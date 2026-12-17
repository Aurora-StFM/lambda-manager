// SPDX-License-Identifier: GPL-3.0-or-later

#include "kitcontrols.h"
#include "sysfs.h"

#include <KAuth/Action>
#include <KAuth/ExecuteJob>

namespace
{
QString systemctl(const QStringList &args)
{
    return Sysfs::run(QStringLiteral("systemctl"), args);
}

bool unitActive(const QString &unit)
{
    return systemctl({QStringLiteral("is-active"), unit}) == QStringLiteral("active");
}

bool unitInstalled(const QString &unit)
{
    return !systemctl({QStringLiteral("list-unit-files"), QStringLiteral("--no-legend"), unit}).isEmpty();
}
}

KitControls::KitControls(QObject *parent)
    : QObject(parent)
{
    m_timer.setInterval(5000);
    connect(&m_timer, &QTimer::timeout, this, &KitControls::refresh);
    m_timer.start();
    refresh();
}

void KitControls::refresh()
{
    // Audio: the ADSP runs the audio; the sound card appears once codec,
    // SLIMbus and SoundWire have come up behind it.
    const QString adsp = Sysfs::remoteproc(QStringLiteral("adsp"));
    m_audioRunning = !adsp.isEmpty() && Sysfs::read(adsp + QStringLiteral("/state")) == QStringLiteral("running");
    const bool card = Sysfs::read(QStringLiteral("/proc/asound/cards")).contains(QStringLiteral("Surface"));
    m_audioOk = m_audioRunning && card;
    if (adsp.isEmpty()) {
        m_audioState = tr("The audio DSP isn't available");
    } else if (!m_audioRunning) {
        m_audioState = tr("Stopped");
    } else if (!card) {
        m_audioState = tr("The DSP runs, but there's no sound card");
    } else {
        m_audioState = tr("Running");
    }

    // Sensors: the SLPI (sensor DSP) and the kit's sensor services.
    const QString slpi = Sysfs::remoteproc(QStringLiteral("slpi"));
    const bool slpiRunning = !slpi.isEmpty() && Sysfs::read(slpi + QStringLiteral("/state")) == QStringLiteral("running");
    m_sensorsInstalled = unitInstalled(QStringLiteral("spx-sensors.service"));
    const bool proxy = unitActive(QStringLiteral("iio-sensor-proxy.service"));
    const bool spx = m_sensorsInstalled && unitActive(QStringLiteral("spx-sensors.service"));
    m_sensorsOk = slpiRunning && spx && proxy;
    if (!m_sensorsInstalled) {
        m_sensorsState = tr("Not set up (tools/setup-sensors.sh in the kit)");
    } else if (!slpiRunning) {
        m_sensorsState = tr("The sensor DSP isn't running");
    } else if (!spx || !proxy) {
        m_sensorsState = tr("Sensor services stopped");
    } else {
        m_sensorsState = tr("Running");
    }

    // Touch and pen: iptsd, started per touchscreen device.
    const QString touch = systemctl({QStringLiteral("list-units"), QStringLiteral("--no-legend"), QStringLiteral("--plain"),
                                     QStringLiteral("--state=active"), QStringLiteral("surface-pro-x-touch@*.service")});
    m_touchOk = !touch.isEmpty();
    m_touchState = m_touchOk ? tr("Running") : tr("Not running");

    Q_EMIT changed();
}

void KitControls::runHelperAction(const QString &action, const QString &what)
{
    if (!m_busy.isEmpty()) {
        return;
    }
    m_busy = what;
    m_lastError.clear();
    Q_EMIT changed();

    KAuth::Action a(QStringLiteral(LAMBDA_HELPER_ID ".") + action);
    a.setHelperId(QStringLiteral(LAMBDA_HELPER_ID));
    a.setTimeout(180000); // starting the audio DSP can take most of a minute
    KAuth::ExecuteJob *job = a.execute();
    connect(job, &KJob::result, this, [this, job] {
        if (job->error()) {
            m_lastError = job->errorString();
        }
        m_busy.clear();
        refresh();
    });
    job->start();
}

void KitControls::restartAudio()
{
    runHelperAction(QStringLiteral("restartaudio"), QStringLiteral("audio"));
}

void KitControls::stopAudio()
{
    runHelperAction(QStringLiteral("stopaudio"), QStringLiteral("audio"));
}

void KitControls::restartSensors()
{
    runHelperAction(QStringLiteral("restartsensors"), QStringLiteral("sensors"));
}

void KitControls::restartTouch()
{
    runHelperAction(QStringLiteral("restarttouch"), QStringLiteral("touch"));
}
