import QtQuick
import QtQuick.Controls
import ".."

// A short confirmation that rises from the bottom edge, stays a moment and
// leaves by itself. It never takes focus and needs no answer.
Rectangle {
    id: root

    // With `action`, the notice carries a button (such as Undo) and stays
    // long enough to be used; `acted` fires when it is pressed, `gone` when
    // the notice leaves either way.
    property string action: ""
    signal acted()
    signal gone()

    function show(message, actionText) {
        label.text = message
        action = actionText === undefined ? "" : actionText
        stay.interval = action.length ? 6000 : 1900
        leaving.stop()
        arriving.restart()
        stay.restart()
    }

    anchors.horizontalCenter: parent.horizontalCenter
    anchors.bottom: parent.bottom
    anchors.bottomMargin: 28
    z: 900
    width: row.implicitWidth + 32
    height: 38
    // Clicks reach the action button; the rest of the notice ignores them.
    radius: 19
    color: Theme.raised
    border.width: 1
    border.color: Theme.line
    opacity: 0
    visible: opacity > 0
    transform: Translate { id: lift }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 9

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: ""
            color: Theme.up
            font.family: Theme.iconFont
            font.pixelSize: Theme.size(13)
        }
        Text {
            id: label
            anchors.verticalCenter: parent.verticalCenter
            color: Theme.text
            font.family: Theme.uiFont
            font.pixelSize: Theme.size(13)
        }
        AbstractButton {
            id: actionButton
            objectName: "toastAction"
            visible: root.action.length > 0
            anchors.verticalCenter: parent.verticalCenter
            height: 26
            width: actionLabel.implicitWidth + 16
            onClicked: { root.acted(); stay.stop(); leaving.restart() }
            contentItem: Text {
                id: actionLabel
                text: root.action
                color: Theme.accent
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(13)
                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }
    }

    ParallelAnimation {
        id: arriving
        NumberAnimation { target: root; property: "opacity"; to: 1; duration: Theme.medium }
        NumberAnimation { target: lift; property: "y"; from: 14; to: 0; duration: Theme.medium; easing.type: Easing.OutCubic }
    }
    Timer { id: stay; interval: 1900; onTriggered: leaving.restart() }
    ParallelAnimation {
        id: leaving
        NumberAnimation { target: root; property: "opacity"; to: 0; duration: Theme.medium }
        NumberAnimation { target: lift; property: "y"; to: 8; duration: Theme.medium }
        onFinished: root.gone()
    }
}
