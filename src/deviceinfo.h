// SPDX-License-Identifier: GPL-3.0-or-later
// The Device page: what this Surface is and which software it runs.

#pragma once

#include <QObject>
#include <QString>
#include <QtQml/qqmlregistration.h>

class DeviceInfo : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    Q_PROPERTY(QString model MEMBER m_model NOTIFY changed)
    Q_PROPERTY(QString sku MEMBER m_sku NOTIFY changed)
    Q_PROPERTY(QString processor MEMBER m_processor NOTIFY changed)
    Q_PROPERTY(QString memory MEMBER m_memory NOTIFY changed)
    Q_PROPERTY(QString uefiVersion MEMBER m_uefiVersion NOTIFY changed)
    Q_PROPERTY(QString uefiDate MEMBER m_uefiDate NOTIFY changed)
    Q_PROPERTY(QString ecFirmware MEMBER m_ecFirmware NOTIFY changed)
    Q_PROPERTY(QString kernel MEMBER m_kernel NOTIFY changed)
    Q_PROPERTY(QString supportPackage MEMBER m_supportPackage NOTIFY changed)
    Q_PROPERTY(QString firmwarePackage MEMBER m_firmwarePackage NOTIFY changed)
    Q_PROPERTY(QString os MEMBER m_os NOTIFY changed)
    Q_PROPERTY(QString serialNumber MEMBER m_serialNumber NOTIFY changed)
    Q_PROPERTY(QString serialError MEMBER m_serialError NOTIFY changed)

public:
    explicit DeviceInfo(QObject *parent = nullptr);

    Q_INVOKABLE void refresh();
    // The serial number is only readable by root, so it comes from the helper.
    Q_INVOKABLE void revealSerial();
    // Copy everything on the page as text (for bug reports).
    Q_INVOKABLE void copyReport() const;

Q_SIGNALS:
    void changed();

private:
    QString m_model, m_sku, m_processor, m_memory;
    QString m_uefiVersion, m_uefiDate, m_ecFirmware;
    QString m_kernel, m_supportPackage, m_firmwarePackage, m_os;
    QString m_serialNumber, m_serialError;
};
