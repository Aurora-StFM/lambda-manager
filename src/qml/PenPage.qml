// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import LambdaManager

Kirigami.ScrollablePage {
    title: qsTr("Pen")

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            text: Pen.lastError
            visible: text.length > 0
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Pen.pairing ? Kirigami.MessageType.Information : Kirigami.MessageType.Positive
            text: Pen.pairingStatus
            visible: text.length > 0
            actions: [
                Kirigami.Action {
                    text: qsTr("Cancel")
                    visible: Pen.pairing
                    onTriggered: Pen.cancelPairing()
                }
            ]
        }

        // The pen
        Kirigami.AbstractCard {
            Layout.fillWidth: true

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    source: "draw-freehand"
                    implicitWidth: Kirigami.Units.iconSizes.huge
                    implicitHeight: Kirigami.Units.iconSizes.huge
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        text: Pen.found ? Pen.name : qsTr("No pen paired")
                        level: 2
                    }
                    Controls.Label {
                        text: !Pen.bluetoothAvailable ? qsTr("Bluetooth is off")
                              : !Pen.found ? qsTr("Pair your pen to see its battery and use the top button.")
                              : Pen.connected ? qsTr("Connected")
                              : qsTr("Asleep (it connects when you pick it up)")
                        color: Pen.connected ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.disabledTextColor
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                    // Shown all the time: the live level while connected, otherwise
                    // the last level the pen reported, dimmed and with its age.
                    RowLayout {
                        readonly property bool live: Pen.battery >= 0
                        readonly property int level: live ? Pen.battery : Pen.lastBattery
                        visible: Pen.found && level >= 0
                        Controls.ProgressBar {
                            from: 0
                            to: 100
                            value: parent.level
                            opacity: parent.live ? 1 : 0.5
                            Layout.preferredWidth: Kirigami.Units.gridUnit * 10
                        }
                        Controls.Label {
                            text: parent.live ? qsTr("%1 %").arg(parent.level)
                                              : qsTr("%1 % (%2)").arg(parent.level).arg(Pen.lastBatteryAge)
                            color: parent.live ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
                        }
                    }
                }
                ColumnLayout {
                    Controls.Button {
                        Layout.fillWidth: true
                        text: Pen.found ? qsTr("Pair another pen") : qsTr("Pair a pen")
                        icon.name: "network-connect"
                        enabled: Pen.bluetoothAvailable && !Pen.pairing
                        onClicked: Pen.startPairing()
                    }
                    Controls.Button {
                        Layout.fillWidth: true
                        text: qsTr("Forget")
                        icon.name: "edit-delete-remove"
                        visible: Pen.found
                        enabled: !Pen.pairing
                        onClicked: Pen.forget()
                    }
                }
            }
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Top button")
            }
            Controls.TextField {
                Kirigami.FormData.label: qsTr("Click:")
                Layout.preferredWidth: Kirigami.Units.gridUnit * 18
                text: Pen.clickCommand
                placeholderText: qsTr("Command, e.g. rnote")
                onEditingFinished: Pen.setCommand("click", text)
            }
            Controls.TextField {
                Kirigami.FormData.label: qsTr("Double click:")
                Layout.preferredWidth: Kirigami.Units.gridUnit * 18
                text: Pen.doubleClickCommand
                placeholderText: qsTr("Command, e.g. spectacle -r")
                onEditingFinished: Pen.setCommand("doubleclick", text)
            }
            Controls.TextField {
                Kirigami.FormData.label: qsTr("Press and hold:")
                Layout.preferredWidth: Kirigami.Units.gridUnit * 18
                text: Pen.holdCommand
                placeholderText: qsTr("Command, e.g. xournalpp")
                onEditingFinished: Pen.setCommand("hold", text)
            }
            RowLayout {
                Kirigami.FormData.label: qsTr("Button service:")
                Controls.Label {
                    text: Pen.buttonServiceRunning ? qsTr("Running") : qsTr("Not running")
                    color: Pen.buttonServiceRunning ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.neutralTextColor
                }
                Controls.Button {
                    text: qsTr("Start")
                    visible: !Pen.buttonServiceRunning
                    onClicked: Pen.startButtonService()
                }
            }
            Controls.Label {
                Layout.maximumWidth: Kirigami.Units.gridUnit * 24
                wrapMode: Text.Wrap
                color: Kirigami.Theme.disabledTextColor
                text: qsTr("Any command you'd type in a terminal; empty does nothing. It starts with your session, so the button works with Lambda Manager closed.")
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Pressure and side button")
            }
            Controls.Button {
                text: qsTr("Open KDE's drawing tablet settings")
                icon.name: "preferences-desktop-tablet"
                onClicked: Pen.openTabletSettings()
            }
        }
    }
}
