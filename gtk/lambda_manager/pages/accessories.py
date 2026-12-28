# SPDX-License-Identifier: GPL-3.0-or-later
"""The Accessories page: the Type Cover (through the EC) and Surface
Bluetooth accessories such as the pen, with what they report about
themselves."""

import os
import re

from gi.repository import GLib, Gtk

from .. import bluez, config, settings, sysfs
from ..widgets import Section, battery_bar, group, heading_label, info_row, note, picture, themed_icon

_ = config.gettext

# The Type Cover's parts are HID devices of the EC's KIP hub (target category
# 0x15); their SSAM instance says which part each one is.
KIP = re.compile(r"/01:15:02:(\d\d):00/")
PARTS = {1: _("Keyboard"), 2: _("Pen tray"), 3: _("Touchpad"), 5: _("Firmware update interface")}
# Device Information service (0x180A) characteristics, by 16-bit UUID.
INFO_FIELDS = [
    ("00002a29", "manufacturer"),
    ("00002a24", "model"),
    ("00002a26", "firmware"),
    ("00002a27", "hardware"),
    ("00002a28", "software"),
]
SURFACE = re.compile(r"^surface\b", re.IGNORECASE)


def settings_key(address, key):
    return "Accessories/%s/%s" % (address.replace(":", ""), key)


def cover_item():
    details = []
    for hid in sysfs.glob("/sys/bus/hid/devices/0019:045E:*"):
        real = os.path.realpath(sysfs.path(hid))
        m = KIP.search(real + "/")
        if not m:
            continue
        instance = int(m.group(1))
        # HID id "0019:045E:09AE.0002" -> product 09AE
        product = os.path.basename(hid).split(":")[2].split(".")[0]
        version = ""
        for inp in sysfs.glob(hid + "/input/input*"):
            version = sysfs.read(inp + "/id/version")
            if version:
                break
        value = "045E:%s" % product
        if version:
            value += _(", version %s") % version
        details.append((PARTS.get(instance, _("Part %d") % instance), value))
    attached = bool(details)
    return {
        "kind": "cover", "title": _("Type Cover"), "status": _("Attached") if attached else _("Not attached"),
        "ok": attached, "image": "cover", "icon": "", "battery": -1, "note": "", "details": details,
    }


class AccessoriesPage(Section):
    icon_name = "input-keyboard-symbolic"
    interval = 5

    def __init__(self):
        super().__init__(_("Accessories"), "accessories")
        self.bz = bluez.Bluez.get()
        self.handler = 0
        self.groups = []
        self.signature = None
        self.info_requested = set()  # addresses whose details were read this connection

        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=_("Refresh"))
        refresh.connect("clicked", lambda _b: self.refresh())
        self.header.pack_end(refresh)

        self.footer = group()
        self.footer.add(note(_('Paired Bluetooth accessories whose name starts with "Surface" are listed here. '
                               "To use your own photos instead of the drawings, put device.png, cover.png or "
                               "pen.png in ~/.local/share/lambda-manager/images.")))

    def activate(self):
        if not self.handler:
            self.handler = self.bz.connect("changed", lambda _b: self.refresh())
        super().activate()

    def deactivate(self):
        if self.handler:
            self.bz.disconnect(self.handler)
            self.handler = 0
        super().deactivate()

    # --- reading ----------------------------------------------------------

    def read_device_information(self, d):
        """Read the Device Information service once per connection; BlueZ
        often has the values already."""
        if not d.connected or not d.services_resolved or d.address in self.info_requested:
            return
        self.info_requested.add(d.address)
        for char in d.gatt_characteristics("0000180a"):
            uuid = char.get_cached_property("UUID")
            uuid = uuid.unpack() if uuid is not None else ""
            for prefix, key in INFO_FIELDS:
                if not uuid.startswith(prefix):
                    continue
                name = settings_key(d.address, key)
                cached = char.get_cached_property("Value")
                if cached is not None and len(cached.unpack()) > 0:
                    settings.set(name, bytes(cached.unpack()).decode("utf-8", "replace").strip("\0 "))
                    continue

                def got(err, result, name=name):
                    if not err and result is not None:
                        text = bytes(result.unpack()[0]).decode("utf-8", "replace").strip("\0 ")
                        settings.set(name, text)
                        self.refresh()

                self.bz.call(char.get_object_path(), bluez.GATT_CHAR, "ReadValue",
                             GLib.Variant("(a{sv})", ({},)), got)

    def bluetooth_item(self, d):
        if d.connected:
            self.read_device_information(d)
        else:
            self.info_requested.discard(d.address)
        pen = bluez.is_pen(d.name)
        level = d.battery

        def stored(key):
            return settings.get(settings_key(d.address, key))

        details = [(label, value) for label, value in (
            (_("Model"), stored("model")),
            (_("Manufacturer"), stored("manufacturer")),
            (_("Firmware"), stored("firmware")),
            (_("Hardware revision"), stored("hardware")),
            (_("Software revision"), stored("software")),
            (_("Bluetooth address"), d.address),
        ) if value]
        # While the pen sleeps, show the last level it reported, marked as such.
        battery_note = ""
        if level < 0 and pen:
            level = settings.get_int("Pen/lastBattery")
            if level >= 0:
                battery_note = _("last reported")
        return {
            "kind": "pen" if pen else "bluetooth", "title": d.name,
            "status": _("Connected") if d.connected else _("Not connected"), "ok": d.connected,
            "image": "pen" if pen else "", "icon": (d.icon or "bluetooth") + "-symbolic",
            "battery": level, "note": battery_note, "details": details,
        }

    def refresh(self):
        items = [cover_item()]
        # Paired Bluetooth devices named "Surface ..." (pen, mouse, headphones).
        for d in self.bz.devices():
            if d.paired and SURFACE.search(d.name):
                items.append(self.bluetooth_item(d))

        # Rebuild only when something changed, so the page doesn't jump.
        signature = repr(items)
        if signature == self.signature:
            return
        self.signature = signature
        for g in self.groups:
            self.page.remove(g)
        self.page.remove(self.footer) if self.footer.get_parent() else None
        self.groups = [self.build(item) for item in items]
        for g in self.groups:
            self.page.add(g)
        self.page.add(self.footer)

    # --- drawing ----------------------------------------------------------

    def build(self, item):
        g = group()
        box = Gtk.Box(spacing=18, margin_bottom=6)
        if item["image"]:
            pic = picture(item["image"], 160, 100)
            pic.set_opacity(1 if item["ok"] else 0.5)
            box.append(pic)
        else:
            names = [item["icon"], item["icon"].removesuffix("-symbolic"), "bluetooth-symbolic", "preferences-system-bluetooth"]
            icon = Gtk.Image(gicon=themed_icon(names), pixel_size=64, width_request=160)
            box.append(icon)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER, hexpand=True)
        title = heading_label(item["title"], css="title-2")
        status = Gtk.Label(label=item["status"], xalign=0)
        status.add_css_class("success" if item["ok"] else "dim-label")
        text.append(title)
        text.append(status)
        if item["battery"] >= 0:
            row = Gtk.Box(spacing=12)
            bar = battery_bar(140)
            bar.set_value(item["battery"])
            bar.set_opacity(0.5 if item["note"] else 1)
            label = Gtk.Label(label=_("%d %% (%s)") % (item["battery"], item["note"]) if item["note"]
                              else _("%d %%") % item["battery"])
            if item["note"]:
                label.add_css_class("dim-label")
            row.append(bar)
            row.append(label)
            text.append(row)
        box.append(text)

        # The picture first, then the details: a preferences group puts its
        # rows before any other widget, so keep them together in one box.
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        column.append(box)
        if item["details"]:
            rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
            rows.add_css_class("boxed-list")
            for label, value in item["details"]:
                rows.append(info_row(label, value))
            column.append(rows)
        if item["kind"] == "pen" and len(item["details"]) <= 1:
            column.append(note(_("Model and firmware show up after the pen has been connected once with "
                                 "Lambda Manager open: press its top button.")))
        g.add(column)
        return g
