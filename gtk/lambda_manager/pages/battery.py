# SPDX-License-Identifier: GPL-3.0-or-later
"""The Battery page: charge, health and power, refreshed every few seconds."""

from gi.repository import Adw, Gtk

from .. import config, sysfs
from ..widgets import Section, battery_bar, group, info_row, set_info

_ = config.gettext


def hours_minutes(hours):
    minutes = round(hours * 60)
    return _("%d h %02d min") % (minutes // 60, minutes % 60)


def read_battery():
    bat = sysfs.power_supply("Battery")
    b = {"present": bool(bat) and sysfs.read(bat + "/present") != "0"}

    # The Surface charger (Surface Connect) shows up as "Mains", USB-C
    # charging as "USB".
    b["charger"] = any(
        s and sysfs.read(s + "/online") == "1" for s in (sysfs.power_supply("Mains"), sysfs.power_supply("USB"))
    )
    if not b["present"]:
        return b

    def num(name):
        return sysfs.number("%s/%s" % (bat, name))

    b["percent"] = int(num("capacity"))
    b["status"] = sysfs.read(bat + "/status")
    b["charging"] = b["status"] == "Charging"
    cycles = sysfs.read(bat + "/cycle_count")
    b["cycles"] = int(cycles) if cycles.isdigit() else -1
    b["maker"] = " · ".join(
        x for x in (sysfs.read(bat + "/manufacturer"), sysfs.read(bat + "/model_name"), sysfs.read(bat + "/technology")) if x
    )

    # The driver reports energy (uWh, power in uW) or charge (uAh, current in
    # uA) depending on the battery's units; convert charge with the design
    # voltage.
    volt_now = num("voltage_now") / 1e6
    if sysfs.read(bat + "/energy_full"):
        now, full, design = num("energy_now") / 1e6, num("energy_full") / 1e6, num("energy_full_design") / 1e6
        power = abs(num("power_now")) / 1e6
    else:
        volt = num("voltage_min_design") / 1e6 or volt_now
        now, full, design = (num(n) / 1e6 * volt for n in ("charge_now", "charge_full", "charge_full_design"))
        power = abs(num("current_now")) / 1e6 * volt_now
    b.update(now=now, full=full, design=design, power=power)
    b["health"] = round(100 * full / design) if design > 0 else 0

    b["time"] = ""
    if power > 0.5:
        if b["status"] == "Discharging":
            b["time"] = _("%s left") % hours_minutes(now / power)
        elif b["charging"] and full > now:
            b["time"] = _("%s until full") % hours_minutes((full - now) / power)
    return b


class BatteryPage(Section):
    icon_name = ("battery-level-100-symbolic", "battery-full-symbolic", "battery-100-symbolic")
    interval = 5

    def __init__(self):
        super().__init__(_("Battery"), "battery")

        self.missing = Adw.StatusPage(icon_name="battery-missing-symbolic", title=_("No battery found"))

        top = group()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, halign=Gtk.Align.CENTER,
                      width_request=320, margin_bottom=12)
        self.percent = Gtk.Label()
        self.percent.add_css_class("title-1")
        self.bar = battery_bar(320)
        self.state = Gtk.Label()
        self.state.add_css_class("dim-label")
        box.append(self.percent)
        box.append(self.bar)
        box.append(self.state)
        top.add(box)
        self.top = top
        self.page.add(top)

        now = group(_("Now"))
        self.charger = info_row(_("Charger"))
        self.power = info_row(_("Using"))
        self.source = info_row(_("Power"))
        self.energy = info_row(_("Energy"))
        for r in (self.charger, self.power, self.source, self.energy):
            now.add(r)
        self.now = now
        self.page.add(now)

        health = group(_("Health"))
        self.capacity = info_row(_("Capacity"))
        self.cycles = info_row(_("Charge cycles"))
        self.cell = info_row(_("Battery"))
        for r in (self.capacity, self.cycles, self.cell):
            health.add(r)
        self.health = health
        self.page.add(health)

        self.missing_group = group()
        self.missing_group.add(self.missing)
        self.page.add(self.missing_group)

    def refresh(self):
        b = read_battery()
        present = b["present"]
        for g in (self.top, self.now, self.health):
            g.set_visible(present)
        self.missing_group.set_visible(not present)
        if not present:
            return

        self.percent.set_markup('<span size="300%%" weight="bold">%d %%</span>' % b["percent"])
        self.bar.set_value(b["percent"])
        self.state.set_label(" · ".join(x for x in (b["status"], b["time"]) if x))

        set_info(self.charger, _("Connected") if b["charger"] else _("Not connected"))
        # Only while the battery charges or discharges; when it's full on the
        # charger, the charger powers the Surface.
        moving = b["charging"] or b["status"] == "Discharging"
        self.power.set_visible(moving)
        self.power.set_title(_("Charging at") if b["charging"] else _("Using"))
        set_info(self.power, _("%.1f W") % b["power"])
        self.source.set_visible(b["charger"] and not moving)
        set_info(
            self.source,
            _("From the charger (battery full)") if b["status"] == "Full" else _("From the charger (battery not charging)"),
        )
        set_info(self.energy, _("%.1f of %.1f Wh") % (b["now"], b["full"]))

        if b["design"] > 0:
            set_info(self.capacity, _("%d %% of new (%.1f of %.1f Wh)") % (b["health"], b["full"], b["design"]))
        else:
            set_info(self.capacity, _("Unknown"))
        set_info(self.cycles, str(b["cycles"]) if b["cycles"] >= 0 else _("Unknown"))
        set_info(self.cell, b["maker"], hide_empty=True)
