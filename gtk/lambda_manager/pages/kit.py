# SPDX-License-Identifier: GPL-3.0-or-later
"""The Kit controls page: state of the pieces of the Surface Pro X kit that
sometimes need a restart (audio DSP, sensors, touch), and the restarts."""

from .. import config, sysfs, tasks
from ..widgets import Section, StatusRow, group

_ = config.gettext


def systemctl(*args):
    return sysfs.run(["systemctl"] + list(args))


def unit_active(unit):
    return systemctl("is-active", unit) == "active"


def unit_installed(unit):
    return bool(systemctl("list-unit-files", "--no-legend", unit))


def read_state():
    s = {}
    # Audio: the ADSP runs the audio; the sound card appears once codec,
    # SLIMbus and SoundWire have come up behind it.
    adsp = sysfs.remoteproc("adsp")
    s["audio_running"] = bool(adsp) and sysfs.read(adsp + "/state") == "running"
    card = "Surface" in sysfs.read("/proc/asound/cards")
    s["audio_ok"] = s["audio_running"] and card
    if not adsp:
        s["audio"] = _("The audio DSP isn't available")
    elif not s["audio_running"]:
        s["audio"] = _("Stopped")
    elif not card:
        s["audio"] = _("The DSP runs, but there's no sound card")
    else:
        s["audio"] = _("Running")

    # Sensors: the SLPI (sensor DSP) and the kit's sensor services.
    slpi = sysfs.remoteproc("slpi")
    slpi_running = bool(slpi) and sysfs.read(slpi + "/state") == "running"
    s["sensors_installed"] = unit_installed("spx-sensors.service")
    proxy = unit_active("iio-sensor-proxy.service")
    spx = s["sensors_installed"] and unit_active("spx-sensors.service")
    s["sensors_ok"] = slpi_running and spx and proxy
    if not s["sensors_installed"]:
        s["sensors"] = _("Not set up (tools/setup-sensors.sh in the kit)")
    elif not slpi_running:
        s["sensors"] = _("The sensor DSP isn't running")
    elif not (spx and proxy):
        s["sensors"] = _("Sensor services stopped")
    else:
        s["sensors"] = _("Running")

    # Touch and pen: iptsd, started per touchscreen device.
    s["touch_ok"] = bool(systemctl("list-units", "--no-legend", "--plain", "--state=active",
                                   "surface-pro-x-touch@*.service"))
    s["touch"] = _("Running") if s["touch_ok"] else _("Not running")
    return s


class KitPage(Section):
    icon_name = "preferences-system-symbolic"
    interval = 5

    def __init__(self):
        super().__init__(_("Kit controls"), "kit")
        self.busy = ""
        self.state = None

        audio = group(_("Audio"), _("The audio DSP runs the speakers and microphones. Restarting it also restarts "
                                    "PipeWire, so playing audio stops briefly. Stopping it leaves audio as it is "
                                    "after boot."))
        self.audio = StatusRow(_("Audio DSP"), _("Restart"), lambda: self.run("restart-audio", "audio"),
                               _("Stop"), lambda: self.run("stop-audio", "audio"))
        audio.add(self.audio)
        self.page.add(audio)

        sensors = group(_("Sensors"), _("Accelerometer and light sensor, through the sensor DSP. "
                                        "Auto-rotation needs them."))
        self.sensors = StatusRow(_("Sensor services"), _("Restart"), lambda: self.run("restart-sensors", "sensors"))
        sensors.add(self.sensors)
        self.page.add(sensors)

        touch = group(_("Touch and pen"), _("iptsd turns the touchscreen's raw data into touch and pen input."))
        self.touch = StatusRow(_("iptsd"), _("Restart"), lambda: self.run("restart-touch", "touch"))
        touch.add(self.touch)
        self.page.add(touch)

    def refresh(self):
        # systemctl takes a moment; ask in a thread.
        tasks.in_thread(read_state, self.show)

    def show(self, s):
        if isinstance(s, Exception):
            self.error(str(s))
            return
        self.state = s
        free = not self.busy
        self.audio.update(s["audio"], s["audio_ok"], self.busy == "audio", free,
                          _("Restart") if s["audio_running"] else _("Start"),
                          _("Stop") if s["audio_running"] else "")
        self.sensors.update(s["sensors"], s["sensors_ok"], self.busy == "sensors", free and s["sensors_installed"])
        self.touch.update(s["touch"], s["touch_ok"], self.busy == "touch", free)

    def run(self, action, what):
        if self.busy:
            return
        self.busy = what
        self.error("")
        if self.state:
            self.show(self.state)

        def done(ok, output):
            self.busy = ""
            if not ok:
                self.error(output)
            self.refresh()

        tasks.helper("admin", [action], done)
