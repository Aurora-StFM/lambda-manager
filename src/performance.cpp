// SPDX-License-Identifier: GPL-3.0-or-later

#include "performance.h"
#include "sysfs.h"

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusReply>
#include <QDBusVariant>

#include <KAuth/Action>
#include <KAuth/ExecuteJob>

namespace
{
const QString PPD_SERVICE = QStringLiteral("net.hadess.PowerProfiles");
const QString PPD_PATH = QStringLiteral("/net/hadess/PowerProfiles");

// Read and write the profile with the standard Properties interface, like
// busctl does. QDBusInterface would first introspect the service, and
// tuned-ppd's introspection doesn't give Qt the property, so reads came
// back empty.
QDBusMessage propertiesCall(const QString &method)
{
    return QDBusMessage::createMethodCall(PPD_SERVICE, PPD_PATH, QStringLiteral("org.freedesktop.DBus.Properties"), method);
}

int mhz(const QString &path, double divisor)
{
    return qRound(Sysfs::read(path).toDouble() / divisor);
}
}

Performance::Performance(QObject *parent)
    : QObject(parent)
{
    m_timer.setInterval(2000);
    connect(&m_timer, &QTimer::timeout, this, &Performance::refresh);
    m_timer.start();
    refresh();
}

void Performance::refresh()
{
    // KDE's power profile: the power-profiles-daemon D-Bus interface, which
    // tuned-ppd provides on Fedora.
    QDBusMessage get = propertiesCall(QStringLiteral("Get"));
    get << PPD_SERVICE << QStringLiteral("ActiveProfile");
    const QDBusReply<QDBusVariant> active = QDBusConnection::systemBus().call(get, QDBus::Block, 2000);
    m_profilesAvailable = active.isValid();
    m_powerProfile = m_profilesAvailable ? active.value().variant().toString() : QString();

    // The Surface's power mode, from the EC through the platform profile
    // class (kernel-spx 6.18.3-18 or later).
    const QStringList profiles = Sysfs::glob(QStringLiteral("/sys/class/platform-profile/platform-profile-*"));
    m_modeAvailable = !profiles.isEmpty();
    if (m_modeAvailable) {
        const QString dir = profiles.constFirst();
        m_modes = Sysfs::read(dir + QStringLiteral("/choices")).split(QLatin1Char(' '), Qt::SkipEmptyParts);
        m_mode = Sysfs::read(dir + QStringLiteral("/profile"));
    }

    // Clocks: policy4 is the fast cluster (cpu4-7), policy0 the efficient one.
    const QString cpufreq = QStringLiteral("/sys/devices/system/cpu/cpufreq/");
    m_governor = Sysfs::read(cpufreq + QStringLiteral("policy0/scaling_governor"));
    m_fastCurMHz = mhz(cpufreq + QStringLiteral("policy4/scaling_cur_freq"), 1000);
    m_fastMaxMHz = mhz(cpufreq + QStringLiteral("policy4/scaling_max_freq"), 1000);
    m_efficientCurMHz = mhz(cpufreq + QStringLiteral("policy0/scaling_cur_freq"), 1000);
    m_efficientMaxMHz = mhz(cpufreq + QStringLiteral("policy0/scaling_max_freq"), 1000);

    const QStringList gpus = Sysfs::glob(QStringLiteral("/sys/class/devfreq/*.gpu"));
    if (!gpus.isEmpty()) {
        m_gpuCurMHz = mhz(gpus.constFirst() + QStringLiteral("/cur_freq"), 1e6);
        m_gpuMaxMHz = mhz(gpus.constFirst() + QStringLiteral("/max_freq"), 1e6);
    }
    m_gpuLoad = m_gpuLoadSampler.sample();

    // Hottest CPU sensor (zones "cpu0-thermal" ... "cpu7-bottom-thermal").
    m_cpuTemp = 0;
    for (const QString &zone : Sysfs::glob(QStringLiteral("/sys/class/thermal/thermal_zone*"))) {
        if (!Sysfs::read(zone + QStringLiteral("/type")).startsWith(QStringLiteral("cpu"))) {
            continue;
        }
        m_cpuTemp = qMax(m_cpuTemp, Sysfs::read(zone + QStringLiteral("/temp")).toDouble() / 1000);
    }

    Q_EMIT changed();
}

void Performance::setPowerProfile(const QString &profile)
{
    // Allowed for the active user without a password (as in KDE's own
    // power profile switch).
    QDBusMessage set = propertiesCall(QStringLiteral("Set"));
    set << PPD_SERVICE << QStringLiteral("ActiveProfile") << QVariant::fromValue(QDBusVariant(profile));
    const QDBusMessage reply = QDBusConnection::systemBus().call(set, QDBus::Block, 5000);
    if (reply.type() == QDBusMessage::ErrorMessage) {
        m_lastError = tr("Couldn't switch the power profile: %1").arg(reply.errorMessage());
    } else {
        m_lastError.clear();
    }
    refresh();
}

void Performance::setMode(const QString &mode)
{
    if (m_busy || mode == m_mode) {
        return;
    }
    m_busy = true;
    m_lastError.clear();
    Q_EMIT changed();

    KAuth::Action action(QStringLiteral(LAMBDA_HELPER_ID ".setpowermode"));
    action.setHelperId(QStringLiteral(LAMBDA_HELPER_ID));
    action.setArguments({{QStringLiteral("mode"), mode}});
    KAuth::ExecuteJob *job = action.execute();
    connect(job, &KJob::result, this, [this, job] {
        if (job->error()) {
            m_lastError = job->errorString();
        }
        m_busy = false;
        refresh();
    });
    job->start();
}
