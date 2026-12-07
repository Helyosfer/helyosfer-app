"""Controller for the settings screen: password, backups, CSV and reset."""

from __future__ import annotations

import os

from PySide6.QtCore import Property, QUrl, Signal, Slot

import database.db

from app.accounts import FormError, _Mutating
from app.controllers import format_amount
from app.language import later, say
from services.background_task_manager import BackgroundTaskManager
from utils.logging_config import get_logger

BACKUP_SUFFIX = ".helyosfer-backup"
RECOVERY_SUFFIX = ".helyosfer-key"
CONTACT_EMAIL = "cakirgozmehmetc@proton.me"
PROJECT_URL = "github.com/Helyosfer/helyosfer-app"
_CONFIRMATION = later("DELETE")
UNWRITABLE = later("The file could not be saved there. Choose another location.")
UNREADABLE_CSV = later("This file could not be read. Choose a CSV file exported from Helyosfer.")


def local_path(url: str, suffix: str = "") -> str:
    """A file dialog's URL as a local path, with `suffix` ensured."""
    path = QUrl(url).toLocalFile() if "://" in (url or "") else (url or "")
    if not path:
        raise FormError(say("Choose a file first."))
    if suffix and not path.lower().endswith(suffix):
        path += suffix
    return path


class SettingsController(_Mutating):
    noticeChanged = Signal()
    passwordChanged = Signal()
    restored = Signal()
    wiped = Signal()

    def __init__(self, auth, store, tasks: BackgroundTaskManager, parent=None):
        super().__init__(tasks, parent)
        self._auth = auth
        self._store = store
        self._notice = ""

    # -- state ---------------------------------------------------------------
    @Property(str, notify=noticeChanged)
    def notice(self):
        """The outcome of the last successful action."""
        return self._notice

    def _set_notice(self, text: str) -> None:
        if text != self._notice:
            self._notice = text
            self.noticeChanged.emit()

    @Property(str, constant=True)
    def keyProtection(self):
        from utils.crypto import key_protection_status

        status = key_protection_status()
        return status.method

    @Property(str, constant=True)
    def keyWarning(self):
        from utils.crypto import key_protection_status

        status = key_protection_status()
        return "" if status.secure_store else (status.warning or "")

    @Property(str, constant=True)
    def dataFolder(self):
        from utils.app_paths import data_dir

        return data_dir()

    @Property(str, constant=True)
    def contactEmail(self):
        return CONTACT_EMAIL

    @Property(str, constant=True)
    def projectUrl(self):
        return PROJECT_URL

    @Property(str, constant=True)
    def confirmationWord(self):
        return say(_CONFIRMATION)

    @Property(str, constant=True)
    def backupSuffix(self):
        return BACKUP_SUFFIX

    def _run(self, work, done, problem: str = "") -> None:
        """Like `_mutate`, but hands the result to `done` on success.

        `problem` replaces the general failure text when the error is not
        one the catalog can explain, such as a file that cannot be read.
        """
        if self._busy:
            return
        self._set_busy(True)
        self._set_notice("")

        def succeeded(result):
            self._set_busy(False)
            self._set_message("")
            done(result)
            self.saved.emit()

        def failed(error):
            from app.accounts import is_explained, user_message

            self._set_busy(False)
            text = user_message(error)
            if problem and not is_explained(error):
                text = say(problem)
            if not isinstance(error, ValueError):
                get_logger().exception(
                    "Ayar işlemi başarısız.",
                    exc_info=(type(error), error, error.__traceback__),
                )
            self._set_message(text)

        self._tasks.submit(
            "settings", lambda _cancel: work(),
            on_success=succeeded, on_error=failed, replace=False,
        )

    # -- password ------------------------------------------------------------
    @Slot(str, str, str)
    def changePassword(self, current, password, confirmation):
        def work():
            result = self._auth.change_password(current, password, confirmation)
            if not result.ok:
                raise FormError(result.message)
            return result

        def done(result):
            self._set_notice(result.message)
            self.passwordChanged.emit()

        self._run(work, done)

    # -- backup --------------------------------------------------------------
    @Slot(str, str, str)
    def createBackup(self, url, passphrase, confirmation):
        def work():
            from services.backup_service import create_backup

            if len(passphrase) < 12:
                raise FormError(say("The backup password must be at least 12 characters."))
            if passphrase != confirmation:
                raise FormError(say("The two backup passwords do not match."))
            destination = local_path(url, BACKUP_SUFFIX)
            create_backup(
                destination, passphrase,
                db_path=database.db.DB_NAME, config_path=self._store.path,
            )
            return destination

        self._run(work, lambda path: self._set_notice(
            say("Backup saved to {0}. Keep its password safe: without it the backup cannot be opened.", os.path.basename(path))
        ), UNWRITABLE)

    @Slot(str, str)
    def restoreBackup(self, url, passphrase):
        def work():
            from services.backup_service import restore_backup
            from utils.errors import HelyosferError

            path = local_path(url)
            try:
                restore_backup(
                    path, passphrase,
                    db_path=database.db.DB_NAME, config_path=self._store.path,
                )
            except (HelyosferError, ValueError, OSError) as error:
                get_logger().warning("Yedek geri yüklenemedi: %s", type(error).__name__)
                raise FormError(
                    say("This backup could not be restored. Check the backup "
                    "password and that the file is a Helyosfer backup.")
                ) from error

        self._run(work, lambda _result: self.restored.emit())

    # -- scheduled backups ---------------------------------------------------------
    copiesChanged = Signal()
    preferences = None  # the PreferencesController, set by main.build

    @Property(bool, notify=noticeChanged)
    def autoBackupReady(self):
        """True when a backup password is kept for scheduled backups."""
        from services.auto_backup_service import load_passphrase

        try:
            return load_passphrase() is not None
        except (OSError, ValueError):
            return False

    @Property(str, constant=True)
    def defaultBackupFolder(self):
        from services.auto_backup_service import default_folder

        return default_folder()

    @Slot(str, str, int, str, str)
    def enableAutoBackup(self, interval, folder_url, keep, passphrase, confirmation):
        def work():
            from services.auto_backup_service import (
                default_folder, store_passphrase, take_backup,
            )

            if interval == "off":
                raise FormError(say("Choose how often to back up."))
            if len(passphrase) < 12:
                raise FormError(say("The backup password must be at least 12 characters."))
            if passphrase != confirmation:
                raise FormError(say("The two backup passwords do not match."))
            folder = local_path(folder_url) if folder_url else default_folder()
            store_passphrase(passphrase)
            # The first one is taken now, so a wrong folder shows at once.
            path = take_backup(folder, passphrase, keep=max(1, int(keep)),
                               config_path=self._store.path)
            return folder, path

        def done(result):
            import datetime

            folder, _path = result
            if self.preferences is not None:
                self.preferences.set_backup(
                    backup_interval=interval, backup_folder=folder,
                    backup_keep=max(1, min(50, int(keep))),
                    last_backup_at=datetime.datetime.now().isoformat(timespec="seconds"),
                )
            self._set_notice(say(
                "Scheduled backups are on. The first one is in {0}. Keep the "
                "backup password safe: it is needed to restore on another computer.",
                folder))
            self.copiesChanged.emit()

        self._run(work, done, UNWRITABLE)

    @Slot()
    def disableAutoBackup(self):
        def work():
            from services.auto_backup_service import forget_passphrase

            forget_passphrase()

        def done(_result):
            if self.preferences is not None:
                self.preferences.set_backup(backup_interval="off")
            self._set_notice(say("Scheduled backups are off. The backups already made are kept."))

        self._run(work, done)

    @Slot()
    def backupNow(self):
        def work():
            from services.auto_backup_service import load_passphrase, take_backup
            from utils import preferences

            passphrase = load_passphrase()
            if passphrase is None:
                raise FormError(say("Turn on scheduled backups first."))
            prefs = preferences.current()
            return take_backup(prefs.backup_folder, passphrase,
                               keep=prefs.backup_keep, config_path=self._store.path)

        def done(path):
            import datetime

            if self.preferences is not None:
                self.preferences.set_backup(
                    last_backup_at=datetime.datetime.now().isoformat(timespec="seconds"))
            self._set_notice(say("Backup saved to {0}.", os.path.basename(path)))
            self.copiesChanged.emit()

        self._run(work, done, UNWRITABLE)

    @Property("QVariantList", notify=copiesChanged)
    def keptCopies(self):
        """The copies Helyosfer keeps by itself, newest first."""
        from services.auto_backup_service import kept_copies
        from utils import preferences

        labels = {
            "auto": say("Scheduled backup"),
            "pre-restore": say("Before a restore"),
            "pre-upgrade": say("Before an update"),
        }
        try:
            copies = kept_copies(preferences.current().backup_folder)
        except OSError:
            return []
        return [
            {
                "path": copy["path"], "kind": copy["kind"],
                "label": labels[copy["kind"]],
                "when": copy["modified"].strftime("%d.%m.%Y %H:%M"),
                "size": f"{copy['size'] / 1024 / 1024:.1f} MB".replace(".", ","),
                "needsPassword": copy["kind"] != "pre-upgrade",
            }
            for copy in copies[:20]
        ]

    @Slot()
    def refreshCopies(self):
        self.copiesChanged.emit()

    @Slot(str)
    def restoreDatabaseCopy(self, path):
        """Puts a copy taken before an update back in place of the database."""
        def work():
            from services.auto_backup_service import restore_database_copy

            restore_database_copy(path)

        self._run(work, lambda _result: self.restored.emit())

    # -- recovery package ------------------------------------------------------------
    @Slot(str, str, str)
    def exportRecoveryPackage(self, url, passphrase, confirmation):
        def work():
            from services.key_recovery_service import export_recovery_package
            from utils.crypto import active_key_provider

            if len(passphrase) < 12:
                raise FormError(say("The backup password must be at least 12 characters."))
            if passphrase != confirmation:
                raise FormError(say("The two backup passwords do not match."))
            return export_recovery_package(
                local_path(url, RECOVERY_SUFFIX), passphrase, active_key_provider())

        self._run(work, lambda path: self._set_notice(say(
            "Recovery key saved to {0}. With it and its password your records "
            "can be opened even if Windows is reinstalled.", os.path.basename(path))
        ), UNWRITABLE)

    # -- CSV -----------------------------------------------------------------
    @Slot(str)
    def exportCsv(self, url):
        def work():
            from services.migration_service import export_all_to_csv

            return export_all_to_csv(local_path(url, ".csv"))

        self._run(work, lambda result: self._set_notice(
            say("Exported {0} rows to {1}. The file is not encrypted; store it carefully.", result[1], os.path.basename(result[0]))
        ), UNWRITABLE)

    @Slot(str, int)
    def importCsv(self, url, account_id):
        def work():
            from services.migration_service import import_transactions_from_csv

            if account_id < 0:
                raise FormError(say("Choose the account the transactions belong to."))
            return import_transactions_from_csv(local_path(url), account_id)

        def done(result):
            imported, skipped, net, duplicates = result
            text = say("Imported {0} transactions", imported)
            if duplicates:
                text += say(", left out {0} that were already in the account", duplicates)
            if skipped:
                text += say(", skipped {0} rows that could not be read", skipped)
            sign = "−" if net < 0 else "+"
            self._set_notice(say("{0}. Net effect on the balance: {1}{2} ₺.", text, sign, format_amount(net)))
            self.dataChanged.emit()

        self._run(work, done, UNREADABLE_CSV)

    # -- reset ---------------------------------------------------------------
    @Slot(str)
    def resetAll(self, typed):
        def work():
            from services.reset_service import reset_all_data

            # Turkish capitals carry a dot the keyboard may or may not give.
            entered = (typed or "").strip().upper().replace("İ", "I")
            if entered not in (_CONFIRMATION, say(_CONFIRMATION).replace("İ", "I")):
                raise FormError(say("Type {0} to confirm.", say(_CONFIRMATION)))
            reset_all_data(self._store)

        def done(_result):
            self._auth.renewal_required = False
            self.wiped.emit()

        self._run(work, done)

