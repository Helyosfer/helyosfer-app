pragma Singleton
import QtQuick

// One place for every color, size and font. Views read tokens, never literals.
QtObject {
    property bool dark: true

    readonly property color page: dark ? "#0d1117" : "#f3f5f8"
    readonly property color panel: dark ? "#131a24" : "#ffffff"
    readonly property color raised: dark ? "#19222f" : "#f7f8fa"
    readonly property color line: dark ? "#263142" : "#d9dee6"
    readonly property color lineSoft: dark ? "#1c2634" : "#e8ebf0"
    // The edge of something to type into: at least 3:1 against the panel,
    // which `line` (a divider) is not.
    readonly property color fieldLine: dark ? "#5e6c84" : "#8a96a8"

    readonly property color text: dark ? "#e9edf3" : "#121a26"
    readonly property color muted: dark ? "#93a0b4" : "#56637a"
    // At least 4.5:1 on every surface it is drawn on (WCAG AA for text).
    readonly property color faint: dark ? "#808ca3" : "#616d85"

    readonly property color accent: dark ? "#9485f7" : "#5646d4"
    readonly property color accentSoft: dark ? "#2e9485f7" : "#1f5646d4"
    readonly property color onAccent: dark ? "#100c26" : "#ffffff"

    readonly property color up: dark ? "#6fcf9a" : "#1d7f4e"
    readonly property color down: dark ? "#ef8f86" : "#b8443a"
    // A loss drawn large, as a whole chart: the same direction as `down`,
    // without its alarm.
    readonly property color downSoft: dark ? "#a98d92" : "#9a7378"
    readonly property color warn: dark ? "#ee8f5b" : "#ad4f1c"

    readonly property string uiFont: "Segoe UI"
    readonly property string displayFont: "Segoe UI"
    readonly property string dataFont: "Consolas"
    readonly property string iconFont: "Segoe MDL2 Assets"

    // Text size the user chose (Settings > Appearance): 1, 1.15 or 1.3.
    property real textScale: 1.0
    function size(px) { return Math.round(px * textScale) }

    readonly property int radius: 8
    readonly property int controlRadius: 6
    readonly property int controlHeight: 36
    readonly property int gap: 20

    // How long things take to move: a hover, a panel arriving, a card turning.
    // With motion turned off every duration is zero, so nothing travels: it
    // is simply where it ends up.
    property bool motion: true
    readonly property int fast: motion ? 120 : 0
    readonly property int medium: motion ? 220 : 0
    readonly property int slow: motion ? 420 : 0

    // The figure each named place last showed. Lists are rebuilt when their
    // data changes, so a figure that is to count on from its old value has
    // to find that value somewhere that outlives it.
    property var figures: ({})

    // Arrivals already played. A row that is new to a list is brought in
    // once; when the screen is opened again later it is simply there.
    property var played: ({})
    function once(key) {
        if (played[key] === true) return false
        played[key] = true
        return true
    }

    // Colours for a celebration: the theme's own, and a warm gold.
    readonly property color gold: dark ? "#f2c45c" : "#c38a12"
    readonly property var festive: [accent, up, gold, warn, dark ? "#7cc4f2" : "#2a7fb8"]

    function direction(value) {
        return value > 0 ? up : value < 0 ? down : muted
    }
}
