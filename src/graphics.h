// SPDX-License-Identifier: GPL-3.0-or-later
// Graphics workarounds on the Kit controls page.
//
// GTK 4 draws with Vulkan by default, and turnip (Mesa's Vulkan driver for
// the Adreno 680) corrupts it: torn, displaced tiles, from its GMEM tile
// rendering. GTK's OpenGL renderer (GSK_RENDERER=ngl, on freedreno) draws
// correctly. The switch sets that for every Flatpak app through Flatpak's
// global per-user override; only GTK 4 reads the variable, so other apps
// are unaffected.

#pragma once

#include <QObject>
#include <QString>
#include <QtQml/qqmlregistration.h>

class Graphics : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    Q_PROPERTY(bool flatpakAvailable MEMBER m_flatpak NOTIFY changed)
    // GTK 4 Flatpak apps draw with OpenGL.
    Q_PROPERTY(bool gtkOpenGL MEMBER m_gtkOpenGL NOTIFY changed)
    // ... because the system (all users, e.g. the atomic image) sets it.
    Q_PROPERTY(bool gtkOpenGLFromSystem MEMBER m_fromSystem NOTIFY changed)
    Q_PROPERTY(bool busy MEMBER m_busy NOTIFY changed)
    Q_PROPERTY(QString lastError MEMBER m_lastError NOTIFY changed)

public:
    explicit Graphics(QObject *parent = nullptr);

    Q_INVOKABLE void refresh();
    Q_INVOKABLE void setGtkOpenGL(bool on);

Q_SIGNALS:
    void changed();

private:
    QString m_flatpakPath;
    bool m_flatpak = false;
    bool m_gtkOpenGL = false;
    bool m_fromSystem = false;
    bool m_busy = false;
    QString m_lastError;
};
