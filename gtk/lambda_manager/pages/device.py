# SPDX-License-Identifier: GPL-3.0-or-later
"""The Device page: model, chip, memory, firmware and software versions."""

import math
import os
import re

from gi.repository import Gdk, Gtk

from .. import config, sysfs, tasks
from ..widgets import Section, group, heading_label, info_row, picture, set_info

_ = config.gettext


def package_version(name):
    """ "kernel-spx-6.18.3-20.aarch64" -> "6.18.3-20"; empty if not installed."""
    v = sysfs.run(["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}\\n", name])
    if not v or "not installed" in v:
        return ""
    return v.splitlines()[0]


def os_name():
    m = re.search(r'^PRETTY_NAME="?([^"\n]*)"?$', sysfs.read("/etc/os-release"), re.MULTILINE)
    return m.group(1) if m else "Linux"


def read_info():
    """Everything on the page (some of it takes a moment: rpm)."""
    dmi = "/sys/class/dmi/id/"
    info = {
        "model": sysfs.read(dmi + "product_name")
        or sysfs.read("/sys/firmware/devicetree/base/model").replace("\0", ""),
        "sku": sysfs.read(dmi + "product_sku"),
        "uefi_version": sysfs.read(dmi + "bios_version"),
        "uefi_date": sysfs.read(dmi + "bios_date"),
    }

    # The SQ1 and SQ2 differ in the fast cores' top clock (2.99 vs 3.15 GHz).
    big = sysfs.number("/sys/devices/system/cpu/cpufreq/policy4/cpuinfo_max_freq") / 1e6
    little = sysfs.number("/sys/devices/system/cpu/cpufreq/policy0/cpuinfo_max_freq") / 1e6
    if big > 0:
        chip = "Microsoft SQ2" if big > 3.05 else "Microsoft SQ1"
        info["processor"] = "%s (4 × %.2f GHz + 4 × %.2f GHz)" % (chip, big, little)
    else:
        info["processor"] = os.uname().machine

    # MemTotal leaves out what firmware and the DSPs reserve, so it's a little
    # below the installed RAM (15.2 GiB on a 16 GB Surface): round up to the
    # next whole 4 GB, as the RAM comes in 8 or 16 GB.
    m = re.search(r"^MemTotal:\s+(\d+) kB", sysfs.read("/proc/meminfo"), re.MULTILINE)
    info["memory"] = "%d GB" % (math.ceil(int(m.group(1)) / 1024 / 1024 / 4) * 4) if m else ""

    # The EC (SAM) reports its firmware version in the "sam" attribute group
    # of its serial device (.../serial1-0/sam/firmware_version).
    info["ec"] = ""
    for dev in sysfs.glob("/sys/bus/serial/devices/*"):
        v = sysfs.read(dev + "/sam/firmware_version")
        if v:
            info["ec"] = v
            break

    info["kernel"] = os.uname().release
    info["support"] = package_version("surface-pro-x-support")
    info["firmware"] = package_version("surface-pro-x-firmware")
    info["os"] = os_name()
    return info


class DevicePage(Section):
    icon_name = "computer-symbolic"

    def __init__(self):
        super().__init__(_("Device"), "device")
        self.info = {}
        self.serial = ""

        copy = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=_("Copy details"))
        copy.connect("clicked", self.copy_report)
        self.header.pack_end(copy)

        # A drawing of the device, or the user's own photo
        # (~/.local/share/lambda-manager/images/device.png).
        top = group()
        box = Gtk.Box(spacing=24, halign=Gtk.Align.CENTER, margin_bottom=12)
        box.append(picture("device", 240, 160))
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, spacing=4)
        self.title = heading_label(css="title-1")
        self.subtitle = heading_label(dim=True)
        text.append(self.title)
        text.append(self.subtitle)
        box.append(text)
        top.add(box)
        self.page.add(top)

        hw = group(_("Hardware"))
        self.model = info_row(_("Model"))
        self.sku = info_row(_("SKU"))
        self.processor = info_row(_("Processor"))
        self.memory = info_row(_("Memory"))
        self.serial_row = info_row(_("Serial number"))
        self.serial_button = Gtk.Button(label=_("Show"), valign=Gtk.Align.CENTER)
        self.serial_button.connect("clicked", self.reveal_serial)
        self.serial_row.add_suffix(self.serial_button)
        for r in (self.model, self.sku, self.processor, self.memory, self.serial_row):
            hw.add(r)
        self.page.add(hw)

        fw = group(_("Firmware"))
        self.uefi = info_row(_("UEFI"))
        self.ec = info_row(_("Embedded controller"))
        fw.add(self.uefi)
        fw.add(self.ec)
        self.page.add(fw)

        sw = group(_("Software"))
        self.os = info_row(_("Operating system"))
        self.kernel = info_row(_("Kernel"))
        self.support = info_row(_("Support package"))
        self.firmware = info_row(_("Firmware package"))
        for r in (self.os, self.kernel, self.support, self.firmware):
            sw.add(r)
        self.page.add(sw)

    def refresh(self):
        tasks.in_thread(read_info, self.show_info)

    def show_info(self, info):
        if isinstance(info, Exception):
            self.error(str(info))
            return
        self.info = info
        self.title.set_label(info["model"] or _("Unknown device"))
        self.subtitle.set_label(info["processor"])
        set_info(self.model, info["model"])
        set_info(self.sku, info["sku"], hide_empty=True)
        set_info(self.processor, info["processor"])
        set_info(self.memory, info["memory"])
        uefi = info["uefi_version"]
        if info["uefi_date"]:
            uefi = _("%s (%s)") % (uefi, info["uefi_date"])
        set_info(self.uefi, uefi)
        set_info(self.ec, info["ec"] or _("Unknown"))
        set_info(self.os, info["os"])
        set_info(self.kernel, info["kernel"])
        set_info(self.support, info["support"] or _("Not installed"))
        set_info(self.firmware, info["firmware"] or _("Not installed"))

    def reveal_serial(self, _button):
        def done(ok, output):
            if ok:
                self.serial = output
                set_info(self.serial_row, output)
                self.serial_button.set_visible(False)
                self.error("")
            else:
                self.error(_("Couldn't read the serial number: %s") % output)

        tasks.helper("user", ["read-serial"], done)

    def copy_report(self, _button):
        i = self.info
        lines = []
        for key, value in (
            ("Model", i.get("model")),
            ("SKU", i.get("sku")),
            ("Processor", i.get("processor")),
            ("Memory", i.get("memory")),
            ("UEFI", "%s (%s)" % (i.get("uefi_version", ""), i.get("uefi_date", ""))),
            ("EC firmware", i.get("ec")),
            ("Operating system", i.get("os")),
            ("Kernel", i.get("kernel")),
            ("surface-pro-x-support", i.get("support")),
            ("surface-pro-x-firmware", i.get("firmware")),
        ):
            if value:
                lines.append("%s: %s" % (key, value))
        Gdk.Display.get_default().get_clipboard().set("\n".join(lines))
        self.toast(_("Copied to the clipboard"))
