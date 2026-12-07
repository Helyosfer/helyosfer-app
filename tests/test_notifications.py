"""Helyosfer tells the user about money moving, once, and in one notice for a burst."""

import datetime
import os
import tempfile
import unittest
from unittest import mock

from tests.fixtures import AccountFixtureMixin
from utils import preferences


class NotificationEngineTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(preferences.apply, preferences.Preferences())
        preferences.apply(preferences.Preferences(
            reminders=False, notify_summary="off", large_expense_amount=1000))
        from database.init_db import initialize_database

        initialize_database()
        self.bank = self.create_test_account("Banka", 50000.0)

    def _add(self, amount, kind="expense", category="Süpermarket", text="Market"):
        from services.transaction_service import TransactionService

        TransactionService.add_transaction(
            self.bank, amount, kind, category, text, detect_subscription=False)

    def _run(self, now=None):
        from services.notification_service import run_checks

        return run_checks(now)

    def test_the_first_check_does_not_report_the_past(self):
        self._add(5000)
        self.assertEqual(self._run(), [])

    def test_income_large_spending_and_automatic_payments(self):
        self._run()
        self._add(45000, "income", "Maaş", "Maaş")
        self._add(200)
        self._add(1500, text="Televizyon")
        self._add(229.99, category="Dijital Abonelik", text="Netflix (Otomatik)")
        kinds = sorted(n["kind"] for n in self._run())
        self.assertEqual(kinds, ["automatic", "income", "large_expense"])

    def test_nothing_is_told_twice(self):
        from services.notification_service import mark_delivered

        self._run()
        self._add(45000, "income", "Maaş", "Maaş")
        first = self._run()
        mark_delivered([n["id"] for n in first])
        self.assertEqual(self._run(), [])

    def test_a_burst_becomes_one_notice(self):
        self._run()
        for _ in range(12):
            self._add(3000)
        found = self._run()
        self.assertEqual([n["kind"] for n in found], ["batch"])
        self.assertEqual(found[0]["values"]["count"], 12)

    def test_transfers_between_own_accounts_are_not_income(self):
        from services.account_service import AccountService

        other = self.create_test_account("Nakit", 0)
        self._run()
        AccountService.transfer_between_accounts(self.bank, other, 20000)
        self.assertEqual(self._run(), [])

    def test_a_budget_warning_and_overrun_are_told_once_each(self):
        from services.budget_service import save_plan_item

        today = datetime.date.today()
        save_plan_item(item_type="expense", name="Market", amount=1000,
                       month=today.month, year=today.year, category="Süpermarket",
                       rollover_enabled=False, is_template=False,
                       alert_threshold_pct=80)
        self._run()
        self._add(850)
        levels = [n["values"]["level"] for n in self._run() if n["kind"] == "budget"]
        self.assertEqual(levels, [80])
        self._add(300)
        levels = [n["values"]["level"] for n in self._run() if n["kind"] == "budget"]
        self.assertIn(100, levels)

    def test_the_weekly_summary_comes_on_monday(self):
        preferences.apply(preferences.Preferences(reminders=False, notify_summary="weekly"))
        monday = datetime.datetime(2026, 12, 7, 9, 0)
        sunday = datetime.datetime(2026, 12, 6, 9, 0)
        from services.transaction_service import TransactionService

        TransactionService.add_transaction(
            self.bank, 400, "expense", "Süpermarket", "Market",
            transaction_date="2026-12-03 10:00:00", detect_subscription=False)
        self._run(sunday)
        self.assertEqual([n for n in self._run(sunday) if n["kind"] == "summary"], [])
        self.assertEqual(len([n for n in self._run(monday) if n["kind"] == "summary"]), 1)
        self.assertEqual(len([n for n in self._run(monday) if n["kind"] == "summary"]), 1)

    def test_a_quiet_week_has_no_summary(self):
        preferences.apply(preferences.Preferences(reminders=False, notify_summary="weekly"))
        self._run(datetime.datetime(2026, 12, 6, 9, 0))
        found = self._run(datetime.datetime(2026, 12, 7, 9, 0))
        self.assertEqual([n for n in found if n["kind"] == "summary"], [])

    def test_turned_off_means_nothing(self):
        preferences.apply(preferences.Preferences(notify=False))
        self._run()
        self._add(45000, "income", "Maaş", "Maaş")
        self.assertEqual(self._run(), [])

    def test_reminders_do_not_block_the_check(self):
        import time

        preferences.apply(preferences.Preferences(notify_summary="off"))
        started = time.monotonic()
        self._run()
        self._add(45000, "income", "Maaş", "Maaş")
        self._run()
        self.assertLess(time.monotonic() - started, 5)

    def test_what_a_notice_says_is_stored_encrypted(self):
        from database.db import managed_connection

        self._run()
        self._add(45000, "income", "Maaş", "GizliMaas")
        self._run()
        with managed_connection() as conn:
            payload = conn.execute("SELECT payload FROM notifications").fetchone()[0]
        self.assertNotIn("GizliMaas", payload)


if __name__ == "__main__":
    unittest.main()
