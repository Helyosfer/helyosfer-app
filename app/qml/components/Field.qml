import QtQuick
import QtQuick.Controls
import ".."

Column {
    id: root
    property alias text: input.text
    property alias placeholder: input.placeholderText
    // TextInput.Password makes it a password field with a show/hide button
    // and a Caps Lock warning.
    property int echoMode: TextInput.Normal
    readonly property bool isPassword: echoMode === TextInput.Password
    property bool revealed: false
    property bool capsLock: false
    property alias input: input
    property string label: ""
    // An amount of money: thousands are grouped while typing, 1000 -> 1.000.
    property bool money: false
    property bool signed: false
    // Long enough for any name or note; a 5.000-character description was
    // accepted before and then broke every list it appeared in.
    property int maxLength: money ? 24 : 120
    signal accepted()

    spacing: 6

    Text {
        text: root.label
        visible: root.label.length > 0
        color: Theme.muted
        font.family: Theme.uiFont
        font.pixelSize: Theme.size(12)
    }

    TextField {
        id: input
        width: root.width
        implicitHeight: Theme.controlHeight + 4
        leftPadding: 12
        color: Theme.text
        placeholderTextColor: Theme.faint
        selectionColor: Theme.accent
        selectedTextColor: Theme.onAccent
        font.family: Theme.uiFont
        font.pixelSize: Theme.size(14)
        maximumLength: root.maxLength
        // A screen reader names the field by its label, not by its
        // placeholder ("0,00", "DD.MM.YYYY").
        Accessible.name: root.label.length > 0 ? root.label : placeholderText
        Accessible.description: root.label.length > 0 ? placeholderText : ""
        onAccepted: root.accepted()
        // Erasing a grouping dot would only bring it back; step over it so
        // the key takes the digit beyond it.
        echoMode: root.isPassword && !root.revealed ? TextInput.Password : TextInput.Normal
        rightPadding: root.isPassword ? 44 : 12
        Keys.onPressed: function (event) {
            event.accepted = false
            if (root.isPassword && event.text.length === 1
                    && event.text.toLowerCase() !== event.text.toUpperCase()) {
                // A letter whose case disagrees with Shift: Caps Lock is on.
                var shifted = (event.modifiers & Qt.ShiftModifier) !== 0
                root.capsLock = (event.text === event.text.toUpperCase()) !== shifted
            }
            if (!root.money) return
            // Either mark typed in an amount means "the decimals start here".
            // The grouping dots are the mask's own; a typed "." used to be
            // dropped, so 12.50 became 1.250.
            if (event.text === "." || event.text === ",") {
                event.accepted = true
                if (text.indexOf(app.decimalMark) >= 0) return
                if (selectedText.length > 0) remove(selectionStart, selectionEnd)
                insert(cursorPosition, app.decimalMark)
                input.remask()
                return
            }
            if (selectedText.length > 0) return
            if (event.key === Qt.Key_Backspace && text[cursorPosition - 1] === app.groupMark)
                cursorPosition -= 1
            else if (event.key === Qt.Key_Delete && text[cursorPosition] === app.groupMark)
                cursorPosition += 1
        }
        function remask() {
            var masked = app.maskAmount(text, root.signed)
            if (masked === text) return
            // Keep the cursor after the same digits it was after.
            var mark = app.decimalMark
            var before = 0
            for (var i = 0; i < cursorPosition; i++)
                if (/[0-9−-]/.test(text[i]) || text[i] === mark) before++
            text = masked
            var position = 0
            for (var seen = 0; position < masked.length && seen < before; position++)
                if (/[0-9−-]/.test(masked[position]) || masked[position] === mark) seen++
            cursorPosition = position
        }
        onTextEdited: {
            if (root.money) remask()
        }

        AbstractButton {
            id: reveal
            visible: root.isPassword
            anchors.right: parent.right
            anchors.rightMargin: 6
            anchors.verticalCenter: parent.verticalCenter
            width: 32; height: 28
            focusPolicy: Qt.NoFocus
            Accessible.name: root.revealed ? qsTr("Hide password") : qsTr("Show password")
            onClicked: root.revealed = !root.revealed
            contentItem: Text {
                text: root.revealed ? qsTr("Hide") : qsTr("Show")
                color: reveal.hovered ? Theme.text : Theme.muted
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(11)
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }

        background: Rectangle {
            radius: Theme.controlRadius
            color: Theme.panel
            border.width: input.activeFocus ? 2 : 1
            border.color: input.activeFocus ? Theme.accent : Theme.fieldLine
            Behavior on border.color { ColorAnimation { duration: Theme.fast } }
        }
    }

    Text {
        visible: root.isPassword && root.capsLock && input.activeFocus
        text: qsTr("Caps Lock is on")
        color: Theme.warn
        font.family: Theme.uiFont
        font.pixelSize: Theme.size(12)
    }
}
