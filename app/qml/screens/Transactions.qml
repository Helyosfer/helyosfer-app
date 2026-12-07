import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import ".."
import "../components"

// Every transaction, filtered by date, account, category, direction, text
// and amount; the filtered view can be saved as a CSV file.
Item {
    id: root
    signal editRequested(int transactionId)

    function apply() {
        txList.apply(from.text, to.text,
                     account.currentKey === undefined ? -1 : account.currentKey,
                     category.currentKey === undefined ? "" : category.currentKey,
                     kindChoice.current, text.text, minAmount.text, maxAmount.text)
    }

    Component.onCompleted: {
        var d = new Date(); d.setDate(d.getDate() - 90)
        from.write(d)
        apply()
    }

    Column {
        id: filters
        x: 28
        y: 24
        width: Math.min(root.width - 56, 1180)
        spacing: 12

        Flow {
            width: parent.width
            spacing: 12
            DateField { id: from; width: 150; label: qsTr("From"); onAccepted: root.apply() }
            DateField { id: to; width: 150; label: qsTr("To"); onAccepted: root.apply() }
            Choice {
                id: account
                width: 190
                label: qsTr("Account")
                placeholder: qsTr("All accounts")
                model: [{ key: -1, label: qsTr("All accounts") }].concat(accounts.options)
            }
            Choice {
                id: category
                width: 190
                label: qsTr("Category")
                placeholder: qsTr("All categories")
                model: [{ key: "", label: qsTr("All categories") }]
                    .concat(transactions.categories("expense"))
                    .concat(transactions.categories("income"))
            }
            Field { id: text; width: 200; label: qsTr("Contains"); onAccepted: root.apply() }
            Field { id: minAmount; width: 110; label: qsTr("Min ₺"); money: true; onAccepted: root.apply() }
            Field { id: maxAmount; width: 110; label: qsTr("Max ₺"); money: true; onAccepted: root.apply() }
        }
        Row {
            spacing: 12
            Segmented {
                id: kindChoice
                model: txList.kinds
                current: ""
                onChosen: function (key) { current = key; root.apply() }
            }
            PrimaryButton { text: qsTr("Show"); onClicked: root.apply() }
            PrimaryButton {
                quiet: true
                text: qsTr("Export these to CSV")
                enabled: !txList.busy && txList.rows.length > 0
                onClicked: exportFile.open()
            }
        }
        Text {
            text: txList.message.length ? txList.message : (txList.notice.length ? txList.notice : txList.summary)
            color: txList.message.length ? Theme.down : Theme.muted
            font.family: Theme.uiFont
            font.pixelSize: Theme.size(12)
            wrapMode: Text.WordWrap
            width: parent.width
        }
    }

    ListView {
        id: list
        objectName: "transactionList"
        anchors.top: filters.bottom
        anchors.topMargin: 12
        anchors.bottom: parent.bottom
        x: 28
        width: filters.width
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        model: txList.rows

        Text {
            visible: list.count === 0
            topPadding: 24
            text: qsTr("No transactions match these filters.")
            color: Theme.faint
            font.family: Theme.uiFont
            font.pixelSize: Theme.size(13)
        }

        delegate: AbstractButton {
            id: row
            required property var modelData
            width: ListView.view.width
            height: 44
            hoverEnabled: true
            enabled: modelData.readable
            Accessible.name: modelData.title + " " + modelData.amount
            onClicked: root.editRequested(modelData.id)
            background: Rectangle {
                color: row.hovered ? Theme.raised : "transparent"
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.lineSoft }
            }
            contentItem: Item {
                Text {
                    id: when
                    anchors.verticalCenter: parent.verticalCenter
                    width: 100
                    text: row.modelData.date
                    color: Theme.muted
                    font.family: Theme.dataFont
                    font.pixelSize: Theme.size(12)
                }
                Text {
                    anchors.left: when.right
                    anchors.right: meta.left
                    anchors.rightMargin: 16
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.modelData.title
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    elide: Text.ElideRight
                }
                Text {
                    id: meta
                    anchors.right: amount.left
                    anchors.rightMargin: 24
                    anchors.verticalCenter: parent.verticalCenter
                    width: 260
                    text: row.modelData.category + "  ·  " + row.modelData.account
                    color: Theme.muted
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(12)
                    elide: Text.ElideRight
                }
                Text {
                    id: amount
                    anchors.right: parent.right
                    anchors.rightMargin: 8
                    anchors.verticalCenter: parent.verticalCenter
                    width: 140
                    horizontalAlignment: Text.AlignRight
                    text: row.modelData.amount
                    color: row.modelData.income ? Theme.up : Theme.text
                    font.family: Theme.dataFont
                    font.pixelSize: Theme.size(13)
                }
            }
        }
    }

    FileDialog {
        id: exportFile
        title: qsTr("Export these to CSV")
        fileMode: FileDialog.SaveFile
        nameFilters: ["CSV (*.csv)"]
        defaultSuffix: "csv"
        onAccepted: txList.exportCsv(selectedFile)
    }
}
