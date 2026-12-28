# SPDX-License-Identifier: GPL-3.0-or-later
"""The settings file shared with the Qt version and the pen button service.

~/.config/lambda-manager/lambda-manager.conf, in the INI format Qt's
QSettings writes: a key "Pen/click" is the key "click" in the group [Pen],
and deeper keys keep their slashes as backslashes ("Accessories/FA5B/model"
is "FA5B\\model" in [Accessories]). Values that contain commas, semicolons,
equals signs or leading or trailing spaces are quoted, with backslashes and
quotes escaped, so QSettings reads them back as one string.

Every call reads the file again (it's tiny), so values written by another
program, such as the pen service, show up at once.
"""

import os
import tempfile

from gi.repository import GLib

FILE = os.path.join(GLib.get_user_config_dir(), "lambda-manager", "lambda-manager.conf")


def _unescape(raw):
    out = []
    quoted = False
    i = 0
    while i < len(raw):
        c = raw[i]
        if c == '"':
            quoted = not quoted
        elif c == "\\" and i + 1 < len(raw):
            i += 1
            n = raw[i]
            if n == "x":
                # \xHHHH: a UTF-16 code unit
                hexdigits = ""
                while i + 1 < len(raw) and len(hexdigits) < 4 and raw[i + 1] in "0123456789abcdefABCDEF":
                    i += 1
                    hexdigits += raw[i]
                out.append(chr(int(hexdigits, 16)) if hexdigits else "x")
            else:
                out.append({"n": "\n", "t": "\t", "r": "\r", "0": "\0"}.get(n, n))
        else:
            out.append(c)
        i += 1
    text = "".join(out)
    if not quoted and text.startswith("@@"):
        text = text[1:]
    return text


def _escape(value):
    needs_quotes = value != value.strip() or any(c in value for c in ",;=")
    out = []
    for c in value:
        if c == "\\":
            out.append("\\\\")
        elif c == '"':
            out.append('\\"')
        elif c == "\n":
            out.append("\\n")
        elif c == "\t":
            out.append("\\t")
        elif ord(c) < 0x20:
            out.append("\\x%04x" % ord(c))
        else:
            out.append(c)
    text = "".join(out)
    if text.startswith("@"):
        text = "@" + text
    return '"' + text + '"' if needs_quotes else text


def _load():
    """[(group, [(key, raw value)])] in file order."""
    groups = []
    current = None
    try:
        with open(FILE, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return groups
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith((";", "#")):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            current = (stripped[1:-1], [])
            groups.append(current)
            continue
        if "=" not in stripped:
            continue
        if current is None:
            current = ("General", [])
            groups.append(current)
        key, raw = stripped.split("=", 1)
        current[1].append((key.strip(), raw.strip()))
    return groups


def _split(name):
    group, _, key = name.partition("/")
    if not key:
        return "General", group
    return group, key.replace("/", "\\")


def get(name, default=""):
    """The value of a key such as "Pen/click", as a string."""
    group, key = _split(name)
    for g, items in _load():
        if g == group:
            for k, raw in items:
                if k == key:
                    return _unescape(raw)
    return default


def get_int(name, default=-1):
    try:
        return int(get(name, ""))
    except ValueError:
        return default


def set(name, value):  # noqa: A001 (mirrors QSettings::setValue)
    """Write one key, keeping the rest of the file as it is."""
    group, key = _split(name)
    raw = _escape(str(value))
    groups = _load()
    for g, items in groups:
        if g == group:
            for i, (k, _) in enumerate(items):
                if k == key:
                    items[i] = (key, raw)
                    break
            else:
                items.append((key, raw))
            break
    else:
        groups.append((group, [(key, raw)]))

    text = "\n\n".join("[%s]\n%s" % (g, "\n".join("%s=%s" % kv for kv in items)) for g, items in groups if items)
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    # Write to a temporary file and rename, so a reader never sees half a file.
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(FILE), prefix=".lambda-manager.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    os.replace(tmp, FILE)
