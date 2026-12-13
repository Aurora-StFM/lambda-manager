// SPDX-License-Identifier: GPL-3.0-or-later
// The Battery page: charge, health and power, refreshed every few seconds.

#pragma once

#include <QObject>
#include <QString>
#include <QTimer>
#include <QtQml/qqmlregistration.h>

class Battery : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    Q_PROPERTY(bool present MEMBER m_present NOTIFY changed)
    Q_PROPERTY(int percent MEMBER m_percent NOTIFY changed)
    Q_PROPERTY(QString status MEMBER m_status NOTIFY changed)
    Q_PROPERTY(bool charging MEMBER m_charging NOTIFY changed)
    Q_PROPERTY(bool chargerConnected MEMBER m_chargerConnected NOTIFY changed)
    Q_PROPERTY(double powerW MEMBER m_powerW NOTIFY changed)
    Q_PROPERTY(double energyNowWh MEMBER m_energyNowWh NOTIFY changed)
    Q_PROPERTY(double energyFullWh MEMBER m_energyFullWh NOTIFY changed)
    Q_PROPERTY(double energyDesignWh MEMBER m_energyDesignWh NOTIFY changed)
    Q_PROPERTY(int healthPercent MEMBER m_healthPercent NOTIFY changed)
    Q_PROPERTY(int cycleCount MEMBER m_cycleCount NOTIFY changed)
    Q_PROPERTY(QString timeRemaining MEMBER m_timeRemaining NOTIFY changed)
    Q_PROPERTY(QString manufacturer MEMBER m_manufacturer NOTIFY changed)
    Q_PROPERTY(QString modelName MEMBER m_modelName NOTIFY changed)
    Q_PROPERTY(QString technology MEMBER m_technology NOTIFY changed)

public:
    explicit Battery(QObject *parent = nullptr);

    Q_INVOKABLE void refresh();

Q_SIGNALS:
    void changed();

private:
    QTimer m_timer;
    bool m_present = false;
    int m_percent = 0;
    QString m_status;
    bool m_charging = false;
    bool m_chargerConnected = false;
    double m_powerW = 0;
    double m_energyNowWh = 0, m_energyFullWh = 0, m_energyDesignWh = 0;
    int m_healthPercent = 0;
    int m_cycleCount = -1;
    QString m_timeRemaining;
    QString m_manufacturer, m_modelName, m_technology;
};
