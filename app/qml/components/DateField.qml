import QtQuick
import QtQuick.Controls
import ".."

// A DD.MM.YYYY field with a calendar beside it. Typing still works; the
// calendar and the Today / Yesterday shortcuts only fill the text in.
Field {
    id: root
    placeholder: qsTr("DD.MM.YYYY")
    maxLength: 10

    function pad(n) { return n < 10 ? "0" + n : "" + n }
    function write(d) { text = pad(d.getDate()) + "." + pad(d.getMonth() + 1) + "." + d.getFullYear() }
    function shown() {
        var m = /^(\d{1,2})[.\/-](\d{1,2})[.\/-](\d{4})$/.exec(text.trim())
        if (m) {
            var d = new Date(parseInt(m[3]), parseInt(m[2]) - 1, parseInt(m[1]))
            if (!isNaN(d.getTime())) return d
        }
        return new Date()
    }

    input.rightPadding: 40

    AbstractButton {
        id: opener
        parent: root.input
        anchors.right: parent.right
        anchors.rightMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        width: 30; height: 28
        focusPolicy: Qt.NoFocus
        Accessible.name: qsTr("Choose a date")
        onClicked: picker.open()
        contentItem: Text {
            text: ""
            font.family: Theme.iconFont
            font.pixelSize: Theme.size(14)
            color: opener.hovered ? Theme.text : Theme.muted
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    Popup {
        id: picker
        objectName: "datePicker"
        parent: root.input
        y: root.input.height + 4
        width: 280
        padding: 12
        focus: true
        property int year: 2026
        property int month: 0
        onAboutToShow: {
            var d = root.shown()
            year = d.getFullYear()
            month = d.getMonth()
        }

        background: Rectangle {
            color: Theme.panel
            radius: Theme.radius
            border.width: 1
            border.color: Theme.line
        }

        contentItem: Column {
            spacing: 8

            Row {
                width: parent.width
                PrimaryButton {
                    compact: true; quiet: true; text: "‹"
                    Accessible.name: qsTr("Previous month")
                    onClicked: { if (picker.month === 0) { picker.month = 11; picker.year-- } else picker.month-- }
                }
                Text {
                    width: parent.width - 2 * 40
                    horizontalAlignment: Text.AlignHCenter
                    anchors.verticalCenter: parent.verticalCenter
                    text: Qt.locale(app.language === "tr" ? "tr_TR" : "en_GB")
                        .standaloneMonthName(picker.month) + " " + picker.year
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    font.weight: Font.DemiBold
                }
                PrimaryButton {
                    compact: true; quiet: true; text: "›"
                    Accessible.name: qsTr("Next month")
                    onClicked: { if (picker.month === 11) { picker.month = 0; picker.year++ } else picker.month++ }
                }
            }

            Grid {
                id: days
                columns: 7
                spacing: 2
                readonly property int first: (new Date(picker.year, picker.month, 1).getDay() + 6) % 7
                readonly property int count: new Date(picker.year, picker.month + 1, 0).getDate()
                Repeater {
                    model: 7
                    Text {
                        required property int index
                        width: 36; height: 20
                        horizontalAlignment: Text.AlignHCenter
                        text: Qt.locale(app.language === "tr" ? "tr_TR" : "en_GB")
                            .dayName((index + 1) % 7, Locale.ShortFormat).substring(0, 2)
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(11)
                    }
                }
                Repeater {
                    model: days.first + days.count
                    AbstractButton {
                        id: cell
                        required property int index
                        readonly property int day: index - days.first + 1
                        width: 36; height: 30
                        enabled: day >= 1
                        onClicked: {
                            root.write(new Date(picker.year, picker.month, day))
                            picker.close()
                            root.input.forceActiveFocus()
                        }
                        background: Rectangle {
                            radius: Theme.controlRadius
                            color: cell.hovered && cell.enabled ? Theme.raised : "transparent"
                        }
                        contentItem: Text {
                            text: cell.day >= 1 ? cell.day : ""
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            color: Theme.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(13)
                        }
                    }
                }
            }

            Row {
                spacing: 8
                PrimaryButton {
                    compact: true; quiet: true; text: qsTr("Today")
                    onClicked: { root.write(new Date()); picker.close() }
                }
                PrimaryButton {
                    compact: true; quiet: true; text: qsTr("Yesterday")
                    onClicked: {
                        var d = new Date(); d.setDate(d.getDate() - 1)
                        root.write(d); picker.close()
                    }
                }
            }
        }
    }
}
