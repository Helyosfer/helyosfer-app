"""The full transaction list filters, totals and exports what it shows."""

import csv
import datetime
import os
import tempfile
import unittest
from unittest import mock

from tests.fixtures import AccountFixtureMixin


class TransactionListTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database
        from services.transaction_service import TransactionService

        initialize_database()
        self.bank = self.create_test_account("Banka", 10000.0)
        self.cash = self.create_test_account("Nakit", 1000.0)
        old = (datetime.date.today() - datetime.timedelta(days=40)).isoformat()
        for account, amount, kind, category, text, day in (
            (self.bank, 250.0, "expense", "Süpermarket", "Migros Kadıköy", None),
            (self.bank, 1200.0, "expense", "Elektrik", "Fatura", None),
            (self.cash, 85.0, "expense", "Dışarıda Yemek", "Kahve", f"{old} 10:00:00"),
            (self.bank, 45000.0, "income", "Maaş", "Kasım", None),
        ):
            TransactionService.add_transaction(
                account, amount, kind, category, text, transaction_date=day,
                detect_subscription=False)

    def _list(self, **kwargs):
        from services.transaction_list_service import (
            TransactionFilter, list_transactions,
        )

        return list_transactions(TransactionFilter(**kwargs))

    def test_every_filter(self):
        self.assertEqual(self._list()["count"], 4)
        self.assertEqual(self._list(account_id=self.cash)["count"], 1)
        self.assertEqual(self._list(kind="income")["count"], 1)
        self.assertEqual(self._list(category="Elektrik")["count"], 1)
        self.assertEqual(self._list(text="migros kadikoy")["count"], 1)
        self.assertEqual(self._list(amount_min=200, amount_max=1500)["count"], 2)
        recent = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
        self.assertEqual(self._list(date_from=recent)["count"], 3)

    def test_totals_follow_the_filter(self):
        result = self._list(account_id=self.bank)
        self.assertEqual(result["income"], 45000.0)
        self.assertEqual(result["expense"], 1450.0)

    def test_the_filtered_view_exports_and_reads_back(self):
        from services.migration_service import parse_transactions_csv
        from services.transaction_list_service import (
            TransactionFilter, export_transactions,
        )

        path = os.path.join(self._tmp.name, "out.csv")
        _, count = export_transactions(TransactionFilter(kind="expense"), path)
        self.assertEqual(count, 3)
        with open(path, encoding="utf-8-sig") as handle:
            self.assertEqual(len(list(csv.reader(handle, delimiter=";"))), 4)
        records, skipped = parse_transactions_csv(path)
        self.assertEqual((len(records), skipped), (3, 0))
        self.assertEqual(sorted(r["amount"] for r in records), [85.0, 250.0, 1200.0])


if __name__ == "__main__":
    unittest.main()
