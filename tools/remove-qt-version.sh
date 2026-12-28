#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Removes the Qt/Kirigami version of Lambda Manager that `sudo cmake --install
# build` put in /usr, and leaves the GTK version (lambda-manager-gtk) alone.
#
# CMake has no uninstall step. It writes the list of files it installed to
# build/install_manifest.txt, so with that list this script removes exactly
# those files. Without it (build folder deleted), it removes the paths the Qt
# version's CMakeLists install to on Fedora.
#
# The Adreno GPU plugin for Plasma's System Monitor is kept unless you pass
# --all: it isn't part of the app window and the GTK version has no
# replacement for it.
#
#   tools/remove-qt-version.sh [--all] [--dry-run] [path/to/install_manifest.txt]

set -euo pipefail

all=0 dry=0 manifest=""
for arg in "$@"; do
    case "$arg" in
        --all) all=1 ;;
        --dry-run) dry=1 ;;
        -h|--help) sed -n '3,17p' "$0"; exit 0 ;;
        *) manifest="$arg" ;;
    esac
done

here="$(cd "$(dirname "$0")/.." && pwd)"
[[ -z "$manifest" && -f "$here/build/install_manifest.txt" ]] && manifest="$here/build/install_manifest.txt"

id=io.github.aurora_stfm.LambdaManager
helper_id=io.github.aurorastfm.lambdamanager

gpu_plugin=(
    /usr/lib64/lambda-manager/plugins/ksystemstats/ksystemstats_plugin_gpu.so
    /usr/lib/systemd/user/plasma-ksystemstats.service.d/lambda-manager-gpu.conf
)

files=()
if [[ -n "$manifest" ]]; then
    echo "Using the install list $manifest"
    mapfile -t files < "$manifest"
else
    echo "No build/install_manifest.txt found; removing the known Qt version paths."
    files=(
        /usr/bin/lambda-manager
        /usr/lib64/libexec/lambda-manager-pen
        /usr/libexec/kf6/kauth/lambda-manager-helper
        /usr/share/dbus-1/system-services/$helper_id.service
        /usr/share/dbus-1/system.d/$helper_id.conf
        /usr/share/polkit-1/actions/$helper_id.policy
        /usr/share/applications/$id.desktop
        /usr/share/metainfo/$id.metainfo.xml
        /usr/share/icons/hicolor/scalable/apps/$id.svg
        /etc/xdg/autostart/$id.Pen.desktop
        /usr/lib/udev/rules.d/70-lambda-manager-pen.rules
        "${gpu_plugin[@]}"
    )
fi

removed=0
for f in "${files[@]}"; do
    [[ -z "$f" ]] && continue
    # Never touch the GTK version, whatever the list says.
    [[ "$f" == *lambda-manager-gtk* || "$f" == *.gtk.policy || "$f" == *LambdaManager.Gtk* ]] && continue
    if (( ! all )) && [[ "$f" == *ksystemstats* ]]; then
        continue
    fi
    if [[ -e "$f" || -L "$f" ]]; then
        if (( dry )); then echo "would remove $f"; else sudo rm -f -- "$f" && echo "removed $f"; fi
        removed=$((removed + 1))
    fi
done

if (( dry )); then echo "$removed file(s) would be removed."; exit 0; fi
echo "$removed file(s) removed."

# Let the system pick up the removed rules, services and icons.
sudo udevadm control --reload
sudo systemctl reload dbus 2>/dev/null || true
sudo gtk-update-icon-cache -q -t /usr/share/icons/hicolor 2>/dev/null || true
sudo update-desktop-database -q /usr/share/applications 2>/dev/null || true
if (( all )); then systemctl --user daemon-reload; systemctl --user restart plasma-ksystemstats 2>/dev/null || true; fi

# A running Qt pen service keeps the pen's button grabbed until it exits.
pkill -x lambda-manager-pen 2>/dev/null && echo "stopped the running Qt pen service" || true

echo
echo "Left over (should list only the GTK version, plus the GPU plugin unless --all):"
ls -d /usr/bin/lambda-manager* /usr/libexec/lambda-manager* /usr/lib64/libexec/lambda-manager* /usr/lib64/lambda-manager \
      /etc/xdg/autostart/*LambdaManager* /usr/share/applications/*LambdaManager* 2>/dev/null || true
