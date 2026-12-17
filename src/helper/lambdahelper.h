// SPDX-License-Identifier: GPL-3.0-or-later
// Root helper for Lambda Manager, started by D-Bus when the app runs one of
// its actions; polkit checks each action first (see the .actions file). The
// actions take no arguments, or (setpowermode) one that must be in a fixed
// list from the kernel: the helper only ever does these fixed things.

#pragma once

#include <QObject>
#include <QVariantMap>

#include <KAuth/ActionReply>

class LambdaHelper : public QObject
{
    Q_OBJECT

public Q_SLOTS:
    KAuth::ActionReply restartaudio(const QVariantMap &args);
    KAuth::ActionReply stopaudio(const QVariantMap &args);
    KAuth::ActionReply restartsensors(const QVariantMap &args);
    KAuth::ActionReply restarttouch(const QVariantMap &args);
    KAuth::ActionReply readserial(const QVariantMap &args);
    KAuth::ActionReply setpowermode(const QVariantMap &args);
};
