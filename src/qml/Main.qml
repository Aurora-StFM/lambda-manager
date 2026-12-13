// SPDX-License-Identifier: GPL-3.0-or-later
// Main window: a sidebar with the sections, like the Surface app on Windows.

import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: root

    property string section: "device"

    title: qsTr("Lambda Manager")
    width: Kirigami.Units.gridUnit * 48
    height: Kirigami.Units.gridUnit * 34
    minimumWidth: Kirigami.Units.gridUnit * 24
    minimumHeight: Kirigami.Units.gridUnit * 20

    function show(name, page) {
        section = name;
        pageStack.clear();
        pageStack.push(page);
    }

    globalDrawer: Kirigami.GlobalDrawer {
        isMenu: false
        modal: !root.wideScreen
        width: Kirigami.Units.gridUnit * 12

        header: Kirigami.AbstractApplicationHeader {
            contentItem: Kirigami.Heading {
                text: qsTr("Lambda Manager")
                level: 2
                leftPadding: Kirigami.Units.largeSpacing
            }
        }

        actions: [
            Kirigami.Action {
                text: qsTr("Device")
                icon.name: "computer-laptop"
                checked: root.section === "device"
                onTriggered: root.show("device", devicePage)
            },
            Kirigami.Action {
                text: qsTr("Battery")
                icon.name: "battery-full"
                checked: root.section === "battery"
                onTriggered: root.show("battery", batteryPage)
            },
            Kirigami.Action {
                text: qsTr("Accessories")
                icon.name: "input-keyboard"
                checked: root.section === "accessories"
                onTriggered: root.show("accessories", accessoriesPage)
            },
            Kirigami.Action {
                text: qsTr("Performance")
                icon.name: "speedometer"
                checked: root.section === "performance"
                onTriggered: root.show("performance", performancePage)
            },
            Kirigami.Action {
                text: qsTr("Pen")
                icon.name: "draw-freehand"
                checked: root.section === "pen"
                onTriggered: root.show("pen", penPage)
            },
            Kirigami.Action {
                text: qsTr("Kit controls")
                icon.name: "configure"
                checked: root.section === "kit"
                onTriggered: root.show("kit", kitPage)
            }
        ]
    }

    pageStack.initialPage: devicePage

    Component {
        id: devicePage
        DevicePage {}
    }
    Component {
        id: batteryPage
        BatteryPage {}
    }
    Component {
        id: accessoriesPage
        AccessoriesPage {}
    }
    Component {
        id: performancePage
        PerformancePage {}
    }
    Component {
        id: penPage
        PenPage {}
    }
    Component {
        id: kitPage
        KitPage {}
    }
}
