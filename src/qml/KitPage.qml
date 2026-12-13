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

        StatusCard {
            title: qsTr("Audio")
            description: qsTr("The audio DSP runs the speakers. Restarting it also restarts PipeWire, so playing audio stops briefly.")
            statusText: KitControls.audioState
            ok: KitControls.audioOk
            busy: KitControls.busy === "audio"
            buttonText: KitControls.audioRunning ? qsTr("Restart") : qsTr("Start")
            canRun: KitControls.busy.length === 0
            onRun: KitControls.restartAudio()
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
    }
}
