// SPDX-License-Identifier: GPL-3.0-or-later
// The Kit controls page: state of the pieces of the Surface Pro X kit that
// sometimes need a restart (audio DSP, sensors, touch), and the restarts.

#pragma once

#include <QObject>
#include <QString>
#include <QTimer>
#include <QtQml/qqmlregistration.h>

class KitControls : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    Q_PROPERTY(bool audioOk MEMBER m_audioOk NOTIFY changed)
    Q_PROPERTY(bool audioRunning MEMBER m_audioRunning NOTIFY changed)
    Q_PROPERTY(QString audioState MEMBER m_audioState NOTIFY changed)
    Q_PROPERTY(bool sensorsOk MEMBER m_sensorsOk NOTIFY changed)
    Q_PROPERTY(bool sensorsInstalled MEMBER m_sensorsInstalled NOTIFY changed)
    Q_PROPERTY(QString sensorsState MEMBER m_sensorsState NOTIFY changed)
    Q_PROPERTY(bool touchOk MEMBER m_touchOk NOTIFY changed)
    Q_PROPERTY(QString touchState MEMBER m_touchState NOTIFY changed)
    // The action that is running ("audio", "sensors", "touch"), or empty.
    Q_PROPERTY(QString busy MEMBER m_busy NOTIFY changed)
    Q_PROPERTY(QString lastError MEMBER m_lastError NOTIFY changed)

public:
    explicit KitControls(QObject *parent = nullptr);

    Q_INVOKABLE void refresh();
    // Start the audio DSP, or stop and start it if it is running.
    Q_INVOKABLE void restartAudio();
    // Stop the audio DSP and leave audio as it is after boot.
    Q_INVOKABLE void stopAudio();
    Q_INVOKABLE void restartSensors();
    Q_INVOKABLE void restartTouch();

Q_SIGNALS:
    void changed();

private:
    void runHelperAction(const QString &action, const QString &what);

    QTimer m_timer;
    bool m_audioOk = false, m_audioRunning = false;
    QString m_audioState;
    bool m_sensorsOk = false, m_sensorsInstalled = false;
    QString m_sensorsState;
    bool m_touchOk = false;
    QString m_touchState;
    QString m_busy;
    QString m_lastError;
};
