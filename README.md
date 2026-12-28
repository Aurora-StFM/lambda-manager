# Lambda Manager

<img src="data/icons/io.github.aurora_stfm.LambdaManager.svg" width="96" align="right" alt="A Surface Pro X seen from the side with its kickstand out, forming a λ">

Settings and status for the **Microsoft Surface Pro X** on Linux, in the spirit
of the Surface app on Windows. Made for the
[Surface Pro X Fedora kit](https://github.com/Aurora-StFM/surface-pro-x-fedora),
in two versions:

| Version | For | Built with | Command |
|---|---|---|---|
| Qt 6 / Kirigami | KDE Plasma | CMake (`CMakeLists.txt`) | `lambda-manager` |
| GTK 4 / libadwaita (0.8, new) | GNOME, and touch; runs on Plasma too | meson (`meson.build`, `gtk/`) | `lambda-manager-gtk` |

Both have the same pages and share the settings file
(`~/.config/lambda-manager/lambda-manager.conf`), so the pen button commands
carry over. They can be installed side by side, but only one pen button
service should run (the first one to grab the pen's button gets the presses).

## What it does (0.5)

| Page | |
|---|---|
| **Device** | Model, SKU, SQ1/SQ2 and clocks, memory, serial number (on request), UEFI and embedded controller firmware, kernel and kit package versions. "Copy details" puts it all on the clipboard for bug reports. |
| **Accessories** | The Type Cover (attached or not, its parts and the versions they report) and paired Bluetooth accessories named "Surface …" (pen, mouse, headphones) with battery, model, manufacturer and firmware from their Device Information service. |
| **Battery** | Charge, charging or discharging power, time left, health (capacity compared with new) and charge cycles. |
| **Performance** | KDE's power profile, the Surface's own power mode (the embedded controller's setting that Windows' power slider changes), and live CPU and GPU clocks and temperature. |
| **Pen** | The Surface pen over Bluetooth: connected or asleep, battery, pairing (hold the top button until the light flashes white) and forgetting; commands for the top button's click, double click and press-and-hold (run by `lambda-manager-pen`, which starts with the session); a shortcut to KDE's drawing tablet settings for pressure and the side button. |
| **Kit controls** | State of the audio DSP, the sensors and touch/pen, with a button to start or restart each (and to stop audio). A switch that makes Flatpak GTK 4 apps draw with OpenGL, since the Adreno 680's Vulkan driver corrupts them. |

Outside the app, an optional plugin shows the GPU in Plasma's System Monitor
and sensor widgets (see [GPU sensors in Plasma](#gpu-sensors-in-plasma)).

The restart buttons need root. They go through a small helper program
(KAuth), which runs as root only when needed and only ever does those few fixed
actions; polkit asks for your password the first time in a session. Reading the
serial number goes through the same helper without a password.

Planned: power profiles made for this Surface, touch-to-pair for the pen, display
colour profiles, audio presets. See the kit's
[roadmap](https://github.com/Aurora-StFM/surface-pro-x-fedora/blob/main/docs/Roadmap.md).

## Pictures

The Device and Accessories pages show pictures of a tablet on its kickstand,
a keyboard cover and a pen. They're vector traces of the maintainer's own
photos of their Surface Pro X, Signature Keyboard and Slim Pen (logos, key
legends and markings left out), not Microsoft's product photos, which aren't
licensed for redistribution. To see your own pictures
instead, put `device.png`, `cover.png` or `pen.png` (or `.jpg`, `.webp`,
`.svg`) in `~/.local/share/lambda-manager/images/`.

## Building

### GTK version

On Fedora:

```bash
sudo dnf install meson python3-gobject gtk4 libadwaita
git clone https://github.com/Aurora-StFM/lambda-manager
cd lambda-manager
meson setup build-gtk --prefix=/usr
sudo meson install -C build-gtk
```

It's Python, so there's nothing to compile; meson puts the files in place.
`meson install` is needed for the root actions (restarts, serial number,
power mode): they go through `pkexec` and the installed polkit policy. The
app shows up as **Lambda Manager** in the launcher, or run
`lambda-manager-gtk`; `lambda-manager-gtk --page kit` opens a page directly.
To try it without installing, run `gtk/run-from-source`.

The pen button service (`lambda-manager-gtk-pen`) starts with your next
login. To start it now: `/usr/libexec/lambda-manager-gtk/lambda-manager-gtk-pen &`.

Differences from the Qt version: the root helper runs through `pkexec`
instead of KAuth (same actions, same checks); the Pen page opens GNOME's or
KDE's tablet settings, whichever desktop is running; the GTK 4 OpenGL switch
is gone, since kernel 6.18.3-35 fixed the Adreno corruption it worked
around; pages only refresh while they're shown.

### Qt version

On Fedora:

```bash
sudo dnf install cmake ninja-build gcc-c++ extra-cmake-modules \
    qt6-qtbase-devel qt6-qtdeclarative-devel \
    kf6-kirigami-devel kf6-kcoreaddons-devel kf6-kauth-devel kf6-bluez-qt-devel \
    libksysguard-devel lm_sensors-devel
git clone https://github.com/Aurora-StFM/lambda-manager
cd lambda-manager
cmake -B build -G Ninja -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build
sudo cmake --install build
```

`cmake --install` is needed even for testing: the root helper only works once
its D-Bus and polkit files are installed. The app shows up as **Lambda
Manager** in the launcher, or run `lambda-manager`.

To remove it again (CMake has no uninstall step), run
`tools/remove-qt-version.sh` from the same clone: it deletes the files listed
in `build/install_manifest.txt`, or the known install paths if that's gone,
and keeps the GTK version and the GPU sensor plugin (`--all` removes the
plugin too, `--dry-run` only lists).

### GPU sensors in Plasma

With `libksysguard-devel` and `lm_sensors-devel` installed, the build also makes a plugin for
Plasma's system statistics service (ksystemstats) that shows the Adreno GPU
in System Monitor and the sensor widgets: usage, clock and temperature.
Plasma's own GPU plugin only knows PCI graphics cards (AMD, Intel, NVIDIA).
The plugin goes in its own directory, and a drop-in for the
`plasma-ksystemstats` user service loads it in place of Plasma's. After
installing, restart the service once:

```bash
systemctl --user daemon-reload
systemctl --user restart plasma-ksystemstats.service
```

Usage is the share of time the GPU was busy, from the GPU time the msm
driver reports for each program. Rebuild Lambda Manager if a Plasma update
changes libksysguard's plugin interface (the service then logs that it
couldn't load the plugin, and falls back to nothing for GPUs).

## Layout

```
meson.build, gtk/         the GTK version (Python, GTK 4, libadwaita)
gtk/lambda_manager/       the app: main.py (window), pages/, sysfs, BlueZ, settings
gtk/helper/               the root helper (pkexec) and its two entry points
gtk/pen/                  lambda-manager-gtk-pen: runs the pen top-button commands
gtk/data/                 desktop entries, AppStream metadata, polkit policy
gtk/tests/                make-fake-root.py: a made-up Surface /sys tree for testing
```

The Qt version:

```
src/main.cpp              starts the Qt Quick app
src/deviceinfo.*          Device page data
src/battery.*             Battery page data (refreshes every 5 s)
src/kitcontrols.*         Kit controls page data and restart actions
src/graphics.*            the GTK 4 OpenGL switch (Flatpak's global override)
src/gpuload.*             GPU load from the DRM per-client counters (/proc/*/fdinfo)
src/sysfs.*               reading /sys and running short commands
src/qml/                  the pages (Kirigami)
src/images/               traced pictures of the device, cover and pen (no product photos)
tools/trace_images.py     writes src/images/*.svg from the traced outlines
src/helper/               the root helper and its polkit actions
src/pend/                 lambda-manager-pen: runs the pen top-button commands
ksystemstats/             Adreno GPU sensors for Plasma's System Monitor (optional)
data/                     desktop entry, AppStream metadata, icon
```

## License

GPL-3.0-or-later.
