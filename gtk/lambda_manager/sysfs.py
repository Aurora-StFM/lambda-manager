# SPDX-License-Identifier: GPL-3.0-or-later
"""Small helpers for reading the kernel's files and running short commands.

LAMBDA_MANAGER_ROOT, if set, is put in front of every absolute path read here
(/sys, /proc, /etc), so the app can be tried against a copied or made-up tree
on another computer.
"""

import glob as _glob
import os
import subprocess

ROOT = os.environ.get("LAMBDA_MANAGER_ROOT", "")


def path(p):
    """The real path of an absolute path, under LAMBDA_MANAGER_ROOT if set."""
    return ROOT + p if ROOT and p.startswith("/") else p


def read(p):
    """Contents of a file, trimmed; empty if it can't be read."""
    try:
        with open(path(p), "rb") as f:
            return f.read().decode("utf-8", "replace").strip()
    except OSError:
        return ""


def number(p, default=0.0):
    """A file's contents as a number, or default."""
    try:
        return float(read(p))
    except ValueError:
        return default


def glob(pattern):
    """Paths matching a pattern, sorted, without the root prefix."""
    found = sorted(_glob.glob(path(pattern)))
    return [f[len(ROOT):] for f in found] if ROOT else found


def exists(p):
    return os.path.exists(path(p))


def power_supply(kind):
    """The first /sys/class/power_supply entry of a type ("Battery", "Mains",
    "USB"), or empty."""
    for s in glob("/sys/class/power_supply/*"):
        if read(s + "/type") == kind:
            return s
    return ""


def remoteproc(name):
    """/sys/class/remoteproc/remoteprocN for the remote processor with this
    name ("adsp", "slpi"), or empty."""
    for r in glob("/sys/class/remoteproc/remoteproc*"):
        if read(r + "/name") == name:
            return r
    return ""


def run(args, timeout=3):
    """Run a command and return its standard output, trimmed; empty on
    failure or timeout."""
    try:
        done = subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.decode("utf-8", "replace").strip()
