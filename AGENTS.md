# AGENTS.md

Guidance for AI coding agents (and humans) working on Lambda Manager.

## What this is

A Qt 6 / Kirigami (KF6) app for the Surface Pro X, used with the
[Surface Pro X Fedora kit](https://github.com/Aurora-StFM/surface-pro-x-fedora).
The kit's `AGENTS.md` has the hardware background; this repo is only the app.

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
compiles it in a Fedora container, installs it into a staging directory,
validates the desktop file and metadata, and lints the QML; check that it
passes after every push. Hand the maintainer exact commands and say what to
expect.

## Conventions

- KDE's compiler settings forbid implicit `const char *` to `QString`
  conversions: use `QStringLiteral`/`QLatin1String`.
- User-visible strings use `tr()` / `qsTr()`.
- Bump `project(... VERSION ...)` in `CMakeLists.txt` and add a release to the
  metainfo for user-visible changes.

## Commits

- Author commits as the maintainer:
  `Aurora-StFM <84717132+Aurora-StFM@users.noreply.github.com>`.
- Credit the agent with a `Co-Authored-By:` trailer.
- Push directly to `main`. Don't rewrite published history.

## Working with the maintainer

The maintainer is learning C++/Qt through this project: explain what a change
does and why, and give exact copy-paste commands.
