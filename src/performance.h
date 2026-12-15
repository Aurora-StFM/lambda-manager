// SPDX-License-Identifier: GPL-3.0-or-later
// The Performance page: KDE's power profile, the Surface's own power mode
// (the EC's platform profile) and live clocks and temperature.

#pragma once

#include <QObject>
#include <QString>
#include <QStringList>
#include <QTimer>

#include "gpuload.h"
#include <QtQml/qqmlregistration.h>

class Performance : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    // Power profile (power-profiles-daemon interface, provided by tuned-ppd)
    Q_PROPERTY(bool profilesAvailable MEMBER m_profilesAvailable NOTIFY changed)
    Q_PROPERTY(QString powerProfile MEMBER m_powerProfile NOTIFY changed)

    // Surface power mode (/sys/class/platform-profile)
    Q_PROPERTY(bool modeAvailable MEMBER m_modeAvailable NOTIFY changed)
    Q_PROPERTY(QStringList modes MEMBER m_modes NOTIFY changed)
    Q_PROPERTY(QString mode MEMBER m_mode NOTIFY changed)

    // Right now
    Q_PROPERTY(QString governor MEMBER m_governor NOTIFY changed)
    Q_PROPERTY(int fastCurMHz MEMBER m_fastCurMHz NOTIFY changed)
    Q_PROPERTY(int fastMaxMHz MEMBER m_fastMaxMHz NOTIFY changed)
    Q_PROPERTY(int efficientCurMHz MEMBER m_efficientCurMHz NOTIFY changed)
    Q_PROPERTY(int efficientMaxMHz MEMBER m_efficientMaxMHz NOTIFY changed)
    Q_PROPERTY(int gpuCurMHz MEMBER m_gpuCurMHz NOTIFY changed)
    Q_PROPERTY(int gpuMaxMHz MEMBER m_gpuMaxMHz NOTIFY changed)
    // Percent, or -1 when unknown.
    Q_PROPERTY(int gpuLoad MEMBER m_gpuLoad NOTIFY changed)
    Q_PROPERTY(double cpuTemp MEMBER m_cpuTemp NOTIFY changed)

    Q_PROPERTY(bool busy MEMBER m_busy NOTIFY changed)
    Q_PROPERTY(QString lastError MEMBER m_lastError NOTIFY changed)

public:
    explicit Performance(QObject *parent = nullptr);

    Q_INVOKABLE void refresh();
    Q_INVOKABLE void setPowerProfile(const QString &profile);
    Q_INVOKABLE void setMode(const QString &mode);

Q_SIGNALS:
    void changed();

private:
    QTimer m_timer;
    bool m_profilesAvailable = false;
    QString m_powerProfile;
    bool m_modeAvailable = false;
    QStringList m_modes;
    QString m_mode;
    QString m_governor;
    int m_fastCurMHz = 0, m_fastMaxMHz = 0, m_efficientCurMHz = 0, m_efficientMaxMHz = 0;
    int m_gpuCurMHz = 0, m_gpuMaxMHz = 0;
    int m_gpuLoad = -1;
    GpuLoad m_gpuLoadSampler;
    double m_cpuTemp = 0;
    bool m_busy = false;
    QString m_lastError;
};
