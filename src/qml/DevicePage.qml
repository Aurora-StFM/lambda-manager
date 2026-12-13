// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import LambdaManager

Kirigami.ScrollablePage {
    title: qsTr("Device")

    actions: [
        Kirigami.Action {
            text: qsTr("Copy details")
            icon.name: "edit-copy"
            onTriggered: {
                DeviceInfo.copyReport();
                applicationWindow().showPassiveNotification(qsTr("Copied to the clipboard"));
            }
        }
    ]

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: Kirigami.Units.largeSpacing * 2

            // A drawing of the device, or the user's own photo
            // (~/.local/share/lambda-manager/images/device.png).
            Image {
                source: Accessories.image("device")
                fillMode: Image.PreserveAspectFit
                Layout.preferredWidth: Kirigami.Units.gridUnit * 14
                Layout.preferredHeight: Kirigami.Units.gridUnit * 11
                sourceSize.width: Kirigami.Units.gridUnit * 28
                smooth: true
            }
            ColumnLayout {
                Kirigami.Heading {
                    text: DeviceInfo.model || qsTr("Unknown device")
                    level: 1
                }
                Controls.Label {
                    text: DeviceInfo.processor
                    color: Kirigami.Theme.disabledTextColor
                }
            }
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Hardware")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Model:")
                text: DeviceInfo.model
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("SKU:")
                text: DeviceInfo.sku
                visible: text.length > 0
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Processor:")
                text: DeviceInfo.processor
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Memory:")
                text: DeviceInfo.memory
            }
            RowLayout {
                Kirigami.FormData.label: qsTr("Serial number:")
                Kirigami.SelectableLabel {
                    text: DeviceInfo.serialNumber
                    visible: text.length > 0
                }
                Controls.Button {
                    text: qsTr("Show")
                    visible: DeviceInfo.serialNumber.length === 0
                    onClicked: DeviceInfo.revealSerial()
                }
                Controls.Label {
                    text: DeviceInfo.serialError
                    visible: text.length > 0
                    color: Kirigami.Theme.negativeTextColor
                }
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Firmware")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("UEFI:")
                text: DeviceInfo.uefiDate.length > 0 ? qsTr("%1 (%2)").arg(DeviceInfo.uefiVersion).arg(DeviceInfo.uefiDate) : DeviceInfo.uefiVersion
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Embedded controller:")
                text: DeviceInfo.ecFirmware || qsTr("Unknown")
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Software")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Operating system:")
                text: DeviceInfo.os
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Kernel:")
                text: DeviceInfo.kernel
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Support package:")
                text: DeviceInfo.supportPackage || qsTr("Not installed")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Firmware package:")
                text: DeviceInfo.firmwarePackage || qsTr("Not installed")
            }
        }
    }
}
