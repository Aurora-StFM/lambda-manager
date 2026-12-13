// SPDX-License-Identifier: GPL-3.0-or-later

#include "accessories.h"
#include "sysfs.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QRegularExpression>
#include <QSettings>
#include <QStandardPaths>
#include <QUrl>

#include <BluezQt/Battery>
#include <BluezQt/Device>
#include <BluezQt/GattCharacteristicRemote>
#include <BluezQt/GattServiceRemote>
#include <BluezQt/InitManagerJob>
#include <BluezQt/Manager>
#include <BluezQt/PendingCall>

using namespace BluezQt;

namespace
{
QVariantMap detail(const QString &label, const QString &value)
{
    return {{QStringLiteral("label"), label}, {QStringLiteral("value"), value}};
}

// Device Information service (0x180A) characteristics, by 16-bit UUID.
struct InfoField {
    const char *uuid;
    const char *key;
};
const InfoField INFO_FIELDS[] = {
    {"00002a29", "manufacturer"},
    {"00002a24", "model"},
    {"00002a26", "firmware"},
    {"00002a27", "hardware"},
    {"00002a28", "software"},
};

QString settingsKey(const QString &address, const char *key)
{
    QString a = address;
    return QStringLiteral("Accessories/%1/%2").arg(a.remove(QLatin1Char(':')), QLatin1String(key));
}

bool isPen(const QString &name)
{
    static const QRegularExpression re(QStringLiteral("surface.*pen|slim pen"), QRegularExpression::CaseInsensitiveOption);
    return re.match(name).hasMatch();
}
}

Accessories::Accessories(QObject *parent)
    : QObject(parent)
    , m_manager(new Manager(this))
{
    m_timer.setInterval(5000);
    connect(&m_timer, &QTimer::timeout, this, &Accessories::refresh);

    connect(m_manager, &Manager::deviceAdded, this, &Accessories::refresh);
    connect(m_manager, &Manager::deviceRemoved, this, &Accessories::refresh);
    connect(m_manager, &Manager::deviceChanged, this, &Accessories::refresh);

    InitManagerJob *job = m_manager->init();
    connect(job, &InitManagerJob::result, this, [this] {
        refresh();
        m_timer.start();
    });
    job->start();
    refresh();
}

QString Accessories::image(const QString &key) const
{
    static const QRegularExpression safe(QStringLiteral("^[a-z]+$"));
    if (!safe.match(key).hasMatch()) {
        return {};
    }
    const QString dir = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation) + QStringLiteral("/lambda-manager/images/");
    for (const char *ext : {".png", ".jpg", ".jpeg", ".webp", ".svg"}) {
        const QString path = dir + key + QLatin1String(ext);
        if (QFileInfo::exists(path)) {
            return QUrl::fromLocalFile(path).toString();
        }
    }
    return QStringLiteral("qrc:/qt/qml/LambdaManager/images/%1.svg").arg(key);
}

QVariantMap Accessories::coverItem() const
{
    // The Type Cover's parts are HID devices of the EC's KIP hub (target
    // category 0x15). Their SSAM instance says which part each one is.
    static const QRegularExpression kip(QStringLiteral("/01:15:02:(\\d\\d):00/"));
    static const QHash<int, QString> parts = {
        {1, tr("Keyboard")}, {2, tr("Pen tray")}, {3, tr("Touchpad")}, {5, tr("Firmware update interface")},
    };

    QVariantList details;
    const QStringList hids = Sysfs::glob(QStringLiteral("/sys/bus/hid/devices/0019:045E:*"));
    for (const QString &hid : hids) {
        const QString real = QFileInfo(hid).canonicalFilePath();
        const auto m = kip.match(real + QLatin1Char('/'));
        if (!m.hasMatch()) {
            continue;
        }
        const int instance = m.captured(1).toInt();
        // HID id "0019:045E:09AE.0002" -> product 09AE
        const QString product = QFileInfo(hid).fileName().section(QLatin1Char(':'), 2).section(QLatin1Char('.'), 0, 0);
        // The version the part reports (input devices only).
        QString version;
        for (const QString &input : Sysfs::glob(hid + QStringLiteral("/input/input*"))) {
            version = Sysfs::read(input + QStringLiteral("/id/version"));
            if (!version.isEmpty()) {
                break;
            }
        }
        QString value = QStringLiteral("045E:%1").arg(product);
        if (!version.isEmpty()) {
            value += tr(", version %1").arg(version);
        }
        details << detail(parts.value(instance, tr("Part %1").arg(instance)), value);
    }

    const bool attached = !details.isEmpty();
    return {
        {QStringLiteral("kind"), QStringLiteral("cover")},
        {QStringLiteral("title"), tr("Type Cover")},
        {QStringLiteral("status"), attached ? tr("Attached") : tr("Not attached")},
        {QStringLiteral("ok"), attached},
        {QStringLiteral("image"), QStringLiteral("cover")},
        {QStringLiteral("battery"), -1},
        {QStringLiteral("batteryNote"), QString()},
        {QStringLiteral("details"), details},
    };
}

void Accessories::readDeviceInformation(const DevicePtr &device)
{
    // Read once per connection; BlueZ often has the values already.
    if (!device->isConnected() || !device->isServicesResolved() || m_infoRequested.contains(device->address())) {
        return;
    }
    m_infoRequested.insert(device->address());

    const QString address = device->address();
    const QList<GattServiceRemotePtr> services = device->gattServices();
    for (const GattServiceRemotePtr &service : services) {
        if (!service->uuid().startsWith(QStringLiteral("0000180a"))) {
            continue;
        }
        const QList<GattCharacteristicRemotePtr> characteristics = service->characteristics();
        for (const GattCharacteristicRemotePtr &c : characteristics) {
            for (const InfoField &field : INFO_FIELDS) {
                if (!c->uuid().startsWith(QLatin1String(field.uuid))) {
                    continue;
                }
                const QString key = settingsKey(address, field.key);
                if (!c->value().isEmpty()) {
                    QSettings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager")).setValue(key, QString::fromUtf8(c->value()).trimmed());
                    continue;
                }
                PendingCall *call = c->readValue({});
                connect(call, &PendingCall::finished, this, [this, key](PendingCall *call) {
                    if (!call->error()) {
                        const QString text = QString::fromUtf8(call->value().toByteArray()).remove(QChar(0)).trimmed();
                        QSettings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager")).setValue(key, text);
                        refresh();
                    }
                });
            }
        }
    }
}

QVariantMap Accessories::bluetoothItem(const DevicePtr &device)
{
    if (device->isConnected()) {
        readDeviceInformation(device);
    } else {
        m_infoRequested.remove(device->address());
    }

    const bool pen = isPen(device->name());
    const BatteryPtr battery = device->battery();
    int level = battery ? battery->percentage() : -1;

    // Shown from the stored values, so they stay while the accessory sleeps.
    const QSettings settings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager"));
    auto stored = [&](const char *key) {
        return settings.value(settingsKey(device->address(), key)).toString();
    };

    QVariantList details;
    auto add = [&details](const QString &label, const QString &value) {
        if (!value.isEmpty()) {
            details << detail(label, value);
        }
    };
    add(tr("Model"), stored("model"));
    add(tr("Manufacturer"), stored("manufacturer"));
    add(tr("Firmware"), stored("firmware"));
    add(tr("Hardware revision"), stored("hardware"));
    add(tr("Software revision"), stored("software"));
    add(tr("Bluetooth address"), device->address());
    // While the pen sleeps, show the last level it reported, marked as such.
    QString batteryNote;
    if (level < 0 && pen) {
        level = settings.value(QStringLiteral("Pen/lastBattery"), -1).toInt();
        if (level >= 0) {
            batteryNote = tr("last reported");
        }
    }

    return {
        {QStringLiteral("kind"), pen ? QStringLiteral("pen") : QStringLiteral("bluetooth")},
        {QStringLiteral("title"), device->name()},
        {QStringLiteral("status"), device->isConnected() ? tr("Connected") : tr("Not connected")},
        {QStringLiteral("ok"), device->isConnected()},
        {QStringLiteral("image"), pen ? QStringLiteral("pen") : QString()},
        {QStringLiteral("icon"), device->icon().isEmpty() ? QStringLiteral("preferences-system-bluetooth") : device->icon()},
        {QStringLiteral("battery"), level},
        {QStringLiteral("batteryNote"), batteryNote},
        {QStringLiteral("details"), details},
    };
}

void Accessories::refresh()
{
    QVariantList items;
    items << coverItem();

    // Paired Bluetooth devices named "Surface ..." (pen, mouse, headphones).
    if (m_manager->isOperational()) {
        static const QRegularExpression surface(QStringLiteral("^surface\\b"), QRegularExpression::CaseInsensitiveOption);
        const QList<DevicePtr> devices = m_manager->devices();
        for (const DevicePtr &d : devices) {
            if (d->isPaired() && surface.match(d->name()).hasMatch()) {
                items << bluetoothItem(d);
            }
        }
    }

    m_items = items;
    Q_EMIT changed();
}
