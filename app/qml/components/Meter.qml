import QtQuick
import ".."

// A progress bar that fills to `value` (0 to 1). With `place` it remembers
// what it last showed, so a bar rebuilt after a payment moves on from where
// it stood; a bar seen for the first time fills from empty. While it moves a
// soft light runs along the filled part.
Rectangle {
    id: root

    property real value: 0
    property string place: ""
    property color fill: Theme.accent
    property real shown: 0

    implicitHeight: 6
    radius: height / 2
    color: Theme.lineSoft

    Rectangle {
        id: bar
        width: root.width * Math.max(0, Math.min(1, root.shown))
        height: parent.height
        radius: parent.radius
        color: root.fill
        clip: true
        Behavior on color { ColorAnimation { duration: Theme.slow } }

        Rectangle {
            visible: run.running
            width: 48
            height: parent.height
            x: (bar.width + width) * run.sweep - width
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Qt.rgba(1, 1, 1, 0.45) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
    }

    property bool ready: false
    Component.onCompleted: {
        var remembered = place.length > 0 ? Theme.figures["meter:" + place] : undefined
        ready = true
        go(remembered === undefined ? 0 : remembered)
    }
    onValueChanged: if (ready) go(shown)
    onShownChanged: if (ready && place.length > 0) Theme.figures["meter:" + place] = shown

    function go(from) {
        if (Theme.slow === 0 || Math.abs(from - value) < 0.0005) {
            run.stop()
            shown = value
            return
        }
        run.from = from
        run.to = value
        run.restart()
    }

    NumberAnimation {
        id: run
        property real sweep: 0
        target: root
        property: "shown"
        duration: Theme.slow * 2
        easing.type: Easing.OutCubic
        onStarted: sweeping.restart()
    }
    NumberAnimation {
        id: sweeping
        target: run
        property: "sweep"
        from: 0
        to: 1
        duration: Theme.slow * 2
        easing.type: Easing.InOutQuad
    }
}
