// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick 2.0
import Sailfish.Silica 1.0

CoverBackground {
    Column {
        anchors.centerIn: parent
        spacing: Theme.paddingMedium
        Image {
            source: "/usr/share/skrynja3/icon.png"
            width: Theme.iconSizeLarge
            height: width
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Label {
            text: "Skrynja 3"
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Label {
            text: "Vibe ACP-klient"
            font.pixelSize: Theme.fontSizeSmall
            color: Theme.secondaryColor
            anchors.horizontalCenter: parent.horizontalCenter
        }
    }
}
