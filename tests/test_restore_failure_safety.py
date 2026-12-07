"""A restore that fails or is interrupted must never cost the user data.

Regressions for three findings:

1. A failure BEFORE the live database was moved aside (a locked config file,
   a full disk) ran the rollback anyway, and the rollback deleted the live
   database first. The user opened an empty application.
2. A crash after the key swap brought the old database back at the next
   start, but left the backup's key in place, so the profile could not be
   opened.
3. The incoming raw key was written to a file next to the database and was
   left there whenever the process died mid-restore.
"""

import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from services.backup_service import (
    create_backup,
    recover_interrupted_restore,
    restore_backup,
)
from utils.errors import DataMigrationError
from utils.key_provider import FileKeyProvider


class _Crash(BaseException):
    """Stands in for the process dying: not caught by `except Exception`."""


class _ProfileWithBackup:
    PASSPHRASE = "test-kurtarma-parolasi-2026"

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        root = Path(self.tempdir.name)
        self.root = root
        self.db_path = root / "finance.db"
        self.key_path = root / "encryption.key"
        self.config_path = root / "config.json"
        self.package = root / "backup.helyosfer-backup"
        self.safety = root / "safety.helyosfer-backup"
        self.key = os.urandom(32)
        self.key_path.write_bytes(self.key)
        os.chmod(self.key_path, 0o600)

        self.db_patch = mock.patch("database.db.DB_NAME", str(self.db_path))
        self.key_patch = mock.patch(
            "utils.crypto._get_aead_key", return_value=self.key
        )
        self.db_patch.start()
        self.key_patch.start()

        from database.init_db import initialize_database
        from services.account_service import AccountService

        initialize_database()
        AccountService.create_account(
            "Yedek Hesabı", "checking", initial_balance=1000
        )
        self.config_path.write_text('{"profile":"backup"}', encoding="utf-8")
        create_backup(
            self.package, self.PASSPHRASE,
            db_path=self.db_path, key_path=self.key_path,
            config_path=str(self.config_path),
        )
        self._set_balance(9999.0)
        self.config_path.write_text('{"profile":"current"}', encoding="utf-8")

    def tearDown(self):
        self.key_patch.stop()
        self.db_patch.stop()
        self.tempdir.cleanup()

    def _set_balance(self, value):
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("UPDATE accounts SET balance=?", (value,))
            conn.commit()

    def _balance(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            return conn.execute("SELECT balance FROM accounts").fetchone()[0]



class RestoreFailureSafetyTest(_ProfileWithBackup, unittest.TestCase):
    def test_an_early_failure_leaves_the_live_database_in_place(self):
        real_copy = shutil.copy2

        def _locked(src, dst, *args, **kwargs):
            if Path(dst).name == "old-config.json":
                raise PermissionError("config is locked by another program")
            return real_copy(src, dst, *args, **kwargs)

        with mock.patch("services.backup_service.shutil.copy2", _locked):
            with self.assertRaises(DataMigrationError):
                restore_backup(
                    self.package, self.PASSPHRASE,
                    db_path=self.db_path, key_path=self.key_path,
                    config_path=str(self.config_path),
                    safety_backup_path=self.safety,
                )
        self.assertTrue(self.db_path.exists(), "the live database was deleted")
        self.assertEqual(self._balance(), 9999.0)
        self.assertEqual(self.key_path.read_bytes(), self.key)
        self.assertEqual(
            self.config_path.read_text(encoding="utf-8"),
            '{"profile":"current"}',
        )

    def test_a_crash_after_the_key_swap_brings_the_old_key_back(self):
        # A backup made under a DIFFERENT key, so a key left behind by the
        # restore would make the old database unreadable.
        other_root = self.root / "other"
        other_root.mkdir()
        other_key = os.urandom(32)
        other_key_path = other_root / "encryption.key"
        other_key_path.write_bytes(other_key)
        other_db = other_root / "finance.db"
        other_package = other_root / "other.helyosfer-backup"
        with mock.patch("database.db.DB_NAME", str(other_db)), \
                mock.patch("utils.crypto._get_aead_key",
                           return_value=other_key):
            from database.init_db import initialize_database
            from services.account_service import AccountService

            initialize_database()
            AccountService.create_account("Başka", "checking",
                                          initial_balance=5)
            create_backup(other_package, self.PASSPHRASE,
                          db_path=other_db, key_path=other_key_path)

        for point in ("after_key_replaced", "after_config_replaced",
                      "after_post_verification"):
            with self.subTest(point=point):
                def _hook(at, point=point):
                    if at == point:
                        raise _Crash(at)

                with self.assertRaises(_Crash):
                    restore_backup(
                        other_package, self.PASSPHRASE,
                        db_path=self.db_path, key_path=self.key_path,
                        config_path=str(self.config_path),
                        safety_backup_path=self.safety,
                        _failure_hook=_hook,
                    )
                self.assertEqual(self.key_path.read_bytes(), other_key)
                result = recover_interrupted_restore(
                    db_path=self.db_path, config_path=str(self.config_path)
                )
                self.assertEqual(result["action"], "rolled-back")
                self.assertEqual(self.key_path.read_bytes(), self.key)
                self.assertEqual(self._balance(), 9999.0)
                self.safety.unlink(missing_ok=True)

    def test_the_raw_key_is_never_written_next_to_the_database(self):
        seen = []

        def _hook(point):
            for folder in self.root.glob("helyosfer-restore-*"):
                seen.extend(p.name for p in folder.iterdir())
            if point == "after_database_replaced":
                raise _Crash(point)

        with self.assertRaises(_Crash):
            restore_backup(
                self.package, self.PASSPHRASE,
                db_path=self.db_path, key_path=self.key_path,
                config_path=str(self.config_path),
                safety_backup_path=self.safety,
                _failure_hook=_hook,
            )
        self.assertNotIn("encryption.key", seen)
        for path in self.root.rglob("*"):
            if path.is_file() and path != self.key_path:
                if path.name.startswith("old-key"):
                    # The escrow slot uses the live key's own protection.
                    continue
                self.assertNotEqual(path.read_bytes(), self.key, path)
        recover_interrupted_restore(
            db_path=self.db_path, config_path=str(self.config_path)
        )

    def test_a_journal_from_an_older_release_is_still_recovered(self):
        journal = self.db_path.parent / ".helyosfer-restore"
        journal.mkdir(mode=0o700)
        (journal / "journal.json").write_text(
            '{"state": "STAGED", "db_path": "%s", "config_path": null,'
            ' "had_config": false, "had_savings_json": false}'
            % str(self.db_path).replace("\\", "\\\\"),
            encoding="utf-8",
        )
        result = recover_interrupted_restore(
            db_path=self.db_path, key_provider=FileKeyProvider(
                str(self.key_path))
        )
        self.assertTrue(result["recovered"])
        self.assertEqual(self.key_path.read_bytes(), self.key)


if __name__ == "__main__":
    unittest.main()


class BackupConfigAuthenticationTest(_ProfileWithBackup, unittest.TestCase):
    """The settings file inside a backup is covered by its passphrase."""

    def _rewrite_member(self, name, data):
        import zipfile

        with zipfile.ZipFile(self.package) as archive:
            members = {n: archive.read(n) for n in archive.namelist()}
        members[name] = data
        with zipfile.ZipFile(self.package, "w") as archive:
            for member, payload in members.items():
                archive.writestr(member, payload)

    def test_an_edited_config_is_refused(self):
        from services.backup_service import verify_backup
        from utils.errors import IntegrityVerificationError

        verify_backup(self.package, self.PASSPHRASE)
        self._rewrite_member(
            "config.json", b'{"security": {"pin_hash": "attacker"}}')
        with self.assertRaises(IntegrityVerificationError):
            verify_backup(self.package, self.PASSPHRASE)

    def test_an_older_backup_keeps_the_current_password(self):
        import json
        import zipfile

        from services.backup_service import _config_for_restore

        with zipfile.ZipFile(self.package) as archive:
            metadata = json.loads(archive.read("metadata.json"))
        self.assertIn("config_sha256", metadata)
        self.config_path.write_text(
            json.dumps({"security": {"pin_hash": "mine"}, "theme": "Dark"}),
            encoding="utf-8",
        )
        verification = {
            "config": json.dumps({
                "security": {"pin_hash": "attacker"}, "theme": "Light",
            }).encode(),
            "config_authenticated": False,
        }
        merged = json.loads(
            _config_for_restore(verification, self.config_path))
        self.assertEqual(merged["security"], {"pin_hash": "mine"})
        self.assertEqual(merged["theme"], "Light")

    def test_a_percent_sign_in_the_folder_name_does_not_stop_a_backup(self):
        folder = self.root / "50%25off"
        folder.mkdir()
        target = folder / "finance.db"
        shutil.copy2(self.db_path, target)
        create_backup(folder / "b.helyosfer-backup", self.PASSPHRASE,
                      db_path=target, key_path=self.key_path)

    def test_stale_work_folders_are_swept_at_start(self):
        stale = self.root / "helyosfer-restore-abc123"
        stale.mkdir()
        (stale / "encryption.key").write_bytes(self.key)
        recover_interrupted_restore(db_path=self.db_path)
        self.assertFalse(stale.exists())


class BackupContentIsEncryptedTest(_ProfileWithBackup, unittest.TestCase):
    def test_account_names_cannot_be_read_from_the_backup_file(self):
        import zipfile

        with zipfile.ZipFile(self.package) as archive:
            for name in archive.namelist():
                self.assertNotIn("Yedek Hesabı".encode("utf-8"),
                                 archive.read(name), name)
                self.assertNotIn(b"SQLite format 3", archive.read(name), name)

    def test_a_cut_short_backup_is_refused(self):
        import zipfile

        from services.backup_service import verify_backup
        from utils.errors import IntegrityVerificationError

        with zipfile.ZipFile(self.package) as archive:
            members = {n: archive.read(n) for n in archive.namelist()}
        members["finance.db"] = members["finance.db"][:-40]
        with zipfile.ZipFile(self.package, "w") as archive:
            for member, payload in members.items():
                archive.writestr(member, payload)
        with self.assertRaises(IntegrityVerificationError):
            verify_backup(self.package, self.PASSPHRASE)

    def test_a_format_two_backup_still_restores(self):
        import base64
        import json
        import zipfile

        from services.backup_service import (
            _backup_auth_tag, _decrypt_payload_file, _payload_key,
            verify_backup,
        )

        with zipfile.ZipFile(self.package) as archive:
            members = {n: archive.read(n) for n in archive.namelist()}
        metadata = json.loads(members["metadata.json"])
        key = _payload_key(
            self.PASSPHRASE, base64.b64decode(metadata["payload_salt"]))
        for name in ("finance.db", "config.json"):
            sealed = self.root / "sealed"
            plain = self.root / "plain"
            sealed.write_bytes(members[name])
            _decrypt_payload_file(sealed, plain, key)
            members[name] = plain.read_bytes()
        metadata["format_version"] = 2
        for field in ("payload_salt", "config_sha256",
                      "authentication_tag"):
            metadata.pop(field)
        metadata["authentication_tag"] = _backup_auth_tag(
            metadata, self.PASSPHRASE)
        members["metadata.json"] = json.dumps(metadata).encode()
        with zipfile.ZipFile(self.package, "w") as archive:
            for member, payload in members.items():
                archive.writestr(member, payload)
        verified = verify_backup(self.package, self.PASSPHRASE)
        self.assertFalse(verified["config_authenticated"])
        restore_backup(
            self.package, self.PASSPHRASE,
            db_path=self.db_path, key_path=self.key_path,
            config_path=str(self.config_path),
            safety_backup_path=self.safety,
        )
        self.assertEqual(self._balance(), 1000.0)
