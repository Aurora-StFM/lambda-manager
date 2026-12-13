// SPDX-License-Identifier: GPL-3.0-or-later
// Small helpers for reading the kernel's files and running short commands.

#pragma once

#include <QString>
#include <QStringList>

namespace Sysfs
{
// Contents of a file, trimmed; empty if it can't be read.
QString read(const QString &path);

// Paths matching a pattern such as "/sys/class/remoteproc/*" (one "*" in the
// last component only).
QStringList glob(const QString &pattern);

// The first /sys/class/power_supply entry of the given type ("Battery",
// "Mains", "USB"); empty if there is none.
QString powerSupply(const QString &type);

// /sys/class/remoteproc/remoteprocN for the remote processor with this name
// ("adsp", "slpi"), or empty.
QString remoteproc(const QString &name);

// Run a command and return its standard output, trimmed. Empty on failure or
// after `msecs` milliseconds.
QString run(const QString &program, const QStringList &args, int msecs = 3000);
}
