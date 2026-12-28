# SPDX-License-Identifier: GPL-3.0-or-later
"""The Performance page: the desktop's power profile, the Surface's own power
mode, and live clocks, GPU load and temperature."""

from gi.repository import Adw, Gio, GLib, Gtk

from .. import config, sysfs, tasks
from ..gpuload import GpuLoad
from ..widgets import Section, group, info_row, note, set_info

_ = config.gettext

# The power profile service: power-profiles-daemon, or tuned-ppd on Fedora,
# under its newer and its older name.
PPD = [
    ("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles"),
    ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles"),
]
PROFILES = [("power-saver", _("Power saver")), ("balanced", _("Balanced")), ("performance", _("Performance"))]
# Named as on Windows' power slider.
MODE_NAMES = {
    "low-power": _("Battery saver"),
    "balanced": _("Recommended"),
    "balanced-performance": _("Better performance"),
    "performance": _("Best performance"),
}


def _bus():
    try:
        return Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    except GLib.Error:
        return None


def get_profile(bus):
    """(service name, path, active profile) of the first service that answers."""
    for name, path in PPD:
        try:
            reply = bus.call_sync(name, path, "org.freedesktop.DBus.Properties", "Get",
                                  GLib.Variant("(ss)", (name, "ActiveProfile")),
                                  None, Gio.DBusCallFlags.NO_AUTO_START, 2000, None)
            return name, path, reply.unpack()[0]
        except GLib.Error:
            continue
    return "", "", ""


def mhz(p, divisor):
    return round(sysfs.number(p) / divisor)


class RadioRows:
    """Rows with a radio button each, for one exclusive choice."""

    def __init__(self, grp, choices, on_pick):
        self.group = grp
        self.rows = {}
        self.updating = False
        first = None
        for value, label in choices:
            check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            if first is None:
                first = check
            else:
                check.set_group(first)
            row = Adw.ActionRow(title=label, activatable_widget=check)
            row.add_prefix(check)
            check.connect("toggled", self._toggled, value, on_pick)
            grp.add(row)
            self.rows[value] = (row, check)

    def _toggled(self, check, value, on_pick):
        if check.get_active() and not self.updating:
            on_pick(value)

    def select(self, value, sensitive=True):
        self.updating = True
        for v, (row, check) in self.rows.items():
            check.set_active(v == value)
            row.set_sensitive(sensitive)
        self.updating = False

    def clear(self):
        for row, _check in self.rows.values():
            self.group.remove(row)
        self.rows = {}


class PerformancePage(Section):
    icon_name = ("power-profile-balanced-symbolic", "battery-profile-balanced-symbolic", "speedometer-symbolic")
    interval = 2

    def __init__(self):
        super().__init__(_("Performance"), "performance")
        self.bus = _bus()
        self.ppd = ("", "")
        self.mode_busy = False
        self.gpu = GpuLoad()

        self.profile_group = group(_("Power profile"))
        self.profiles = RadioRows(self.profile_group, PROFILES, self.set_profile)
        self.profile_note = note("")
        self.profile_group.add(self.profile_note)
        self.page.add(self.profile_group)

        self.mode_group = group(_("Surface power mode"))
        self.modes = None
        self.mode_choices = []
        self.mode_note = note("")
        self.mode_group.add(self.mode_note)
        self.page.add(self.mode_group)

        now = group(_("Right now"))
        self.fast = info_row(_("Fast cores (4–7)"))
        self.efficient = info_row(_("Efficient cores (0–3)"))
        self.gpu_clock = info_row(_("Graphics"))
        self.gpu_load = info_row(_("Graphics load"))
        self.governor = info_row(_("CPU governor"))
        self.temp = info_row(_("Hottest CPU sensor"))
        for r in (self.fast, self.efficient, self.gpu_clock, self.gpu_load, self.governor, self.temp):
            now.add(r)
        self.page.add(now)

    def refresh(self):
        # The desktop's power profile.
        name, path, profile = get_profile(self.bus) if self.bus else ("", "", "")
        self.ppd = (name, path)
        self.profiles.select(profile, sensitive=bool(name))
        self.profile_note.set_label(
            _("The same switch as in the desktop's power menu. On the Surface Pro X it doesn't do much yet: "
              "power saver only writes to disk less often, and performance holds every core at full speed, "
              "which mostly makes heat. Profiles made for this Surface are planned.")
            if name else
            _("No power profile service (tuned-ppd or power-profiles-daemon) is running.")
        )

        # The Surface's power mode, from the EC through the platform profile
        # class (kernel-spx 6.18.3-18 or later).
        profiles = sysfs.glob("/sys/class/platform-profile/platform-profile-*")
        choices = sysfs.read(profiles[0] + "/choices").split() if profiles else []
        mode = sysfs.read(profiles[0] + "/profile") if profiles else ""
        if choices != self.mode_choices:
            if self.modes:
                self.modes.clear()
            self.mode_group.remove(self.mode_note)
            self.modes = RadioRows(self.mode_group, [(c, MODE_NAMES.get(c, c)) for c in choices], self.set_mode)
            self.mode_group.add(self.mode_note)
            self.mode_choices = choices
        if self.modes:
            self.modes.select(mode, sensitive=not self.mode_busy)
        self.mode_note.set_label(
            _("The embedded controller's own setting, the one Windows' power slider changes. What it changes "
              "on the Surface Pro X, which has no fan, isn't known yet.")
            if profiles else _("Not available: needs kernel-spx 6.18.3-18 or later.")
        )

        # Clocks: policy4 is the fast cluster (cpu4-7), policy0 the efficient one.
        cf = "/sys/devices/system/cpu/cpufreq/"
        set_info(self.fast, _("%d MHz (up to %d)") % (mhz(cf + "policy4/scaling_cur_freq", 1000),
                                                     mhz(cf + "policy4/scaling_max_freq", 1000)))
        set_info(self.efficient, _("%d MHz (up to %d)") % (mhz(cf + "policy0/scaling_cur_freq", 1000),
                                                          mhz(cf + "policy0/scaling_max_freq", 1000)))
        gpus = sysfs.glob("/sys/class/devfreq/*.gpu")
        if gpus:
            set_info(self.gpu_clock, _("%d MHz (up to %d)") % (mhz(gpus[0] + "/cur_freq", 1e6),
                                                              mhz(gpus[0] + "/max_freq", 1e6)))
        else:
            set_info(self.gpu_clock, _("Unknown"))
        load = self.gpu.sample()
        set_info(self.gpu_load, _("%d %%") % load if load >= 0 else _("Measuring…"))
        set_info(self.governor, sysfs.read(cf + "policy0/scaling_governor"))

        # Hottest CPU sensor (zones "cpu0-thermal" ... "cpu7-bottom-thermal").
        temp = 0.0
        for zone in sysfs.glob("/sys/class/thermal/thermal_zone*"):
            if sysfs.read(zone + "/type").startswith("cpu"):
                temp = max(temp, sysfs.number(zone + "/temp") / 1000)
        set_info(self.temp, _("%.1f °C") % temp if temp > 0 else _("Unknown"))

    def set_profile(self, profile):
        # Allowed for the active user without a password, as in the desktop's
        # own switch.
        name, path = self.ppd
        if not name:
            return

        def done(conn, result):
            try:
                conn.call_finish(result)
                self.error("")
            except GLib.Error as e:
                self.error(_("Couldn't switch the power profile: %s") % Gio.DBusError.strip_remote_error(e))
            self.refresh()

        self.bus.call(name, path, "org.freedesktop.DBus.Properties", "Set",
                      GLib.Variant("(ssv)", (name, "ActiveProfile", GLib.Variant("s", profile))),
                      None, Gio.DBusCallFlags.NONE, 5000, None, done)

    def set_mode(self, mode):
        if self.mode_busy:
            return
        self.mode_busy = True

        def done(ok, output):
            self.mode_busy = False
            self.error("" if ok else output)
            self.refresh()

        tasks.helper("user", ["set-power-mode", mode], done)
