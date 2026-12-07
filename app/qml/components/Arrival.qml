import QtQuick
import ".."

// Brings an item that is new to its list in: it moves into place and glows
// in the accent colour for a moment. Put it inside the item; `host` is the
// item that moves (by default the parent). Each `key` arrives once, so
// opening the screen again later does not replay it.
Rectangle {
    id: root

    property bool fresh: false
    property string key: ""
    property Item host: parent
    // In from the side; turn off for items a Flow or a grid places, which
    // grow into place instead.
    property bool slide: true
    property bool fade: true
    // How far the glow reaches past the edges of its parent.
    property real spread: 6
    // Behind a row it is a soft fill; on a card, which paints its own
    // background, it is a frame drawn over the card's edge instead.
    property bool frame: false

    anchors.fill: parent
    anchors.margins: -spread
    radius: Theme.radius
    color: frame ? "transparent" : Theme.accentSoft
    border.width: frame ? 2 : 1
    border.color: Theme.accent
    opacity: 0
    z: frame ? 2 : -1

    Component.onCompleted: {
        if (!fresh || key.length === 0 || host === null || Theme.slow === 0 || !Theme.once(key))
            return
        if (fade) host.opacity = 0
        if (slide) host.x = 28
        else host.scale = 0.94
        play.start()
    }

    SequentialAnimation {
        id: play
        ParallelAnimation {
            NumberAnimation { target: root.host; property: "opacity"; to: 1; duration: Theme.medium * 1.5 }
            NumberAnimation {
                target: root.host
                property: root.slide ? "x" : "scale"
                to: root.slide ? 0 : 1
                duration: Theme.slow * 1.2
                easing.type: Easing.OutBack
                easing.overshoot: 1.4
            }
            NumberAnimation { target: root; property: "opacity"; to: 1; duration: Theme.medium }
        }
        PauseAnimation { duration: 600 }
        NumberAnimation { target: root; property: "opacity"; to: 0; duration: 900; easing.type: Easing.InOutQuad }
    }
}
