# SPDX-License-Identifier: GPL-3.0-or-later
"""BlueZ over D-Bus (GIO's object manager), shared by the Pen and Accessories
pages: adapters, devices, batteries and the Device Information service."""

import re

from gi.repository import Gio, GLib, GObject

BLUEZ = "org.bluez"
ADAPTER = "org.bluez.Adapter1"
DEVICE = "org.bluez.Device1"
BATTERY = "org.bluez.Battery1"
GATT_SERVICE = "org.bluez.GattService1"
GATT_CHAR = "org.bluez.GattCharacteristic1"
PROPERTIES = "org.freedesktop.DBus.Properties"

_PEN = re.compile(r"surface.*pen|slim pen", re.IGNORECASE)


def is_pen(name):
    """ "Surface Pen", "Surface Slim Pen", "Surface Slim Pen 2", ..."""
    return bool(name) and bool(_PEN.search(name))


class Device:
    """A snapshot of one BlueZ device."""

    def __init__(self, client, path):
        self.client = client
        self.path = path
        self._dev = client.proxy(path, DEVICE)

    def _prop(self, name, default=None):
        v = self._dev.get_cached_property(name) if self._dev else None
        return v.unpack() if v is not None else default

    name = property(lambda self: self._prop("Alias") or self._prop("Name") or "")
    address = property(lambda self: self._prop("Address", ""))
    paired = property(lambda self: bool(self._prop("Paired", False)))
    connected = property(lambda self: bool(self._prop("Connected", False)))
    services_resolved = property(lambda self: bool(self._prop("ServicesResolved", False)))
    icon = property(lambda self: self._prop("Icon", ""))
    adapter = property(lambda self: self._prop("Adapter", ""))

    @property
    def battery(self):
        """0-100, or -1 if the device doesn't report it now."""
        bat = self.client.proxy(self.path, BATTERY)
        v = bat.get_cached_property("Percentage") if bat else None
        return int(v.unpack()) if v is not None else -1

    def gatt_characteristics(self, service_prefix):
        """Proxies of the characteristics of the services whose UUID starts
        with service_prefix ("0000180a" is Device Information)."""
        services = []
        for path, ifaces in self.client.objects_under(self.path):
            if GATT_SERVICE in ifaces:
                uuid = ifaces[GATT_SERVICE].get_cached_property("UUID")
                if uuid is not None and uuid.unpack().startswith(service_prefix):
                    services.append(path)
        chars = []
        for path, ifaces in self.client.objects_under(self.path):
            if GATT_CHAR in ifaces:
                svc = ifaces[GATT_CHAR].get_cached_property("Service")
                if svc is not None and svc.unpack() in services:
                    chars.append(ifaces[GATT_CHAR])
        return chars


class Bluez(GObject.Object):
    """The BlueZ object tree. "changed" fires on any device change."""

    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_LAST, None, ())}

    _instance = None

    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = Bluez()
        return cls._instance

    def __init__(self):
        super().__init__()
        self.error = ""
        self.manager = None
        self._pending = 0
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self.manager = Gio.DBusObjectManagerClient.new_for_bus_sync(
                Gio.BusType.SYSTEM, Gio.DBusObjectManagerClientFlags.DO_NOT_AUTO_START, BLUEZ, "/", None, None, None
            )
        except GLib.Error as e:
            self.error = e.message
            return
        for sig in ("object-added", "object-removed", "interface-added", "interface-removed"):
            self.manager.connect(sig, self._changed)
        self.manager.connect("interface-proxy-properties-changed", self._changed)
        self.manager.connect("notify::name-owner", self._changed)

    def _changed(self, *_args):
        # Many signals arrive in bursts (a device appears with five
        # interfaces): tell the pages once, shortly after.
        if not self._pending:
            self._pending = GLib.timeout_add(150, self._emit)

    def _emit(self):
        self._pending = 0
        self.emit("changed")
        return False

    @property
    def running(self):
        return self.manager is not None and self.manager.get_name_owner() is not None

    def _objects(self):
        if not self.running:
            return []
        out = []
        for obj in self.manager.get_objects():
            ifaces = {i.get_interface_name(): i for i in obj.get_interfaces()}
            out.append((obj.get_object_path(), ifaces))
        return out

    def objects_under(self, path):
        return [(p, i) for p, i in self._objects() if p.startswith(path + "/")]

    def proxy(self, path, interface):
        if not self.running:
            return None
        return self.manager.get_interface(path, interface)

    def adapter(self):
        """Path of a powered adapter, or empty."""
        for path, ifaces in self._objects():
            if ADAPTER in ifaces:
                powered = ifaces[ADAPTER].get_cached_property("Powered")
                if powered is not None and powered.unpack():
                    return path
        return ""

    def devices(self):
        return [Device(self, p) for p, i in self._objects() if DEVICE in i]

    # --- calls ------------------------------------------------------------

    def call(self, path, interface, method, args=None, done=None, timeout=25000):
        """Call a BlueZ method; done(error message or "", result) if given."""

        def finished(conn, result):
            try:
                value = conn.call_finish(result)
                if done:
                    done("", value)
            except GLib.Error as e:
                if done:
                    done(Gio.DBusError.strip_remote_error(e) or e.message, None)

        self.bus.call(BLUEZ, path, interface, method, args, None, Gio.DBusCallFlags.NONE, timeout, None, finished)

    def set_property(self, path, interface, name, value, done=None):
        self.call(path, PROPERTIES, "Set", GLib.Variant("(ssv)", (interface, name, value)), done)
