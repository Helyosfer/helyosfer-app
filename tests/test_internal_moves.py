"""Money moved between the user's own accounts is not income or spending."""

import datetime
import os
import tempfile
import unittest
from unittest import mock

from tests.fixtures import AccountFixtureMixin


class InternalMovesTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database
        from services.dashboard_service import invalidate_dashboard_cache

        initialize_database()
        invalidate_dashboard_cache()
        self.addCleanup(invalidate_dashboard_cache)
        self.bank = self.create_test_account("Banka", 20000.0)
        self.cash = self.create_test_account("Nakit", 0.0)
        self.card = self.create_test_account(
            "Kart", 0.0, account_type="credit_card", credit_limit=50000)

    def _totals(self):
        from database.db import COMPLETED_TX, managed_connection, real_flow_sql
        from services.financial_summary_service import summarize_transactions

        with managed_connection() as conn:
            rows = conn.execute(
                f"SELECT t.id, t.amount, t.type, 'extra' AS importance"
                f" FROM transactions t WHERE {COMPLETED_TX}"
                f" AND {real_flow_sql('t')}").fetchall()
        return summarize_transactions(rows)

    def _balance(self, account):
        from services.account_service import AccountService

        return AccountService.get_account(account)["balance"]

    def test_a_transfer_and_a_card_payment_are_not_spending(self):
        from services.account_service import AccountService
        from services.transaction_service import TransactionService

        TransactionService.add_transaction(
            self.card, 1000.0, "expense", "Süpermarket", "Market",
            detect_subscription=False)
        AccountService.transfer_between_accounts(self.bank, self.cash, 5000.0)
        AccountService.transfer_between_accounts(self.bank, self.card, 1000.0)
        totals = self._totals()
        self.assertEqual(float(totals.total_expense), 1000.0)
        self.assertEqual(float(totals.total_income), 0.0)
        self.assertEqual(self._balance(self.bank), 14000.0)
        self.assertEqual(self._balance(self.cash), 5000.0)
        self.assertEqual(self._balance(self.card), 0.0)

    def test_a_card_debt_built_from_cents_can_be_paid_off_exactly(self):
        from services.account_service import AccountService
        from services.transaction_service import TransactionService

        for amount in (0.10, 0.70):
            TransactionService.add_transaction(
                self.card, amount, "expense", "Süpermarket", "x",
                detect_subscription=False)
        AccountService.pay_credit_card_debt(self.card, self.bank, 0.80)
        self.assertEqual(self._balance(self.card), 0.0)

    def test_a_card_payment_keeps_its_date_and_note(self):
        from database.db import managed_connection
        from services.account_service import AccountService
        from services.transaction_service import TransactionService
        from utils.crypto import decrypt

        TransactionService.add_transaction(
            self.card, 300.0, "expense", "Süpermarket", "x",
            detect_subscription=False)
        day = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
        AccountService.transfer_between_accounts(
            self.bank, self.card, 300.0, description="Kasım ödemesi",
            transaction_date=f"{day} 10:00:00")
        with managed_connection() as conn:
            row = conn.execute(
                "SELECT transaction_date, description FROM transactions"
                " WHERE account_id = ? AND category = 'Borç Ödeme'",
                (self.bank,)).fetchone()
        self.assertTrue(row["transaction_date"].startswith(day))
        self.assertEqual(decrypt(row["description"]), "Kasım ödemesi")

    def test_a_future_transfer_is_refused(self):
        from services.account_service import AccountService

        later = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
        with self.assertRaises(ValueError):
            AccountService.transfer_between_accounts(
                self.bank, self.cash, 100.0, transaction_date=later)
        self.assertEqual(self._balance(self.bank), 20000.0)

    def test_an_asset_purchase_is_not_spending(self):
        from database.db import managed_connection
        from services.transaction_service import TransactionService

        TransactionService.add_transaction(
            self.bank, 2000.0, "expense", "Varlık Alımı", "Altın",
            detect_subscription=False)
        with managed_connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        self.assertEqual(count, 1)
        self.assertEqual(float(self._totals().total_expense), 0.0)


if __name__ == "__main__":
    unittest.main()


class DeletedCardHistoryTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database

        initialize_database()

    def test_the_past_balance_agrees_with_today_after_a_card_is_deleted(self):
        from services.account_service import AccountService
        from services.history_service import get_balance_at, write_daily_snapshot
        from services.transaction_service import TransactionService

        self.create_test_account("Banka", 10000.0)
        card = self.create_test_account(
            "Kart", 0.0, account_type="credit_card", credit_limit=50000)
        TransactionService.add_transaction(
            card, 3000.0, "expense", "Süpermarket", "x",
            detect_subscription=False)
        write_daily_snapshot(force=True)
        AccountService.delete_credit_card(card)
        today = datetime.date.today().isoformat()
        self.assertEqual(get_balance_at(today)["total_balance"], 10000.0)
