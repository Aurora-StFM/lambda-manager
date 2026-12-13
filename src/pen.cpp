// SPDX-License-Identifier: GPL-3.0-or-later

#include "pen.h"

#include <QDateTime>
#include <QLocale>
#include <QProcess>
#include <QRegularExpression>
#include <QSettings>

#include "sysfs.h"

#include <unistd.h>

#include <BluezQt/Adapter>
#include <BluezQt/Battery>
#include <BluezQt/Device>
#include <BluezQt/InitManagerJob>
#include <BluezQt/Manager>
#include <BluezQt/PendingCall>

using namespace BluezQt;

Pen::Pen(QObject *parent)
    : QObject(parent)
    , m_manager(new Manager(this))
{
    m_poll.setInterval(5000);
    connect(&m_poll, &QTimer::timeout, this, &Pen::update);

    m_pairTimeout.setSingleShot(true);
    m_pairTimeout.setInterval(60000);
    connect(&m_pairTimeout, &QTimer::timeout, this, [this] {
        finishPairing({}, tr("No pen showed up. Hold the top button until the light flashes white, then try again."));
    });

    auto refresh = [this] {
        Pen::update();
    };
    connect(m_manager, &Manager::operationalChanged, this, refresh);
    connect(m_manager, &Manager::usableAdapterChanged, this, refresh);
    connect(m_manager, &Manager::deviceRemoved, this, refresh);
    connect(m_manager, &Manager::deviceAdded, this, [this](const DevicePtr &device) {
        tryPair(device);
        Pen::update();
    });
    connect(m_manager, &Manager::deviceChanged, this, [this](const DevicePtr &device) {
        tryPair(device); // the name often arrives after the device itself
        Pen::update();
    });

    InitManagerJob *job = m_manager->init();
    connect(job, &InitManagerJob::result, this, [this](InitManagerJob *job) {
        if (job->error()) {
            m_lastError = tr("Bluetooth isn't available: %1").arg(job->errorText());
        }
        Pen::update();
        m_poll.start();
    });
    job->start();
}

bool Pen::isPen(const DevicePtr &device)
{
    // "Surface Pen", "Surface Slim Pen", "Surface Slim Pen 2", ...
    static const QRegularExpression re(QStringLiteral("surface.*pen|slim pen"), QRegularExpression::CaseInsensitiveOption);
    return device && re.match(device->name()).hasMatch();
}

void Pen::update()
{
    m_bluetoothAvailable = m_manager->isOperational() && m_manager->usableAdapter();

    m_device.clear();
    if (m_manager->isOperational()) {
        const QList<DevicePtr> devices = m_manager->devices();
        for (const DevicePtr &d : devices) {
            if (isPen(d) && d->isPaired()) {
                m_device = d;
                break;
            }
        }
    }

    m_found = !m_device.isNull();
    m_name = m_found ? m_device->name() : QString();
    m_address = m_found ? m_device->address() : QString();
    m_connected = m_found && m_device->isConnected();
    const BatteryPtr battery = m_found ? m_device->battery() : BatteryPtr();
    m_battery = battery ? battery->percentage() : -1;

    // Last reported level: written here and by lambda-manager-pen (which
    // also catches readings while this app is closed).
    QSettings settings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager"));
    if (m_battery >= 0) {
        settings.setValue(QStringLiteral("Pen/lastBattery"), m_battery);
        settings.setValue(QStringLiteral("Pen/lastBatteryTime"), QDateTime::currentDateTimeUtc().toString(Qt::ISODate));
    }
    m_lastBattery = settings.value(QStringLiteral("Pen/lastBattery"), -1).toInt();
    const QDateTime when = QDateTime::fromString(settings.value(QStringLiteral("Pen/lastBatteryTime")).toString(), Qt::ISODate);
    m_lastBatteryAge.clear();
    if (when.isValid()) {
        const qint64 minutes = when.secsTo(QDateTime::currentDateTimeUtc()) / 60;
        if (minutes < 1) {
            m_lastBatteryAge = tr("just now");
        } else if (minutes < 60) {
            m_lastBatteryAge = tr("%n minute(s) ago", nullptr, int(minutes));
        } else if (minutes < 48 * 60) {
            m_lastBatteryAge = tr("%n hour(s) ago", nullptr, int(minutes / 60));
        } else {
            m_lastBatteryAge = QLocale().toString(when.toLocalTime(), QLocale::ShortFormat);
        }
    }

    m_buttonServiceRunning = !Sysfs::run(QStringLiteral("pgrep"), {QStringLiteral("-u"), QString::number(getuid()), QStringLiteral("-f"), QStringLiteral("lambda-manager-pen")}).isEmpty();

    Q_EMIT changed();
}

void Pen::startPairing()
{
    if (m_pairing) {
        return;
    }
    const AdapterPtr adapter = m_manager->usableAdapter();
    if (!adapter) {
        m_lastError = tr("Bluetooth is off or not available.");
        Q_EMIT changed();
        return;
    }
    m_pairing = true;
    m_candidate.clear();
    m_lastError.clear();
    m_pairingStatus = tr("Hold the pen's top button for 5–7 seconds, until its light flashes white.");
    Q_EMIT changed();

    adapter->startDiscovery();
    m_pairTimeout.start();

    // A pen that is already advertising may be known before the search.
    const QList<DevicePtr> devices = m_manager->devices();
    for (const DevicePtr &d : devices) {
        tryPair(d);
    }
}

void Pen::tryPair(const DevicePtr &device)
{
    if (!m_pairing || m_candidate || !isPen(device) || device->isPaired()) {
        return;
    }
    m_candidate = device;
    m_pairTimeout.stop();
    m_pairingStatus = tr("Pairing with %1…").arg(device->name());
    Q_EMIT changed();

    PendingCall *call = device->pair();
    connect(call, &PendingCall::finished, this, [this](PendingCall *call) {
        if (call->error()) {
            finishPairing({}, tr("Pairing failed: %1").arg(call->errorText()));
            return;
        }
        // Trusted: BlueZ lets it reconnect by itself when the pen wakes up.
        m_candidate->setTrusted(true);
        m_candidate->connectToDevice();
        finishPairing(tr("%1 is paired.").arg(m_candidate->name()));
    });
}

void Pen::finishPairing(const QString &status, const QString &error)
{
    m_pairTimeout.stop();
    if (const AdapterPtr adapter = m_manager->usableAdapter()) {
        adapter->stopDiscovery();
    }
    m_pairing = false;
    m_candidate.clear();
    m_pairingStatus = status;
    m_lastError = error;
    update();
}

void Pen::cancelPairing()
{
    finishPairing({});
}

void Pen::forget()
{
    const AdapterPtr adapter = m_manager->usableAdapter();
    if (!adapter || !m_device) {
        return;
    }
    PendingCall *call = adapter->removeDevice(m_device);
    connect(call, &PendingCall::finished, this, [this](PendingCall *call) {
        m_lastError = call->error() ? tr("Couldn't remove the pen: %1").arg(call->errorText()) : QString();
        m_pairingStatus.clear();
        update();
    });
}

void Pen::openTabletSettings()
{
    QProcess::startDetached(QStringLiteral("systemsettings"), {QStringLiteral("kcm_tablet")});
}

namespace
{
// Shared with lambda-manager-pen: ~/.config/lambda-manager/lambda-manager.conf
QString penSetting(const QString &key)
{
    const QSettings settings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager"));
    return settings.value(QStringLiteral("Pen/") + key).toString();
}
}

QString Pen::clickCommand() const
{
    return penSetting(QStringLiteral("click"));
}

QString Pen::doubleClickCommand() const
{
    return penSetting(QStringLiteral("doubleclick"));
}

QString Pen::holdCommand() const
{
    return penSetting(QStringLiteral("hold"));
}

void Pen::setCommand(const QString &press, const QString &command)
{
    static const QStringList presses = {QStringLiteral("click"), QStringLiteral("doubleclick"), QStringLiteral("hold")};
    if (!presses.contains(press)) {
        return;
    }
    QSettings settings(QStringLiteral("lambda-manager"), QStringLiteral("lambda-manager"));
    settings.setValue(QStringLiteral("Pen/") + press, command.trimmed());
    settings.sync();
    Q_EMIT commandsChanged();
}

void Pen::startButtonService()
{
    QProcess::startDetached(QStringLiteral(LAMBDA_LIBEXEC_DIR "/lambda-manager-pen"), {});
    QTimer::singleShot(1000, this, &Pen::update);
}
