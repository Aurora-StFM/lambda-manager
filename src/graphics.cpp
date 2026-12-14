// SPDX-License-Identifier: GPL-3.0-or-later

#include "graphics.h"

#include <QDir>
#include <QFile>
#include <QProcess>
#include <QStandardPaths>
#include <QTextStream>

namespace
{
const QString kVariable = QStringLiteral("GSK_RENDERER");

// What a Flatpak override file says about the variable: "set" (to the
// value in *value), "unset", or empty when it doesn't mention it. The file
// is a GKeyFile: GSK_RENDERER=ngl under [Environment], or the name in the
// ';'-separated unset-environment list under [Context].
QString overrideState(const QString &path, QString *value)
{
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        return {};
    }
    QString group, state;
    QTextStream in(&file);
    while (!in.atEnd()) {
        const QString line = in.readLine().trimmed();
        if (line.startsWith(QLatin1Char('[')) && line.endsWith(QLatin1Char(']'))) {
            group = line.mid(1, line.size() - 2);
            continue;
        }
        const int eq = line.indexOf(QLatin1Char('='));
        if (eq < 0) {
            continue;
        }
        const QString key = line.left(eq).trimmed(), val = line.mid(eq + 1).trimmed();
        if (group == QStringLiteral("Environment") && key == kVariable) {
            state = QStringLiteral("set");
            *value = val;
        } else if (group == QStringLiteral("Context") && key == QStringLiteral("unset-environment")
                   && val.split(QLatin1Char(';'), Qt::SkipEmptyParts).contains(kVariable)) {
            state = QStringLiteral("unset");
        }
    }
    return state;
}
}

Graphics::Graphics(QObject *parent)
    : QObject(parent)
{
    m_flatpakPath = QStandardPaths::findExecutable(QStringLiteral("flatpak"));
    m_flatpak = !m_flatpakPath.isEmpty();
    refresh();
}

void Graphics::refresh()
{
    QString userValue, systemValue;
    const QString user = overrideState(QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation)
                                           + QStringLiteral("/flatpak/overrides/global"),
                                       &userValue);
    const QString system = overrideState(QStringLiteral("/var/lib/flatpak/overrides/global"), &systemValue);

    // A user override wins over the system's.
    if (user == QStringLiteral("set")) {
        m_gtkOpenGL = userValue.startsWith(QStringLiteral("ngl")) || userValue == QStringLiteral("opengl");
        m_fromSystem = false;
    } else if (user == QStringLiteral("unset")) {
        m_gtkOpenGL = false;
        m_fromSystem = false;
    } else {
        m_gtkOpenGL = system == QStringLiteral("set")
            && (systemValue.startsWith(QStringLiteral("ngl")) || systemValue == QStringLiteral("opengl"));
        m_fromSystem = m_gtkOpenGL;
    }
    Q_EMIT changed();
}

void Graphics::setGtkOpenGL(bool on)
{
    if (!m_flatpak || m_busy) {
        return;
    }
    // Off unsets the variable in the sandbox, which also overrides a
    // system-wide setting for this user; GTK then picks its default.
    const QStringList args{QStringLiteral("override"), QStringLiteral("--user"),
                           on ? QStringLiteral("--env=%1=ngl").arg(kVariable)
                              : QStringLiteral("--unset-env=%1").arg(kVariable)};
    auto *process = new QProcess(this);
    m_busy = true;
    m_lastError.clear();
    Q_EMIT changed();
    connect(process, &QProcess::finished, this, [this, process](int code, QProcess::ExitStatus status) {
        if (status != QProcess::NormalExit || code != 0) {
            m_lastError = tr("flatpak override failed: %1")
                              .arg(QString::fromLocal8Bit(process->readAllStandardError()).trimmed());
        }
        process->deleteLater();
        m_busy = false;
        refresh();
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error != QProcess::FailedToStart) {
            return;
        }
        m_lastError = tr("Couldn't run flatpak: %1").arg(process->errorString());
        process->deleteLater();
        m_busy = false;
        refresh();
    });
    process->start(m_flatpakPath, args);
}
