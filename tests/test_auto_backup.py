"""Backups taken by themselves, and the copies Helyosfer keeps."""

import datetime
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from utils import preferences
from utils.config_store import ConfigStore


class AutoBackupTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.db_path = self.root / "finance.db"
        self.key = os.urandom(32)
        self.key_path = self.root / "encryption.key"
        self.key_path.write_bytes(self.key)
        from utils.key_provider import FileKeyProvider

        self.provider = FileKeyProvider(str(self.key_path))
        for target, value in (
            ("database.db.DB_NAME", str(self.db_path)),
            ("utils.crypto._get_aead_key", None),
            ("utils.crypto.active_key_provider", None),
            ("utils.app_paths.data_dir", None),
        ):
            if target == "utils.crypto._get_aead_key":
                patcher = mock.patch(target, return_value=self.key)
            elif target == "utils.crypto.active_key_provider":
                patcher = mock.patch(target, return_value=self.provider)
            elif target == "utils.app_paths.data_dir":
                patcher = mock.patch(target, return_value=str(self.root))
            else:
                patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        from database.init_db import initialize_database
        from services.account_service import AccountService

        initialize_database()
        AccountService.create_account("Ana", "checking", 100.0)
        self.store = ConfigStore(str(self.root / "config.json"))
        self.addCleanup(preferences.apply, preferences.Preferences())

    def test_when_a_backup_is_due(self):
        from services.auto_backup_service import is_due

        now = datetime.datetime(2026, 12, 7, 10)
        self.assertFalse(is_due("off", "", now))
        self.assertTrue(is_due("daily", "", now))
        self.assertFalse(is_due("weekly", "2026-12-03T10:00:00", now))
        self.assertTrue(is_due("weekly", "2026-11-30T10:30:00", now))

    def test_the_password_is_kept_sealed_and_read_back(self):
        from services.auto_backup_service import (
            forget_passphrase, load_passphrase, store_passphrase,
        )

        store_passphrase("uzun-bir-yedek-sifresi")
        secret = (self.root / "auto-backup.secret").read_bytes()
        self.assertNotIn(b"uzun-bir-yedek-sifresi", secret)
        self.assertEqual(load_passphrase(), "uzun-bir-yedek-sifresi")
        forget_passphrase()
        self.assertIsNone(load_passphrase())

    def test_a_due_backup_is_taken_and_old_ones_pruned(self):
        from services.auto_backup_service import (
            run_if_due, store_passphrase, take_backup,
        )
        from services.backup_service import verify_backup

        folder = self.root / "yedekler"
        store_passphrase("uzun-bir-yedek-sifresi")
        for day in range(1, 5):
            take_backup(str(folder), "uzun-bir-yedek-sifresi", keep=3,
                        now=datetime.datetime(2026, 11, day, 9))
        self.assertEqual(len(list(folder.iterdir())), 3)
        preferences.load(self.store)
        preferences.update(self.store, backup_interval="weekly",
                           backup_folder=str(folder), backup_keep=3)
        path = run_if_due(self.store, now=datetime.datetime(2026, 12, 7, 9))
        self.assertIsNotNone(path)
        verify_backup(path, "uzun-bir-yedek-sifresi")
        self.assertEqual(len(list(folder.iterdir())), 3)
        self.assertIsNone(run_if_due(self.store, now=datetime.datetime(2026, 12, 8, 9)))

    def test_a_copy_is_taken_before_an_upgrade_and_can_be_restored(self):
        from services.auto_backup_service import (
            kept_copies, restore_database_copy, snapshot_before_upgrade,
        )

        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("PRAGMA user_version = 1")
            conn.commit()
        copy = snapshot_before_upgrade(str(self.db_path), 2)
        self.assertIsNotNone(copy)
        self.assertIsNone(snapshot_before_upgrade(str(self.db_path), 1))
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("UPDATE accounts SET balance = 5")
            conn.commit()
        kinds = {item["kind"] for item in kept_copies()}
        self.assertIn("pre-upgrade", kinds)
        restore_database_copy(copy)
        with closing(sqlite3.connect(self.db_path)) as conn:
            self.assertEqual(
                conn.execute("SELECT balance FROM accounts").fetchone()[0], 100.0)

    def test_only_an_update_copy_can_be_put_back_this_way(self):
        from services.auto_backup_service import restore_database_copy

        stray = self.root / "somewhere.db"
        stray.write_bytes(b"")
        with self.assertRaises(ValueError):
            restore_database_copy(str(stray))


if __name__ == "__main__":
    unittest.main()
