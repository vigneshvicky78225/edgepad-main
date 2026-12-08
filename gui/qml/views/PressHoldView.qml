import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

ScrollView {
    id: root

    contentWidth: availableWidth
    clip: true

    property string selectedZone: "top-left"
    property string editingZone: "top-left"
    property var pendingShortcutKeys: []
    property string pendingShortcutDisplay: ""
    property var savedShortcutKeysBeforeRecord: []
    property string savedShortcutDisplayBeforeRecord: ""

    readonly property var allZones: [
        { id: "left", name: "Left Edge", icon: "⬅️", isCorner: false },
        { id: "right", name: "Right Edge", icon: "➡️", isCorner: false },
        { id: "top", name: "Top Edge", icon: "⬆️", isCorner: false },
        { id: "bottom", name: "Bottom Edge", icon: "⬇️", isCorner: false },
        { id: "top-left", name: "Top-Left Corner", icon: "↖️", isCorner: true },
        { id: "top-right", name: "Top-Right Corner", icon: "↗️", isCorner: true },
        { id: "bottom-left", name: "Bottom-Left Corner", icon: "↙️", isCorner: true },
        { id: "bottom-right", name: "Bottom-Right Corner", icon: "↘️", isCorner: true }
    ]

    function zoneRule(zoneId) {
        if (!edgepadController || !edgepadController.pressHoldZoneRules)
            return { configured: false, enabled: false, actionSummary: "Unassigned", actionType: "none", keys: [], action: { type: "none" } };
        return edgepadController.pressHoldZoneRules[zoneId] || { configured: false, enabled: false, actionSummary: "Unassigned", actionType: "none", keys: [], action: { type: "none" } };
    }

    function openActionEditor(zoneId) {
        editingZone = zoneId;
        var r = zoneRule(zoneId);
        ruleNameField.text = r.configured ? (r.name || "") : (zoneId.replace("-", " ").toUpperCase() + " Press & Hold");
        var act = r.action || { type: "key" };
        var t = (r.actionType || act.type || "key").toLowerCase();
        if (t === "none") t = "shortcut";
        var typeMap = { "shortcut": 0, "key": 1, "media": 2, "workspace": 3, "command": 4, "log": 5 };
        actionTypeCombo.currentIndex = typeMap[t] !== undefined ? typeMap[t] : 0;

        var existingKeys = (r.keys && r.keys.length > 0) ? r.keys : [];
        pendingShortcutKeys = existingKeys;
        pendingShortcutDisplay = (edgepadController && existingKeys.length > 0)
            ? edgepadController.formatShortcut(existingKeys)
            : "";
        if (edgepadController) {
            edgepadController.resetLiveShortcutRecorder();
        }
        singleKeyField.text = act.key || "KEY_MUTE";
        var mediaIdx = ["play_pause", "next", "previous", "stop", "mute"].indexOf(act.media_action || "play_pause");
        mediaActionCombo.currentIndex = mediaIdx >= 0 ? mediaIdx : 0;
        workspaceCombo.currentIndex = (act.workspace_action === "previous") ? 1 : 0;
        commandField.text = (act.argv && act.argv.length > 0) ? act.argv.join(" ") : "";

        actionEditorDialog.open();
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 16

        // Page Header
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    text: "Press & Hold Actions"
                    font.bold: true
                    font.pixelSize: 22
                    color: "#ffffff"
                }
                Text {
                    text: "Hold a finger stationary in an edge or corner zone to trigger its assigned action once"
                    font.pixelSize: 12
                    color: "#94a3b8"
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            Button {
                text: "Restore Defaults"
                onClicked: resetDefaultsDialog.open()
            }
        }

        // General Press & Hold Settings Card
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: generalLayout.implicitHeight + 28
            radius: 12
            color: "#1a1d24"
            border.color: "#282d37"
            border.width: 1

            ColumnLayout {
                id: generalLayout
                anchors.fill: parent
                anchors.margins: 16
                spacing: 14

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text {
                            text: "Enable Press & Hold"
                            font.bold: true
                            font.pixelSize: 14
                            color: "#f1f5f9"
                        }
                        Text {
                            text: "Recognizes stationary holds across all configured edge and corner zones"
                            font.pixelSize: 11
                            color: "#94a3b8"
                        }
                    }

                    Switch {
                        id: pressHoldEnabledSwitch
                        checked: edgepadController ? edgepadController.pressHoldEnabled : true
                        onToggled: if (edgepadController) edgepadController.setPressHoldEnabled(checked)
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#282d37" }

                GridLayout {
                    Layout.fillWidth: true
                    columns: root.width > 760 ? 2 : 1
                    columnSpacing: 24
                    rowSpacing: 14
                    enabled: pressHoldEnabledSwitch.checked
                    opacity: pressHoldEnabledSwitch.checked ? 1.0 : 0.45

                    // Hold Duration Slider (300 - 1500 ms)
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        RowLayout {
                            Layout.fillWidth: true
                            Text {
                                text: "Hold Duration"
                                color: "#f1f5f9"
                                font.pixelSize: 13
                                font.bold: true
                                Layout.fillWidth: true
                            }
                            Rectangle {
                                color: "#0f172a"
                                radius: 6
                                border.color: "#334155"
                                implicitWidth: holdDurationValueText.implicitWidth + 14
                                implicitHeight: 24
                                Text {
                                    id: holdDurationValueText
                                    anchors.centerIn: parent
                                    text: Math.round(holdDurationSlider.value) + " ms"
                                    color: "#38bdf8"
                                    font.bold: true
                                    font.pixelSize: 12
                                }
                            }
                        }

                        Slider {
                            id: holdDurationSlider
                            Layout.fillWidth: true
                            from: 300
                            to: 1500
                            stepSize: 25
                            value: edgepadController ? edgepadController.pressHoldDurationMs : 600
                            onMoved: if (edgepadController) edgepadController.setPressHoldDurationMs(Math.round(value))
                        }

                        Text {
                            text: "Range: 300 ms – 1500 ms (Default: 600 ms)"
                            color: "#64748b"
                            font.pixelSize: 11
                        }
                    }

                    // Movement Threshold Slider
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        RowLayout {
                            Layout.fillWidth: true
                            Text {
                                text: "Movement Threshold"
                                color: "#f1f5f9"
                                font.pixelSize: 13
                                font.bold: true
                                Layout.fillWidth: true
                            }
                            Rectangle {
                                color: "#0f172a"
                                radius: 6
                                border.color: "#334155"
                                implicitWidth: movementThresholdText.implicitWidth + 14
                                implicitHeight: 24
                                Text {
                                    id: movementThresholdText
                                    anchors.centerIn: parent
                                    text: movementThresholdSlider.value.toFixed(1) + "%"
                                    color: "#38bdf8"
                                    font.bold: true
                                    font.pixelSize: 12
                                }
                            }
                        }

                        Slider {
                            id: movementThresholdSlider
                            Layout.fillWidth: true
                            from: 1.0
                            to: 15.0
                            stepSize: 0.5
                            value: edgepadController ? Math.round(edgepadController.pressHoldMaxMovement * 1000) / 10.0 : 4.0
                            onMoved: if (edgepadController) edgepadController.setPressHoldMaxMovement(value / 100.0)
                        }

                        Text {
                            text: "Cancels hold if finger moves beyond this % of touchpad size (Default: 4%)"
                            color: "#64748b"
                            font.pixelSize: 11
                        }
                    }
                }
            }
        }

        // Responsive Split: Interactive Touchpad Zone Map + All 8 Zone Cards
        GridLayout {
            Layout.fillWidth: true
            columns: root.width > 920 ? 2 : 1
            rowSpacing: 16
            columnSpacing: 16
            Layout.alignment: Qt.AlignTop

            // Left Column: Interactive Touchpad Zone Diagram
            Rectangle {
                Layout.fillWidth: root.width <= 920
                Layout.preferredWidth: root.width > 920 ? 360 : -1
                Layout.alignment: Qt.AlignTop
                implicitHeight: diagramLayout.implicitHeight + 32
                radius: 12
                color: "#1a1d24"
                border.color: "#282d37"
                border.width: 1

                ColumnLayout {
                    id: diagramLayout
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 12

                    Text {
                        text: "Interactive Zone Map"
                        font.bold: true
                        font.pixelSize: 14
                        color: "#f1f5f9"
                    }

                    Rectangle {
                        id: touchpadSurface
                        Layout.fillWidth: true
                        implicitHeight: 250
                        radius: 14
                        color: "#15181f"
                        border.color: "#2c3e50"
                        border.width: 2
                        clip: true

                        property real cornerRatio: edgepadController ? edgepadController.cornerHitbox : 0.15

                        // Center label
                        ColumnLayout {
                            anchors.centerIn: parent
                            spacing: 4
                            Text {
                                text: "TOUCHPAD SURFACE"
                                font.bold: true
                                font.pixelSize: 11
                                color: "#4a5568"
                                Layout.alignment: Qt.AlignHCenter
                            }
                            Text {
                                text: "Click any edge or corner to select"
                                font.pixelSize: 10
                                color: "#64748b"
                                Layout.alignment: Qt.AlignHCenter
                            }
                        }

                        // Edge Zones
                        Repeater {
                            model: [
                                { id: "left", label: "L", rx: 0, ry: 0.16, rw: 0.12, rh: 0.68 },
                                { id: "right", label: "R", rx: 0.88, ry: 0.16, rw: 0.12, rh: 0.68 },
                                { id: "top", label: "T", rx: 0.16, ry: 0, rw: 0.68, rh: 0.14 },
                                { id: "bottom", label: "B", rx: 0.16, ry: 0.86, rw: 0.68, rh: 0.14 },
                                { id: "top-left", label: "↖", rx: 0, ry: 0, rw: 0.15, rh: 0.18 },
                                { id: "top-right", label: "↗", rx: 0.85, ry: 0, rw: 0.15, rh: 0.18 },
                                { id: "bottom-left", label: "↙", rx: 0, ry: 0.82, rw: 0.15, rh: 0.18 },
                                { id: "bottom-right", label: "↘", rx: 0.85, ry: 0.82, rw: 0.15, rh: 0.18 }
                            ]

                            Rectangle {
                                x: touchpadSurface.width * modelData.rx
                                y: touchpadSurface.height * modelData.ry
                                width: touchpadSurface.width * modelData.rw
                                height: touchpadSurface.height * modelData.rh
                                radius: 6
                                color: root.selectedZone === modelData.id ? "#1e4976" : (root.zoneRule(modelData.id).enabled ? "#1a2e40" : "#181c24")
                                border.color: root.selectedZone === modelData.id ? "#3daee9" : (root.zoneRule(modelData.id).configured ? "#2980b9" : "#334155")
                                border.width: root.selectedZone === modelData.id ? 2 : 1

                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: "#f1f5f9"
                                    font.bold: true
                                    font.pixelSize: 12
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.selectedZone = modelData.id
                                    onDoubleClicked: root.openActionEditor(modelData.id)
                                }
                            }
                        }
                    }

                    // Selected Zone Quick Summary
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: quickSummaryLayout.implicitHeight + 20
                        radius: 8
                        color: "#11141a"
                        border.color: "#282d37"

                        ColumnLayout {
                            id: quickSummaryLayout
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 6

                            Text {
                                text: {
                                    var found = root.allZones.find(function(z) { return z.id === root.selectedZone; });
                                    return found ? found.icon + " " + found.name : root.selectedZone;
                                }
                                font.bold: true
                                font.pixelSize: 13
                                color: "#38bdf8"
                            }

                            Text {
                                text: "Action: " + root.zoneRule(root.selectedZone).actionSummary
                                font.pixelSize: 12
                                color: "#cbd5e1"
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 8
                                Button {
                                    text: root.zoneRule(root.selectedZone).configured ? "Edit Action" : "Assign Action"
                                    onClicked: root.openActionEditor(root.selectedZone)
                                }
                                Button {
                                    text: "Clear"
                                    visible: root.zoneRule(root.selectedZone).configured
                                    onClicked: if (edgepadController) edgepadController.clearPressHoldZoneRule(root.selectedZone)
                                }
                            }
                        }
                    }
                }
            }

            // Right Column: All 8 Edge & Corner Zone Cards
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 10

                Repeater {
                    model: root.allZones

                    Rectangle {
                        id: zoneCard
                        property var zRule: root.zoneRule(modelData.id)
                        Layout.fillWidth: true
                        implicitHeight: cardRow.implicitHeight + 20
                        radius: 10
                        color: root.selectedZone === modelData.id ? "#1e2633" : "#1a1d24"
                        border.color: root.selectedZone === modelData.id ? "#3daee9" : "#282d37"
                        border.width: root.selectedZone === modelData.id ? 2 : 1

                        MouseArea {
                            anchors.fill: parent
                            onClicked: root.selectedZone = modelData.id
                        }

                        RowLayout {
                            id: cardRow
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 12

                            Text {
                                text: modelData.icon
                                font.pixelSize: 18
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2

                                RowLayout {
                                    spacing: 8
                                    Text {
                                        text: modelData.name
                                        font.bold: true
                                        font.pixelSize: 13
                                        color: "#f1f5f9"
                                    }
                                    Rectangle {
                                        color: modelData.isCorner ? "#1e3a5f" : "#1e293b"
                                        radius: 4
                                        implicitWidth: badgeText.implicitWidth + 10
                                        implicitHeight: 18
                                        Text {
                                            id: badgeText
                                            anchors.centerIn: parent
                                            text: modelData.isCorner ? "CORNER" : "EDGE"
                                            font.pixelSize: 9
                                            font.bold: true
                                            color: modelData.isCorner ? "#38bdf8" : "#94a3b8"
                                        }
                                    }
                                }

                                Text {
                                    text: zoneCard.zRule.configured ? zoneCard.zRule.actionSummary : "Unassigned — click Configure to set an action"
                                    font.pixelSize: 12
                                    color: zoneCard.zRule.configured ? "#cbd5e1" : "#64748b"
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                            }

                            Switch {
                                visible: zoneCard.zRule.configured
                                checked: zoneCard.zRule.enabled
                                onToggled: if (edgepadController) edgepadController.togglePressHoldZoneRule(modelData.id, checked)
                            }

                            Button {
                                text: zoneCard.zRule.configured ? "Configure" : "Assign"
                                onClicked: {
                                    root.selectedZone = modelData.id;
                                    root.openActionEditor(modelData.id);
                                }
                            }

                            Button {
                                text: "Clear"
                                visible: zoneCard.zRule.configured
                                onClicked: if (edgepadController) edgepadController.clearPressHoldZoneRule(modelData.id)
                            }
                        }
                    }
                }
            }
        }
    }

    // Action Editor Dialog supporting all Edgepad action types
    Dialog {
        id: actionEditorDialog
        title: "Configure Press & Hold Action (" + root.editingZone + ")"
        modal: true
        anchors.centerIn: parent
        width: Math.min(480, root.width - 40)
        standardButtons: Dialog.Ok | Dialog.Cancel

        onRejected: {
            if (edgepadController) edgepadController.cancelLiveShortcutRecording();
        }
        onClosed: {
            if (edgepadController && edgepadController.isRecording) {
                edgepadController.cancelLiveShortcutRecording();
            }
        }

        onAccepted: {
            if (!edgepadController) return;
            if (edgepadController.isRecording) {
                edgepadController.stopLiveShortcutRecording();
            }
            var idx = actionTypeCombo.currentIndex;
            var action = {};
            var rule = {
                name: ruleNameField.text.trim() || (root.editingZone + " Press & Hold"),
                enabled: true,
                edge: root.editingZone,
                direction: "press-hold"
            };

            if (idx === 0) {
                var keys = root.pendingShortcutKeys || [];
                if (keys.length === 0) return;
                action = { type: "shortcut", keys: keys };
                rule.keys = keys;
            } else if (idx === 1) {
                action = { type: "key", key: singleKeyField.text.trim() || "KEY_MUTE", repeat: 1 };
            } else if (idx === 2) {
                var mediaKeys = ["play_pause", "next", "previous", "stop", "mute"];
                action = edgepadController.getMediaAction(mediaKeys[mediaActionCombo.currentIndex] || "play_pause");
            } else if (idx === 3) {
                action = edgepadController.getWorkspaceAction(workspaceCombo.currentIndex === 1 ? "previous" : "next");
            } else if (idx === 4) {
                var argv = commandField.text.trim().split(/\s+/).filter(function(a) { return a.length > 0; });
                action = { type: "command", argv: argv };
            } else {
                action = { type: "log" };
            }
            rule.action = action;
            edgepadController.setPressHoldZoneRule(root.editingZone, rule);
        }

        ColumnLayout {
            width: parent.width
            spacing: 12

            Text { text: "Rule Name:"; color: "#cbd5e1"; font.pixelSize: 12 }
            TextField {
                id: ruleNameField
                Layout.fillWidth: true
                placeholderText: "e.g. Mute Microphone"
            }

            Text { text: "Action Type:"; color: "#cbd5e1"; font.pixelSize: 12 }
            ComboBox {
                id: actionTypeCombo
                Layout.fillWidth: true
                model: [
                    "Keyboard Shortcut (e.g. Ctrl+Alt+T)",
                    "Single Key Press (e.g. KEY_MUTE)",
                    "Media Control",
                    "Workspace / Window Navigation",
                    "System Command",
                    "Log Event Only"
                ]
            }

            // 0: Live Keyboard Shortcut Recorder
            ColumnLayout {
                id: shortcutRecorderBox
                visible: actionTypeCombo.currentIndex === 0
                Layout.fillWidth: true
                spacing: 8

                readonly property bool isRec: Boolean(edgepadController && edgepadController.isRecording)
                readonly property string recState: edgepadController ? edgepadController.recorderState : "IDLE"
                readonly property string dupZone: (edgepadController && !isRec && root.pendingShortcutKeys.length > 0)
                    ? edgepadController.checkDuplicateShortcut(root.editingZone, root.pendingShortcutKeys)
                    : ""

                Connections {
                    target: edgepadController
                    function onShortcutRecordingStateChanged() {
                        if (!edgepadController) return;
                        var sc = edgepadController.recordedShortcut || {};
                        if (edgepadController.recorderState === "COMPLETED" && sc.valid) {
                            root.pendingShortcutKeys = sc.keys || [];
                            root.pendingShortcutDisplay = sc.display || "";
                        } else if (edgepadController.recorderState === "SHORTCUT_DETECTED" && sc.valid) {
                            root.pendingShortcutKeys = sc.keys || [];
                            root.pendingShortcutDisplay = sc.display || "";
                        } else if (edgepadController.recorderState === "CANCELLED") {
                            root.pendingShortcutKeys = root.savedShortcutKeysBeforeRecord;
                            root.pendingShortcutDisplay = root.savedShortcutDisplayBeforeRecord;
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: "Keyboard Shortcut"
                        color: "#cbd5e1"
                        font.bold: true
                        font.pixelSize: 12
                        Layout.fillWidth: true
                    }
                    Rectangle {
                        visible: shortcutRecorderBox.isRec
                        radius: 4
                        color: "#7f1d1d"
                        border.color: "#ef4444"
                        implicitWidth: recBadgeText.implicitWidth + 12
                        implicitHeight: 20
                        Text {
                            id: recBadgeText
                            anchors.centerIn: parent
                            text: "● RECORDING..."
                            color: "#fecaca"
                            font.bold: true
                            font.pixelSize: 10
                        }
                    }
                }

                Rectangle {
                    id: shortcutDisplayBox
                    Layout.fillWidth: true
                    implicitHeight: 46
                    radius: 8
                    color: shortcutRecorderBox.isRec ? "#172554" : "#0f172a"
                    border.color: shortcutRecorderBox.isRec ? "#38bdf8" : "#334155"
                    border.width: shortcutRecorderBox.isRec ? 2 : 1
                    focus: shortcutRecorderBox.isRec

                    Keys.onPressed: function(event) {
                        if (edgepadController && shortcutRecorderBox.isRec) {
                            edgepadController.processFallbackKey(event.key, event.modifiers, event.isAutoRepeat);
                            event.accepted = true;
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        text: {
                            if (shortcutRecorderBox.isRec) {
                                var liveDisp = edgepadController ? edgepadController.recordedShortcutDisplay : "";
                                return (liveDisp && liveDisp !== "None") ? liveDisp : "Press your desired shortcut (Enter to confirm, Esc to cancel)";
                            }
                            return root.pendingShortcutDisplay ? root.pendingShortcutDisplay : "No shortcut assigned";
                        }
                        color: shortcutRecorderBox.isRec ? "#38bdf8" : (root.pendingShortcutDisplay ? "#f1f5f9" : "#64748b")
                        font.bold: Boolean(root.pendingShortcutDisplay || shortcutRecorderBox.isRec)
                        font.pixelSize: 13
                    }
                }

                // Controls: Record / Stop Recording / Record Again / Cancel / Clear
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Button {
                        text: shortcutRecorderBox.isRec
                            ? "Stop Recording"
                            : (root.pendingShortcutKeys.length > 0 ? "Record Again" : "Record")
                        highlighted: true
                        onClicked: {
                            if (!edgepadController) return;
                            if (shortcutRecorderBox.isRec) {
                                var res = edgepadController.stopLiveShortcutRecording();
                                if (res && res.valid) {
                                    root.pendingShortcutKeys = res.keys || [];
                                    root.pendingShortcutDisplay = res.display || "";
                                }
                            } else {
                                root.savedShortcutKeysBeforeRecord = root.pendingShortcutKeys;
                                root.savedShortcutDisplayBeforeRecord = root.pendingShortcutDisplay;
                                edgepadController.startLiveShortcutRecording(root.editingZone);
                                shortcutDisplayBox.forceActiveFocus();
                            }
                        }
                    }

                    Button {
                        text: "Cancel"
                        visible: shortcutRecorderBox.isRec
                        onClicked: {
                            if (edgepadController) edgepadController.cancelLiveShortcutRecording();
                        }
                    }

                    Button {
                        text: "Clear"
                        visible: !shortcutRecorderBox.isRec && root.pendingShortcutKeys.length > 0
                        onClicked: {
                            root.pendingShortcutKeys = [];
                            root.pendingShortcutDisplay = "";
                            if (edgepadController) edgepadController.resetLiveShortcutRecorder();
                        }
                    }
                }

                // Status: Suppression active / Fallback warning / Error / Duplicate warning
                Text {
                    visible: shortcutRecorderBox.isRec && Boolean(edgepadController && edgepadController.recorderSuppressionActive)
                    text: "System shortcuts suppressed via evdev grab (" + (edgepadController ? edgepadController.recorderSessionType : "") + "). Press Enter to confirm or Esc to cancel."
                    color: "#4ade80"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                Text {
                    visible: Boolean(edgepadController && edgepadController.recorderWarning !== "")
                    text: edgepadController ? edgepadController.recorderWarning : ""
                    color: "#fbbf24"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                Text {
                    visible: Boolean(edgepadController && edgepadController.recorderError !== "")
                    text: edgepadController ? edgepadController.recorderError : ""
                    color: "#f87171"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                Text {
                    visible: shortcutRecorderBox.dupZone !== ""
                    text: "Warning: This shortcut is already assigned to '" + shortcutRecorderBox.dupZone + "'."
                    color: "#fbbf24"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            // 1: Single Key
            ColumnLayout {
                visible: actionTypeCombo.currentIndex === 1
                Layout.fillWidth: true
                spacing: 6
                Text { text: "Linux Key Code Name:"; color: "#94a3b8"; font.pixelSize: 11 }
                RowLayout {
                    Layout.fillWidth: true
                    TextField {
                        id: singleKeyField
                        Layout.fillWidth: true
                        placeholderText: "KEY_MUTE"
                    }
                    Button {
                        text: "Browse / Search..."
                        ToolTip.visible: hovered
                        ToolTip.text: "Browse or search all supported Linux keys"
                        onClicked: keySelectorDialog.open()
                    }
                }
            }

            // 2: Media Control
            ColumnLayout {
                visible: actionTypeCombo.currentIndex === 2
                Layout.fillWidth: true
                spacing: 6
                Text { text: "Media Action:"; color: "#94a3b8"; font.pixelSize: 11 }
                ComboBox {
                    id: mediaActionCombo
                    Layout.fillWidth: true
                    model: ["Play / Pause", "Next Track", "Previous Track", "Stop Playback", "Mute / Unmute"]
                }
            }

            // 3: Workspace
            ColumnLayout {
                visible: actionTypeCombo.currentIndex === 3
                Layout.fillWidth: true
                spacing: 6
                Text { text: "Workspace Direction:"; color: "#94a3b8"; font.pixelSize: 11 }
                ComboBox {
                    id: workspaceCombo
                    Layout.fillWidth: true
                    model: ["Next Workspace", "Previous Workspace"]
                }
            }

            // 4: System Command
            ColumnLayout {
                visible: actionTypeCombo.currentIndex === 4
                Layout.fillWidth: true
                spacing: 6
                Text { text: "Command & Arguments:"; color: "#94a3b8"; font.pixelSize: 11 }
                TextField {
                    id: commandField
                    Layout.fillWidth: true
                    placeholderText: "notify-send Edgepad Hello"
                }
            }
        }
    }

    KeySelectorDialog {
        id: keySelectorDialog
        knownKeysList: edgepadController ? edgepadController.knownKeys : []
        currentKey: singleKeyField.text
        onKeySelected: function(keyName) {
            singleKeyField.text = keyName;
        }
    }

    Dialog {
        id: resetDefaultsDialog
        title: "Restore Default Press & Hold Settings"
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Yes | Dialog.No
        onAccepted: if (edgepadController) edgepadController.resetPressHoldToDefaults()

        Text {
            text: "Restore default Press & Hold duration (600 ms), movement threshold (4%), and default zone actions?"
            color: "#ecf0f1"
            wrapMode: Text.WordWrap
        }
    }
}
