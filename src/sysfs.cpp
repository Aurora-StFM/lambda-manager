// SPDX-License-Identifier: GPL-3.0-or-later

#include "sysfs.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QProcess>

namespace Sysfs
{

QString read(const QString &path)
{
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) {
        return {};
    }
    return QString::fromUtf8(f.readAll()).trimmed();
}

QStringList glob(const QString &pattern)
{
    const QFileInfo info(pattern);
    const QDir dir = info.dir();
    QStringList out;
    const QStringList names = dir.entryList({info.fileName()}, QDir::AllEntries | QDir::System | QDir::NoDotAndDotDot, QDir::Name);
    for (const QString &name : names) {
        out << dir.filePath(name);
    }
    return out;
}

QString powerSupply(const QString &type)
{
    const QStringList supplies = glob(QStringLiteral("/sys/class/power_supply/*"));
    for (const QString &s : supplies) {
        if (read(s + QStringLiteral("/type")) == type) {
            return s;
        }
    }
    return {};
}

QString remoteproc(const QString &name)
{
    const QStringList procs = glob(QStringLiteral("/sys/class/remoteproc/remoteproc*"));
    for (const QString &r : procs) {
        if (read(r + QStringLiteral("/name")) == name) {
            return r;
        }
    }
    return {};
}

QString run(const QString &program, const QStringList &args, int msecs)
{
    QProcess p;
    p.start(program, args);
    if (!p.waitForFinished(msecs)) {
        p.kill();
        p.waitForFinished(500);
        return {};
    }
    return QString::fromUtf8(p.readAllStandardOutput()).trimmed();
}

}
