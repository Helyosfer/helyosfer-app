import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import ".."
import "../components"
import "../dialogs"

Item {
    id: root

    // One setting: what it is on the left, its action on the right.
    component SettingRow: Item {
        id: setting
        property string title: ""
        property string detail: ""
        property bool warning: false
        default property alias actions: actionRow.data

        width: parent.width
        height: Math.max(texts.height, actionRow.height) + 24

        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }

        Column {
            id: texts
            anchors.left: parent.left
            anchors.right: actionRow.left
            anchors.rightMargin: 24
            anchors.verticalCenter: parent.verticalCenter
            spacing: 3

            Text {
                width: parent.width
                text: setting.title
                color: Theme.text
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(14)
                wrapMode: Text.WordWrap
            }
            Text {
                width: parent.width
                visible: setting.detail.length > 0
                text: setting.detail
                color: setting.warning ? Theme.warn : Theme.muted
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(12)
                lineHeight: 1.25
                wrapMode: Text.WordWrap
            }
        }

        Row {
            id: actionRow
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: 8
        }
    }

    component Section: Card {
        property string heading: ""
        default property alias rows: sectionBody.data
        width: parent.width

        Column {
            id: sectionBody
            width: parent.width

            Text {
                bottomPadding: 10
                text: heading
                color: Theme.text
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(13)
                font.weight: Font.DemiBold
            }
        }
    }

    Flickable {
        id: scroller
        anchors.fill: parent
        contentWidth: width
        contentHeight: page.implicitHeight + 48
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        Column {
            id: page
            x: 28
            y: 24
            width: Math.min(scroller.width - 56, 860)
            spacing: Theme.gap

            Text {
                text: qsTr("Settings")
                color: Theme.text
                font.family: Theme.displayFont
                font.pixelSize: Theme.size(22)
                font.weight: Font.Light
            }

            Rectangle {
                width: parent.width
                visible: settings.notice.length > 0 || settings.message.length > 0
                height: outcome.height + 24
                radius: Theme.radius
                color: Theme.raised
                border.width: 1
                border.color: settings.message.length > 0 ? Theme.down : Theme.line

                Text {
                    id: outcome
                    anchors.verticalCenter: parent.verticalCenter
                    x: 16
                    width: parent.width - 32
                    text: settings.message.length > 0 ? settings.message : settings.notice
                    color: settings.message.length > 0 ? Theme.down : Theme.text
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(13)
                    wrapMode: Text.WordWrap
                }
            }

            Section {
                heading: qsTr("Appearance")
                SettingRow {
                    title: qsTr("Dark theme")
                    detail: qsTr("Applies immediately and is remembered on this device.")
                    Toggle {
                        checked: app.dark
                        onToggled: app.toggleTheme()
                    }
                }
                SettingRow {
                    title: qsTr("Animations")
                    detail: qsTr("Turn off to make every change immediate.")
                    Toggle {
                        objectName: "motionToggle"
                        checked: app.motion
                        onToggled: app.setMotion(checked)
                    }
                }
                SettingRow {
                    title: qsTr("Language")
                    detail: qsTr("Amounts and dates are written the same way in both.")
                    Segmented {
                        objectName: "languageChoice"
                        model: app.languages
                        current: app.language
                        onChosen: function (key) { app.setLanguage(key) }
                    }
                }
                SettingRow {
                    title: qsTr("Text size")
                    detail: qsTr("Makes every text in the application larger.")
                    Segmented {
                        objectName: "textScaleChoice"
                        model: prefs.textScales
                        current: prefs.textScaleKey
                        onChosen: function (key) { prefs.chooseTextScale(key) }
                    }
                }
                SettingRow {
                    title: qsTr("Number format")
                    detail: qsTr("How amounts are written and typed. Either mark starts the decimals when you type.")
                    Segmented {
                        objectName: "numberFormatChoice"
                        model: prefs.numberFormats
                        current: prefs.numberFormat
                        onChosen: function (key) { prefs.setNumberFormat(key) }
                    }
                }
            }

            Section {
                heading: qsTr("Overview")
                SettingRow {
                    title: qsTr("Pay day")
                    detail: qsTr("The day your month starts. The overview's month, the month-end forecast and the pay-day card follow it.")
                    Field {
                        objectName: "paydayField"
                        width: 80
                        text: prefs.payday
                        placeholder: "1"
                        onAccepted: prefs.setPayday(parseInt(text) || 1)
                        input.onEditingFinished: prefs.setPayday(Math.max(1, Math.min(28, parseInt(text) || 1)))
                    }
                }
                SettingRow {
                    title: qsTr("Opens on")
                    detail: qsTr("The period the overview shows first.")
                    Segmented {
                        model: dashboard ? dashboard.periods : []
                        current: prefs.defaultPeriod
                        onChosen: function (key) { prefs.setDefaultPeriod(key) }
                    }
                }
                Repeater {
                    model: prefs.dashboardCards
                    SettingRow {
                        required property var modelData
                        required property int index
                        title: modelData.label
                        detail: index === 0 ? qsTr("Cards on the overview, in this order. Turn one off to hide it.") : ""
                        PrimaryButton {
                            compact: true; quiet: true
                            text: "↑"
                            enabled: modelData.shown && index > 0
                            Accessible.name: qsTr("Move up")
                            onClicked: prefs.moveCard(modelData.key, -1)
                        }
                        PrimaryButton {
                            compact: true; quiet: true
                            text: "↓"
                            enabled: modelData.shown && index < prefs.shownCards.length - 1
                            Accessible.name: qsTr("Move down")
                            onClicked: prefs.moveCard(modelData.key, 1)
                        }
                        Toggle {
                            checked: modelData.shown
                            Accessible.name: modelData.label
                            onToggled: prefs.showCard(modelData.key, checked)
                        }
                    }
                }
            }

            Section {
                heading: qsTr("Security")
                SettingRow {
                    title: qsTr("Password")
                    detail: qsTr("You will be asked to sign in again after changing it.")
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Change password")
                        onClicked: passwordDialog.openFresh()
                    }
                }
                SettingRow {
                    title: qsTr("Encryption key")
                    detail: settings.keyWarning.length > 0
                        ? settings.keyProtection + " — " + settings.keyWarning
                        : qsTr("Protected by %1.").arg(settings.keyProtection)
                    warning: settings.keyWarning.length > 0
                }
                SettingRow {
                    title: qsTr("Encrypt with my password")
                    detail: settings.sealed
                        ? qsTr("On. The records open only with your password on this device. If you forget it, only a backup or a recovery key brings them back.")
                        : qsTr("Off. The password locks the window; Windows protects the key. Turn on so that the records cannot be opened without your password, even by someone signed in to your Windows account.")
                    warning: !settings.sealed
                    PrimaryButton {
                        objectName: "sealButton"
                        compact: true; quiet: true
                        text: settings.sealed ? qsTr("Turn off") : qsTr("Turn on")
                        enabled: !settings.busy
                        onClicked: sealPrompt.openFor({ enable: !settings.sealed }, "")
                    }
                }
                SettingRow {
                    title: qsTr("Lock automatically")
                    detail: qsTr("Locks Helyosfer when it has not been used for a while.")
                    Choice {
                        objectName: "autoLockChoice"
                        width: 180
                        model: prefs.autoLockOptions
                        Component.onCompleted: select(prefs.autoLockMinutes)
                        onCurrentKeyChanged: if (currentKey !== undefined && currentKey !== prefs.autoLockMinutes) prefs.setAutoLockMinutes(currentKey)
                    }
                }
                SettingRow {
                    title: qsTr("Lock when minimized")
                    detail: qsTr("Locks as soon as the window is minimized or Windows is locked.")
                    Toggle {
                        checked: prefs.lockOnMinimize
                        onToggled: prefs.setLockOnMinimize(checked)
                    }
                }
            }

            Section {
                heading: qsTr("Notifications")
                SettingRow {
                    title: qsTr("Notify me")
                    detail: qsTr("Money coming in, automatic payments, large spending and budget limits appear behind the bell, and as Windows notifications.")
                    Toggle {
                        objectName: "notifyToggle"
                        checked: prefs.notifications.on
                        onToggled: prefs.setNotify("on", checked)
                    }
                }
                Repeater {
                    model: [
                        { key: "income", title: qsTr("Money coming in"), detail: qsTr("Salary and every other income.") },
                        { key: "automatic", title: qsTr("Automatic payments"), detail: qsTr("Recurring payments and installments taken by themselves.") },
                        { key: "budget", title: qsTr("Budget limits"), detail: qsTr("When a category reaches its warning level, and when it passes its plan.") },
                        { key: "desktop", title: qsTr("Windows notifications"), detail: qsTr("Also show them in the corner of the screen, even while Helyosfer is in the background.") },
                        { key: "amounts", title: qsTr("Show amounts"), detail: qsTr("Turn off so that a notification on the screen does not show figures.") }
                    ]
                    SettingRow {
                        required property var modelData
                        visible: prefs.notifications.on
                        title: modelData.title
                        detail: modelData.detail
                        Toggle {
                            checked: prefs.notifications[modelData.key]
                            Accessible.name: modelData.title
                            onToggled: prefs.setNotify(modelData.key, checked)
                        }
                    }
                }
                SettingRow {
                    visible: prefs.notifications.on
                    title: qsTr("Large spending")
                    detail: qsTr("A notification for any single spending of at least this much.")
                    Toggle {
                        checked: prefs.notifications.large
                        Accessible.name: qsTr("Large spending")
                        onToggled: prefs.setNotify("large", checked)
                    }
                    Field {
                        width: 110
                        money: true
                        text: prefs.notifications.largeAmount
                        input.onEditingFinished: prefs.setLargeAmount(text)
                    }
                }
                SettingRow {
                    visible: prefs.notifications.on
                    title: qsTr("Summary")
                    detail: qsTr("What came in and went out: each evening for the day, or each Monday for the week before.")
                    Segmented {
                        model: prefs.summaryKinds
                        current: prefs.notifications.summary
                        onChosen: function (key) { prefs.setSummary(key) }
                    }
                }
                SettingRow {
                    visible: notices && notices.trayAvailable
                    title: qsTr("Keep running in the tray")
                    detail: qsTr("Closing the window leaves Helyosfer in the notification area, so notifications still arrive. Quit from its tray menu.")
                    Toggle {
                        checked: prefs.closeToTray
                        onToggled: prefs.setCloseToTray(checked)
                    }
                }
                SettingRow {
                    visible: prefs.canStartWithWindows
                    title: qsTr("Start with Windows")
                    detail: qsTr("Helyosfer starts in the tray when you sign in to Windows.")
                    Toggle {
                        checked: prefs.startWithWindows
                        onToggled: prefs.setStartWithWindows(checked)
                    }
                }
            }

            Section {
                heading: qsTr("Reminders")
                SettingRow {
                    title: qsTr("Remind me of what falls due")
                    detail: qsTr("A notice when Helyosfer opens, and while it is open, for payments, card statements and goals falling behind.")
                    Toggle {
                        objectName: "remindersToggle"
                        checked: prefs.reminders
                        onToggled: prefs.setReminders(checked)
                    }
                }
                SettingRow {
                    title: qsTr("How many days before")
                    visible: prefs.reminders
                    Field {
                        width: 80
                        text: prefs.reminderDays
                        placeholder: "3"
                        input.onEditingFinished: prefs.setReminderDays(Math.max(0, Math.min(14, parseInt(text) || 0)))
                    }
                }
            }

            Section {
                heading: qsTr("Investments and planning")
                SettingRow {
                    title: qsTr("Gold in a coin (grams of 24 carat)")
                    detail: qsTr("Quarter, half and full coins are priced at the gram price times these. Change them to match what your jeweller pays.")
                    Field {
                        width: 70; label: qsTr("Quarter")
                        text: prefs.goldMultipliers["GOLD-CEYREK"] || ""
                        input.onEditingFinished: prefs.setGoldMultiplier("GOLD-CEYREK", text)
                    }
                    Field {
                        width: 70; label: qsTr("Half")
                        text: prefs.goldMultipliers["GOLD-YARIM"] || ""
                        input.onEditingFinished: prefs.setGoldMultiplier("GOLD-YARIM", text)
                    }
                    Field {
                        width: 70; label: qsTr("Full")
                        text: prefs.goldMultipliers["GOLD-TAM"] || ""
                        input.onEditingFinished: prefs.setGoldMultiplier("GOLD-TAM", text)
                    }
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Reset")
                        onClicked: prefs.resetGoldMultipliers()
                    }
                }
                SettingRow {
                    title: qsTr("Yearly inflation (%)")
                    detail: qsTr("For the real return of your assets: what they would have to be worth just to keep up with prices. Use the latest TÜFE figure, or leave empty to turn it off.")
                    Field {
                        width: 90
                        text: prefs.inflationText
                        placeholder: "0"
                        input.onEditingFinished: prefs.setInflation(text)
                    }
                }
                SettingRow {
                    title: qsTr("Carry unused budget over")
                    detail: qsTr("What is left of a category's plan is added to the next month's plan, and an overspend is taken from it.")
                    Toggle {
                        checked: prefs.budgetRollover
                        onToggled: prefs.setBudgetRollover(checked)
                    }
                }
                Notice {
                    width: parent.width
                    text: prefs.message
                }
            }

            Section {
                heading: qsTr("Backup")
                SettingRow {
                    title: qsTr("Create a backup")
                    detail: qsTr("One encrypted file with your records, the encryption key and your settings. It is protected by a separate backup password.")
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Create backup")
                        onClicked: backupDialog.openFresh()
                    }
                }
                SettingRow {
                    title: qsTr("Restore from a backup")
                    detail: qsTr("Replaces everything on this device with the backup's contents. A safety copy of the current state is kept next to your data.")
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Restore")
                        enabled: !settings.busy
                        onClicked: restoreFile.open()
                    }
                }
                SettingRow {
                    title: qsTr("Scheduled backups")
                    detail: prefs.backupInterval === "off" || !settings.autoBackupReady
                        ? qsTr("Off. Turn on to have a backup taken by itself, into a folder you choose, keeping the newest ones.")
                        : qsTr("%1, into %2, keeping the newest %3. Last one: %4.")
                            .arg(prefs.backupIntervals.filter(function (o) { return o.key === prefs.backupInterval })[0].label)
                            .arg(prefs.backupFolder).arg(prefs.backupKeep)
                            .arg(prefs.lastBackup.length ? prefs.lastBackup.replace("T", " ") : "—")
                    PrimaryButton {
                        compact: true; quiet: true
                        visible: prefs.backupInterval !== "off" && settings.autoBackupReady
                        text: qsTr("Back up now")
                        enabled: !settings.busy
                        onClicked: settings.backupNow()
                    }
                    PrimaryButton {
                        compact: true; quiet: true
                        text: prefs.backupInterval !== "off" && settings.autoBackupReady
                            ? qsTr("Turn off") : qsTr("Set up")
                        enabled: !settings.busy
                        onClicked: prefs.backupInterval !== "off" && settings.autoBackupReady
                            ? settings.disableAutoBackup() : autoBackupDialog.openFresh()
                    }
                }
                SettingRow {
                    title: qsTr("Recovery key")
                    detail: qsTr("A small file that opens your records if Windows is reinstalled or you move to a new computer without a backup. Keep it away from this computer.")
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Save recovery key")
                        enabled: !settings.busy
                        onClicked: recoveryDialog.openFresh()
                    }
                }
                SettingRow {
                    title: qsTr("Copies kept by Helyosfer")
                    detail: settings.keptCopies.length === 0
                        ? qsTr("None yet. Helyosfer keeps a copy before a restore, before an update and on each scheduled backup.")
                        : qsTr("Made by Helyosfer before a restore, before an update, and on schedule. Newest first.")
                    Component.onCompleted: settings.refreshCopies()
                }
                Repeater {
                    model: settings.keptCopies
                    SettingRow {
                        required property var modelData
                        title: modelData.label + "  ·  " + modelData.when
                        detail: modelData.path + "  ·  " + modelData.size
                        PrimaryButton {
                            compact: true; quiet: true
                            text: qsTr("Restore")
                            enabled: !settings.busy
                            onClicked: modelData.needsPassword
                                ? restorePrompt.openFor({ file: modelData.path }, "")
                                : copyPrompt.openFor({ file: modelData.path }, "")
                        }
                    }
                }
            }

            Section {
                heading: qsTr("Import and export")
                SettingRow {
                    title: qsTr("Export to CSV")
                    detail: qsTr("Transactions, assets, debts and recurring payments in one spreadsheet file. The file is not encrypted.")
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Export")
                        enabled: !settings.busy
                        onClicked: exportFile.open()
                    }
                }
                SettingRow {
                    title: qsTr("Import transactions from CSV")
                    detail: qsTr("Adds the transactions in a CSV file to one of your accounts. Rows that cannot be read are skipped.")
                    PrimaryButton {
                        compact: true; quiet: true
                        text: qsTr("Import")
                        enabled: !settings.busy
                        onClicked: importFile.open()
                    }
                }
            }

            Section {
                id: categorySection
                heading: qsTr("Categories")
                property string kind: "expense"

                Component.onCompleted: categories.refresh()

                Item {
                    width: parent.width
                    height: kindChoice.height + 12

                    Text {
                        anchors.verticalCenter: kindChoice.verticalCenter
                        width: parent.width - kindChoice.width - 24
                        text: qsTr("Essential categories are counted as needs in summaries and the health score; the rest as extras.")
                        color: Theme.muted
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                        wrapMode: Text.WordWrap
                    }
                    Segmented {
                        id: kindChoice
                        anchors.right: parent.right
                        model: [{ key: "expense", label: qsTr("Spending") }, { key: "income", label: qsTr("Income") }]
                        current: categorySection.kind
                        onChosen: function (key) { categorySection.kind = key }
                    }
                }

                // Only the visible rows exist; the list scrolls on its own.
                ListView {
                    width: parent.width
                    height: 264
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar {}
                    model: categories.items.filter(function (item) { return item.kind === categorySection.kind })

                    delegate: Item {
                        id: categoryRow
                        required property var modelData
                        width: ListView.view.width
                        height: 44

                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                        // The category's color: click to go to the next one.
                        AbstractButton {
                            id: swatch
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            width: 18; height: 18
                            Accessible.name: qsTr("Change color")
                            ToolTip.visible: hovered
                            ToolTip.text: qsTr("Change color")
                            onClicked: {
                                var list = categories.colors
                                var next = list[(list.indexOf(categoryRow.modelData.color) + 1) % list.length]
                                categories.setColor(categoryRow.modelData.key, next)
                            }
                            background: Rectangle {
                                radius: 9
                                color: categoryRow.modelData.color.length ? categoryRow.modelData.color : "transparent"
                                border.width: 1
                                border.color: Theme.fieldLine
                            }
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.left: swatch.right
                            anchors.leftMargin: 10
                            anchors.right: own.left
                            anchors.rightMargin: 16
                            text: categoryRow.modelData.name
                            color: Theme.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(13)
                            elide: Text.ElideRight
                        }
                        Row {
                            id: own
                            anchors.right: essential.left
                            anchors.rightMargin: 20
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 8
                            visible: categoryRow.modelData.editable

                            PrimaryButton {
                                quiet: true
                                compact: true
                                text: qsTr("Rename")
                                onClicked: renamePrompt.openFor(categoryRow.modelData, categoryRow.modelData.name)
                            }
                            PrimaryButton {
                                quiet: true
                                danger: true
                                compact: true
                                text: qsTr("Remove")
                                enabled: !categories.busy
                                onClicked: {
                                    if (categoryRow.modelData.inUse) moveDialog.openFor(categoryRow.modelData)
                                    else categories.remove(categoryRow.modelData.key)
                                }
                            }
                        }
                        Toggle {
                            id: essential
                            anchors.right: inInsights.left
                            anchors.rightMargin: 14
                            anchors.verticalCenter: parent.verticalCenter
                            text: qsTr("Essential")
                            checked: categoryRow.modelData.essential
                            onToggled: categories.setEssential(categoryRow.modelData.key, checked)
                        }
                        // Off for a category that would skew the score and
                        // forecast (a one-off, a business expense).
                        Toggle {
                            id: inInsights
                            anchors.right: parent.right
                            anchors.rightMargin: 14
                            anchors.verticalCenter: parent.verticalCenter
                            text: qsTr("In insights")
                            checked: prefs.insightExcluded.indexOf(categoryRow.modelData.key) < 0
                            onToggled: prefs.setInsightExcluded(categoryRow.modelData.key, !checked)
                        }
                    }
                }

                Item {
                    width: parent.width
                    height: newCategory.height + 20

                    Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }

                    Row {
                        anchors.bottom: parent.bottom
                        spacing: 12

                        Field {
                            id: newCategory
                            width: 260
                            label: categorySection.kind === "income" ? qsTr("New income category") : qsTr("New spending category")
                            placeholder: qsTr("Name")
                            onAccepted: categories.add(categorySection.kind, text, newEssential.checked)
                        }
                        Item {
                            width: newEssential.width
                            height: newCategory.height
                            Toggle {
                                id: newEssential
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 10
                                text: qsTr("Essential")
                            }
                        }
                        Item {
                            width: addCategory.width
                            height: newCategory.height
                            PrimaryButton {
                                id: addCategory
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 2
                                quiet: true
                                text: qsTr("Add category")
                                enabled: !categories.busy && newCategory.text.trim().length > 0
                                onClicked: categories.add(categorySection.kind, newCategory.text, newEssential.checked)
                            }
                        }
                    }
                }

                // -- the user's own keyword rules ------------------------------
                Text {
                    topPadding: 16
                    bottomPadding: 6
                    width: parent.width
                    text: qsTr("Rules: a word in a quick-add line or a bank statement row puts it in a category. Yours are tried before Helyosfer's own guesses.")
                    color: Theme.muted
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.size(12)
                    wrapMode: Text.WordWrap
                }
                Repeater {
                    model: categories.rules.filter(function (rule) { return rule.kind === categorySection.kind })
                    Item {
                        required property var modelData
                        width: parent.width
                        height: 40
                        Rectangle { width: parent.width; height: 1; color: Theme.lineSoft }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            text: "“" + modelData.keyword + "”  →  " + modelData.category
                            color: Theme.text
                            font.family: Theme.uiFont
                            font.pixelSize: Theme.size(13)
                        }
                        PrimaryButton {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            quiet: true; danger: true; compact: true
                            text: qsTr("Remove")
                            onClicked: categories.removeRule(modelData.id)
                        }
                    }
                }
                Row {
                    spacing: 12
                    Field {
                        id: ruleWord
                        objectName: "ruleWord"
                        width: 200
                        label: qsTr("When the text has")
                        placeholder: "migros"
                        onAccepted: categories.addRule(text, ruleCategory.currentKey === undefined ? "" : ruleCategory.currentKey)
                    }
                    Choice {
                        id: ruleCategory
                        width: 220
                        label: qsTr("File it under")
                        model: categories.items.filter(function (item) { return item.kind === categorySection.kind })
                            .map(function (item) { return { key: item.key, label: item.name } })
                    }
                    Item {
                        width: addRule.width
                        height: ruleWord.height
                        PrimaryButton {
                            id: addRule
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 2
                            quiet: true
                            text: qsTr("Add rule")
                            enabled: !categories.busy && ruleWord.text.trim().length > 0
                            onClicked: categories.addRule(ruleWord.text, ruleCategory.currentKey === undefined ? "" : ruleCategory.currentKey)
                        }
                    }
                }

                Connections {
                    target: categories
                    function onSaved() { newCategory.text = ""; ruleWord.text = "" }
                }

                Notice {
                    width: parent.width
                    text: categories.message
                }
            }

            Section {
                heading: qsTr("Danger zone")
                SettingRow {
                    title: qsTr("Delete all data")
                    detail: qsTr("Erases every account, transaction, debt and setting, and your password. This cannot be undone; create a backup first.")
                    PrimaryButton {
                        compact: true; quiet: true; danger: true
                        text: qsTr("Delete everything")
                        onClicked: resetDialog.openFor(null, "")
                    }
                }
            }

            Section {
                heading: qsTr("About")
                SettingRow {
                    title: "Helyosfer " + app.version
                    detail: qsTr("Questions, feedback and bug reports: %1").arg(settings.projectUrl)
                        + "  ·  " + settings.contactEmail
                }
                SettingRow {
                    title: qsTr("Where your data is kept")
                    detail: settings.dataFolder
                }
            }
        }
    }

    // -- Dialogs --------------------------------------------------------------
    Sheet {
        id: passwordDialog
        objectName: "passwordDialog"
        title: qsTr("Change password")

        function openFresh() {
            current.text = ""; next.text = ""; again.text = ""
            settings.clearMessage()
            open()
            current.input.forceActiveFocus()
        }
        function submit() { settings.changePassword(current.text, next.text, again.text) }

        Connections {
            target: settings
            function onSaved() { if (passwordDialog.visible) passwordDialog.close() }
        }

        Field {
            id: current
            width: parent.width
            label: qsTr("Current password")
            echoMode: TextInput.Password
            onAccepted: next.input.forceActiveFocus()
        }
        Field {
            id: next
            width: parent.width
            label: qsTr("New password")
            echoMode: TextInput.Password
            onAccepted: again.input.forceActiveFocus()
        }
        Field {
            id: again
            width: parent.width
            label: qsTr("Repeat new password")
            echoMode: TextInput.Password
            onAccepted: passwordDialog.submit()
        }
        Notice {
            width: parent.width
            problem: false
            visible: settings.message.length === 0
            text: qsTr("At least 12 characters, with upper and lower case letters, a digit and a symbol.")
        }
        Notice { width: parent.width; text: settings.message }

        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: passwordDialog.close() },
            PrimaryButton {
                text: settings.busy ? qsTr("Saving…") : qsTr("Change password")
                enabled: !settings.busy
                onClicked: passwordDialog.submit()
            }
        ]
    }

    Sheet {
        id: backupDialog
        objectName: "backupDialog"
        title: qsTr("Create a backup")
        subtitle: qsTr("Choose a password for this backup file. It is separate from your sign-in password and cannot be recovered.")

        function openFresh() {
            phrase.text = ""; phraseAgain.text = ""
            settings.clearMessage()
            open()
            phrase.input.forceActiveFocus()
        }

        Connections {
            target: settings
            function onSaved() { if (backupDialog.visible) backupDialog.close() }
        }

        Field {
            id: phrase
            width: parent.width
            label: qsTr("Backup password (at least 12 characters)")
            echoMode: TextInput.Password
            onAccepted: phraseAgain.input.forceActiveFocus()
        }
        Field {
            id: phraseAgain
            width: parent.width
            label: qsTr("Repeat backup password")
            echoMode: TextInput.Password
        }
        Notice { width: parent.width; text: settings.message }

        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: backupDialog.close() },
            PrimaryButton {
                text: settings.busy ? qsTr("Creating…") : qsTr("Choose where to save")
                enabled: !settings.busy && phrase.text.length > 0
                onClicked: backupFile.open()
            }
        ]
    }

    Sheet {
        id: autoBackupDialog
        objectName: "autoBackupDialog"
        title: qsTr("Scheduled backups")
        subtitle: qsTr("Choose how often, where, and a backup password. The password is kept on this device so later backups need no typing; write it down, as restoring on another computer needs it.")
        property string folder: ""

        function openFresh() {
            autoPhrase.text = ""; autoPhraseAgain.text = ""
            folder = prefs.backupFolder.length ? prefs.backupFolder : settings.defaultBackupFolder
            interval.select(prefs.backupInterval === "off" ? "weekly" : prefs.backupInterval)
            keep.text = prefs.backupKeep
            settings.clearMessage()
            open()
        }

        Connections {
            target: settings
            function onSaved() { if (autoBackupDialog.visible) autoBackupDialog.close() }
        }

        Row {
            width: parent.width
            spacing: 12
            Choice {
                id: interval
                width: (parent.width - 12) * 0.6
                label: qsTr("How often")
                model: prefs.backupIntervals.filter(function (o) { return o.key !== "off" })
            }
            Field {
                id: keep
                width: (parent.width - 12) * 0.4
                label: qsTr("Keep the newest")
                placeholder: "5"
            }
        }
        Row {
            width: parent.width
            spacing: 12
            Text {
                width: parent.width - chooseFolder.width - 12
                anchors.verticalCenter: parent.verticalCenter
                text: autoBackupDialog.folder
                color: Theme.muted
                font.family: Theme.uiFont
                font.pixelSize: Theme.size(12)
                elide: Text.ElideMiddle
            }
            PrimaryButton {
                id: chooseFolder
                compact: true; quiet: true
                text: qsTr("Choose folder")
                onClicked: backupFolderDialog.open()
            }
        }
        Field {
            id: autoPhrase
            width: parent.width
            label: qsTr("Backup password (at least 12 characters)")
            echoMode: TextInput.Password
            onAccepted: autoPhraseAgain.input.forceActiveFocus()
        }
        Field {
            id: autoPhraseAgain
            width: parent.width
            label: qsTr("Repeat backup password")
            echoMode: TextInput.Password
        }
        Notice { width: parent.width; text: settings.message }

        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: autoBackupDialog.close() },
            PrimaryButton {
                text: settings.busy ? qsTr("Creating…") : qsTr("Turn on")
                enabled: !settings.busy && autoPhrase.text.length > 0
                onClicked: settings.enableAutoBackup(
                    interval.currentKey === undefined ? "weekly" : interval.currentKey,
                    autoBackupDialog.folder, parseInt(keep.text) || 5,
                    autoPhrase.text, autoPhraseAgain.text)
            }
        ]
    }

    FolderDialog {
        id: backupFolderDialog
        title: qsTr("Choose folder")
        onAccepted: autoBackupDialog.folder = selectedFolder.toString().replace(/^file:\/\/\/?/, Qt.platform.os === "windows" ? "" : "/")
    }

    Sheet {
        id: recoveryDialog
        objectName: "recoveryDialog"
        title: qsTr("Save recovery key")
        subtitle: qsTr("Choose a password for the recovery key file. Without both, it cannot be used; keep them apart from this computer.")

        function openFresh() {
            recoveryPhrase.text = ""; recoveryPhraseAgain.text = ""
            settings.clearMessage()
            open()
        }

        Connections {
            target: settings
            function onSaved() { if (recoveryDialog.visible) recoveryDialog.close() }
        }

        Field {
            id: recoveryPhrase
            width: parent.width
            label: qsTr("Password (at least 12 characters)")
            echoMode: TextInput.Password
            onAccepted: recoveryPhraseAgain.input.forceActiveFocus()
        }
        Field {
            id: recoveryPhraseAgain
            width: parent.width
            label: qsTr("Repeat password")
            echoMode: TextInput.Password
        }
        Notice { width: parent.width; text: settings.message }

        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: recoveryDialog.close() },
            PrimaryButton {
                text: settings.busy ? qsTr("Creating…") : qsTr("Choose where to save")
                enabled: !settings.busy && recoveryPhrase.text.length > 0
                onClicked: recoveryFile.open()
            }
        ]
    }

    FileDialog {
        id: recoveryFile
        title: qsTr("Save recovery key")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("Helyosfer recovery key") + " (*.helyosfer-key)"]
        defaultSuffix: "helyosfer-key"
        onAccepted: settings.exportRecoveryPackage(selectedFile, recoveryPhrase.text, recoveryPhraseAgain.text)
    }

    Prompt {
        id: copyPrompt
        objectName: "copyPrompt"
        source: settings
        asksText: false
        title: qsTr("Go back to this copy?")
        subtitle: qsTr("The records are replaced with the copy taken before the update; the current ones are kept as another copy. Helyosfer then closes so it can start again.")
        danger: true
        confirmText: qsTr("Restore")
        onSubmitted: function (_text) { settings.restoreDatabaseCopy(subject.file) }
    }

    FileDialog {
        id: backupFile
        title: qsTr("Save backup")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("Helyosfer backup") + " (*" + settings.backupSuffix + ")"]
        defaultSuffix: settings.backupSuffix.substring(1)
        onAccepted: settings.createBackup(selectedFile, phrase.text, phraseAgain.text)
    }

    FileDialog {
        id: restoreFile
        title: qsTr("Choose a backup to restore")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("Helyosfer backup") + " (*" + settings.backupSuffix + ")", qsTr("All files") + " (*)"]
        onAccepted: restorePrompt.openFor({ file: selectedFile.toString() }, "")
    }

    Sheet {
        id: moveDialog
        objectName: "moveDialog"
        property var subject: null
        title: subject ? qsTr("Remove %1?").arg(subject.name) : ""
        subtitle: qsTr("Transactions, plan items and recurring payments are filed under it. Choose the category that takes them over.")

        function openFor(item) {
            subject = item
            categories.clearMessage()
            successor.select("")
            open()
        }

        Connections {
            target: categories
            function onSaved() { if (moveDialog.visible) moveDialog.close() }
        }

        Choice {
            id: successor
            width: parent.width
            label: qsTr("Move its records to")
            placeholder: qsTr("Choose a category")
            model: moveDialog.subject
                ? (transactions.categoryRevision, transactions.categories(moveDialog.subject.kind)).filter(
                      function (option) { return option.key !== moveDialog.subject.key })
                : []
        }
        Notice { width: parent.width; text: categories.message }

        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: moveDialog.close() },
            PrimaryButton {
                quiet: true
                danger: true
                text: categories.busy ? qsTr("Working…") : qsTr("Move and remove")
                enabled: !categories.busy
                onClicked: categories.removeAndMove(
                    moveDialog.subject.key,
                    successor.currentKey === undefined ? "" : successor.currentKey)
            }
        ]
    }

    Prompt {
        id: renamePrompt
        objectName: "renamePrompt"
        source: categories
        title: qsTr("Rename category")
        subtitle: qsTr("Everything filed under it moves to the new name.")
        fieldLabel: qsTr("Name")
        onSubmitted: function (text) { categories.rename(subject.key, text) }
    }

    Prompt {
        id: restorePrompt
        objectName: "restorePrompt"
        source: settings
        title: qsTr("Restore this backup?")
        subtitle: qsTr("Everything on this device is replaced, then Helyosfer closes so it can start from the restored data.")
        fieldLabel: qsTr("Backup password")
        secret: true
        danger: true
        confirmText: qsTr("Restore")
        onSubmitted: function (text) { settings.restoreBackup(subject.file, text) }
    }

    FileDialog {
        id: exportFile
        title: qsTr("Export to CSV")
        fileMode: FileDialog.SaveFile
        nameFilters: ["CSV (*.csv)"]
        defaultSuffix: "csv"
        onAccepted: settings.exportCsv(selectedFile)
    }

    FileDialog {
        id: importFile
        title: qsTr("Choose a CSV file")
        fileMode: FileDialog.OpenFile
        nameFilters: ["CSV (*.csv)", qsTr("All files") + " (*)"]
        onAccepted: importDialog.openFor(selectedFile.toString())
    }

    Sheet {
        id: importDialog
        objectName: "importDialog"
        property string file: ""
        // -1: decided by the account; 0/1: the user's choice.
        property int flip: -1
        width: Math.min(760, parent ? parent.width - 48 : 760)
        title: qsTr("Import transactions")
        subtitle: qsTr("Each row is added as a transaction with its original date and changes the account's balance. Check the rows below before importing.")

        function openFor(url) {
            file = url
            flip = -1
            settings.clearMessage()
            if (accounts.options.length === 1) target.select(accounts.options[0].key)
            else target.select(-1)
            open()
            refresh()
        }
        function column(choice) { return choice.currentKey === undefined ? -2 : choice.currentKey }
        function refresh() {
            if (target.currentKey === undefined || target.currentKey < 0) return
            settings.previewCsv(file, target.currentKey, flip,
                                column(dateColumn), column(amountColumn), column(textColumn))
        }

        Connections {
            target: settings
            function onSaved() { if (importDialog.visible) importDialog.close() }
            function onPreviewChanged() {
                var p = settings.csvPreview
                if (p.headers === undefined) return
                dateColumn.select(p.dateCol)
                amountColumn.select(p.amountCol)
                textColumn.select(p.textCol)
                if (importDialog.flip < 0) flipToggle.checked = p.flip
            }
        }

        Choice {
            id: target
            width: parent.width
            label: qsTr("Add to account")
            placeholder: qsTr("Choose an account")
            model: accounts.options
            onActivated: importDialog.refresh()
        }

        Row {
            width: parent.width
            spacing: 12
            visible: settings.csvPreview.headers !== undefined
            Choice {
                id: dateColumn
                width: (parent.width - 24) / 3
                label: qsTr("Date column")
                model: settings.csvPreview.headers || []
                onActivated: importDialog.refresh()
            }
            Choice {
                id: amountColumn
                width: (parent.width - 24) / 3
                label: qsTr("Amount column")
                model: settings.csvPreview.headers || []
                onActivated: importDialog.refresh()
            }
            Choice {
                id: textColumn
                width: (parent.width - 24) / 3
                label: qsTr("Description column")
                model: settings.csvPreview.headers || []
                onActivated: importDialog.refresh()
            }
        }

        Toggle {
            id: flipToggle
            visible: settings.csvPreview.headers !== undefined
            text: qsTr("Purchases are listed as positive amounts (a card statement)")
            onToggled: { importDialog.flip = checked ? 1 : 0; importDialog.refresh() }
        }

        Text {
            width: parent.width
            visible: (settings.csvPreview.summary || "").length > 0
            text: settings.csvPreview.summary || ""
            color: Theme.text
            font.family: Theme.uiFont
            font.pixelSize: Theme.size(13)
            wrapMode: Text.WordWrap
        }

        Column {
            width: parent.width
            Repeater {
                model: settings.csvPreview.rows || []
                Item {
                    required property var modelData
                    width: parent.width
                    height: 26
                    opacity: modelData.duplicate ? 0.45 : 1
                    Text {
                        id: previewDate
                        width: 100
                        text: modelData.date
                        color: Theme.muted
                        font.family: Theme.dataFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        anchors.left: previewDate.right
                        width: parent.width - 100 - 300
                        text: modelData.text + (modelData.duplicate ? "  ·  " + qsTr("already in the account") : "")
                        color: Theme.text
                        elide: Text.ElideRight
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        anchors.right: previewAmount.left
                        anchors.rightMargin: 12
                        width: 160
                        text: modelData.category
                        color: Theme.muted
                        elide: Text.ElideRight
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.size(12)
                    }
                    Text {
                        id: previewAmount
                        anchors.right: parent.right
                        width: 120
                        horizontalAlignment: Text.AlignRight
                        text: modelData.amount
                        color: modelData.income ? Theme.up : Theme.text
                        font.family: Theme.dataFont
                        font.pixelSize: Theme.size(12)
                    }
                }
            }
        }

        Notice { width: parent.width; text: settings.message }

        footer: [
            PrimaryButton { quiet: true; text: qsTr("Cancel"); onClicked: importDialog.close() },
            PrimaryButton {
                text: settings.busy ? qsTr("Importing…") : qsTr("Import")
                enabled: !settings.busy
                onClicked: settings.importCsvWith(importDialog.file,
                    target.currentKey === undefined ? -1 : target.currentKey,
                    importDialog.flip, importDialog.column(dateColumn),
                    importDialog.column(amountColumn), importDialog.column(textColumn))
            }
        ]
    }

    Prompt {
        id: resetDialog
        objectName: "resetDialog"
        source: settings
        title: qsTr("Delete all data?")
        subtitle: qsTr("Every account, transaction, debt, recurring payment and your password are erased from this device. This cannot be undone.")
        fieldLabel: qsTr("Type %1 to confirm").arg(settings.confirmationWord)
        danger: true
        confirmText: qsTr("Delete everything")
        onSubmitted: function (text) { settings.resetAll(text) }
    }

    Prompt {
        id: sealPrompt
        objectName: "sealPrompt"
        source: settings
        title: subject && subject.enable ? qsTr("Encrypt your records with your password?")
                                         : qsTr("Stop encrypting with your password?")
        subtitle: subject && subject.enable
            ? qsTr("From now on the records can only be opened with your password. If you forget it, there is no way back except a backup or a recovery key; save one first.")
            : qsTr("The records will again open on this Windows account without your password.")
        fieldLabel: qsTr("Your password")
        secret: true
        danger: subject ? subject.enable : false
        confirmText: subject && subject.enable ? qsTr("Turn on") : qsTr("Turn off")
        onSubmitted: function (text) { settings.setSealed(subject.enable, text) }
    }
}
