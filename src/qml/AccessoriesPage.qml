// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import LambdaManager

Kirigami.ScrollablePage {
    title: qsTr("Accessories")

    actions: [
        Kirigami.Action {
            text: qsTr("Refresh")
            icon.name: "view-refresh"
            onTriggered: Accessories.refresh()
        }
    ]

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Repeater {
            model: Accessories.items

            delegate: Kirigami.AbstractCard {
                id: card

                required property var modelData

                Layout.fillWidth: true

                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing * 2

                    // The accessory's picture, or a theme icon for accessories without one.
                    Item {
                        Layout.preferredWidth: Kirigami.Units.gridUnit * 9
                        Layout.preferredHeight: Kirigami.Units.gridUnit * 6
                        Layout.alignment: Qt.AlignTop

                        Image {
                            anchors.fill: parent
                            visible: card.modelData.image.length > 0
                            source: visible ? Accessories.image(card.modelData.image) : ""
                            fillMode: Image.PreserveAspectFit
                            sourceSize.width: Kirigami.Units.gridUnit * 18
                            smooth: true
                            opacity: card.modelData.ok ? 1 : 0.5
                        }
                        Kirigami.Icon {
                            anchors.centerIn: parent
                            visible: card.modelData.image.length === 0
                            source: card.modelData.icon || ""
                            implicitWidth: Kirigami.Units.iconSizes.huge
                            implicitHeight: Kirigami.Units.iconSizes.huge
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing

                        Kirigami.Heading {
                            text: card.modelData.title
                            level: 2
                        }
                        Controls.Label {
                            text: card.modelData.status
                            color: card.modelData.ok ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.disabledTextColor
                        }
                        RowLayout {
                            visible: card.modelData.battery >= 0
                            Controls.ProgressBar {
                                from: 0
                                to: 100
                                value: card.modelData.battery
                                opacity: card.modelData.batteryNote.length > 0 ? 0.5 : 1
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 8
                            }
                            Controls.Label {
                                text: card.modelData.batteryNote.length > 0
                                      ? qsTr("%1 % (%2)").arg(card.modelData.battery).arg(card.modelData.batteryNote)
                                      : qsTr("%1 %").arg(card.modelData.battery)
                                color: card.modelData.batteryNote.length > 0 ? Kirigami.Theme.disabledTextColor
                                                                              : Kirigami.Theme.textColor
                            }
                        }

                        // What the accessory reports about itself
                        GridLayout {
                            columns: 2
                            columnSpacing: Kirigami.Units.largeSpacing
                            rowSpacing: Kirigami.Units.smallSpacing
                            Layout.topMargin: Kirigami.Units.smallSpacing

                            Repeater {
                                model: card.modelData.details
                                delegate: Controls.Label {
                                    required property var modelData
                                    required property int index
                                    text: modelData.label + ":"
                                    color: Kirigami.Theme.disabledTextColor
                                    Layout.row: index
                                    Layout.column: 0
                                }
                            }
                            Repeater {
                                model: card.modelData.details
                                delegate: Kirigami.SelectableLabel {
                                    required property var modelData
                                    required property int index
                                    text: modelData.value
                                    Layout.row: index
                                    Layout.column: 1
                                }
                            }
                        }
                        Controls.Label {
                            visible: card.modelData.kind === "pen" && card.modelData.details.length <= 1
                            Layout.fillWidth: true
                            wrapMode: Text.Wrap
                            color: Kirigami.Theme.disabledTextColor
                            text: qsTr("Model and firmware show up after the pen has been connected once with Lambda Manager open: press its top button.")
                        }
                    }
                }
            }
        }

        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Kirigami.Theme.disabledTextColor
            text: qsTr("Paired Bluetooth accessories whose name starts with \"Surface\" are listed here. To use your own photos instead of the drawings, put device.png, cover.png or pen.png in ~/.local/share/lambda-manager/images.")
        }
    }
}
