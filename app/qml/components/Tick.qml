import QtQuick
import ".."

// A check mark in a ring that draws itself: the ring closes, then the tick
// is written. `play()` draws it again; without motion it is simply there.
Canvas {
    id: root

    property real progress: 1
    property color tone: Theme.up
    property real line: Math.max(1.6, width / 11)

    implicitWidth: 16
    implicitHeight: 16
    onProgressChanged: requestPaint()
    onToneChanged: requestPaint()
    onWidthChanged: requestPaint()

    function play() {
        if (Theme.slow === 0) {
            run.stop()
            progress = 1
            return
        }
        run.restart()
    }

    onPaint: {
        var c = getContext("2d")
        c.reset()
        var w = width, h = height
        var r = Math.min(w, h) / 2 - line / 2
        c.lineWidth = line
        c.lineCap = "round"
        c.lineJoin = "round"
        c.strokeStyle = tone

        var ring = Math.min(1, progress / 0.55)
        if (ring > 0) {
            c.beginPath()
            c.arc(w / 2, h / 2, r, -Math.PI / 2, -Math.PI / 2 + ring * 2 * Math.PI, false)
            c.stroke()
        }
        var tick = Math.max(0, (progress - 0.45) / 0.55)
        if (tick <= 0) return
        var a = [w * 0.30, h * 0.52], b = [w * 0.45, h * 0.66], d = [w * 0.71, h * 0.38]
        var first = Math.sqrt(Math.pow(b[0] - a[0], 2) + Math.pow(b[1] - a[1], 2))
        var second = Math.sqrt(Math.pow(d[0] - b[0], 2) + Math.pow(d[1] - b[1], 2))
        var length = tick * (first + second)
        c.beginPath()
        c.moveTo(a[0], a[1])
        if (length <= first) {
            var k = length / first
            c.lineTo(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        } else {
            var m = (length - first) / second
            c.lineTo(b[0], b[1])
            c.lineTo(b[0] + (d[0] - b[0]) * m, b[1] + (d[1] - b[1]) * m)
        }
        c.stroke()
    }

    NumberAnimation {
        id: run
        target: root
        property: "progress"
        from: 0
        to: 1
        duration: Theme.slow * 1.4
        easing.type: Easing.InOutCubic
    }
}
