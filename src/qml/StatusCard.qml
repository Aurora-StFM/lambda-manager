// SPDX-License-Identifier: GPL-3.0-or-later
// One component on the Kit controls page: name, state and a restart button.

import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.AbstractCard {
    id: card

    property string title
    property string description
    property string statusText
    property bool ok
    property bool busy
    property bool canRun: true
    property string buttonText: qsTr("Restart")

    signal run()

    Layout.fillWidth: true

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            source: card.ok ? "emblem-ok-symbolic" : "emblem-warning"
            implicitWidth: Kirigami.Units.iconSizes.medium
            implicitHeight: Kirigami.Units.iconSizes.medium
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            Kirigami.Heading {
                text: card.title
                level: 3
            }
            Controls.Label {
                Layout.fillWidth: true
                text: card.statusText
                color: card.ok ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.neutralTextColor
                wrapMode: Text.Wrap
            }
            Controls.Label {
                Layout.fillWidth: true
                text: card.description
                color: Kirigami.Theme.disabledTextColor
                wrapMode: Text.Wrap
                visible: text.length > 0
            }
        }
        Controls.BusyIndicator {
            running: card.busy
            visible: card.busy
        }
        Controls.Button {
            text: card.buttonText
            icon.name: "view-refresh"
            enabled: card.canRun && !card.busy
            onClicked: card.run()
        }
    }
}
