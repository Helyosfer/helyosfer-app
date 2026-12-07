import QtQuick
import QtQuick.Controls
import QtQuick.Window
import ".."
import "../components"

Flickable {
    id: root
    signal addRequested()

    // Rows arrive one after another when the overview opens. Once it has
    // settled, a row added by a refresh is simply there.
    property bool settled: false
    Timer { interval: 900; running: true; onTriggered: root.settled = true }
    signal editRequested(int transactionId)
    signal openRequested(string section, string argument)
    contentWidth: width
    contentHeight: page.implicitHeight + 48
    clip: true
    boundsBehavior: Flickable.StopAtBounds

    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    Component.onCompleted: dashboard.refresh()

    function quickSubmit() {
        if (quickAddBox.text.trim().length === 0) return
        transactions.quickAddAs(quickAddBox.text, -1,
            quickCategory.currentKey === undefined ? "" : quickCategory.currentKey)
    }

    Column {
        id: page
        x: 28
        y: 24
        width: Math.min(root.width - 56, 1180)
        spacing: Theme.gap

        Item {
            width: parent.width
            height: addButton.height

            Field {
                id: searchBox
                objectName: "searchBox"
                anchors.verticalCenter: parent.verticalCenter
                width: Math.min(420, parent.width - addButton.width - 24)
                placeholder: qsTr("Search transactions, accounts and categories   Ctrl+K")
                onTextChanged: search.search(text)
                Keys.onEscapePressed: text = ""
            }
            Shortcut {
                sequence: "Ctrl+K"
                onActivated: searchBox.input.forceActiveFocus()
            }
            PrimaryButton {
                id: addButton
                anchors.right: parent.right
                text: qsTr("Add transaction")
                ToolTip.visible: hovered
                ToolTip.delay: 600
                ToolTip.text: "Ctrl+N"
                onClicked: root.addRequested()
            }
        }

        // -- Quick Add Bar -------------------------------------------------
        Row {
            width: parent.width
            spacing: 12

            Field {
                id: quickAddBox
                objectName: "quickAddBox"
                width: parent.width - quickAddBtn.width - 12
                placeholder: qsTr("Quick add (e.g. 250 Groceries or +5000 Salary)   Enter")
                input.enabled: !transactions.busy
                onAccepted: root.quickSubmit()
                onTextChanged: quickCategory.select(undefined)
                Keys.onEscapePressed: text = ""
            }
            PrimaryButton {
                id: quickAddBtn
                quiet: true
                text: qsTr("Add")
                enabled: !transactions.busy && quickAddBox.text.trim().length > 0
                onClicked: root.quickSubmit()
            }
            Connections {
                target: transactions
                function onSaved() {
                    if (quickAddBox.text.length > 0) quickAddBox.text = ""
                }
            }
        }

        // What Enter will record, before it is recorded. The category can be
        // changed here; date words ("dün", "yesterday", "05.11") and an
        // account's name in the line are understood.
        Row {
            objectName: "quickPreview"
            width: parent.width
            spacing: 12
            visible: quickAddBox.text.trim().length > 0
            readonly property var preview: transactions.quickPreview(quickAddBox.text)

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: parent.preview.ok
                    ? parent.preview.amount + "  ·  " + parent.preview.account + "  ·  " + parent.preview.date
                    : parent.preview.problem
                color: parent.preview.ok
                    ? (parent.preview.kind === "income" ? Theme.up : Theme.text)
                    : Theme.muted
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(13)
            }
            Choice {
                id: quickCategory
                objectName: "quickCategory"
                width: 220
                visible: parent.preview.ok === true
                placeholder: parent.preview.ok ? parent.preview.label : ""
                model: (transactions.categoryRevision,
                        transactions.categories(parent.preview.kind || "expense"))
            }
        }

        // -- Search results ------------------------------------------------
        Card {
            width: parent.width
            visible: search.active

            Column {
                width: parent.width

                Text {
                    visible: search.results.length === 0
                    text: search.searching ? qsTr("Searching…") : qsTr("Nothing matches.")
                    color: Theme.faint
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                }

                Repeater {
                    model: search.results

                    AbstractButton {
                        id: hit
                        required property var modelData
                        required property int index
                        width: parent.width
                        height: 42
                        enabled: modelData.target.length > 0
                        hoverEnabled: true
                        Accessible.name: modelData.title
                        onClicked: root.openRequested(modelData.target, modelData.argument)

                        background: Rectangle {
                            color: hit.hovered && hit.enabled ? Theme.raised : "transparent"
                            radius: Theme.controlRadius
                            border.width: hit.visualFocus ? 2 : 0
                            border.color: Theme.accent
                            Rectangle {
                                visible: hit.index > 0
                                width: parent.width; height: 1; color: Theme.lineSoft
                            }
                        }
                        contentItem: Item {
                            Text {
                                id: hitKind
                                anchors.verticalCenter: parent.verticalCenter
                                width: 96
                                text: hit.modelData.kind
                                color: Theme.faint
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.left: hitKind.right
                                anchors.right: hitDetail.left
                                anchors.rightMargin: 16
                                text: hit.modelData.title
                                color: Theme.text
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(13)
                                elide: Text.ElideRight
                            }
                            Text {
                                id: hitDetail
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.right: parent.right
                                anchors.rightMargin: 4
                                text: hit.modelData.detail
                                color: Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                        }
                    }
                }
            }
        }

        // -- Getting started, until the user puts it away ---------------
        Card {
            objectName: "gettingStarted"
            width: parent.width
            visible: prefs !== null && !prefs.tipsSeen
            Column {
                width: parent.width
                spacing: 8
                Item {
                    width: parent.width
                    height: startTitle.height
                    Text {
                        id: startTitle
                        text: qsTr("Getting started")
                        color: Theme.text
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(13)
                        font.weight: Font.DemiBold
                    }
                    PrimaryButton {
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        compact: true; quiet: true
                        text: qsTr("Got it")
                        onClicked: prefs.dismissTips()
                    }
                }
                Repeater {
                    model: [
                        { text: qsTr("Add your cards and accounts, with a card's statement day."), section: "cards" },
                        { text: qsTr("Add what repeats: rent, bills, salary. Automatic ones record themselves."), section: "subscriptions" },
                        { text: qsTr("Bring in past months from your bank's statement (Settings, Import)."), section: "settings" },
                        { text: qsTr("Plan the month's budget and set your pay day."), section: "tools" },
                        { text: qsTr("Turn on scheduled backups and save a recovery key."), section: "settings" },
                        { text: qsTr("Type “250 market” above to add spending in one line. F1 lists the shortcuts."), section: "" }
                    ]
                    AbstractButton {
                        required property var modelData
                        required property int index
                        width: parent.width
                        height: stepText.implicitHeight + 6
                        enabled: modelData.section.length > 0
                        onClicked: root.openRequested(modelData.section, "")
                        contentItem: Text {
                            id: stepText
                            text: (index + 1) + ".  " + modelData.text
                            color: parent.hovered && parent.enabled ? Theme.accent : Theme.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(13)
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }

        // -- Reminders (Settings > Reminders) ------------------------------
        Card {
            id: remindersCard
            objectName: "remindersCard"
            width: parent.width
            property bool dismissed: false
            visible: dashboard.reminders.length > 0 && !dismissed
            onVisibleChanged: if (visible && Window.window) Window.window.alert(0)
            Column {
                width: parent.width
                spacing: 6
                Item {
                    width: parent.width
                    height: remindersTitle.height
                    Text {
                        id: remindersTitle
                        text: qsTr("Reminders")
                        color: Theme.text
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(13)
                        font.weight: Font.DemiBold
                    }
                    PrimaryButton {
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        compact: true; quiet: true
                        text: qsTr("Hide for now")
                        onClicked: remindersCard.dismissed = true
                    }
                }
                Repeater {
                    model: dashboard.reminders
                    AbstractButton {
                        required property var modelData
                        width: parent.width
                        height: reminderText.implicitHeight + 8
                        onClicked: root.openRequested(modelData.section, "")
                        contentItem: Text {
                            id: reminderText
                            text: "•  " + modelData.text
                            color: modelData.overdue ? Theme.down : Theme.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(13)
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }

        Text {
            width: parent.width
            visible: dashboard.error.length > 0
            text: dashboard.error
            color: Theme.down
            font.family: Theme.uiFont
            font.pixelSize: Theme.size(13)
            wrapMode: Text.WordWrap
        }

        // -- The cards the user chose, in their order (Settings > Overview) --
        Repeater {
            model: prefs ? prefs.shownCards : ["balance", "upcoming", "recent"]
            Loader {
                required property string modelData
                width: page.width
                active: sourceComponent !== null
                // Decided here, not from the card: a hidden Loader hides its
                // card, which would then keep the Loader hidden for good.
                visible: modelData === "upcoming" ? dashboard.upcoming.length > 0
                    : modelData === "budget" ? dashboard.budgetCard.has === true
                    : modelData === "goals" ? dashboard.goalsCard.length > 0
                    : modelData === "payday" ? dashboard.paydayCard.date !== undefined
                    : true
                sourceComponent: modelData === "balance" ? balanceCard
                    : modelData === "upcoming" ? upcomingCard
                    : modelData === "budget" ? budgetCard
                    : modelData === "goals" ? goalsCard
                    : modelData === "payday" ? paydayCard
                    : modelData === "recent" ? recentCard : null
            }
        }
    }

    Component {
        id: balanceCard
    Card {
        width: parent.width

        Column {
            width: parent.width
            spacing: 14

            Item {
                width: parent.width
                height: headline.height

                Column {
                    id: headline
                    spacing: 4

                    Text {
                        text: qsTr("Total balance")
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                    }
                    Row {
                        id: balanceFigure
                        spacing: 2
                        property real counted: dashboard.balanceValue
                        Behavior on counted {
                            NumberAnimation { duration: Theme.slow * 1.5; easing.type: Easing.OutCubic }
                        }
                        readonly property var parts: dashboard.hasBalance
                            ? app.amountParts(counted)
                            : [dashboard.balanceWhole, dashboard.balanceFraction]
                        Text {
                            id: whole
                            text: balanceFigure.parts[0]
                            color: Theme.text
                            font.family: Theme.displayFont
                            font.pixelSize: Theme.size(48)
                            font.weight: Font.Light
                        }
                        Text {
                            anchors.baseline: whole.baseline
                            text: balanceFigure.parts[1]
                            color: Theme.muted
                            font.family: Theme.displayFont
                            font.pixelSize: Theme.size(22)
                            font.weight: Font.Light
                        }
                    }
                    Text {
                        text: dashboard.changeText
                        color: Theme.direction(dashboard.changeDirection)
                        font.family: Theme.dataFont
                        font.pixelSize: Theme.size(12)
                    }
                }

                Segmented {
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    model: dashboard.periods
                    current: dashboard.period
                    onChosen: function (key) { dashboard.setPeriod(key) }
                }
            }

            LineChart {
                width: parent.width
                height: 220
                values: dashboard.series
                labels: dashboard.seriesLabels
                directional: true
            }

            Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }

            Row {
                width: parent.width

                Repeater {
                    model: [
                        { label: qsTr("Income"), value: dashboard.incomeText, tone: 0 },
                        { label: qsTr("Spending"), value: dashboard.expenseText, tone: 0 },
                        { label: qsTr("Net"), value: dashboard.netText, tone: dashboard.netDirection }
                    ]
                    Column {
                        required property var modelData
                        width: parent.width / 3
                        spacing: 2
                        Text {
                            text: modelData.label
                            color: Theme.muted
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(12)
                        }
                        Text {
                            text: modelData.value
                            color: modelData.tone === 0 ? Theme.text : Theme.direction(modelData.tone)
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(17)
                            font.weight: Font.Medium
                        }
                    }
                }
            }
        }
    }
    }

    Component {
        id: upcomingCard
    Card {
        width: parent.width
        visible: dashboard.upcoming.length > 0

        Column {
            width: parent.width

            Text {
                bottomPadding: 10
                text: qsTr("Coming up")
                color: Theme.text
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(13)
                font.weight: Font.DemiBold
            }

            Repeater {
                model: dashboard.upcoming

                AbstractButton {
                    id: due
                    required property var modelData
                    required property int index
                    opacity: 0
                    Component.onCompleted: if (root.settled) opacity = 1; else dueArrival.start()
                    SequentialAnimation {
                        id: dueArrival
                        PauseAnimation { duration: Theme.motion ? due.index * 35 : 0 }
                        NumberAnimation { target: due; property: "opacity"; to: 1; duration: Theme.medium }
                    }
                    width: parent.width
                    height: 46
                    hoverEnabled: true
                    Accessible.name: modelData.title + ", " + modelData.when
                    onClicked: root.openRequested(modelData.section, "")

                    background: Rectangle {
                        color: due.hovered ? Theme.raised : "transparent"
                        radius: Theme.controlRadius
                        border.width: due.visualFocus ? 2 : 0
                        border.color: Theme.accent
                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                    }
                    contentItem: Item {
                        Column {
                            id: dueDate
                            anchors.verticalCenter: parent.verticalCenter
                            width: 44
                            Text {
                                text: due.modelData.day
                                color: Theme.text
                                font.family: Theme.dataFont
                                font.pixelSize: Theme.size(14)
                            }
                            Text {
                                text: due.modelData.month
                                color: Theme.faint
                                font.family: Theme.dataFont
                                font.pixelSize: Theme.size(10)
                            }
                        }
                        Column {
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.left: dueDate.right
                            anchors.right: dueAmount.left
                            anchors.rightMargin: 16
                            spacing: 1
                            Text {
                                width: parent.width
                                text: due.modelData.title
                                color: Theme.text
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(13)
                                elide: Text.ElideRight
                            }
                            Text {
                                text: due.modelData.when + "  ·  " + due.modelData.note
                                color: due.modelData.overdue ? Theme.warn : Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                            }
                        }
                        Text {
                            id: dueAmount
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.right: parent.right
                            anchors.rightMargin: 4
                            text: due.modelData.amount
                            color: due.modelData.income ? Theme.up : Theme.text
                            font.family: Theme.dataFont
                            font.pixelSize: Theme.size(13)
                        }
                    }
                }
            }
        }
    }
    }

    Component {
        id: recentCard
    Card {
        width: parent.width

        Column {
            width: parent.width
            spacing: 0

            Text {
                bottomPadding: 10
                text: qsTr("Recent transactions")
                color: Theme.text
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(13)
                font.weight: Font.DemiBold
            }

            Text {
                visible: dashboard.recent.length === 0
                topPadding: 6
                text: qsTr("Transactions you add will appear here.")
                color: Theme.faint
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(13)
            }

            Repeater {
                model: dashboard.recent

                Item {
                    id: row
                    required property var modelData
                    required property int index
                    opacity: 0
                    Component.onCompleted: if (root.settled) opacity = 1; else rowArrival.start()
                    SequentialAnimation {
                        id: rowArrival
                        PauseAnimation { duration: Theme.motion ? row.index * 35 : 0 }
                        NumberAnimation { target: row; property: "opacity"; to: 1; duration: Theme.medium }
                    }
                    width: parent.width
                    height: 40

                    Rectangle {
                        anchors.fill: parent
                        anchors.leftMargin: -8
                        anchors.rightMargin: -8
                        radius: 6
                        color: Theme.raised
                        visible: rowArea.containsMouse
                    }
                    Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                    // A transaction just added slides in with a glow.
                    Arrival {
                        fresh: row.modelData.fresh === true
                        key: "tx:" + row.modelData.id
                        fade: false
                        anchors.leftMargin: -8
                        anchors.rightMargin: -8
                        anchors.topMargin: 2
                        anchors.bottomMargin: 2
                        radius: 6
                    }
                    MouseArea {
                        id: rowArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.editRequested(row.modelData.id)
                    }

                    Text {
                        id: dateLabel
                        anchors.verticalCenter: parent.verticalCenter
                        width: 64
                        text: row.modelData.date
                        color: Theme.faint
                        font.family: Theme.dataFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.left: dateLabel.right
                        anchors.right: categoryLabel.left
                        anchors.rightMargin: 16
                        text: row.modelData.title
                        color: row.modelData.readable ? Theme.text : Theme.down
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(13)
                        elide: Text.ElideRight
                    }
                    Text {
                        id: categoryLabel
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.right: amountLabel.left
                        anchors.rightMargin: 24
                        width: 180
                        text: row.modelData.category
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(13)
                        elide: Text.ElideRight
                    }
                    Text {
                        id: amountLabel
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.right: parent.right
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
    }
    }

    // -- Budget left this month ---------------------------------------------
    Component {
        id: budgetCard
        Card {
            width: parent.width
            visible: dashboard.budgetCard.has === true
            Column {
                width: parent.width
                spacing: 10
                Text {
                    text: qsTr("Budget left this month")
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    font.weight: Font.DemiBold
                }
                Text {
                    text: dashboard.budgetCard.left || ""
                    color: dashboard.budgetCard.over ? Theme.down : Theme.text
                    font.family: Theme.displayFont
                    font.pixelSize: Theme.size(26)
                    font.weight: Font.Light
                }
                Rectangle {
                    width: parent.width
                    height: 8
                    radius: 4
                    color: Theme.lineSoft
                    Rectangle {
                        width: parent.width * (dashboard.budgetCard.ratio || 0)
                        height: parent.height
                        radius: 4
                        color: dashboard.budgetCard.over ? Theme.down : Theme.accent
                    }
                }
                Text {
                    text: qsTr("%1 spent of %2 planned").arg(dashboard.budgetCard.spent || "").arg(dashboard.budgetCard.planned || "")
                    color: Theme.muted
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(12)
                }
            }
        }
    }

    // -- Savings goals -------------------------------------------------------
    Component {
        id: goalsCard
        Card {
            width: parent.width
            visible: dashboard.goalsCard.length > 0
            Column {
                width: parent.width
                spacing: 12
                Text {
                    text: qsTr("Savings goals")
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    font.weight: Font.DemiBold
                }
                Repeater {
                    model: dashboard.goalsCard
                    Column {
                        required property var modelData
                        width: parent.width
                        spacing: 4
                        Item {
                            width: parent.width
                            height: goalName.height
                            Text {
                                id: goalName
                                width: parent.width - goalText.width - 12
                                text: modelData.name
                                color: Theme.text
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(13)
                                elide: Text.ElideRight
                            }
                            Text {
                                id: goalText
                                anchors.right: parent.right
                                text: modelData.text
                                color: Theme.muted
                                font.family: Theme.dataFont
                                font.pixelSize: Theme.size(12)
                            }
                        }
                        Rectangle {
                            width: parent.width
                            height: 6
                            radius: 3
                            color: Theme.lineSoft
                            Rectangle {
                                width: parent.width * modelData.ratio
                                height: parent.height
                                radius: 3
                                color: Theme.up
                            }
                        }
                    }
                }
            }
        }
    }

    // -- Days to pay day ------------------------------------------------------
    Component {
        id: paydayCard
        Card {
            width: parent.width
            visible: dashboard.paydayCard.date !== undefined
            Row {
                width: parent.width
                spacing: 32
                Column {
                    spacing: 2
                    Text {
                        text: qsTr("Next pay day")
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        text: (dashboard.paydayCard.date || "") + "  ·  " + (dashboard.paydayCard.days || "")
                        color: Theme.text
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(17)
                        font.weight: Font.Medium
                    }
                }
                Column {
                    spacing: 2
                    Text {
                        text: qsTr("Free to spend until then")
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        text: dashboard.paydayCard.free || ""
                        color: dashboard.paydayCard.short ? Theme.down : Theme.text
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(17)
                        font.weight: Font.Medium
                    }
                }
                Column {
                    spacing: 2
                    Text {
                        text: qsTr("A day")
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        text: dashboard.paydayCard.perDay || ""
                        color: Theme.text
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(17)
                        font.weight: Font.Medium
                    }
                }
            }
        }
    }

}
