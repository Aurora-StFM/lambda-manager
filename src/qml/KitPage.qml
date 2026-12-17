// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import LambdaManager

Kirigami.ScrollablePage {
    title: qsTr("Kit controls")

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            text: KitControls.lastError
            visible: text.length > 0
            showCloseButton: true
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            text: Graphics.lastError
            visible: text.length > 0
            showCloseButton: true
        }

        StatusCard {
            title: qsTr("Audio")
            description: qsTr("The audio DSP runs the speakers and microphones. Restarting it also restarts PipeWire, so playing audio stops briefly. Stopping it leaves audio as it is after boot.")
            statusText: KitControls.audioState
            ok: KitControls.audioOk
            busy: KitControls.busy === "audio"
            buttonText: KitControls.audioRunning ? qsTr("Restart") : qsTr("Start")
            canRun: KitControls.busy.length === 0
            onRun: KitControls.restartAudio()
            secondaryText: KitControls.audioRunning ? qsTr("Stop") : ""
            onRunSecondary: KitControls.stopAudio()
        }

        StatusCard {
            title: qsTr("Sensors")
            description: qsTr("Accelerometer and light sensor, through the sensor DSP. Auto-rotation needs them.")
            statusText: KitControls.sensorsState
            ok: KitControls.sensorsOk
            busy: KitControls.busy === "sensors"
            canRun: KitControls.sensorsInstalled && KitControls.busy.length === 0
            onRun: KitControls.restartSensors()
        }

        StatusCard {
            title: qsTr("Touch and pen")
            description: qsTr("iptsd turns the touchscreen's raw data into touch and pen input.")
            statusText: KitControls.touchState
            ok: KitControls.touchOk
            busy: KitControls.busy === "touch"
            canRun: KitControls.busy.length === 0
            onRun: KitControls.restartTouch()
        }

        Kirigami.Heading {
            text: qsTr("Graphics")
            level: 2
            Layout.topMargin: Kirigami.Units.largeSpacing
        }

        Kirigami.AbstractCard {
            Layout.fillWidth: true
            visible: Graphics.flatpakAvailable

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0

                    Kirigami.Heading {
                        text: qsTr("OpenGL for GTK 4 apps (Flatpak)")
                        level: 3
                    }
                    Controls.Label {
                        Layout.fillWidth: true
                        text: qsTr("GNOME and other GTK 4 apps draw with Vulkan, which the Adreno 680's driver corrupts into torn, displaced tiles. With this on, Flatpak GTK 4 apps draw with OpenGL instead. Other apps aren't affected. Restart open apps for it to take effect.")
                        color: Kirigami.Theme.disabledTextColor
                        wrapMode: Text.Wrap
                    }
                    Controls.Label {
                        Layout.fillWidth: true
                        visible: Graphics.gtkOpenGLFromSystem
                        text: qsTr("On for all users by the system's settings.")
                        color: Kirigami.Theme.disabledTextColor
                        wrapMode: Text.Wrap
                    }
                }
                Controls.BusyIndicator {
                    running: Graphics.busy
                    visible: Graphics.busy
                }
                Controls.Switch {
                    checked: Graphics.gtkOpenGL
                    enabled: !Graphics.busy
                    onToggled: {
                        Graphics.setGtkOpenGL(checked)
                        checked = Qt.binding(() => Graphics.gtkOpenGL)
                    }
                }
            }
        }
    }
}
