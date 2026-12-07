import QtQuick
import QtQuick.Controls
import ".."
import "../components"
import "../dialogs"

// Signed-in frame: navigation rail on the left, the selected section on the right.
Rectangle {
    id: root
    objectName: "shell"
    property string section: window.resumeSection
    onSectionChanged: window.resumeSection = section
    readonly property bool dialogOpen: addTransaction.visible || addAccount.visible
        || payDebt.visible || confirmDelete.visible || addDebt.visible
        || payInstallments.visible || addRecurring.visible || stopRecurring.visible
        || autoPayDay.visible || reschedule.visible || changeAmount.visible
        || addAsset.visible || sellAsset.visible || addGoal.visible || moveSavings.visible
        || addPlanItem.visible || autoSaving.visible || removePlanItem.visible
        || shortcutSheet.visible
    color: Theme.page

    property string pendingTool: ""

    // Goes to a section; "calendar" opens the calendar tool on a given date.
    function open(target, argument) {
        search.clear()
        if (target === "calendar") {
            calendar.showDate(argument)
            pendingTool = "calendar"
            section = "tools"
        } else {
            section = target
        }
    }

    readonly property var sections: [
        { key: "overview", label: qsTr("Overview"), glyph: "", group: ["overview"] },
        { key: "cards", label: qsTr("Cards and accounts"), glyph: "", group: ["cards", "transactions", "assets", "savings"] },
        { key: "debts", label: qsTr("Debts and payments"), glyph: "", group: ["debts", "subscriptions"] },
        { key: "tools", label: qsTr("Tools"), glyph: "", group: ["tools"] },
        { key: "settings", label: qsTr("Settings"), glyph: "", group: ["settings"] }
    ]

    readonly property var activeSubTabs: {
        if (section === "cards" || section === "transactions" || section === "assets" || section === "savings") {
            return [
                { key: "cards", label: qsTr("Cards and accounts") },
                { key: "transactions", label: qsTr("All transactions") },
                { key: "assets", label: qsTr("Assets") },
                { key: "savings", label: qsTr("Savings goals") }
            ]
        }
        if (section === "debts" || section === "subscriptions") {
            return [
                { key: "debts", label: qsTr("Debts and payments") },
                { key: "subscriptions", label: qsTr("Subscriptions") }
            ]
        }
        return []
    }

    Rectangle {
        id: rail
        width: 216
        height: parent.height
        color: Theme.page

        Rectangle {
            anchors.right: parent.right
            width: 1
            height: parent.height
            color: Theme.lineSoft
        }

        // The marker behind the chosen section; it slides when another is chosen.
        Rectangle {
            readonly property int chosen: {
                for (var i = 0; i < root.sections.length; i++)
                    if (root.sections[i].group.indexOf(root.section) >= 0) return i
                return -1
            }
            readonly property Item entry: chosen >= 0 ? navigation.itemAt(chosen) : null
            visible: entry !== null
            x: menu.x
            y: menu.y + (entry ? entry.y : 0)
            width: entry ? entry.width : 0
            height: entry ? entry.height : 0
            radius: Theme.controlRadius
            color: Theme.accentSoft
            Behavior on y { NumberAnimation { duration: Theme.medium; easing.type: Easing.OutCubic } }
        }

        Column {
            id: menu
            anchors.fill: parent
            anchors.margins: 12
            spacing: 2

            Row {
                height: 44
                leftPadding: 8
                spacing: 10

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 22; height: 22; radius: 6
                    color: Theme.accent
                    Text {
                        anchors.centerIn: parent
                        text: "H"
                        color: Theme.onAccent
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                        font.weight: Font.DemiBold
                    }
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: "Helyosfer"
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(14)
                    font.weight: Font.DemiBold
                }
            }

            Item { width: 1; height: 8 }

            Repeater {
                id: navigation
                model: root.sections
                NavItem {
                    required property var modelData
                    width: rail.width - 24
                    text: modelData.label
                    glyph: modelData.glyph
                    selected: modelData.group.indexOf(root.section) >= 0
                    marked: false
                    onClicked: root.section = modelData.key
                }
            }
        }

        Column {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 12
            spacing: 2

            // The bell: what Helyosfer has told about, with a count of the unread.
            NavItem {
                id: bell
                objectName: "bell"
                width: parent.width
                visible: notices !== null
                text: qsTr("Notifications")
                glyph: "\uEA8F"
                onClicked: noticePanel.opened ? noticePanel.close() : noticePanel.open()
                Rectangle {
                    id: badge
                    visible: notices !== null && notices.unread > 0
                    anchors.right: parent.right
                    anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    width: Math.max(20, countText.implicitWidth + 10)
                    height: 20
                    radius: 10
                    color: Theme.accent
                    Text {
                        id: countText
                        anchors.centerIn: parent
                        text: notices ? (notices.unread > 99 ? "99+" : notices.unread) : ""
                        color: Theme.onAccent
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(11)
                        font.weight: Font.DemiBold
                    }
                    // A new notification makes the count pulse once.
                    property int seen: 0
                    SequentialAnimation {
                        id: pulse
                        NumberAnimation { target: badge; property: "scale"; to: 1.35; duration: Theme.fast; easing.type: Easing.OutBack }
                        NumberAnimation { target: badge; property: "scale"; to: 1.0; duration: Theme.medium; easing.type: Easing.OutCubic }
                    }
                    Connections {
                        target: notices
                        function onChanged() {
                            if (notices.unread > badge.seen) pulse.restart()
                            badge.seen = notices.unread
                        }
                    }
                }
            }
            NavItem {
                width: parent.width
                text: Theme.dark ? qsTr("Light theme") : qsTr("Dark theme")
                glyph: ""
                onClicked: app.toggleTheme()
            }
            NavItem {
                width: parent.width
                text: qsTr("Lock")
                glyph: ""
                onClicked: auth.logout()
            }
            Text {
                leftPadding: 10
                topPadding: 8
                text: qsTr("Encrypted on this device") + "  ·  " + app.version
                color: Theme.faint
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(11)
            }
        }
    }

    Item {
        id: subHeader
        visible: root.activeSubTabs.length > 0
        anchors.left: rail.right
        anchors.right: parent.right
        anchors.top: parent.top
        height: visible ? 52 : 0
        z: 2

        Segmented {
            anchors.left: parent.left
            anchors.leftMargin: 28
            anchors.bottom: parent.bottom
            model: root.activeSubTabs
            current: root.section
            onChosen: function (key) { root.section = key }
        }
    }

    Loader {
        id: sectionLoader
        anchors.left: rail.right
        anchors.right: parent.right
        anchors.top: subHeader.bottom
        anchors.bottom: parent.bottom
        transform: Translate { id: sectionShift }
        onLoaded: sectionArrival.restart()
        sourceComponent: root.section === "overview" ? overview
            : root.section === "cards" ? cards
            : root.section === "transactions" ? transactionsSection
            : root.section === "debts" ? debtsSection
            : root.section === "subscriptions" ? subscriptionsSection
            : root.section === "settings" ? settingsSection
            : root.section === "assets" ? assetsSection
            : root.section === "savings" ? savingsSection
            : root.section === "tools" ? toolsSection : pending
    }

    // Something was written: say so, briefly, wherever the user is.
    Toast {
        id: toast
        objectName: "toast"
        onActed: transactions.undoRemove()
        onGone: transactions.forgetUndo()
    }
    // A debt paid off, a goal reached: a moment of its own.
    Celebration { id: celebration }

    Repeater {
        model: [accounts, debts, recurring, savings, assets, budget, categories]
        Item {
            required property var modelData
            Connections {
                target: modelData
                function onSaved() { toast.show(qsTr("Done")) }
                function onCelebrated(kind, name) { celebration.play(kind, name) }
            }
        }
    }
    Connections {
        target: transactions
        function onSaved() {
            if (transactions.canUndo) toast.show(qsTr("Transaction deleted"), qsTr("Undo"))
            else toast.show(qsTr("Done"))
        }
    }

    ParallelAnimation {
        id: sectionArrival
        NumberAnimation { target: sectionLoader; property: "opacity"; from: 0; to: 1; duration: Theme.medium }
        NumberAnimation { target: sectionShift; property: "y"; from: 10; to: 0; duration: Theme.medium; easing.type: Easing.OutCubic }
    }

    Component {
        id: overview
        Dashboard {
            onAddRequested: addTransaction.openFor(-1)
            onEditRequested: function (transactionId) { addTransaction.openForEdit(transactionId) }
            onOpenRequested: function (section, argument) { root.open(section, argument) }
        }
    }

    Component {
        id: transactionsSection
        Transactions {
            onEditRequested: function (transactionId) { addTransaction.openForEdit(transactionId) }
        }
    }

    Component {
        id: cards
        Accounts {
            onAddAccountRequested: addAccount.openFresh()
            onAddTransactionRequested: function (accountId) { addTransaction.openFor(accountId) }
            onPayDebtRequested: function (account) { payDebt.openFor(account) }
            onDeleteRequested: function (account) { confirmDelete.openFor(account) }
            onEditRequested: function (transactionId) { addTransaction.openForEdit(transactionId) }
        }
    }

    Component {
        id: debtsSection
        Debts {
            onAddRequested: addDebt.openFresh()
            onPayRequested: function (debt, payOff) { payInstallments.openFor(debt, payOff) }
            onAutoPayRequested: function (debt) { autoPayDay.openFor(debt, "1") }
            onRescheduleRequested: function (item) { reschedule.openFor(item, "") }
        }
    }

    Component {
        id: subscriptionsSection
        Subscriptions {
            onAddRequested: addRecurring.openFresh()
            onAmountRequested: function (item) { changeAmount.openFor(item, "") }
            onStopRequested: function (item) { stopRecurring.openFor(item) }
        }
    }

    Component { id: settingsSection; Settings {} }

    Component {
        id: assetsSection
        Assets {
            onAddRequested: addAsset.openFresh()
            onSellRequested: function (holding) { sellAsset.openFor(holding) }
        }
    }

    Component {
        id: savingsSection
        Savings {
            onAddRequested: addGoal.openFresh()
            onMoveRequested: function (goal, mode) { moveSavings.openFor(goal, mode) }
            onAutoRequested: function (goal) { autoSaving.openFor(goal) }
        }
    }

    Component {
        id: toolsSection
        Tools {
            objectName: "tools"
            Component.onCompleted: {
                if (root.pendingTool.length > 0) { tool = root.pendingTool; root.pendingTool = "" }
            }
            onAddPlanItemRequested: addPlanItem.openFresh()
            onEditPlanItemRequested: function (item) { addPlanItem.openFor(item) }
            onRemovePlanItemRequested: function (item) { removePlanItem.openFor(item) }
            onEditTransactionRequested: function (transactionId) { addTransaction.openForEdit(transactionId) }
        }
    }

    AddPlanItem { id: addPlanItem; objectName: "addPlanItem" }
    RemovePlanItem { id: removePlanItem; objectName: "removePlanItem" }

    AddGoal { id: addGoal; objectName: "addGoal" }
    MoveSavings { id: moveSavings; objectName: "moveSavings" }
    AutoSaving { id: autoSaving; objectName: "autoSaving" }
    AddAsset { id: addAsset; objectName: "addAsset" }
    SellAsset { id: sellAsset; objectName: "sellAsset" }

    AddDebt { id: addDebt; objectName: "addDebt" }
    PayInstallments { id: payInstallments; objectName: "payInstallments" }
    AddRecurring { id: addRecurring; objectName: "addRecurring" }
    StopRecurring { id: stopRecurring; objectName: "stopRecurring" }
    AutoPay { id: autoPayDay; objectName: "autoPayDay" }
    Prompt {
        id: reschedule
        objectName: "reschedule"
        source: debts
        title: qsTr("Reschedule")
        subtitle: subject ? subject.title + "  ·  " + subject.amount : ""
        fieldLabel: qsTr("New date")
        fieldPlaceholder: qsTr("DD.MM.YYYY")
        onSubmitted: function (text) { debts.reschedule(subject.id, text) }
    }
    Prompt {
        id: changeAmount
        objectName: "changeAmount"
        source: recurring
        title: qsTr("Change amount")
        subtitle: subject ? subject.name + "  ·  " + qsTr("currently %1").arg(subject.amountText) : ""
        fieldLabel: qsTr("New amount (₺)")
        money: true
        fieldPlaceholder: "0,00"
        onSubmitted: function (text) { recurring.changeAmount(subject.id, text) }
    }

    AddTransaction { id: addTransaction; objectName: "addTransaction" }
    AddAccount { id: addAccount; objectName: "addAccount" }
    PayDebt { id: payDebt; objectName: "payDebt" }
    ConfirmDelete { id: confirmDelete; objectName: "confirmDelete" }

    Shortcut {
        sequence: "Ctrl+N"
        enabled: !root.dialogOpen
        onActivated: addTransaction.openFor(-1)
    }

    // Ctrl+1 to Ctrl+5 go to the sections in the order of the rail.
    Repeater {
        model: root.sections
        Item {
            required property var modelData
            required property int index
            Shortcut {
                sequence: "Ctrl+" + (index + 1)
                enabled: !root.dialogOpen
                onActivated: root.open(modelData.key)
            }
        }
    }
    Shortcut {
        sequence: "Ctrl+L"
        onActivated: auth.logout()
    }
    Shortcut {
        // Search is on the overview: go there and put the cursor in it.
        sequences: ["Ctrl+F", StandardKey.Find]
        enabled: !root.dialogOpen
        onActivated: {
            root.section = "overview"
            focusSearch.restart()
        }
    }
    Timer {
        id: focusSearch
        interval: 50
        onTriggered: {
            var box = root.findSearchBox(sectionLoader.item)
            if (box) box.input.forceActiveFocus()
        }
    }
    function findSearchBox(item) {
        if (!item) return null
        if (item.objectName === "searchBox") return item
        for (var i = 0; i < item.children.length; i++) {
            var found = findSearchBox(item.children[i])
            if (found) return found
        }
        return null
    }
    Shortcut {
        sequences: ["F1", "Ctrl+/"]
        onActivated: shortcutSheet.open()
    }

    Sheet {
        id: shortcutSheet
        objectName: "shortcutSheet"
        title: qsTr("Keyboard shortcuts")
        Repeater {
            model: [
                { keys: "Ctrl+1 … Ctrl+5", what: qsTr("Go to a section") },
                { keys: "Ctrl+N", what: qsTr("Add a transaction") },
                { keys: "Ctrl+F / Ctrl+K", what: qsTr("Search") },
                { keys: "Ctrl+L", what: qsTr("Lock") },
                { keys: "Enter", what: qsTr("Save the open form") },
                { keys: "Esc", what: qsTr("Close a form without saving") },
                { keys: "F1 / Ctrl+/", what: qsTr("Show this list") }
            ]
            Row {
                required property var modelData
                spacing: 16
                Text {
                    width: 150
                    text: modelData.keys
                    color: Theme.text
                    font.family: Theme.dataFont
                    font.pixelSize: Theme.size(13)
                }
                Text {
                    text: modelData.what
                    color: Theme.muted
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                }
            }
        }
        footer: [
            PrimaryButton { text: qsTr("Close"); onClicked: shortcutSheet.close() }
        ]
    }

    Component {
        id: pending
        Item {
            Column {
                anchors.centerIn: parent
                spacing: 8
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: {
                        for (var i = 0; i < root.sections.length; i++)
                            if (root.sections[i].key === root.section) return root.sections[i].label
                        return ""
                    }
                    color: Theme.text
                    font.family: Theme.displayFont
                    font.pixelSize: Theme.size(22)
                    font.weight: Font.Light
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: qsTr("This section is being built.")
                    color: Theme.muted
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                }
            }
        }
    }

    Connections {
        target: notices
        function onOpenRequested(section) { noticePanel.close(); root.open(section) }
    }

    Popup {
        id: noticePanel
        objectName: "noticePanel"
        x: rail.width + 8
        y: Math.max(12, root.height - height - 12)
        width: 400
        height: Math.min(root.height - 24, 560)
        padding: 0
        modal: false
        focus: true
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        onOpened: if (notices) notices.check()
        onClosed: if (notices && notices.unread > 0) notices.markAllRead()

        enter: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.medium }
                NumberAnimation { property: "x"; from: rail.width - 12; to: rail.width + 8; duration: Theme.medium; easing.type: Easing.OutCubic }
            }
        }
        exit: Transition {
            NumberAnimation { property: "opacity"; to: 0; duration: Theme.fast }
        }

        background: Rectangle {
            color: Theme.panel
            radius: Theme.radius + 2
            border.width: 1
            border.color: Theme.line
        }

        contentItem: Column {
            Item {
                width: noticePanel.width
                height: 52
                Text {
                    x: 18
                    anchors.verticalCenter: parent.verticalCenter
                    text: qsTr("Notifications")
                    color: Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(15)
                    font.weight: Font.DemiBold
                }
                Row {
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6
                    PrimaryButton {
                        compact: true; quiet: true
                        visible: notices && notices.unread > 0
                        text: qsTr("Mark all read")
                        onClicked: notices.markAllRead()
                    }
                    PrimaryButton {
                        compact: true; quiet: true
                        visible: notices && notices.items.length > 0
                        text: qsTr("Clear")
                        onClicked: notices.clearAll()
                    }
                }
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.lineSoft }
            }

            ListView {
                id: noticeList
                width: noticePanel.width
                height: noticePanel.height - 52
                clip: true
                model: notices ? notices.items : []
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                Text {
                    anchors.centerIn: parent
                    visible: noticeList.count === 0
                    width: parent.width - 48
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    text: qsTr("Nothing yet. Money coming in, automatic payments and budget limits will show here.")
                    color: Theme.faint
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                }

                delegate: AbstractButton {
                    id: notice
                    required property var modelData
                    required property int index
                    width: ListView.view.width
                    height: noticeBody.implicitHeight + 24
                    hoverEnabled: true
                    onClicked: notices.open(modelData.section)
                    Accessible.name: modelData.title + ". " + modelData.body

                    // Each row slides in, one a little after another.
                    opacity: 0
                    Component.onCompleted: arrive.start()
                    SequentialAnimation {
                        id: arrive
                        PauseAnimation { duration: Math.min(notice.index, 8) * (Theme.fast / 3) }
                        ParallelAnimation {
                            NumberAnimation { target: notice; property: "opacity"; to: 1; duration: Theme.medium }
                            NumberAnimation { target: shift; property: "x"; from: 16; to: 0; duration: Theme.medium; easing.type: Easing.OutCubic }
                        }
                    }
                    transform: Translate { id: shift }

                    background: Rectangle {
                        color: notice.hovered ? Theme.raised : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.fast } }
                        Rectangle {
                            visible: !notice.modelData.read
                            width: 3; height: parent.height - 16
                            anchors.verticalCenter: parent.verticalCenter
                            radius: 2
                            color: Theme.accent
                        }
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.lineSoft }
                    }
                    contentItem: Item {
                        Rectangle {
                            id: dot
                            x: 16
                            y: 18
                            width: 10; height: 10; radius: 5
                            color: notice.modelData.tone > 0 ? Theme.up
                                : notice.modelData.tone < 0 ? Theme.warn : Theme.accent
                        }
                        Column {
                            id: noticeBody
                            x: 38
                            y: 12
                            width: parent.width - 38 - 70
                            spacing: 3
                            Text {
                                width: parent.width
                                text: notice.modelData.title
                                color: Theme.text
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(13)
                                font.weight: notice.modelData.read ? Font.Normal : Font.DemiBold
                                wrapMode: Text.WordWrap
                            }
                            Text {
                                width: parent.width
                                visible: text.length > 0
                                text: notice.modelData.body
                                color: Theme.muted
                                font.family: Theme.uiFont
                                font.pixelSize: Theme.size(12)
                                wrapMode: Text.WordWrap
                            }
                        }
                        Text {
                            anchors.right: parent.right
                            anchors.rightMargin: 16
                            y: 13
                            text: notice.modelData.when
                            color: Theme.faint
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(11)
                        }
                    }
                }
            }
        }
    }
}
