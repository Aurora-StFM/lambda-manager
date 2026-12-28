# AGENTS.md

Guidance for AI coding agents (and humans) working on Lambda Manager.

## What this is

An app for the Surface Pro X, used with the
[Surface Pro X Fedora kit](https://github.com/Aurora-StFM/surface-pro-x-fedora),
in two versions with the same pages: Qt 6 / Kirigami (KF6) for Plasma
(`src/`, CMake) and GTK 4 / libadwaita in Python for GNOME and touch
(`gtk/`, meson). The kit's `AGENTS.md` has the hardware background; this repo
is only the app. A feature added to one version should go into the other.

### GTK version (`gtk/`)

- `gtk/lambda_manager/pages/*.py` are the pages (`widgets.Section`
  subclasses); each reads its data in `refresh()`, which only runs while the
  page is shown, every `interval` seconds. Slow reads (rpm, systemctl) go
  through `tasks.in_thread`.
- Root actions go through `tasks.helper(group, args)`: `pkexec` runs
  `gtk/helper/entry.in` (installed as `admin-helper` / `user-helper`, one
  polkit action each in `gtk/data/helper.policy.in`), which runs
  `gtk/helper/helper.py` with `--group`. Same rule as the KAuth helper: no
  arguments, or one checked against a list the helper reads itself.
- `settings.py` reads and writes QSettings' INI format, so both versions and
  both pen services share one file.
- Paths: `sysfs.path()`/`read()`/`glob()` honour `LAMBDA_MANAGER_ROOT`, so the
  app runs against `gtk/tests/make-fake-root.py`'s tree. With GTK 4 and
  libadwaita installed (Ubuntu: `gir1.2-gtk-4.0 gir1.2-adw-1`), check pages
  with `LAMBDA_MANAGER_ROOT=/tmp/fake-spx gtk/run-from-source --page kit`
  under Xvfb, and `--smoke-test` (CI) opens every page and fails on any
  exception. Target libadwaita 1.5 (no `Adw.Spinner`, `Adw.ButtonRow`).
- Rows and banners use plain text (`use_markup=False`): firmware and
  Bluetooth names can contain `&` or `<`.

- C++ backends (`src/*.cpp`) are QML singletons (`QML_ELEMENT`,
  `QML_SINGLETON`) that read sysfs, `/proc`, `rpm` and `systemctl`.
- Anything that needs root goes through the KAuth helper (`src/helper/`). Its
  actions take **no arguments**, or an argument the helper checks against a
  fixed list it reads itself (`setpowermode` only accepts a mode from the
  kernel's `choices`), and run fixed commands; keep it that way, so the app
  can't be used to make the helper run or write something else. New actions
  need an entry in the `.actions` file (polkit policy).
- The helper reuses the kit's scripts (for example
  `/usr/libexec/surface-pro-x/surface-pro-x-audio-sleep`) instead of
  duplicating their logic.

## You can't test here

The app only runs on the maintainer's Surface. CI (`.github/workflows/build.yml`)
compiles the Qt version in a Fedora container, installs it into a staging
directory, validates the desktop file and metadata, and lints the QML; a
second job installs the GTK version, validates its files, runs pyflakes and
the smoke test. Check that both pass after every push. Hand the maintainer exact commands and say what to
expect.

## Conventions

- KDE's compiler settings forbid implicit `const char *` to `QString`
  conversions: use `QStringLiteral`/`QLatin1String`.
- User-visible strings use `tr()` / `qsTr()`.
- Bump `project(... VERSION ...)` in `CMakeLists.txt` and add a release to the
  metainfo for user-visible changes. For the GTK version: `version` in
  `meson.build`, `VERSION` in `gtk/lambda_manager/config.py`, and a release in
  `gtk/data/app.metainfo.xml.in`.
- GTK version: user-visible strings use `_()` (gettext, from `config`);
  check with `python3 -m pyflakes gtk/`.

## Commits

- Author commits as the maintainer:
  `Aurora-StFM <84717132+Aurora-StFM@users.noreply.github.com>`.
- Credit the agent with a `Co-Authored-By:` trailer.
- Push directly to `main`. Don't rewrite published history.

## Working with the maintainer

The maintainer is learning C++/Qt and Python through this project: explain
what a change does and why, and give exact copy-paste commands.
