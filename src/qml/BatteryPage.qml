// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import LambdaManager

Kirigami.ScrollablePage {
    title: qsTr("Battery")

    Kirigami.PlaceholderMessage {
        anchors.centerIn: parent
        width: parent.width - Kirigami.Units.gridUnit * 4
        visible: !Battery.present
        icon.name: "battery-missing"
        text: qsTr("No battery found")
    }

    ColumnLayout {
        visible: Battery.present
        spacing: Kirigami.Units.largeSpacing

        ColumnLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Kirigami.Units.gridUnit * 20
            Layout.maximumWidth: Kirigami.Units.gridUnit * 20

            Kirigami.Heading {
                Layout.alignment: Qt.AlignHCenter
                text: qsTr("%1 %").arg(Battery.percent)
                level: 1
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 3
            }
            Controls.ProgressBar {
                Layout.fillWidth: true
                from: 0
                to: 100
                value: Battery.percent
            }
            Controls.Label {
                Layout.alignment: Qt.AlignHCenter
                text: {
                    let s = Battery.status;
                    if (Battery.timeRemaining.length > 0)
                        s += " · " + Battery.timeRemaining;
                    return s;
                }
                color: Kirigami.Theme.disabledTextColor
            }
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Now")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Charger:")
                text: Battery.chargerConnected ? qsTr("Connected") : qsTr("Not connected")
            }
            Controls.Label {
                // Only while the battery charges or discharges; when it's
                // full on the charger, the charger powers the Surface.
                Kirigami.FormData.label: Battery.charging ? qsTr("Charging at:") : qsTr("Using:")
                text: qsTr("%1 W").arg(Battery.powerW.toFixed(1))
                visible: Battery.charging || Battery.status === "Discharging"
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Power:")
                text: Battery.status === "Full" ? qsTr("From the charger (battery full)") : qsTr("From the charger (battery not charging)")
                visible: Battery.chargerConnected && !Battery.charging && Battery.status !== "Discharging"
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Energy:")
                text: qsTr("%1 of %2 Wh").arg(Battery.energyNowWh.toFixed(1)).arg(Battery.energyFullWh.toFixed(1))
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Health")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Capacity:")
                text: Battery.energyDesignWh > 0
                      ? qsTr("%1 % of new (%2 of %3 Wh)").arg(Battery.healthPercent).arg(Battery.energyFullWh.toFixed(1)).arg(Battery.energyDesignWh.toFixed(1))
                      : qsTr("Unknown")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Charge cycles:")
                text: Battery.cycleCount >= 0 ? Battery.cycleCount : qsTr("Unknown")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Battery:")
                text: [Battery.manufacturer, Battery.modelName, Battery.technology].filter(s => s.length > 0).join(" · ")
            }
        }
    }
}
