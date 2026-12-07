"""Encrypt with my password: the records open only with the app password."""

import os
import tempfile
import unittest
from unittest import mock

from utils import key_seal
from utils.config_store import ConfigStore
from utils.errors import KeyUnavailableError
from utils.key_provider import FileKeyProvider

PASSWORD = "Guclu-Parola-2026!"


class KeySealTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        root = self._tmp.name
        self.provider = FileKeyProvider(os.path.join(root, "encryption.key"))
        self.data_key = self.provider.get_or_create_key()
        for patcher in (
            mock.patch("database.db.DB_NAME", os.path.join(root, "finance.db")),
            mock.patch("utils.crypto._get_key_provider", return_value=self.provider),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self._reset_state)
        self._reset_state()
        self.config = os.path.join(root, "config.json")
        self.store = ConfigStore(self.config)
        from database.init_db import initialize_database
        from services.account_service import AccountService
        from services.auth_service import AuthService
        from services.transaction_service import TransactionService

        initialize_database()
        account = AccountService.create_account("Banka", "checking", 1000.0)
        TransactionService.add_transaction(
            account, 250.0, "expense", "Süpermarket", "Gizli market",
            detect_subscription=False)
        self.auth = AuthService(self.store)
        self.auth.setup(PASSWORD, PASSWORD)

    @staticmethod
    def _reset_state():
        from utils.crypto import _get_aead_key

        key_seal.set_sealed(False)
        key_seal.set_facade(None)
        _get_aead_key.cache_clear()

    def _restart(self):
        """A new process: nothing of the session is left in memory."""
        from services.auth_service import AuthService

        self._reset_state()
        self.store = ConfigStore(self.config)
        self.auth = AuthService(self.store)
        return self.auth

    def _description(self):
        from services.transaction_list_service import (
            TransactionFilter, list_transactions,
        )

        return list_transactions(TransactionFilter())["rows"][0]["description"]

    def test_turning_it_on_keeps_the_records_readable(self):
        self.assertTrue(self.auth.enable_seal(PASSWORD).ok)
        self.assertNotEqual(self.provider.load_key(), self.data_key)
        self.assertEqual(self._description(), "Gizli market")

    def test_after_a_restart_only_the_password_opens_the_records(self):
        self.auth.enable_seal(PASSWORD)
        auth = self._restart()
        with self.assertRaises(KeyUnavailableError):
            self._description()
        self.assertFalse(auth.login("yanlis-parola-123").ok)
        with self.assertRaises(KeyUnavailableError):
            self._description()
        self.assertTrue(auth.login(PASSWORD).ok)
        self.assertEqual(self._description(), "Gizli market")

    def test_deleting_the_password_from_the_settings_file_opens_nothing(self):
        self.auth.enable_seal(PASSWORD)
        auth = self._restart()
        self.store.delete("security")
        auth = self._restart()
        self.assertEqual(auth.start_screen(), "setup")
        auth.setup("Baska-Parola-2027?", "Baska-Parola-2027?")
        from services.transaction_list_service import (
            TransactionFilter, list_transactions,
        )

        rows = list_transactions(TransactionFilter())["rows"]
        self.assertFalse(rows[0]["readable"])

    def test_locking_forgets_the_key(self):
        self.auth.enable_seal(PASSWORD)
        self.auth.lock()
        with self.assertRaises(KeyUnavailableError):
            self._description()

    def test_a_new_password_reseals(self):
        self.auth.enable_seal(PASSWORD)
        result = self.auth.change_password(PASSWORD, "Yeni-Parola-2027!", "Yeni-Parola-2027!")
        self.assertTrue(result.ok)
        auth = self._restart()
        self.assertTrue(auth.login("Yeni-Parola-2027!").ok)
        self.assertEqual(self._description(), "Gizli market")

    def test_turning_it_off_gives_the_key_back_to_windows(self):
        self.auth.enable_seal(PASSWORD)
        self.assertTrue(self.auth.disable_seal(PASSWORD).ok)
        self.assertEqual(self.provider.load_key(), self.data_key)
        self._restart()
        self.assertEqual(self._description(), "Gizli market")

    def test_a_crash_while_turning_it_on_leaves_the_profile_unsealed(self):
        with mock.patch.object(self.provider, "replace_key",
                               side_effect=OSError("power cut")):
            with self.assertRaises(OSError):
                self.auth.enable_seal(PASSWORD)
        auth = self._restart()
        self.assertTrue(auth.sealed)  # the seal was written first
        self.assertTrue(auth.login(PASSWORD).ok)
        self.assertFalse(auth.sealed)
        self.assertEqual(self._description(), "Gizli market")

    def test_another_device_key_is_reported_not_guessed(self):
        self.auth.enable_seal(PASSWORD)
        auth = self._restart()
        self.provider.replace_key(os.urandom(32),
                                  expected_current=self.provider.load_key())
        result = auth.login(PASSWORD)
        self.assertFalse(result.ok)
        self.assertEqual(result.screen, "failure")
        self.assertIsNotNone(auth.failure)

    def test_the_seal_itself_is_authenticated(self):
        device = os.urandom(32)
        seal = key_seal.make_seal(self.data_key, device, PASSWORD)
        self.assertEqual(key_seal.open_seal(seal, device, PASSWORD), self.data_key)
        with self.assertRaises(KeyUnavailableError):
            key_seal.open_seal(seal, device, "baska")
        with self.assertRaises(KeyUnavailableError):
            key_seal.open_seal(seal, os.urandom(32), PASSWORD)

    def test_a_backup_restores_into_a_sealed_profile(self):
        from database.db import DB_NAME
        from services.backup_service import create_backup, restore_backup

        self.auth.enable_seal(PASSWORD)
        package = os.path.join(self._tmp.name, "b.helyosfer-backup")
        create_backup(package, "yedek-parolasi-12", db_path=DB_NAME,
                      config_path=self.config)
        restore_backup(package, "yedek-parolasi-12", db_path=DB_NAME,
                       config_path=self.config,
                       safety_backup_path=os.path.join(self._tmp.name, "s.hb"))
        auth = self._restart()
        self.assertTrue(auth.sealed)
        self.assertTrue(auth.login(PASSWORD).ok)
        self.assertEqual(self._description(), "Gizli market")


if __name__ == "__main__":
    unittest.main()
