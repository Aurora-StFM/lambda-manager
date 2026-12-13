// SPDX-License-Identifier: GPL-3.0-or-later
// The Accessories page: the Type Cover (through the EC) and Surface
// Bluetooth accessories such as the pen, with what they report about
// themselves. Also picks the pictures shown in the app.

#pragma once

#include <QObject>
#include <QSet>
#include <QString>
#include <QTimer>
#include <QVariantList>
#include <QtQml/qqmlregistration.h>

#include <BluezQt/Types>

namespace BluezQt
{
class Manager;
}

class Accessories : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    // One map per accessory: kind ("cover", "pen", "bluetooth"), title,
    // status, ok (bool), image (picture key), icon (theme icon, for
    // accessories without a picture), battery (-1 if unknown) and details
    // (a list of {label, value}).
    Q_PROPERTY(QVariantList items MEMBER m_items NOTIFY changed)

public:
    explicit Accessories(QObject *parent = nullptr);

    Q_INVOKABLE void refresh();

    // URL of a picture: the user's own file in
    // ~/.local/share/lambda-manager/images/<key>.{png,jpg,svg} if there is
    // one, otherwise the drawing that comes with the app.
    Q_INVOKABLE QString image(const QString &key) const;

Q_SIGNALS:
    void changed();

private:
    QVariantMap coverItem() const;
    QVariantMap bluetoothItem(const BluezQt::DevicePtr &device);
    void readDeviceInformation(const BluezQt::DevicePtr &device);

    BluezQt::Manager *m_manager = nullptr;
    QTimer m_timer;
    QSet<QString> m_infoRequested; // addresses whose details were read this connection
    QVariantList m_items;
};
