"""The bell and the tray say what the engine found, and hide amounts when asked."""

import os
import tempfile
import unittest
from unittest import mock

try:
    from PySide6.QtGui import QGuiApplication

    from app.notify import NotificationController, describe
except ImportError:  # pragma: no cover - the interface toolkit is optional
    NotificationController = None

from tests.fixtures import AccountFixtureMixin
from utils import preferences

SAMPLES = [
    {"kind": "income", "values": {"amount": 45000, "text": "Maaş", "category": "Maaş",
                                  "account": "Banka"}},
    {"kind": "automatic", "values": {"amount": 229.99, "text": "Netflix (Otomatik)",
                                     "category": "Dijital Abonelik"}},
    {"kind": "large_expense", "values": {"amount": 7400, "text": "Mont",
                                         "category": "Giyim"}},
    {"kind": "batch", "values": {"count": 12, "income": 0, "expense": 36000}},
    {"kind": "budget", "values": {"category": "Süpermarket", "level": 80,
                                  "spent": 850, "planned": 1000}},
    {"kind": "budget", "values": {"category": "Süpermarket", "level": 100,
                                  "spent": 1150, "planned": 1000}},
    {"kind": "reminder", "values": {"kind": "card", "name": "Kart", "date": "2026-12-20",
                                    "amount": 3000}},
    {"kind": "reminder", "values": {"kind": "subscription", "name": "Kira",
                                    "date": "2026-12-10", "amount": 15000}},
    {"kind": "summary", "values": {"period": "weekly", "income": 1000, "expense": 400,
                                   "count": 3}},
]


class _NowTasks:
    """Runs submitted work at once, as the background manager would later."""

    def __init__(self):
        self.names = []

    def submit(self, name, work, on_success, on_error):
        self.names.append(name)
        try:
            result = work(None)
        except Exception as error:  # noqa: BLE001 - handed on, as the manager does
            on_error(error)
        else:
            on_success(result)


@unittest.skipIf(NotificationController is None, "PySide6 is not installed")
class DescribeTest(unittest.TestCase):
    def test_every_kind_has_a_title(self):
        for item in SAMPLES:
            title, _body = describe(item, True)
            self.assertTrue(title)
            self.assertNotEqual(title, item["kind"])

    def test_amounts_can_be_left_out(self):
        for item in SAMPLES:
            title, body = describe(item, False)
            self.assertNotIn("₺", title + body, item["kind"])

    def test_amounts_are_shown_by_default(self):
        _title, body = describe(SAMPLES[0], True)
        self.assertIn("₺", body)
        self.assertIn("Banka", body)


@unittest.skipIf(NotificationController is None, "PySide6 is not installed")
class ControllerTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self.qt = QGuiApplication.instance() or QGuiApplication([])
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(preferences.apply, preferences.Preferences())
        preferences.apply(preferences.Preferences(reminders=False, notify_summary="off"))
        from database.init_db import initialize_database

        initialize_database()
        self.bank = self.create_test_account("Banka", 50000.0)
        self.signed_in = True
        self.tasks = _NowTasks()
        self.notices = NotificationController(self.tasks, lambda: self.signed_in)

    def _income(self):
        from services.transaction_service import TransactionService

        TransactionService.add_transaction(self.bank, 45000, "income", "Maaş", "Maaş",
                                           detect_subscription=False)

    def test_new_income_reaches_the_bell(self):
        self.notices.check()
        self.assertEqual(self.notices.unread, 0)
        self._income()
        self.notices.check()
        self.assertEqual(self.notices.unread, 1)
        item = self.notices.items[0]
        self.assertEqual(item["kind"], "income")
        self.assertEqual(item["tone"], 1)
        self.assertFalse(item["read"])
        self.assertIn("notifications-delivered", self.tasks.names)

    def test_mark_all_read_and_clear(self):
        self.notices.check()
        self._income()
        self.notices.check()
        self.notices.markAllRead()
        self.assertEqual(self.notices.unread, 0)
        self.assertTrue(all(item["read"] for item in self.notices.items))
        self.notices.clearAll()
        self.assertEqual(self.notices.items, [])

    def test_nothing_is_checked_while_locked(self):
        self.signed_in = False
        self.notices.check()
        self.assertEqual(self.tasks.names, [])

    def test_opening_a_notice_goes_to_its_section(self):
        seen = []
        self.notices.openRequested.connect(seen.append)
        self.notices.open("budget")
        self.notices.open("")
        self.assertEqual(seen, ["budget"])


if __name__ == "__main__":
    unittest.main()
