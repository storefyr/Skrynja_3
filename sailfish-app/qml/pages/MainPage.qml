// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick 2.0
import Sailfish.Silica 1.0
import io.thp.pyotherside 1.0

Page {
    id: page
    allowedOrientations: Orientation.Portrait

    property bool ready: false
    property string statusText: "starter…"
    property string streamText: ""
    property string cwd: "/home/defaultuser/Documents"

    ListModel { id: messages }

    Python {
        id: py
        Component.onCompleted: {
            importModule("acpbridge", function () {
                py.call("acpbridge.start", ["", page.cwd], function (res) {})
            })
        }
        Connections {
            target: py
            function onStatus(data) {
                if (data.state === "ready") {
                    page.ready = true
                    page.statusText = data.detail
                } else {
                    page.statusText = data.state + ": " + data.detail
                }
            }
            function onChunk(data) {
                page.streamText += data.text
                var n = messages.count
                if (n > 0 && messages.get(n - 1).kind === "agent") {
                    messages.setProperty(n - 1, "text", page.streamText)
                } else {
                    messages.append({ kind: "agent", text: page.streamText })
                }
            }
            function onTool(data) {
                var label = data.title ? data.title : "tool"
                if (data.kind) label = "[" + data.kind + "] " + label
                if (data.status) label += " — " + data.status
                messages.append({ kind: "tool", text: label })
            }
            function onPromptDone(data) {
                page.streamText = ""
                page.statusText = data.error ? ("fejl: " + data.error) : ("stopReason: " + data.stopReason)
            }
            function onPermissionRequest(data) {
                permDialog.tool = data.tool
                permDialog.options = data.options
                permDialog.open()
            }
        }
    }

    function send() {
        var t = promptField.text.trim()
        if (t.length === 0 || !page.ready) return
        messages.append({ kind: "user", text: t })
        promptField.text = ""
        page.streamText = ""
        py.callAsync("acpbridge.send_prompt", [t], function (res) {})
    }

    PageHeader {
        id: header
        title: "Skrynja 3 — Vibe ACP"
    }

    Label {
        id: statusLabel
        anchors.top: header.bottom
        x: Theme.horizontalPageMargin
        width: parent.width - 2 * Theme.horizontalPageMargin
        text: page.statusText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        color: page.ready ? Theme.highlightColor : Theme.secondaryHighlightColor
    }

    Row {
        id: cwdRow
        anchors.top: statusLabel.bottom
        anchors.topMargin: Theme.paddingSmall
        x: Theme.horizontalPageMargin
        width: parent.width - 2 * Theme.horizontalPageMargin
        spacing: Theme.paddingMedium
        TextField {
            id: cwdField
            width: parent.width - reconnectButton.width - parent.spacing
            text: page.cwd
            label: "arbejdsmappe"
            placeholderText: "/home/defaultuser/Documents"
            EnterKey.iconSource: "image://theme/icon-m-enter-close"
            EnterKey.onClicked: focus = false
        }
        Button {
            id: reconnectButton
            text: "Tilslut"
            onClicked: {
                page.cwd = cwdField.text
                py.call("acpbridge.start", ["", page.cwd], function (res) {})
            }
        }
    }

    SilicaListView {
        id: list
        anchors.top: cwdRow.bottom
        anchors.topMargin: Theme.paddingSmall
        anchors.bottom: inputRow.top
        anchors.left: parent.left
        anchors.right: parent.right
        clip: true
        model: messages
        spacing: Theme.paddingSmall
        onCountChanged: positionViewAtEnd()
        delegate: Label {
            width: list.width - 2 * Theme.horizontalPageMargin
            x: Theme.horizontalPageMargin
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            text: model.kind === "user" ? "Du: " + model.text
                : model.kind === "tool" ? "⚒ " + model.text
                : model.text
            color: model.kind === "user" ? Theme.highlightColor
                : model.kind === "tool" ? Theme.secondaryHighlightColor
                : Theme.primaryColor
        }
        VerticalScrollDecorator {}
    }

    Row {
        id: inputRow
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.paddingMedium
        width: parent.width
        spacing: Theme.paddingMedium
        TextField {
            id: promptField
            x: Theme.horizontalPageMargin
            width: parent.width - sendButton.width - parent.spacing - 2 * Theme.horizontalPageMargin
            placeholderText: "skriv til Vibe…"
            EnterKey.iconSource: "image://theme/icon-m-enter-send"
            EnterKey.onClicked: page.send()
        }
        Button {
            id: sendButton
            text: "Send"
            anchors.verticalCenter: parent.verticalCenter
            enabled: page.ready
            onClicked: page.send()
        }
    }

    Dialog {
        id: permDialog
        property string tool: ""
        property var options: []
        canAccept: false

        Column {
            width: parent.width
            spacing: Theme.paddingMedium
            DialogHeader { title: "Tilladelse nødvendig" }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * Theme.horizontalPageMargin
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                text: permDialog.tool
            }
            Repeater {
                model: permDialog.options
                Button {
                    width: parent.width - 2 * Theme.horizontalPageMargin
                    x: Theme.horizontalPageMargin
                    text: modelData.name + " (" + modelData.optionId + ")"
                    onClicked: {
                        py.call("acpbridge.answer_permission", [modelData.optionId], function (r) {})
                        permDialog.close()
                    }
                }
            }
            Button {
                width: parent.width - 2 * Theme.horizontalPageMargin
                x: Theme.horizontalPageMargin
                text: "Afvis"
                onClicked: {
                    py.call("acpbridge.answer_permission", [""], function (r) {})
                    permDialog.close()
                }
            }
        }
    }
}
