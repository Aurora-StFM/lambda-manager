// SPDX-License-Identifier: GPL-3.0-or-later

#include "lambdahelper.h"

#include <QDir>
#include <QFile>
#include <QProcess>

#include <KAuth/HelperSupport>

using namespace KAuth;

namespace
{
const QString AUDIO_SCRIPT = QStringLiteral("/usr/libexec/surface-pro-x/surface-pro-x-audio-sleep");
// Written by the script's "stop" when it stopped a running DSP.
const QString AUDIO_STATE = QStringLiteral("/run/surface-pro-x/adsp-was-running");

// Run a command; on failure return an error reply with its output.
bool run(const QString &program, const QStringList &args, int msecs, ActionReply *error)
{
    QProcess p;
    p.setProcessChannelMode(QProcess::MergedChannels);
    p.start(program, args);
    if (!p.waitForFinished(msecs)) {
        p.kill();
        p.waitForFinished(1000);
        *error = ActionReply::HelperErrorReply();
        error->setErrorDescription(QStringLiteral("%1 %2 timed out").arg(program, args.join(QLatin1Char(' '))));
        return false;
    }
    if (p.exitStatus() != QProcess::NormalExit || p.exitCode() != 0) {
        *error = ActionReply::HelperErrorReply();
        error->setErrorDescription(QStringLiteral("%1 %2 failed: %3")
                                       .arg(program, args.join(QLatin1Char(' ')), QString::fromUtf8(p.readAll()).trimmed()));
        return false;
    }
    return true;
}

bool unitInstalled(const QString &unit)
{
    QProcess p;
    p.start(QStringLiteral("systemctl"), {QStringLiteral("list-unit-files"), QStringLiteral("--no-legend"), unit});
    p.waitForFinished(5000);
    return !p.readAllStandardOutput().trimmed().isEmpty();
}
}

ActionReply LambdaHelper::restartaudio(const QVariantMap &)
{
    // The kit's sleep script does the whole job: "stop" closes PipeWire and
    // stops the ADSP if it runs; "start" (after a stop) or "restore" starts
    // the ADSP, waits for the sound card (rebinding the card driver if it
    // doesn't come), keeps the speaker links powered and restarts PipeWire.
    ActionReply error;
    if (!QFile::exists(AUDIO_SCRIPT)) {
        error = ActionReply::HelperErrorReply();
        error.setErrorDescription(QStringLiteral("%1 is missing; is surface-pro-x-support installed?").arg(AUDIO_SCRIPT));
        return error;
    }
    if (!run(AUDIO_SCRIPT, {QStringLiteral("stop")}, 60000, &error)) {
        return error;
    }
    const QString next = QFile::exists(AUDIO_STATE) ? QStringLiteral("start") : QStringLiteral("restore");
    if (!run(AUDIO_SCRIPT, {next}, 120000, &error)) {
        return error;
    }
    return ActionReply::SuccessReply();
}

ActionReply LambdaHelper::stopaudio(const QVariantMap &)
{
    // "off" stops the ADSP like "stop", then brings PipeWire back without it
    // (as after boot) and forgets that the DSP was running, so the next
    // resume from sleep doesn't start it again. Added in support 1.26.
    ActionReply error;
    QFile script(AUDIO_SCRIPT);
    if (!script.open(QIODevice::ReadOnly)) {
        error = ActionReply::HelperErrorReply();
        error.setErrorDescription(QStringLiteral("%1 is missing; is surface-pro-x-support installed?").arg(AUDIO_SCRIPT));
        return error;
    }
    if (!script.readAll().contains("\n    off)")) {
        error = ActionReply::HelperErrorReply();
        error.setErrorDescription(QStringLiteral("Stopping audio needs surface-pro-x-support 1.26 or later."));
        return error;
    }
    if (!run(AUDIO_SCRIPT, {QStringLiteral("off")}, 90000, &error)) {
        return error;
    }
    return ActionReply::SuccessReply();
}

ActionReply LambdaHelper::restartsensors(const QVariantMap &)
{
    // spx-sensors starts the sensor stack and then restarts iio-sensor-proxy
    // itself, once the sensors are up.
    ActionReply error;
    const QString unit = QStringLiteral("spx-sensors.service");
    if (!unitInstalled(unit)) {
        error = ActionReply::HelperErrorReply();
        error.setErrorDescription(QStringLiteral("The sensors aren't set up (run tools/setup-sensors.sh from the kit)."));
        return error;
    }
    if (!run(QStringLiteral("systemctl"), {QStringLiteral("restart"), unit}, 60000, &error)) {
        return error;
    }
    return ActionReply::SuccessReply();
}

ActionReply LambdaHelper::restarttouch(const QVariantMap &)
{
    ActionReply error;
    if (!run(QStringLiteral("systemctl"), {QStringLiteral("restart"), QStringLiteral("surface-pro-x-touch@*.service")}, 30000, &error)) {
        return error;
    }
    return ActionReply::SuccessReply();
}

ActionReply LambdaHelper::readserial(const QVariantMap &)
{
    QFile f(QStringLiteral("/sys/class/dmi/id/product_serial"));
    if (!f.open(QIODevice::ReadOnly)) {
        ActionReply error = ActionReply::HelperErrorReply();
        error.setErrorDescription(f.errorString());
        return error;
    }
    ActionReply reply = ActionReply::SuccessReply();
    reply.addData(QStringLiteral("serial"), QString::fromUtf8(f.readAll()).trimmed());
    return reply;
}

ActionReply LambdaHelper::setpowermode(const QVariantMap &args)
{
    // The Surface's power mode (the EC's performance mode) through the
    // platform profile class. Only a mode from the device's own "choices"
    // list is accepted, so nothing else can be written.
    const QString mode = args.value(QStringLiteral("mode")).toString();
    const QDir dir(QStringLiteral("/sys/class/platform-profile"));
    const QStringList entries = dir.entryList({QStringLiteral("platform-profile-*")}, QDir::AllEntries | QDir::System);
    if (entries.isEmpty()) {
        ActionReply error = ActionReply::HelperErrorReply();
        error.setErrorDescription(QStringLiteral("No platform profile (needs kernel-spx 6.18.3-18 or later)."));
        return error;
    }
    const QString base = dir.filePath(entries.constFirst());

    QFile choicesFile(base + QStringLiteral("/choices"));
    if (!choicesFile.open(QIODevice::ReadOnly)) {
        ActionReply error = ActionReply::HelperErrorReply();
        error.setErrorDescription(choicesFile.errorString());
        return error;
    }
    const QStringList choices = QString::fromUtf8(choicesFile.readAll()).simplified().split(QLatin1Char(' '));
    if (mode.isEmpty() || !choices.contains(mode)) {
        ActionReply error = ActionReply::HelperErrorReply();
        error.setErrorDescription(QStringLiteral("Unknown power mode \"%1\".").arg(mode));
        return error;
    }

    QFile profile(base + QStringLiteral("/profile"));
    if (!profile.open(QIODevice::WriteOnly) || profile.write(mode.toLatin1()) < 0) {
        ActionReply error = ActionReply::HelperErrorReply();
        error.setErrorDescription(profile.errorString());
        return error;
    }
    return ActionReply::SuccessReply();
}

KAUTH_HELPER_MAIN(LAMBDA_HELPER_ID, LambdaHelper)
