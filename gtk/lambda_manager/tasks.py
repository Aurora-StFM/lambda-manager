# SPDX-License-Identifier: GPL-3.0-or-later
"""Running slow work off the main loop, and the root helper.

The helper (lambda-manager-gtk-helper) runs as root through pkexec, which
asks polkit, and only knows a fixed list of actions. It has two entry points
with their own polkit actions: "admin" (restarting the kit's services, asks
for the password, remembered for a few minutes) and "user" (reading the
serial number and setting the Surface power mode, no password for the active
user).
"""

import os
import threading

from gi.repository import Gio, GLib

from . import config

_ = config.gettext


def in_thread(work, done):
    """Run work() in a thread and done(result) back on the main loop."""

    def runner():
        try:
            result = work()
        except Exception as e:  # report, don't lose the callback
            result = e
        GLib.idle_add(lambda: done(result) and False)

    threading.Thread(target=runner, daemon=True).start()


def helper(group, args, done):
    """Run the root helper's action; done(ok, output or error message)."""
    program = os.path.join(config.LIBEXECDIR, "%s-helper" % group)
    try:
        proc = Gio.Subprocess.new(
            ["pkexec", program] + list(args),
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE,
        )
    except GLib.Error as e:
        done(False, _("Couldn't run pkexec: %s") % e.message)
        return

    def finished(p, result):
        try:
            _ok, out, err = p.communicate_utf8_finish(result)
        except GLib.Error as e:
            done(False, e.message)
            return
        status = p.get_exit_status()
        out = (out or "").strip()
        err = (err or "").strip()
        prefix = "lambda-manager-gtk-helper: "
        err = "\n".join(line[len(prefix):] if line.startswith(prefix) else line for line in err.splitlines())
        if status == 0:
            done(True, out)
        elif status == 126:
            # pkexec's own codes (the helper only exits with 1 or 2): 126 is
            # a dismissed or refused password dialog, 127 a pkexec error
            done(False, _("Not authorised."))
        elif status == 127:
            done(False, _("pkexec couldn't run the helper: %s") % (err or program))
        else:
            done(False, err or out or _("The helper failed (exit code %d).") % status)

    proc.communicate_utf8_async(None, None, finished)
