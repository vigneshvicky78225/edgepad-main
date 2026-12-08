import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: root

    property string currentKey: "KEY_BRIGHTNESSUP"
    property var knownKeysList: (typeof edgepadController !== "undefined" && edgepadController) ? edgepadController.knownKeys : []
    signal keySelected(string keyName, int keyCode)

    function resolvedKeys() {
        if (root.knownKeysList && root.knownKeysList.length > 0) {
            return root.knownKeysList
        }
        if (typeof edgepadController !== "undefined" && edgepadController) {
            return edgepadController.knownKeys
        }
        return []
    }

    function matchesKeyQuery(entry, q, qCompact) {
        if (entry.name.toLowerCase().indexOf(q) !== -1 ||
            entry.friendly.toLowerCase().indexOf(q) !== -1 ||
            entry.category.toLowerCase().indexOf(q) !== -1 ||
            (entry.description && entry.description.toLowerCase().indexOf(q) !== -1) ||
            entry.code.toString() === q) {
            return true
        }
        if (qCompact.length > 0 && entry.name.toLowerCase().replace(/_/g, "").indexOf(qCompact) !== -1) {
            return true
        }
        if (entry.aliases) {
            for (var j = 0; j < entry.aliases.length; j++) {
                if (entry.aliases[j].toLowerCase().indexOf(q) !== -1) {
                    return true
                }
            }
        }
        return false
    }

    function applyFilter(queryText) {
        var keys = root.resolvedKeys()
        var q = queryText.trim().toLowerCase()
        if (q === "") {
            keyListView.model = keys
        } else {
            var qCompact = q.replace(/[\s_-]+/g, "")
            var filtered = []
            for (var i = 0; i < keys.length; i++) {
                if (root.matchesKeyQuery(keys[i], q, qCompact)) {
                    filtered.push(keys[i])
                }
            }
            keyListView.model = filtered
        }
        if (keyListView.count > 0 && keyListView.currentIndex >= keyListView.count) {
            keyListView.currentIndex = 0
        }
    }

    function selectInitialKey() {
        var model = keyListView.model
        if (!model || model.length === 0) {
            keyListView.currentIndex = -1
            return
        }
        var target = (root.currentKey || "").trim().toUpperCase()
        for (var i = 0; i < model.length; i++) {
            if (model[i].name === target) {
                keyListView.currentIndex = i
                keyListView.positionViewAtIndex(i, ListView.Center)
                return
            }
        }
        keyListView.currentIndex = 0
    }

    title: "Select Key"
    standardButtons: Dialog.Ok | Dialog.Cancel
    modal: true
    width: 560
    height: 500
    anchors.centerIn: parent

    onOpened: {
        searchField.text = ""
        keyListView.model = root.resolvedKeys()
        root.selectInitialKey()
        searchField.forceActiveFocus()
    }

    onAccepted: {
        if (keyListView.currentIndex >= 0 && keyListView.currentIndex < keyListView.model.length) {
            var item = keyListView.model[keyListView.currentIndex]
            root.keySelected(item.name, item.code)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        // Search Field
        RowLayout {
            Layout.fillWidth: true
            spacing: 6

            TextField {
                id: searchField
                Layout.fillWidth: true
                placeholderText: "Search keys (e.g. Esc, Ctrl, Brightness, KP_Enter, F13)..."
                selectByMouse: true

                onTextChanged: root.applyFilter(text)
            }

            Button {
                visible: searchField.text.length > 0
                text: "✕"
                implicitWidth: 32
                ToolTip.visible: hovered
                ToolTip.text: "Clear search"
                onClicked: {
                    searchField.text = ""
                    searchField.forceActiveFocus()
                }
            }

            Text {
                text: keyListView.count + (keyListView.count === 1 ? " key" : " keys")
                color: "#95a5a6"
                font.pixelSize: 11
            }
        }

        // Selected key preview badge
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 36
            radius: 6
            color: "#2c3e50"
            border.color: "#3daee9"
            border.width: 1

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 12
                spacing: 8

                Text {
                    text: "Selected Key:"
                    color: "#bdc3c7"
                    font.pixelSize: 11
                }

                Text {
                    id: selectedKeyBadge
                    text: {
                        if (keyListView.currentIndex >= 0 && keyListView.currentIndex < keyListView.model.length) {
                            var item = keyListView.model[keyListView.currentIndex]
                            return item.name + " (" + item.friendly + " • Code " + item.code + ")"
                        }
                        return root.currentKey
                    }
                    color: "#3daee9"
                    font.bold: true
                    font.pixelSize: 12
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
            }
        }

        // Key List
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            ListView {
                id: keyListView
                spacing: 4
                boundsBehavior: Flickable.StopAtBounds

                delegate: Rectangle {
                    id: delegateItem
                    width: keyListView.width
                    height: 44
                    radius: 6
                    color: {
                        if (keyListView.currentIndex === index) return "#3daee9"
                        if (hoverArea.containsMouse) return "#34495e"
                        return "#242831"
                    }

                    MouseArea {
                        id: hoverArea
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            keyListView.currentIndex = index
                        }
                        onDoubleClicked: {
                            keyListView.currentIndex = index
                            root.accept()
                        }
                    }

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 12
                        anchors.rightMargin: 12
                        spacing: 10

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1

                            Text {
                                text: modelData.friendly
                                font.bold: true
                                font.pixelSize: 12
                                color: keyListView.currentIndex === index ? "#ffffff" : "#ecf0f1"
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }

                            Text {
                                visible: modelData.description && modelData.description !== modelData.friendly
                                text: modelData.description || ""
                                font.pixelSize: 10
                                color: keyListView.currentIndex === index ? "#e0f2fe" : "#95a5a6"
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }
                        }

                        Rectangle {
                            implicitWidth: categoryText.implicitWidth + 10
                            implicitHeight: 20
                            radius: 4
                            color: keyListView.currentIndex === index ? "#2980b9" : "#1f2937"

                            Text {
                                id: categoryText
                                anchors.centerIn: parent
                                text: modelData.category
                                font.pixelSize: 10
                                color: keyListView.currentIndex === index ? "#ffffff" : "#94a3b8"
                            }
                        }

                        Text {
                            text: modelData.name
                            font.family: "monospace"
                            font.pixelSize: 11
                            color: keyListView.currentIndex === index ? "#ffffff" : "#cbd5e1"
                            Layout.preferredWidth: 165
                            elide: Text.ElideRight
                        }

                        Rectangle {
                            implicitWidth: codeText.implicitWidth + 8
                            implicitHeight: 20
                            radius: 4
                            color: keyListView.currentIndex === index ? "#2980b9" : "#1a1d24"

                            Text {
                                id: codeText
                                anchors.centerIn: parent
                                text: "#" + modelData.code
                                font.pixelSize: 10
                                color: keyListView.currentIndex === index ? "#ffffff" : "#95a5a6"
                            }
                        }
                    }
                }
            }

            Text {
                anchors.centerIn: parent
                visible: keyListView.count === 0
                text: searchField.text.trim() !== ""
                    ? ("No keys match \"" + searchField.text.trim() + "\"")
                    : "No keys available"
                color: "#94a3b8"
                font.pixelSize: 13
            }
        }
    }
}
