import QtQuick
import QtQuick.Controls
import ".."
import "../components"
import "../dialogs"

Flickable {
    id: root
    signal addAccountRequested()
    signal addTransactionRequested(int accountId)
    signal payDebtRequested(var account)
    signal deleteRequested(var account)
    signal editRequested(int transactionId)

    contentWidth: width
    contentHeight: page.implicitHeight + 48
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    Component.onCompleted: accounts.refresh()

    Column {
        id: page
        x: 28
        y: 24
        width: Math.min(root.width - 56, 1180)
        spacing: Theme.gap

        // -- Header ---------------------------------------------------------
        // The totals wrap onto a second line rather than run under the
        // button when the window is narrow or the amounts are long.
        Item {
            width: parent.width
            height: Math.max(totals.height, addAccount.height)

            Flow {
                id: totals
                width: parent.width - addAccount.width - 24
                spacing: 16

                Repeater {
                    model: [
                        { label: qsTr("Cash and checking"), value: accounts.cashText, tone: 0 },
                        { label: qsTr("Card debt"), value: accounts.debtText, tone: 0 },
                        { label: qsTr("Net liquid position"), value: accounts.netText, tone: accounts.netDirection }
                    ]
                    Column {
                        required property var modelData
                        spacing: 2
                        rightPadding: 24
                        Text {
                            text: modelData.label
                            color: Theme.muted
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(12)
                        }
                        Counting {
                            value: modelData.value
                            place: "accounts:" + modelData.label
                            color: modelData.tone < 0 ? Theme.down : modelData.tone > 0 ? Theme.up : Theme.text
                            font.family: Theme.displayFont
                            font.pixelSize: Theme.size(26)
                            font.weight: Font.Light
                        }
                    }
                }
            }

            PrimaryButton {
                id: addAccount
                anchors.right: parent.right
                anchors.top: parent.top
                text: qsTr("Add account")
                onClicked: root.addAccountRequested()
            }
        }

        Text {
            width: parent.width
            visible: accounts.accounts.length === 0
            topPadding: 24
            text: qsTr("No accounts yet. Add the account you use most to get started.")
            color: Theme.faint
            font.family: Theme.uiFont
            font.pixelSize: Theme.size(13)
        }

        // -- Account cards --------------------------------------------------
        Flow {
            width: parent.width
            spacing: Theme.gap

            Repeater {
                model: accounts.accounts

                Card {
                    id: card
                    required property var modelData
                    readonly property bool credit: modelData.kind === "credit_card"
                    responsive: true
                    width: page.width >= 900 ? (page.width - Theme.gap) / 2 : page.width

                    Column {
                        width: parent.width
                        spacing: 14

                        // The card as an object; a click turns it over.
                        CardVisual {
                            visible: card.credit
                            width: Math.min(280, parent.width)
                            holder: card.modelData.name
                            lastFour: card.modelData.lastFour
                            network: card.modelData.network
                            frozen: card.modelData.frozen
                            flippable: true
                            details: [
                                { label: qsTr("Card limit"), value: card.modelData.limitText },
                                { label: qsTr("Available"), value: card.modelData.availableText },
                                { label: qsTr("Statement day"),
                                  value: card.modelData.statementDay > 0 ? String(card.modelData.statementDay) : "—" }
                            ]
                        }

                        // name, type and card digits
                        Item {
                            width: parent.width
                            height: 38

                            Column {
                                spacing: 2
                                Text {
                                    text: card.modelData.name
                                    color: Theme.text
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.size(15)
                                    font.weight: Font.DemiBold
                                }
                                Text {
                                    text: card.modelData.typeLabel
                                        + (card.modelData.frozen ? "  ·  " + qsTr("Frozen") : "")
                                    color: card.modelData.frozen ? Theme.warn : Theme.muted
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.size(12)
                                }
                            }
                            Text {
                                anchors.right: parent.right
                                // A credit card shows these on the card itself.
                                visible: card.modelData.lastFour.length > 0 && !card.credit
                                text: (card.modelData.network.length > 0 ? card.modelData.network + "  " : "")
                                    + "•••• " + card.modelData.lastFour
                                color: Theme.muted
                                font.family: Theme.dataFont
                                font.pixelSize: Theme.size(12)
                            }
                        }

                        // headline figure
                        Column {
                            width: parent.width
                            spacing: 8

                            Row {
                                spacing: 8
                                Counting {
                                    id: figure
                                    value: card.credit ? card.modelData.debtText : card.modelData.balanceText
                                    place: "account:" + card.modelData.id
                                    color: Theme.text
                                    font.family: Theme.displayFont
                                    font.pixelSize: Theme.size(28)
                                    font.weight: Font.Light
                                }
                                Text {
                                    anchors.baseline: figure.baseline
                                    visible: card.credit
                                    text: qsTr("owed of %1").arg(card.modelData.limitText)
                                    color: Theme.muted
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.size(12)
                                }
                            }

                            Rectangle {
                                visible: card.credit
                                width: parent.width
                                height: 6
                                radius: 3
                                color: Theme.lineSoft
                                Rectangle {
                                    width: parent.width * card.modelData.usage
                                    Behavior on width { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutCubic } }
                                    height: parent.height
                                    radius: 3
                                    color: card.modelData.usage > 0.85 ? Theme.warn : Theme.accent
                                }
                            }

                            Text {
                                visible: card.credit
                                text: qsTr("%1 available").arg(card.modelData.availableText)
                                    + (card.modelData.statementDay > 0
                                       ? "  ·  " + qsTr("statement on day %1").arg(card.modelData.statementDay) : "")
                                color: Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                            // The last statement: billed, due, least to pay, left.
                            Row {
                                visible: card.credit && card.modelData.statementDay > 0
                                width: parent.width
                                spacing: 8
                                Text {
                                    width: parent.width - dueButton.width - 8
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: card.modelData.statementText
                                    color: card.modelData.dueSoon ? Theme.warn : Theme.text
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.size(12)
                                    wrapMode: Text.WordWrap
                                }
                                PrimaryButton {
                                    id: dueButton
                                    compact: true; quiet: true
                                    text: qsTr("Due day")
                                    onClicked: dueDayPrompt.openFor(card.modelData,
                                        card.modelData.dueDay > 0 ? String(card.modelData.dueDay) : "")
                                }
                            }
                        }

                        // recent activity
                        Column {
                            width: parent.width

                            Text {
                                visible: card.modelData.recent.length === 0
                                text: qsTr("No transactions yet.")
                                color: Theme.faint
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }

                            Repeater {
                                model: card.modelData.recent
                                Item {
                                    id: line
                                    required property var modelData
                                    width: parent.width
                                    height: 30

                                    Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                                    Text {
                                        id: when
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 60
                                        text: line.modelData.date
                                        color: Theme.faint
                                        font.family: Theme.dataFont
                                        font.pixelSize: Theme.size(11)
                                    }
                                    Text {
                                        anchors.verticalCenter: parent.verticalCenter
                                        anchors.left: when.right
                                        anchors.right: sum.left
                                        anchors.rightMargin: 12
                                        text: line.modelData.title
                                        color: Theme.text
                                        font.family: Theme.uiFont
                                        font.pixelSize: Theme.size(12)
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        id: sum
                                        anchors.verticalCenter: parent.verticalCenter
                                        anchors.right: parent.right
                                        text: line.modelData.amount
                                        color: line.modelData.income ? Theme.up : Theme.text
                                        font.family: Theme.dataFont
                                        font.pixelSize: Theme.size(12)
                                    }
                                }
                            }
                        }

                        // purchases in installments, as the statements carry them
                        Column {
                            width: parent.width
                            visible: card.modelData.installments.length > 0

                            Item {
                                width: parent.width
                                height: 30
                                Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: qsTr("Installment purchases")
                                    color: Theme.muted
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.size(12)
                                    font.weight: Font.DemiBold
                                }
                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.right: parent.right
                                    text: qsTr("%1 still to be billed").arg(card.modelData.installmentsLeftText)
                                    color: Theme.muted
                                    font.family: Theme.uiFont
                                    font.pixelSize: Theme.size(12)
                                }
                            }

                            Repeater {
                                model: card.modelData.installments
                                Item {
                                    id: plan
                                    required property var modelData
                                    width: parent.width
                                    height: 30

                                    Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                                    Rectangle {
                                        anchors.fill: parent
                                        anchors.topMargin: 1
                                        color: Theme.text
                                        opacity: planArea.containsMouse ? 0.05 : 0
                                        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
                                    }
                                    Text {
                                        id: count
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 60
                                        text: plan.modelData.progress
                                        color: Theme.faint
                                        font.family: Theme.dataFont
                                        font.pixelSize: Theme.size(11)
                                    }
                                    Text {
                                        anchors.verticalCenter: parent.verticalCenter
                                        anchors.left: count.right
                                        anchors.right: monthly.left
                                        anchors.rightMargin: 12
                                        text: plan.modelData.title + "  ·  " + qsTr("next %1").arg(plan.modelData.next)
                                        color: Theme.text
                                        font.family: Theme.uiFont
                                        font.pixelSize: Theme.size(12)
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        id: monthly
                                        anchors.verticalCenter: parent.verticalCenter
                                        anchors.right: parent.right
                                        text: qsTr("%1 a month").arg(plan.modelData.monthlyText)
                                        color: Theme.text
                                        font.family: Theme.dataFont
                                        font.pixelSize: Theme.size(12)
                                    }
                                    // Opens the purchase the plan belongs to.
                                    MouseArea {
                                        id: planArea
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        enabled: plan.modelData.id >= 0
                                        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                                        onClicked: root.editRequested(plan.modelData.id)
                                    }
                                }
                            }
                        }

                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }

                        // controls
                        Flow {
                            width: parent.width
                            spacing: 20

                            Toggle {
                                text: qsTr("Freeze")
                                checked: card.modelData.frozen
                                onToggled: accounts.setFrozen(card.modelData.id, checked)
                            }
                            Toggle {
                                visible: card.credit || card.modelData.lastFour.length > 0
                                text: qsTr("Online payments")
                                checked: card.modelData.onlinePayments
                                onToggled: accounts.setOnlinePayments(card.modelData.id, checked)
                            }
                        }

                        Flow {
                            width: parent.width
                            spacing: 10

                            PrimaryButton {
                                quiet: true
                                text: qsTr("Add transaction")
                                enabled: !card.modelData.frozen
                                onClicked: root.addTransactionRequested(card.modelData.id)
                            }
                            PrimaryButton {
                                quiet: true
                                visible: card.credit
                                enabled: card.modelData.hasDebt
                                text: qsTr("Pay debt")
                                onClicked: root.payDebtRequested(card.modelData)
                            }
                            PrimaryButton {
                                quiet: true
                                danger: true
                                visible: card.credit
                                text: qsTr("Delete")
                                onClicked: root.deleteRequested(card.modelData)
                            }
                        }
                    }
                }
            }
        }
    }

    Prompt {
        id: dueDayPrompt
        objectName: "dueDayPrompt"
        source: accounts
        title: subject ? qsTr("Payment due day for %1").arg(subject.name) : ""
        subtitle: qsTr("The day of the month the statement must be paid by. Leave empty for ten days after the statement.")
        fieldLabel: qsTr("Day (1–31)")
        onSubmitted: function (text) { accounts.setDueDay(subject.id, text) }
    }
}
