// SPDX-License-Identifier: GPL-3.0-or-later
// The Pen page: the Surface pen over Bluetooth (BlueZ, through BluezQt):
// connection, battery, pairing and forgetting.

#pragma once

#include <QObject>
#include <QString>
#include <QTimer>
#include <QtQml/qqmlregistration.h>

#include <BluezQt/Types>

namespace BluezQt
{
class Manager;
}

class Pen : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    Q_PROPERTY(bool bluetoothAvailable MEMBER m_bluetoothAvailable NOTIFY changed)
    Q_PROPERTY(bool found MEMBER m_found NOTIFY changed)
    Q_PROPERTY(QString name MEMBER m_name NOTIFY changed)
    Q_PROPERTY(QString address MEMBER m_address NOTIFY changed)
    Q_PROPERTY(bool connected MEMBER m_connected NOTIFY changed)
    // 0-100, or -1 while the pen doesn't report it (asleep, not connected)
    Q_PROPERTY(int battery MEMBER m_battery NOTIFY changed)
    // The last level the pen reported, and how long ago ("12 minutes ago"),
    // for while it sleeps; -1 / empty if never seen.
    Q_PROPERTY(int lastBattery MEMBER m_lastBattery NOTIFY changed)
    Q_PROPERTY(QString lastBatteryAge MEMBER m_lastBatteryAge NOTIFY changed)
    Q_PROPERTY(bool pairing MEMBER m_pairing NOTIFY changed)
    Q_PROPERTY(QString pairingStatus MEMBER m_pairingStatus NOTIFY changed)
    Q_PROPERTY(QString lastError MEMBER m_lastError NOTIFY changed)
    // The top button (lambda-manager-pen runs these)
    Q_PROPERTY(QString clickCommand READ clickCommand NOTIFY commandsChanged)
    Q_PROPERTY(QString doubleClickCommand READ doubleClickCommand NOTIFY commandsChanged)
    Q_PROPERTY(QString holdCommand READ holdCommand NOTIFY commandsChanged)
    Q_PROPERTY(bool buttonServiceRunning MEMBER m_buttonServiceRunning NOTIFY changed)

public:
    explicit Pen(QObject *parent = nullptr);

    // Search for a pen in pairing mode and pair, trust and connect it.
    Q_INVOKABLE void startPairing();
    Q_INVOKABLE void cancelPairing();
    // Remove the pairing.
    Q_INVOKABLE void forget();
    // KDE's drawing tablet settings (pressure curve, pen buttons).
    Q_INVOKABLE void openTabletSettings();

    QString clickCommand() const;
    QString doubleClickCommand() const;
    QString holdCommand() const;
    // press: "click", "doubleclick" or "hold"
    Q_INVOKABLE void setCommand(const QString &press, const QString &command);
    Q_INVOKABLE void startButtonService();

Q_SIGNALS:
    void changed();
    void commandsChanged();

private:
    static bool isPen(const BluezQt::DevicePtr &device);
    void update();
    void tryPair(const BluezQt::DevicePtr &device);
    void finishPairing(const QString &status, const QString &error = {});

    BluezQt::Manager *m_manager = nullptr;
    BluezQt::DevicePtr m_device;     // the paired pen
    BluezQt::DevicePtr m_candidate;  // the pen being paired
    QTimer m_poll;                   // battery and state refresh
    QTimer m_pairTimeout;

    bool m_bluetoothAvailable = false;
    bool m_found = false;
    QString m_name, m_address;
    bool m_connected = false;
    int m_battery = -1;
    int m_lastBattery = -1;
    QString m_lastBatteryAge;
    bool m_pairing = false;
    QString m_pairingStatus;
    QString m_lastError;
    bool m_buttonServiceRunning = false;
};
