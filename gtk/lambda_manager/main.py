# SPDX-License-Identifier: GPL-3.0-or-later
"""Lambda Manager (GTK version): the application and its window.

A sidebar with the sections, like the Surface app on Windows. On a narrow
window (the Surface in portrait, or a small window) the sidebar and the page
fold into one column with a back button, which suits touch.
"""

import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from . import config, widgets  # noqa: E402
from .pages.accessories import AccessoriesPage  # noqa: E402
from .pages.battery import BatteryPage  # noqa: E402
from .pages.device import DevicePage  # noqa: E402
from .pages.kit import KitPage  # noqa: E402
from .pages.pen import PenPage  # noqa: E402
from .pages.performance import PerformancePage  # noqa: E402

_ = config.gettext

PAGES = [DevicePage, BatteryPage, AccessoriesPage, PerformancePage, PenPage, KitPage]


class Window(Adw.ApplicationWindow):
    def __init__(self, app, start=""):
        super().__init__(application=app, title=_("Lambda Manager"), default_width=960, default_height=680,
                         width_request=360, height_request=360)
        self.pages = [cls() for cls in PAGES]
        self.current = None

        self.sidebar_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.sidebar_list.add_css_class("navigation-sidebar")
        for page in self.pages:
            row = Gtk.ListBoxRow()
            box = Gtk.Box(spacing=12, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
            box.append(Gtk.Image(gicon=widgets.themed_icon(page.icon_name)))
            box.append(Gtk.Label(label=page.get_title(), xalign=0))
            row.set_child(box)
            self.sidebar_list.append(row)
        self.sidebar_list.connect("row-activated", self.on_row)

        sidebar_header = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append(_("About Lambda Manager"), "app.about")
        sidebar_header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                               tooltip_text=_("Main menu")))
        sidebar_view = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=self.sidebar_list,
                                                                   hscrollbar_policy=Gtk.PolicyType.NEVER))
        sidebar_view.add_top_bar(sidebar_header)
        sidebar = Adw.NavigationPage(title=_("Lambda Manager"), child=sidebar_view)

        self.split = Adw.NavigationSplitView(sidebar=sidebar, content=self.pages[0],
                                             min_sidebar_width=200, max_sidebar_width=260)
        self.split.connect("notify::show-content", self.on_show_content)
        self.split.connect("notify::collapsed", self.on_show_content)
        self.toasts = Adw.ToastOverlay(child=self.split)
        self.set_content(self.toasts)

        # Fold into one column below 600 pixels wide.
        bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 600sp"))
        bp.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(bp)

        # Pages only refresh while they're shown and the window is visible.
        self.connect("notify::visible", lambda *_a: self.update_activity())
        self.connect("notify::is-active", lambda *_a: self.update_activity())

        index = next((i for i, p in enumerate(self.pages) if p.get_tag() == start), 0)
        self.show_page(index)
        # Asked for a page: show it, also in the folded layout.
        self.split.set_show_content(bool(start))

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text, timeout=3))

    def on_row(self, _list, row):
        self.show_page(row.get_index())
        self.split.set_show_content(True)

    def on_show_content(self, *_args):
        # Back on the sidebar in the folded layout: nothing is shown.
        self.update_activity()

    def show_page(self, index):
        page = self.pages[index]
        if self.current is not None and self.current is not page:
            self.current.deactivate()
        self.current = page
        if self.split.get_content() is not page:
            self.split.set_content(page)
        self.sidebar_list.select_row(self.sidebar_list.get_row_at_index(index))
        self.update_activity()

    def update_activity(self):
        page = self.current
        if page is None:
            return
        visible = self.get_visible() and (not self.split.get_collapsed() or self.split.get_show_content())
        if visible:
            page.activate()
        else:
            page.deactivate()


class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id=config.APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option("page", ord("p"), GLib.OptionFlags.NONE, GLib.OptionArg.STRING,
                             _("Open this page (device, battery, accessories, performance, pen, kit)"), "PAGE")
        # For CI: show every page in turn, then quit; fails on any error.
        self.add_main_option("smoke-test", 0, GLib.OptionFlags.HIDDEN, GLib.OptionArg.NONE, "", None)
        self.smoke = False
        self.failed = False
        about = Gio.SimpleAction.new("about", None)
        about.connect("activate", self.on_about)
        self.add_action(about)
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_a: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])
        self.start = ""

    def do_command_line(self, command_line):
        options = command_line.get_options_dict().end().unpack()
        self.start = options.get("page", "")
        self.smoke = bool(options.get("smoke-test"))
        self.activate()
        return 0

    def do_activate(self):
        win = self.get_active_window() or Window(self, self.start)
        win.present()
        if self.smoke:
            self.run_smoke_test(win)

    def run_smoke_test(self, win):
        """Show each page for two seconds (its refresh runs), then quit with
        status 1 if anything raised."""
        def hook(kind, value, tb):
            self.failed = True
            sys.__excepthook__(kind, value, tb)

        sys.excepthook = hook
        self.hold()
        steps = list(range(len(win.pages)))

        def step():
            try:
                return next_step()
            except Exception:  # a page that raises fails the test, but still quit
                hook(*sys.exc_info())
                steps.clear()
                return next_step()

        def next_step():
            if steps:
                i = steps.pop(0)
                win.show_page(i)
                print("smoke test: page %s" % win.pages[i].get_tag(), flush=True)
                return True
            self.release()
            win.close()
            self.quit()
            return False

        GLib.timeout_add(2000, step)

    def on_about(self, *_args):
        # AboutDialog from libadwaita 1.5; AboutWindow before that.
        dialog = hasattr(Adw, "AboutDialog")
        about = (Adw.AboutDialog if dialog else Adw.AboutWindow)(
            application_name=_("Lambda Manager"),
            application_icon=config.APP_ID,
            developer_name="Aurora-StFM",
            version=config.VERSION,
            comments=_("Settings and status for the Surface Pro X"),
            website="https://github.com/Aurora-StFM/lambda-manager",
            issue_url="https://github.com/Aurora-StFM/lambda-manager/issues",
            license_type=Gtk.License.GPL_3_0,
            copyright="© 2026 Aurora-StFM",
        )
        if dialog:
            about.present(self.get_active_window())
        else:
            about.set_transient_for(self.get_active_window())
            about.present()


def main():
    app = Application()
    status = app.run(sys.argv)
    return 1 if app.failed else status
