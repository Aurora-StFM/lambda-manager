// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import LambdaManager

Kirigami.ScrollablePage {
    id: page

    title: qsTr("Performance")

    // Names as in KDE (power profiles) and in Windows' power slider (the
    // Surface's own modes).
    readonly property var profileNames: ({
        "power-saver": qsTr("Power saver"),
        "balanced": qsTr("Balanced"),
        "performance": qsTr("Performance")
    })
    readonly property var modeNames: ({
        "low-power": qsTr("Battery saver"),
        "balanced": qsTr("Recommended"),
        "balanced-performance": qsTr("Better performance"),
        "performance": qsTr("Best performance")
    })

    // One group per section: radio buttons with the same parent are
    // otherwise one exclusive group, and the profile and the mode kept
    // unchecking each other.
    Controls.ButtonGroup {
        id: profileGroup
    }
    Controls.ButtonGroup {
        id: modeGroup
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            text: Performance.lastError
            visible: text.length > 0
            showCloseButton: true
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Power profile")
            }
            Repeater {
                model: ["power-saver", "balanced", "performance"]
                delegate: Controls.RadioButton {
                    required property string modelData
                    Kirigami.FormData.label: modelData === "power-saver" ? qsTr("Profile:") : ""
                    Controls.ButtonGroup.group: profileGroup
                    text: page.profileNames[modelData]
                    checked: Performance.powerProfile === modelData
                    enabled: Performance.profilesAvailable
                    // A click sets "checked" by hand, which drops the binding
                    // above: switch, then bind it to the real state again.
                    onClicked: {
                        Performance.setPowerProfile(modelData);
                        checked = Qt.binding(() => Performance.powerProfile === modelData);
                    }
                }
            }
            Controls.Label {
                Layout.maximumWidth: Kirigami.Units.gridUnit * 24
                wrapMode: Text.Wrap
                color: Kirigami.Theme.disabledTextColor
                text: Performance.profilesAvailable
                      ? qsTr("The same switch as in KDE's battery menu. On the Surface Pro X it doesn't do much yet: power saver only writes to disk less often, and performance holds every core at full speed, which mostly makes heat. Profiles made for this Surface are planned.")
                      : qsTr("No power profile service (tuned-ppd or power-profiles-daemon) is running.")
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Surface power mode")
            }
            Repeater {
                model: Performance.modes
                delegate: Controls.RadioButton {
                    required property string modelData
                    required property int index
                    Kirigami.FormData.label: index === 0 ? qsTr("Mode:") : ""
                    Controls.ButtonGroup.group: modeGroup
                    text: page.modeNames[modelData] || modelData
                    checked: Performance.mode === modelData
                    enabled: !Performance.busy
                    onClicked: {
                        Performance.setMode(modelData);
                        checked = Qt.binding(() => Performance.mode === modelData);
                    }
                }
            }
            Controls.Label {
                Layout.maximumWidth: Kirigami.Units.gridUnit * 24
                wrapMode: Text.Wrap
                color: Kirigami.Theme.disabledTextColor
                text: Performance.modeAvailable
                      ? qsTr("The embedded controller's own setting, the one Windows' power slider changes. What it changes on the Surface Pro X, which has no fan, isn't known yet.")
                      : qsTr("Not available: needs kernel-spx 6.18.3-18 or later.")
            }

            Kirigami.Separator {
                Kirigami.FormData.isSection: true
                Kirigami.FormData.label: qsTr("Right now")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Fast cores (4–7):")
                text: qsTr("%1 MHz (up to %2)").arg(Performance.fastCurMHz).arg(Performance.fastMaxMHz)
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Efficient cores (0–3):")
                text: qsTr("%1 MHz (up to %2)").arg(Performance.efficientCurMHz).arg(Performance.efficientMaxMHz)
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Graphics:")
                text: Performance.gpuMaxMHz > 0 ? qsTr("%1 MHz (up to %2)").arg(Performance.gpuCurMHz).arg(Performance.gpuMaxMHz) : qsTr("Unknown")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Graphics load:")
                text: Performance.gpuLoad >= 0 ? qsTr("%1 %").arg(Performance.gpuLoad) : qsTr("Measuring…")
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("CPU governor:")
                text: Performance.governor
            }
            Controls.Label {
                Kirigami.FormData.label: qsTr("Hottest CPU sensor:")
                text: Performance.cpuTemp > 0 ? qsTr("%1 °C").arg(Performance.cpuTemp.toFixed(1)) : qsTr("Unknown")
            }
        }
    }
}
