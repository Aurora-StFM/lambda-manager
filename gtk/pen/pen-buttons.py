#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""lambda-manager-gtk-pen: runs a command for each press of the Surface pen's
top button. Started with the desktop session (XDG autostart), in GNOME and
Plasma alike.

The pen's top button is a Bluetooth keyboard ("Surface ... Pen Keyboard")
that sends Win+F20 (click), Win+F19 (double click) and Win+F18 (press and
hold). Its device node only exists while the pen is connected. This watches
for it, grabs it (EVIOCGRAB, so the desktop never sees those keys, Meta
included) and runs the command set on Lambda Manager's Pen page. A udev rule
gives the logged-in user access to that one device.

A port of the Qt version's lambda-manager-pen; it reads and writes the same
settings file, so the two can be swapped. Only one should run: the first to
grab the device gets the presses.
"""

import fcntl
import os
import re
import struct
import sys

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

sys.path.insert(0, "@PKGDATADIR@")
try:
    from lambda_manager import settings  # noqa: E402
except ImportError:  # run from the source tree
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from lambda_manager import settings  # noqa: E402

EVIOCGRAB = 0x40044590  # _IOW('E', 0x90, int)
EV_KEY = 1
KEY_F18, KEY_F19, KEY_F20 = 188, 189, 190
PRESSES = {KEY_F20: "click", KEY_F19: "doubleclick", KEY_F18: "hold"}
# struct input_event on 64-bit Linux: struct timeval, u16 type, u16 code, s32 value
EVENT = struct.Struct("llHHi")
PEN_KEYBOARD = re.compile(r"^Surface.*Pen.*Keyboard$")


def log(msg):
    print("lambda-manager-gtk-pen: " + msg, flush=True)


def read_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


class PenButtons:
    def __init__(self):
        self.fd = -1
        self.watch = 0
        self.buffer = b""
        # New device nodes appear in /dev/input when the pen connects; the
        # user's access (udev "uaccess") can follow a moment later, so try at
        # once and a few times shortly after, and every 10 s as a fallback.
        # The node goes away while the pen sleeps; a press that wakes it
        # recreates the node, and opening it at once wins the race for that
        # first press in practice.
        self.monitor = Gio.File.new_for_path("/dev/input").monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.monitor.connect("changed", self.on_dev_changed)
        GLib.timeout_add_seconds(10, self.scan_timer)
        self.scan()

    def on_dev_changed(self, *_args):
        for ms in (0, 100, 300, 800):
            GLib.timeout_add(ms, self.scan_once)

    def scan_once(self):
        self.scan()
        return False

    def scan_timer(self):
        self.scan()
        return True

    def scan(self):
        if self.fd >= 0:
            return
        for event_dir in sorted(os.listdir("/sys/class/input")):
            if not event_dir.startswith("event"):
                continue
            sys_dir = os.path.join("/sys/class/input", event_dir)
            name = read_file(sys_dir + "/device/name")
            if not PEN_KEYBOARD.match(name):
                continue
            node = "/dev/input/" + event_dir
            try:
                fd = os.open(node, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
            except OSError as e:
                log("can't open %s: %s (is the udev rule installed?)" % (node, e.strerror))
                continue
            try:
                fcntl.ioctl(fd, EVIOCGRAB, 1)
            except OSError as e:
                log("can't grab %s: %s" % (node, e.strerror))
            self.fd = fd
            self.buffer = b""
            self.watch = GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self.on_input)
            log("listening to %s (%s)" % (node, name))
            # The pen only reports its battery while connected: note it for
            # the Pen page. BlueZ reads it shortly after the connection.
            address = read_file(sys_dir + "/device/uniq")
            for ms in (3000, 8000):
                GLib.timeout_add(ms, self.record_battery, address)
            return

    def on_input(self, fd, condition):
        while True:
            try:
                chunk = os.read(fd, EVENT.size * 16)
            except BlockingIOError:
                return True
            except OSError:
                chunk = b""
            if not chunk:
                # ENODEV or end of file: the pen disconnected (it sleeps a few
                # seconds after being put down) and its node went away.
                self.close()
                return False
            self.buffer += chunk
            while len(self.buffer) >= EVENT.size:
                _sec, _usec, kind, code, value = EVENT.unpack_from(self.buffer)
                self.buffer = self.buffer[EVENT.size:]
                if kind == EV_KEY and value == 1 and code in PRESSES:
                    self.run(PRESSES[code])

    def close(self):
        os.close(self.fd)
        self.fd = -1
        self.watch = 0
        log("pen disconnected")

    @staticmethod
    def record_battery(address):
        if not address:
            return False
        path = "/org/bluez/hci0/dev_" + address.upper().replace(":", "_")
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            reply = bus.call_sync(
                "org.bluez", path, "org.freedesktop.DBus.Properties", "Get",
                GLib.Variant("(ss)", ("org.bluez.Battery1", "Percentage")),
                None, Gio.DBusCallFlags.NONE, 2000, None,
            )
        except GLib.Error:
            return False
        percent = int(reply.unpack()[0])
        settings.set("Pen/lastBattery", percent)
        settings.set("Pen/lastBatteryTime", GLib.DateTime.new_now_utc().format("%Y-%m-%dT%H:%M:%SZ"))
        log("pen battery: %d %%" % percent)
        return False

    @staticmethod
    def run(press):
        # Read the setting on every press, so changes on the Pen page apply
        # at once.
        command = settings.get("Pen/" + press).strip()
        log("top button: %s -> %s" % (press, command or "(nothing set)"))
        if command:
            # GLib reaps the child itself, so finished commands don't linger.
            try:
                GLib.spawn_async(["/bin/sh", "-c", command], flags=GLib.SpawnFlags.STDIN_FROM_DEV_NULL)
            except GLib.Error as e:
                log("couldn't run the command: %s" % e.message)


def main():
    PenButtons()
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
