# SPDX-License-Identifier: GPL-3.0-or-later
"""Pieces shared by the pages."""

import os

from gi.repository import Adw, Gio, GLib, Gtk

from . import config

_ = config.gettext


class Section(Adw.NavigationPage):
    """One page of the window: a header bar, an error banner and a
    preferences page. refresh() runs when the page is shown and then every
    `interval` seconds while it stays shown (and not at all while another
    page is, so the app doesn't wake the CPU for nothing)."""

    icon_name = "applications-system-symbolic"
    interval = 0

    def __init__(self, title, tag):
        super().__init__(title=title, tag=tag)
        self._timer = 0
        self.header = Adw.HeaderBar()
        self.banner = Adw.Banner(button_label=_("Dismiss"), use_markup=False)
        self.banner.connect("button-clicked", lambda b: b.set_revealed(False))
        self.page = Adw.PreferencesPage()
        view = Adw.ToolbarView(content=self.page)
        view.add_top_bar(self.header)
        view.add_top_bar(self.banner)
        self.set_child(view)

    # --- shown and hidden -------------------------------------------------

    def activate(self):
        self.refresh()
        if self.interval and not self._timer:
            self._timer = GLib.timeout_add_seconds(self.interval, self._tick)

    def deactivate(self):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def _tick(self):
        self.refresh()
        return True

    def refresh(self):
        pass

    # --- messages ---------------------------------------------------------

    def error(self, text):
        """Show an error in the banner (empty hides it)."""
        if text:
            self.banner.set_title(text)
        self.banner.set_revealed(bool(text))

    def toast(self, text):
        root = self.get_root()
        if root is not None and hasattr(root, "toast"):
            root.toast(text)


def group(title="", description=""):
    return Adw.PreferencesGroup(title=title, description=description)


def info_row(title, value=""):
    """A row showing a value under its label, selectable for copying."""
    # Plain text: values such as firmware strings may contain "&" or "<".
    row = Adw.ActionRow(title=title, subtitle=value, subtitle_selectable=True, use_markup=False)
    row.add_css_class("property")
    return row


def set_info(row, value, hide_empty=False):
    row.set_subtitle(value or "")
    if hide_empty:
        row.set_visible(bool(value))


def heading_label(text="", css="", dim=False):
    """A label that takes the width it needs and only wraps when there
    isn't room (a plain wrapping label asks for very little width)."""
    label = Gtk.Label(label=text, xalign=0, wrap=True, natural_wrap_mode=Gtk.NaturalWrapMode.NONE)
    if css:
        label.add_css_class(css)
    if dim:
        label.add_css_class("dim-label")
    return label


def note(text):
    """A dimmed, wrapping paragraph."""
    label = Gtk.Label(label=text, wrap=True, xalign=0, margin_top=6)
    label.add_css_class("dim-label")
    return label


def themed_icon(names):
    """An icon from the first of `names` the icon theme has.

    Icon themes don't all use the same names: GNOME's Adwaita has
    battery-level-100-symbolic and power-profile-balanced-symbolic, KDE's
    Breeze (which GTK apps use on Plasma) has neither and calls them
    battery-full-symbolic and battery-profile-balanced-symbolic. GTK shows
    a "missing icon" picture for a name the theme lacks, so list the
    Adwaita name first and the others after it."""
    if isinstance(names, str):
        names = [names]
    return Gio.ThemedIcon.new_from_names(list(names))


def status_icon(ok):
    if ok:
        return themed_icon(["emblem-ok-symbolic", "checkmark-symbolic", "dialog-ok"])
    return themed_icon(["dialog-warning-symbolic", "dialog-warning"])


def battery_bar(width=160):
    bar = Gtk.LevelBar(min_value=0, max_value=100, width_request=width, valign=Gtk.Align.CENTER)
    # Levels coloured like GNOME's battery: low, then normal.
    bar.add_offset_value("low", 15)
    bar.add_offset_value("high", 100)
    bar.add_offset_value("full", 100)
    return bar


def picture_path(key):
    """The user's own picture (~/.local/share/lambda-manager/images/<key>.png,
    .jpg, .jpeg, .webp or .svg) if there is one, otherwise the drawing that
    comes with the app; empty if neither exists."""
    if not key.isalpha():
        return ""
    user_dir = os.path.join(GLib.get_user_data_dir(), "lambda-manager", "images")
    for ext in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
        p = os.path.join(user_dir, key + ext)
        if os.path.exists(p):
            return p
    for d in config.image_dirs():
        p = os.path.join(d, key + ".svg")
        if os.path.exists(p):
            return p
    return ""


def picture(key, width, height):
    pic = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=True,
                      width_request=width, height_request=height)
    p = picture_path(key)
    if p:
        pic.set_filename(p)
    return pic


class StatusRow(Adw.ActionRow):
    """A kit component: a state icon, its name, what state it's in, and a
    button (with an optional second one) to act on it."""

    def __init__(self, title, button_label, on_run, secondary_label="", on_secondary=None):
        super().__init__(title=title, use_markup=False)
        self.icon = Gtk.Image(icon_size=Gtk.IconSize.LARGE)
        self.add_prefix(self.icon)
        self.spinner = Gtk.Spinner(visible=False)
        self.add_suffix(self.spinner)
        self.secondary = Gtk.Button(label=secondary_label, valign=Gtk.Align.CENTER, visible=bool(secondary_label))
        if on_secondary:
            self.secondary.connect("clicked", lambda _b: on_secondary())
        self.add_suffix(self.secondary)
        self.button = Gtk.Button(label=button_label, valign=Gtk.Align.CENTER)
        self.button.add_css_class("suggested-action")
        self.button.connect("clicked", lambda _b: on_run())
        self.add_suffix(self.button)

    def update(self, state, ok, busy, can_run=True, button_label=None, secondary_label=None):
        self.set_subtitle(state)
        self.icon.set_from_gicon(status_icon(ok))
        self.icon.remove_css_class("success" if not ok else "warning")
        self.icon.add_css_class("success" if ok else "warning")
        self.spinner.set_visible(busy)
        self.spinner.set_spinning(busy)
        self.button.set_sensitive(can_run and not busy)
        self.secondary.set_sensitive(can_run and not busy)
        if button_label is not None:
            self.button.set_label(button_label)
        if secondary_label is not None:
            self.secondary.set_label(secondary_label)
            self.secondary.set_visible(bool(secondary_label))
