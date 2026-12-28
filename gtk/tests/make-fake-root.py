#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write a made-up Surface Pro X /sys, /proc and /etc tree, for running the
GTK version on another computer or in CI:

    gtk/tests/make-fake-root.py /tmp/fake-spx
    LAMBDA_MANAGER_ROOT=/tmp/fake-spx gtk/run-from-source

Only the files the app reads; values like an SQ2 on battery.
"""

import os
import sys

root = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fake-spx"


def put(path, value):
    p = root + path
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(str(value) + "\n")


def link(path, target):
    p = root + path
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.lexists(p):
        os.symlink(target, p)


dmi = "/sys/class/dmi/id/"
put(dmi + "product_name", "Surface Pro X")
put(dmi + "product_sku", "Surface_Pro_X_2010")
put(dmi + "bios_version", "4.234.140")
put(dmi + "bios_date", "04/30/2025")

cf = "/sys/devices/system/cpu/cpufreq/"
for policy, cur, top in (("policy0", 1363200, 1804800), ("policy4", 1536000, 3148800)):
    put(cf + policy + "/cpuinfo_max_freq", top)
    put(cf + policy + "/scaling_cur_freq", cur)
    put(cf + policy + "/scaling_max_freq", top)
    put(cf + policy + "/scaling_governor", "schedutil")
put("/sys/class/devfreq/2c00000.gpu/cur_freq", 180000000)
put("/sys/class/devfreq/2c00000.gpu/max_freq", 700000000)
for i, (kind, temp) in enumerate((("cpu0-thermal", 41200), ("cpu4-top-thermal", 44800), ("gpu-thermal", 39000))):
    put("/sys/class/thermal/thermal_zone%d/type" % i, kind)
    put("/sys/class/thermal/thermal_zone%d/temp" % i, temp)

put("/proc/meminfo", "MemTotal:       15938524 kB\nMemFree:         8000000 kB")
put("/etc/os-release", 'NAME="Fedora Linux"\nPRETTY_NAME="Fedora Linux 44 (KDE Plasma Desktop Edition)"')
put("/sys/bus/serial/devices/serial1-0/sam/firmware_version", "14.900.139")

bat = "/sys/class/power_supply/BAT1/"
for name, value in (
    ("type", "Battery"), ("present", 1), ("status", "Discharging"), ("capacity", 74),
    ("energy_now", 29612000), ("energy_full", 40100000), ("energy_full_design", 45400000),
    ("power_now", 3620000), ("voltage_now", 7900000), ("cycle_count", 312),
    ("manufacturer", "DYN"), ("model_name", "M1087426"), ("technology", "Li-poly"),
):
    put(bat + name, value)
put("/sys/class/power_supply/ADP1/type", "Mains")
put("/sys/class/power_supply/ADP1/online", 0)

put("/sys/class/platform-profile/platform-profile-0/choices", "low-power balanced balanced-performance performance")
put("/sys/class/platform-profile/platform-profile-0/profile", "balanced")

for i, (name, state) in enumerate((("modem", "running"), ("slpi", "running"), ("cdsp", "offline"), ("adsp", "running"))):
    put("/sys/class/remoteproc/remoteproc%d/name" % i, name)
    put("/sys/class/remoteproc/remoteproc%d/state" % i, state)
put("/proc/asound/cards", " 0 [Surface        ]: SC8180X-SPX - Surface Pro X")

# The Type Cover: keyboard (instance 01) and touchpad (03) under the KIP hub.
for instance, product, version in (("01", "09AE", "0110"), ("03", "09AF", "0110")):
    real = "/sys/devices/platform/surface_aggregator/01:15:02:%s:00/0019:045E:%s.000%s" % (instance, product, instance[1])
    put(real + "/input/input%s/id/version" % instance, version)
    link("/sys/bus/hid/devices/0019:045E:%s.000%s" % (product, instance[1]), root + real)

print(root)
