# SPDX-License-Identifier: GPL-3.0-or-later
"""Build settings: meson writes _paths.py at install time; running from the
source tree (gtk/run-from-source) uses the defaults below."""

import gettext as _gettext
import os

VERSION = "0.8.0"
APP_ID = "io.github.aurora_stfm.LambdaManager.Gtk"
# The data folder (pictures) and the root helper's folder.
PKGDATADIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "src")
LIBEXECDIR = "/usr/libexec/lambda-manager-gtk"
LOCALEDIR = "/usr/share/locale"

try:
    from . import _paths
except ImportError:
    _paths = None
if _paths is not None:
    VERSION, PKGDATADIR, LIBEXECDIR, LOCALEDIR = _paths.VERSION, _paths.PKGDATADIR, _paths.LIBEXECDIR, _paths.LOCALEDIR

_translation = _gettext.translation("lambda-manager", LOCALEDIR, fallback=True)
gettext = _translation.gettext
ngettext = _translation.ngettext


def image_dirs():
    """Where the pictures that come with the app are."""
    return [os.path.join(PKGDATADIR, "images")]
