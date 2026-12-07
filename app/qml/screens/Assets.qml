import QtQuick
import QtQuick.Controls
import ".."
import "../components"
import "../dialogs"

Flickable {
    id: root
    signal addRequested()
    signal sellRequested(var holding)

    contentWidth: width
    contentHeight: page.implicitHeight + 48
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    Component.onCompleted: assets.refresh()

    // Column widths shared by the header and every row.
    readonly property int colQuantity: 110
    readonly property int colMoney: 130
    readonly property int colPnl: 190
    readonly property int colAction: 130
    property bool grouped: false

    Column {
        id: page
        x: 28
        y: 24
        width: Math.min(root.width - 56, 1180)
        spacing: Theme.gap

        PageHeader {
            width: parent.width
            figures: [
                { label: qsTr("Portfolio value"), value: assets.valueText },
                { label: qsTr("Cost"), value: assets.costText }
            ]
            actionText: qsTr("Add asset")
            onAction: root.addRequested()
        }

        Item {
            width: parent.width
            height: refresh.height

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: assets.pnlText.length > 0 ? qsTr("Profit or loss") + "  " + assets.pnlText : ""
                color: Theme.direction(assets.pnlDirection)
                font.family: Theme.dataFont
                font.pixelSize: Theme.size(13)
            }
            Row {
                anchors.right: parent.right
                spacing: 12
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: assets.pricing || assets.unpricedCount > 0
                    text: assets.pricing ? qsTr("Updating prices…")
                        : (assets.unpricedCount === 1
                            ? qsTr("1 holding has no current price and is counted at cost")
                            : qsTr("%1 holdings have no current price and are counted at cost").arg(assets.unpricedCount))
                    color: assets.pricing ? Theme.muted : Theme.warn
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(12)
                    SequentialAnimation on opacity {
                        running: assets.pricing && Theme.motion
                        loops: Animation.Infinite
                        alwaysRunToEnd: true
                        NumberAnimation { to: 0.35; duration: 600; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1; duration: 600; easing.type: Easing.InOutSine }
                    }
                }
                PrimaryButton {
                    id: refresh
                    compact: true; quiet: true
                    text: qsTr("Refresh prices")
                    enabled: !assets.pricing && assets.holdings.length > 0
                    onClicked: assets.refreshPrices()
                }
            }
        }

        Notice {
            width: parent.width
            text: assets.message
        }

        // When the prices are from, the holdings in dollars and after
        // inflation, and any target price reached.
        Column {
            width: parent.width
            spacing: 4
            visible: assets.holdings.length > 0
            Repeater {
                model: assets.extras.alerts || []
                Text {
                    required property var modelData
                    text: "•  " + modelData
                    color: Theme.warn
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    font.weight: Font.DemiBold
                }
            }
            Text {
                visible: text.length > 0
                text: [assets.extras.asOf || "", assets.extras.usd || "", assets.extras.real || ""]
                    .filter(function (t) { return t.length > 0 }).join("   ·   ")
                color: Theme.muted
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(12)
                wrapMode: Text.WordWrap
                width: parent.width
            }
            Row {
                spacing: 8
                Toggle {
                    objectName: "groupToggle"
                    checked: root.grouped
                    text: qsTr("One row per symbol")
                    onToggled: root.grouped = checked
                }
            }
        }

        // -- One row per symbol -----------------------------------------------
        Card {
            width: parent.width
            visible: root.grouped && assets.groups.length > 0
            Column {
                width: parent.width
                Repeater {
                    model: assets.groups
                    Item {
                        required property var modelData
                        width: parent.width
                        height: 50
                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                        Column {
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 2
                            Text {
                                text: modelData.name
                                color: Theme.text
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(14)
                                font.weight: Font.DemiBold
                            }
                            Text {
                                text: modelData.code + "  ·  " + modelData.kind + "  ·  "
                                    + (modelData.lots === 1 ? qsTr("1 purchase") : qsTr("%1 purchases").arg(modelData.lots))
                                color: Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                        }
                        Row {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            Repeater {
                                model: [
                                    { text: modelData.quantityText, width: root.colQuantity },
                                    { text: qsTr("avg %1").arg(modelData.averageText), width: root.colMoney + 30 },
                                    { text: modelData.valueText, width: root.colMoney },
                                    { text: modelData.pnlText, width: root.colPnl + root.colAction }
                                ]
                                Text {
                                    required property var modelData
                                    width: modelData.width
                                    horizontalAlignment: Text.AlignRight
                                    text: modelData.text
                                    color: Theme.text
                                    font.family: Theme.dataFont
                                    font.pixelSize: Theme.size(13)
                                }
                            }
                        }
                    }
                }
            }
        }

        // -- Holdings -------------------------------------------------------
        Card {
            width: parent.width
            visible: !root.grouped

            Column {
                width: parent.width

                Item {
                    width: parent.width
                    height: 28

                    Text { text: qsTr("Holding"); color: Theme.muted; font.family: Theme.uiFont; font.pixelSize: 12 }
                    Row {
                        anchors.right: parent.right
                        Repeater {
                            model: [
                                { label: qsTr("Quantity"), width: root.colQuantity },
                                { label: qsTr("Unit cost"), width: root.colMoney },
                                { label: qsTr("Price"), width: root.colMoney },
                                { label: qsTr("Value"), width: root.colMoney },
                                { label: qsTr("Profit or loss"), width: root.colPnl },
                                { label: "", width: root.colAction }
                            ]
                            Text {
                                required property var modelData
                                width: modelData.width
                                horizontalAlignment: Text.AlignRight
                                text: modelData.label
                                color: Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                        }
                    }
                }

                Text {
                    visible: assets.holdings.length === 0
                    topPadding: 10
                    text: qsTr("No assets yet. Add shares, gold, currency or crypto to follow their value.")
                    color: Theme.faint
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                }

                Repeater {
                    model: assets.holdings

                    Item {
                        id: row
                        required property var modelData
                        width: parent.width
                        height: 54

                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }

                        Column {
                            anchors.left: parent.left
                            anchors.right: cells.left
                            anchors.rightMargin: 12
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 2
                            Text {
                                width: parent.width
                                text: row.modelData.name
                                color: Theme.text
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(14)
                                font.weight: Font.DemiBold
                                elide: Text.ElideRight
                            }
                            Text {
                                text: row.modelData.code + "  ·  " + row.modelData.kind
                                color: Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                        }

                        Row {
                            id: cells
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter

                            Repeater {
                                model: [
                                    { text: row.modelData.quantityText, width: root.colQuantity, tone: 0 },
                                    { text: row.modelData.costText, width: root.colMoney, tone: 0 },
                                    { text: row.modelData.priceText, width: root.colMoney, tone: 0 },
                                    { text: row.modelData.valueText, width: root.colMoney, tone: 0 },
                                    { text: row.modelData.pnlText, width: root.colPnl,
                                      tone: row.modelData.priced ? (row.modelData.direction === 0 ? 3 : row.modelData.direction) : 2 }
                                ]
                                Counting {
                                    required property var modelData
                                    required property int index
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: modelData.width
                                    horizontalAlignment: Text.AlignRight
                                    value: modelData.text
                                    place: "asset:" + row.modelData.id + ":" + index
                                    color: modelData.tone === 1 ? Theme.up
                                        : modelData.tone === -1 ? Theme.down
                                        : modelData.tone === 2 ? Theme.faint
                                        : modelData.tone === 3 ? Theme.muted : Theme.text
                                    font.family: Theme.dataFont
                                    font.pixelSize: Theme.size(13)
                                }
                            }
                            Item {
                                width: root.colAction
                                height: sell.height
                                Row {
                                    anchors.right: parent.right
                                    spacing: 6
                                    PrimaryButton {
                                        compact: true; quiet: true
                                        text: qsTr("Alert")
                                        Accessible.name: qsTr("Target price for %1").arg(row.modelData.code)
                                        onClicked: alertDialog.openFor(row.modelData)
                                    }
                                    PrimaryButton {
                                        id: sell
                                        compact: true; quiet: true
                                        text: qsTr("Sell")
                                        onClicked: root.sellRequested(row.modelData)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // -- History --------------------------------------------------------
        Card {
            width: parent.width
            visible: assets.history.length > 0

            Column {
                width: parent.width

                Text {
                    bottomPadding: 10
                    text: qsTr("Purchases and sales")
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    font.weight: Font.DemiBold
                }

                Repeater {
                    model: assets.history
                    Item {
                        id: line
                        required property var modelData
                        width: parent.width
                        height: 38

                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                        Text {
                            id: when
                            anchors.verticalCenter: parent.verticalCenter
                            width: 64
                            text: line.modelData.date
                            color: Theme.faint
                            font.family: Theme.dataFont
                            font.pixelSize: Theme.size(12)
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.left: when.right
                            anchors.right: sum.left
                            anchors.rightMargin: 16
                            text: line.modelData.title
                            color: Theme.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(13)
                            elide: Text.ElideRight
                        }
                        Text {
                            id: sum
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.right: parent.right
                            text: line.modelData.amount
                            color: line.modelData.income ? Theme.up : Theme.text
                            font.family: Theme.dataFont
                            font.pixelSize: Theme.size(13)
                        }
                    }
                }
            }
        }
    }

    Sheet {
        id: alertDialog
        objectName: "alertDialog"
        property var holding: null
        title: holding ? qsTr("Target prices for %1").arg(holding.code) : ""
        subtitle: qsTr("Helyosfer tells you, on this screen and among the reminders, when the price goes above the upper target or below the lower one. Leave both empty to remove.")

        function openFor(item) {
            holding = item
            var current = assets.alertFor(item.code, item.assetType)
            above.text = current.above
            below.text = current.below
            assets.clearMessage()
            open()
        }

        Connections {
            target: assets
            function onSaved() { if (alertDialog.visible) alertDialog.close() }
        }

        Row {
            width: parent.width
            spacing: 12
            Field { id: above; width: (parent.width - 12) / 2; label: qsTr("Above (₺)") }
            Field { id: below; width: (parent.width - 12) / 2; label: qsTr("Below (₺)") }
        }
        Notice { width: parent.width; text: assets.message }
        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: alertDialog.close() },
            PrimaryButton {
                text: qsTr("Save")
                enabled: !assets.busy
                onClicked: assets.setAlert(alertDialog.holding.code, alertDialog.holding.assetType,
                                           above.text, below.text)
            }
        ]
    }
}
