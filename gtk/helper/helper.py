#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-3.0-or-later
"""Lambda Manager's root helper (GTK version), run through pkexec.

Two entry points start it, each with its own polkit action:

  admin-helper  restart-audio | stop-audio | restart-sensors | restart-touch
                (asks for the administrator password, kept for a few minutes)
  user-helper   read-serial | set-power-mode MODE
                (no password for the active local user)

The entry point passes --group, and each group only accepts its own actions.
No action takes an argument except set-power-mode, whose mode must be one of
the kernel's own choices, so the helper can't be made to run or write
anything else. It reuses the kit's scripts instead of copying their logic.
"""

import glob
import os
import subprocess
import sys

AUDIO_SCRIPT = "/usr/libexec/surface-pro-x/surface-pro-x-audio-sleep"
# Written by the script's "stop" when it stopped a running DSP.
AUDIO_STATE = "/run/surface-pro-x/adsp-was-running"
# pkexec's environment is minimal; set a known PATH for systemctl.
os.environ["PATH"] = "/usr/sbin:/usr/bin:/sbin:/bin"


class Failed(Exception):
    pass


def run(args, timeout):
    try:
        done = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise Failed("%s timed out" % " ".join(args)) from None
    except OSError as e:
        raise Failed("couldn't run %s: %s" % (args[0], e.strerror)) from None
    if done.returncode != 0:
        output = done.stdout.decode("utf-8", "replace").strip()
        raise Failed("%s failed: %s" % (" ".join(args), output))


def unit_installed(unit):
    out = subprocess.run(
        ["systemctl", "list-unit-files", "--no-legend", unit], capture_output=True, timeout=10, check=False
    ).stdout
    return bool(out.strip())


def need_audio_script():
    if not os.path.exists(AUDIO_SCRIPT):
        raise Failed("%s is missing; is surface-pro-x-support installed?" % AUDIO_SCRIPT)


def restart_audio():
    # The kit's sleep script does the whole job: "stop" closes PipeWire and
    # stops the ADSP if it runs; "start" (after a stop) or "restore" starts
    # the ADSP, waits for the sound card (rebinding the card driver if it
    # doesn't come), keeps the speaker links powered and restarts PipeWire.
    need_audio_script()
    run([AUDIO_SCRIPT, "stop"], 60)
    run([AUDIO_SCRIPT, "start" if os.path.exists(AUDIO_STATE) else "restore"], 120)


def stop_audio():
    # "off" stops the ADSP like "stop", then brings PipeWire back without it
    # (as after boot) and forgets that the DSP was running, so the next
    # resume from sleep doesn't start it again. Added in support 1.26.
    need_audio_script()
    with open(AUDIO_SCRIPT, "rb") as f:
        if b"\n    off)" not in f.read():
            raise Failed("Stopping audio needs surface-pro-x-support 1.26 or later.")
    run([AUDIO_SCRIPT, "off"], 90)


def restart_sensors():
    # spx-sensors starts the sensor stack and then restarts iio-sensor-proxy
    # itself, once the sensors are up.
    if not unit_installed("spx-sensors.service"):
        raise Failed("The sensors aren't set up (run tools/setup-sensors.sh from the kit).")
    run(["systemctl", "restart", "spx-sensors.service"], 60)


def restart_touch():
    run(["systemctl", "restart", "surface-pro-x-touch@*.service"], 30)


def read_serial():
    try:
        with open("/sys/class/dmi/id/product_serial", encoding="utf-8") as f:
            print(f.read().strip())
    except OSError as e:
        raise Failed(e.strerror) from None


def set_power_mode(mode):
    # The Surface's power mode (the EC's performance mode) through the
    # platform profile class. Only a mode from the device's own "choices"
    # list is accepted, so nothing else can be written.
    profiles = sorted(glob.glob("/sys/class/platform-profile/platform-profile-*"))
    if not profiles:
        raise Failed("No platform profile (needs kernel-spx 6.18.3-18 or later).")
    base = profiles[0]
    with open(base + "/choices", encoding="utf-8") as f:
        choices = f.read().split()
    if mode not in choices:
        raise Failed('Unknown power mode "%s".' % mode)
    try:
        with open(base + "/profile", "w", encoding="utf-8") as f:
            f.write(mode)
    except OSError as e:
        raise Failed(e.strerror) from None


GROUPS = {
    "admin": {
        "restart-audio": restart_audio,
        "stop-audio": stop_audio,
        "restart-sensors": restart_sensors,
        "restart-touch": restart_touch,
    },
    "user": {
        "read-serial": read_serial,
        "set-power-mode": set_power_mode,
    },
}
ARGS = {"set-power-mode": 1}


def main(argv):
    if len(argv) < 3 or argv[0] != "--group" or argv[1] not in GROUPS:
        print("lambda-manager-gtk-helper: started without a valid --group", file=sys.stderr)
        return 2
    actions = GROUPS[argv[1]]
    action, args = argv[2], argv[3:]
    if action not in actions or len(args) != ARGS.get(action, 0):
        print("lambda-manager-gtk-helper: unknown action or arguments: %s" % " ".join(argv[2:]), file=sys.stderr)
        return 2
    if os.geteuid() != 0:
        print("lambda-manager-gtk-helper: must run as root (through pkexec)", file=sys.stderr)
        return 2
    try:
        actions[action](*args)
    except Failed as e:
        print("lambda-manager-gtk-helper: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
