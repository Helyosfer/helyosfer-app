import QtQuick
import ".."

// The moment a debt is paid off or a savings goal is reached: confetti
// bursts up from the middle of the window and a short card says what was
// done. It takes no clicks and leaves by itself. Without motion only the
// card is shown, for the same short while.
Item {
    id: root

    anchors.fill: parent
    z: 950
    visible: card.opacity > 0 || burst.running

    property real t: 0
    property var pieces: []
    readonly property real seconds: 3.2

    function play(kind, name) {
        heading.text = kind === "debt" ? qsTr("Debt paid off") : qsTr("Goal reached")
        detail.text = name
        note.text = kind === "debt" ? qsTr("Every installment is paid. Well done.")
                                    : qsTr("The whole amount is saved. Well done.")
        var list = []
        if (Theme.motion) {
            var colours = Theme.festive
            for (var i = 0; i < 110; i++) {
                var angle = (-90 + (Math.random() - 0.5) * 150) * Math.PI / 180
                var speed = 600 + Math.random() * 800
                list.push({
                    vx: Math.cos(angle) * speed,
                    vy: Math.sin(angle) * speed,
                    w: 5 + Math.random() * 6,
                    h: Math.random() < 0.3 ? 5 + Math.random() * 3 : 3 + Math.random() * 3,
                    round: Math.random() < 0.3,
                    spin: (Math.random() - 0.5) * 1400,
                    turn: Math.random() * 360,
                    flip: 4 + Math.random() * 10,
                    sway: 6 + Math.random() * 14,
                    phase: Math.random() * 6.28,
                    colour: colours[i % colours.length]
                })
            }
        }
        pieces = list
        t = 0
        if (list.length > 0) burst.restart()
        showing.restart()
        tick.play()
    }

    Repeater {
        model: root.pieces

        Rectangle {
            required property var modelData
            // Air slows each piece quickly; then it drifts down at the slow
            // speed paper falls at, swaying a little from side to side.
            readonly property real s: root.t * root.seconds
            readonly property real carried: (1 - Math.exp(-2 * s)) / 2
            width: modelData.w
            height: modelData.h
            radius: modelData.round ? width / 2 : 1
            color: modelData.colour
            x: root.width / 2 + modelData.vx * carried - width / 2
               + Math.sin(s * 5 + modelData.phase) * modelData.sway
            y: root.height * 0.42 + modelData.vy * carried + 260 * (s - carried)
            rotation: modelData.turn + modelData.spin * s
            opacity: root.t < 0.65 ? 1 : Math.max(0, (1 - root.t) / 0.35)
            transform: Scale {
                origin.x: width / 2
                xScale: Math.cos(root.t * modelData.flip * Math.PI)
            }
        }
    }

    NumberAnimation {
        id: burst
        target: root
        property: "t"
        from: 0
        to: 1
        duration: root.seconds * 1000
    }

    Rectangle {
        id: card
        objectName: "celebration"
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height * 0.42 - height / 2
        width: Math.max(280, Math.min(380, column.implicitWidth + 56))
        height: column.implicitHeight + 44
        radius: 14
        color: Theme.raised
        border.width: 1
        border.color: Theme.line
        opacity: 0
        scale: 0.8

        Column {
            id: column
            anchors.centerIn: parent
            width: parent.width - 56
            spacing: 8

            Tick {
                id: tick
                anchors.horizontalCenter: parent.horizontalCenter
                width: 44
                height: 44
                tone: Theme.up
            }
            Text {
                id: heading
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                color: Theme.text
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(17)
                font.weight: Font.DemiBold
            }
            Text {
                id: detail
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                color: Theme.accent
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(14)
            }
            Text {
                id: note
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                color: Theme.muted
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(12)
            }
        }
    }

    SequentialAnimation {
        id: showing
        ParallelAnimation {
            NumberAnimation { target: card; property: "opacity"; from: 0; to: 1; duration: Theme.medium }
            NumberAnimation {
                target: card; property: "scale"; from: Theme.motion ? 0.8 : 1; to: 1
                duration: Theme.slow; easing.type: Easing.OutBack; easing.overshoot: 1.6
            }
        }
        PauseAnimation { duration: 2300 }
        ParallelAnimation {
            NumberAnimation { target: card; property: "opacity"; to: 0; duration: Theme.slow }
            NumberAnimation { target: card; property: "scale"; to: Theme.motion ? 0.96 : 1; duration: Theme.slow }
        }
    }
}
