import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import ".."
import "../components"
import "../dialogs"

// Shown instead of the application when startup had to stop. It depends on
// nothing but fixed text, so it can stand up even when the profile cannot.
AuthFrame {
    title: app.failureTitle
    subtitle: app.failureMessage

    Notice {
        width: parent.width
        problem: false
        text: app.failureNote
    }

    // The key that opens the records may be gone (Windows reinstalled, a
    // new computer); a saved recovery key brings it back.
    PrimaryButton {
        objectName: "useRecoveryKey"
        visible: recovery !== null && app.failureRecoverable
        quiet: true
        text: qsTr("Use a recovery key")
        onClicked: recoveryFile.open()
    }

    PrimaryButton {
        text: qsTr("Close")
        onClicked: Qt.quit()
    }

    FileDialog {
        id: recoveryFile
        title: qsTr("Choose your recovery key")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("Helyosfer recovery key") + " (*.helyosfer-key)", qsTr("All files") + " (*)"]
        onAccepted: keyPrompt.openFor({ file: selectedFile.toString() }, "")
    }

    Prompt {
        id: keyPrompt
        source: recovery
        title: qsTr("Use this recovery key?")
        subtitle: qsTr("Its password is the one chosen when it was saved.")
        fieldLabel: qsTr("Password")
        secret: true
        confirmText: qsTr("Use it")
        onSubmitted: function (text) { recovery.importKey(subject.file, text) }
    }
}
