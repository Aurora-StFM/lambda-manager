# SPDX-License-Identifier: GPL-3.0-or-later
"""The Pen page: the Surface pen over Bluetooth (connection, battery,
pairing, forgetting) and the top button's commands."""

import os
import shutil

from gi.repository import Adw, GLib, Gtk

from .. import bluez, config, settings, sysfs
from ..widgets import Section, battery_bar, group, heading_label, note, picture

_ = config.gettext
ngettext = config.ngettext

PEN_SERVICE = os.path.join(config.LIBEXECDIR, "lambda-manager-gtk-pen")


def age_text(when):
    """ "just now", "12 minutes ago", "3 hours ago" or a date."""
    minutes = int(GLib.DateTime.new_now_utc().difference(when) / 60e6)
    if minutes < 1:
        return _("just now")
    if minutes < 60:
        return ngettext("%d minute ago", "%d minutes ago", minutes) % minutes
    if minutes < 48 * 60:
        hours = minutes // 60
        return ngettext("%d hour ago", "%d hours ago", hours) % hours
    return when.to_local().format("%x %H:%M")


def tablet_settings_command():
    """The desktop's drawing tablet settings, if there are any."""
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    if "KDE" in desktop and shutil.which("systemsettings"):
        return ["systemsettings", "kcm_tablet"]
    if "GNOME" in desktop and shutil.which("gnome-control-center"):
        return ["gnome-control-center", "wacom"]
    return None


class PenPage(Section):
    icon_name = "document-edit-symbolic"
    interval = 5

    def __init__(self):
        super().__init__(_("Pen"), "pen")
        self.bz = bluez.Bluez.get()
        self.device = None
        self.pairing = False
        self.candidate = None
        self.pair_timeout = 0
        self.handler = 0

        # Pairing progress, with a Cancel button while it runs.
        self.pair_banner = Adw.Banner(button_label=_("Cancel"), use_markup=False)
        self.pair_banner.connect("button-clicked", lambda _b: self.finish_pairing("") if self.pairing
                                 else self.pair_banner.set_revealed(False))
        self.get_child().add_top_bar(self.pair_banner)

        pen = group()
        box = Gtk.Box(spacing=18, margin_bottom=6)
        box.append(picture("pen", 120, 80))
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER, hexpand=True)
        self.name = heading_label(css="title-2")
        self.state = heading_label()
        battery = Gtk.Box(spacing=12)
        self.bar = battery_bar(160)
        self.level = Gtk.Label(xalign=0)
        battery.append(self.bar)
        battery.append(self.level)
        self.battery = battery
        for w in (self.name, self.state, battery):
            text.append(w)
        box.append(text)
        pen.add(box)

        buttons = Gtk.Box(spacing=12, halign=Gtk.Align.END, margin_top=6)
        self.forget_button = Gtk.Button(label=_("Forget"))
        self.forget_button.add_css_class("destructive-action")
        self.forget_button.connect("clicked", self.forget)
        self.pair_button = Gtk.Button(label=_("Pair a pen"))
        self.pair_button.add_css_class("suggested-action")
        self.pair_button.connect("clicked", self.start_pairing)
        buttons.append(self.forget_button)
        buttons.append(self.pair_button)
        pen.add(buttons)
        self.page.add(pen)

        top = group(_("Top button"), _("Any command you'd type in a terminal; empty does nothing. It runs in "
                                       "the background with your session, so the button works with Lambda "
                                       "Manager closed."))
        self.entries = {}
        for press, title, example in (
            ("click", _("Click"), "rnote"),
            ("doubleclick", _("Double click"), "gnome-screenshot -i"),
            ("hold", _("Press and hold"), "xournalpp"),
        ):
            row = Adw.EntryRow(title=_("%s (for example %s)") % (title, example), show_apply_button=True)
            row.set_text(settings.get("Pen/" + press))
            row.connect("apply", self.save_command, press)
            top.add(row)
            self.entries[press] = row
        self.service = Adw.ActionRow(title=_("Button service"))
        self.service_button = Gtk.Button(label=_("Start"), valign=Gtk.Align.CENTER)
        self.service_button.connect("clicked", self.start_service)
        self.service.add_suffix(self.service_button)
        top.add(self.service)
        self.page.add(top)

        self.tablet_command = tablet_settings_command()
        if self.tablet_command:
            tablet = group(_("Pressure and side button"))
            row = Adw.ActionRow(title=_("Drawing tablet settings"), activatable=True)
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            row.connect("activated", lambda _r: GLib.spawn_async(self.tablet_command, flags=GLib.SpawnFlags.SEARCH_PATH))
            tablet.add(row)
            self.page.add(tablet)

        self.pair_note = note("")

    # --- shown and hidden -------------------------------------------------

    def activate(self):
        if not self.handler:
            self.handler = self.bz.connect("changed", self.on_bluez)
        super().activate()

    def deactivate(self):
        # Keep listening while a pairing runs, even if another page is shown.
        if self.handler and not self.pairing:
            self.bz.disconnect(self.handler)
            self.handler = 0
        super().deactivate()

    def on_bluez(self, _bz):
        self.try_pair_any()
        self.refresh()

    # --- state ------------------------------------------------------------

    def refresh(self):
        available = self.bz.running and bool(self.bz.adapter())
        self.device = next((d for d in self.bz.devices() if bluez.is_pen(d.name) and d.paired), None)
        d = self.device
        live = d.battery if d else -1

        # Last reported level: written here and by the pen button service
        # (which also catches readings while this app is closed).
        if live >= 0:
            settings.set("Pen/lastBattery", live)
            settings.set("Pen/lastBatteryTime", GLib.DateTime.new_now_utc().format("%Y-%m-%dT%H:%M:%SZ"))
        last = settings.get_int("Pen/lastBattery")
        when = None
        stamp = settings.get("Pen/lastBatteryTime")
        if stamp:
            try:
                when = GLib.DateTime.new_from_iso8601(stamp, GLib.TimeZone.new_utc())
            except TypeError:  # not a valid date: GLib returns NULL
                when = None

        self.name.set_label(d.name if d else _("No pen paired"))
        if not available:
            state = _("Bluetooth is off")
        elif not d:
            state = _("Pair your pen to see its battery and use the top button.")
        elif d.connected:
            state = _("Connected")
        else:
            state = _("Asleep (it connects when you pick it up)")
        self.state.set_label(state)
        for c in ("success", "dim-label"):
            self.state.remove_css_class(c)
        self.state.add_css_class("success" if d and d.connected else "dim-label")

        # The live level while connected, otherwise the last level the pen
        # reported, dimmed and with its age.
        level = live if live >= 0 else last
        self.battery.set_visible(bool(d) and level >= 0)
        if level >= 0:
            self.bar.set_value(level)
            self.bar.set_opacity(1 if live >= 0 else 0.5)
            if live >= 0 or when is None:
                self.level.set_label(_("%d %%") % level)
            else:
                self.level.set_label(_("%d %% (%s)") % (level, age_text(when)))

        self.pair_button.set_label(_("Pair another pen") if d else _("Pair a pen"))
        self.pair_button.set_sensitive(available and not self.pairing)
        self.forget_button.set_visible(bool(d))
        self.forget_button.set_sensitive(not self.pairing)

        running = bool(sysfs.run(["pgrep", "-u", str(os.getuid()), "-f", "lambda-manager(-gtk)?-pen"]))
        self.service.set_subtitle(_("Running") if running else _("Not running"))
        self.service_button.set_visible(not running and os.path.exists(PEN_SERVICE))
        if self.bz.error:
            self.error(_("Bluetooth isn't available: %s") % self.bz.error)

    # --- pairing ----------------------------------------------------------

    def start_pairing(self, _button):
        adapter = self.bz.adapter()
        if not adapter or self.pairing:
            self.error(_("Bluetooth is off or not available."))
            return
        self.pairing = True
        self.candidate = None
        self.error("")
        self.show_status(_("Hold the pen's top button for 5–7 seconds, until its light flashes white."))
        self.bz.call(adapter, bluez.ADAPTER, "StartDiscovery")
        self.pair_timeout = GLib.timeout_add_seconds(60, self.pairing_timed_out)
        self.refresh()
        # A pen that is already advertising may be known before the search.
        self.try_pair_any()

    def pairing_timed_out(self):
        self.pair_timeout = 0
        self.finish_pairing("", _("No pen showed up. Hold the top button until the light flashes white, "
                                  "then try again."))
        return False

    def try_pair_any(self):
        if not self.pairing or self.candidate:
            return
        for d in self.bz.devices():
            if bluez.is_pen(d.name) and not d.paired:
                self.pair(d)
                return

    def pair(self, device):
        self.candidate = device
        if self.pair_timeout:
            GLib.source_remove(self.pair_timeout)
            self.pair_timeout = 0
        self.show_status(_("Pairing with %s…") % device.name)

        def paired(err, _result):
            if err:
                self.finish_pairing("", _("Pairing failed: %s") % err)
                return
            # Trusted: BlueZ lets it reconnect by itself when the pen wakes up.
            self.bz.set_property(device.path, bluez.DEVICE, "Trusted", GLib.Variant("b", True))
            self.bz.call(device.path, bluez.DEVICE, "Connect")
            self.finish_pairing(_("%s is paired.") % device.name)

        self.bz.call(device.path, bluez.DEVICE, "Pair", done=paired, timeout=90000)

    def finish_pairing(self, status, error=""):
        if self.pair_timeout:
            GLib.source_remove(self.pair_timeout)
            self.pair_timeout = 0
        adapter = self.bz.adapter()
        if adapter:
            self.bz.call(adapter, bluez.ADAPTER, "StopDiscovery")
        self.pairing = False
        self.candidate = None
        self.show_status(status)
        self.error(error)
        self.refresh()

    def show_status(self, text):
        if text:
            self.pair_banner.set_title(text)
        self.pair_banner.set_button_label(_("Cancel") if self.pairing else _("Dismiss"))
        self.pair_banner.set_revealed(bool(text))

    def forget(self, _button):
        d = self.device
        if not d or not d.adapter:
            return

        def removed(err, _result):
            self.error(_("Couldn't remove the pen: %s") % err if err else "")
            self.show_status("")
            self.refresh()

        self.bz.call(d.adapter, bluez.ADAPTER, "RemoveDevice", GLib.Variant("(o)", (d.path,)), removed)

    # --- top button -------------------------------------------------------

    def save_command(self, row, press):
        settings.set("Pen/" + press, row.get_text().strip())
        self.toast(_("Saved"))

    def start_service(self, _button):
        try:
            GLib.spawn_async([PEN_SERVICE])
        except GLib.Error as e:
            self.error(e.message)
        GLib.timeout_add_seconds(1, lambda: self.refresh() and False)
