"""Bank statements as Turkish banks really write them."""

import os
import tempfile
import unittest
from unittest import mock

from services.migration_service import parse_transactions_csv


def _write(content, encoding="utf-8"):
    fd, path = tempfile.mkstemp(suffix=".csv")
    os.close(fd)
    with open(path, "w", encoding=encoding, newline="") as handle:
        handle.write(content)
    return path


class BankStatementParsingTest(unittest.TestCase):
    def _parse(self, content, encoding="utf-8", **kwargs):
        path = _write(content, encoding)
        self.addCleanup(os.unlink, path)
        return parse_transactions_csv(path, **kwargs)

    def test_turkish_thousands_are_not_read_as_decimals(self):
        records, skipped = self._parse(
            "Tarih;Açıklama;Tutar\n"
            "01.11.2026;KIRA;-45.000\n"
            "02.11.2026;MARKET;-1.250\n"
            "03.11.2026;ARABA;-1.234.567\n"
            "04.11.2026;KAHVE;-1.250,50\n"
        )
        self.assertEqual(skipped, 0)
        self.assertEqual([r["amount"] for r in records],
                         [45000.0, 1250.0, 1234567.0, 1250.5])

    def test_a_windows_1254_file_is_read(self):
        records, skipped = self._parse(
            "Tarih;Açıklama;Tutar\n15.01.2026;ŞOK MARKET İSTANBUL;-120,00\n",
            encoding="cp1254",
        )
        self.assertEqual(skipped, 0)
        self.assertEqual(records[0]["description"], "ŞOK MARKET İSTANBUL")

    def test_upper_case_turkish_headers_after_a_preamble(self):
        records, _ = self._parse(
            "Hesap No: 1234-5678\n"
            "Dönem: 01.11.2026 - 30.11.2026\n"
            "\n"
            "TARİH;AÇIKLAMA;İŞLEM TUTARI\n"
            "05.11.2026;ECZANE;-85,00\n"
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["amount"], 85.0)
        self.assertEqual(records[0]["category"], "İlaç/Eczane")

    def test_separate_debit_and_credit_columns(self):
        records, _ = self._parse(
            "Tarih;Açıklama;Borç;Alacak\n"
            "05.11.2026;MIGROS;350,00;\n"
            "06.11.2026;MAAS ODEMESI;;52.000,00\n"
        )
        self.assertEqual([(r["type"], r["amount"]) for r in records],
                         [("expense", 350.0), ("income", 52000.0)])

    def test_a_refund_is_income_and_never_an_expense_category(self):
        records, _ = self._parse(
            "Tarih;Açıklama;Tutar\n07.11.2026;IADE MIGROS;+99,90\n")
        self.assertEqual(records[0]["type"], "income")
        self.assertEqual(records[0]["category"], "İade")

    def test_words_are_matched_whole(self):
        records, _ = self._parse(
            "Tarih;Açıklama;Tutar\n07.11.2026;SUSHI BAR;-300,00\n")
        self.assertNotEqual(records[0]["category"], "Su")

    def test_a_card_statement_lists_purchases_as_positive(self):
        records, _ = self._parse(
            "Tarih;Açıklama;Tutar\n"
            "07.11.2026;MIGROS;250,00\n"
            "10.11.2026;ODEME;-250,00\n",
            positive_is_expense=True,
        )
        self.assertEqual([r["type"] for r in records], ["expense", "income"])

    def test_unknown_categories_fall_back_to_ones_that_exist(self):
        records, _ = self._parse(
            "Tarih;Açıklama;Tutar\n07.11.2026;XYZ LTD;-10,00\n",
            categories={"expense": {"Diğer Gider"}, "income": set()},
        )
        self.assertEqual(records[0]["category"], "Diğer Gider")


class ImportDoesNotInventSubscriptionsTest(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._folder.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._folder.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database
        from services.account_service import AccountService

        initialize_database()
        self.account = AccountService.create_account("Main", "checking", 1000.0)

    def test_an_old_netflix_row_is_history_only(self):
        from database.db import managed_connection
        from services.migration_service import import_transactions_from_csv

        path = _write("Tarih;Açıklama;Tutar\n05.01.2025;NETFLIX.COM;-149,99\n")
        self.addCleanup(os.unlink, path)
        imported, *_ = import_transactions_from_csv(path, self.account)
        self.assertEqual(imported, 1)
        with managed_connection() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM recurring_payments").fetchone()[0]
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()


class PreviewAndMappingTest(ImportDoesNotInventSubscriptionsTest):
    test_an_old_netflix_row_is_history_only = None
    def test_the_preview_changes_nothing_and_counts_what_would_happen(self):
        from services.account_service import AccountService
        from services.migration_service import preview_csv

        path = _write("Tarih;Açıklama;Tutar;Bakiye\n"
                      "05.11.2026;MIGROS;-350,00;650,00\n"
                      "06.11.2026;MAAS;52.000,00;52.650,00\n")
        self.addCleanup(os.unlink, path)
        result = preview_csv(path, self.account)
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["net"], 51650.0)
        self.assertEqual(result["headers"][3], "Bakiye")
        self.assertEqual(AccountService.get_account(self.account)["balance"], 1000.0)

    def test_a_chosen_column_replaces_the_detected_one(self):
        from services.migration_service import import_transactions_from_csv

        path = _write("Tarih;Açıklama;Tutar;Tutar2\n05.11.2026;X;-1,00;-99,00\n")
        self.addCleanup(os.unlink, path)
        imported, _skipped, net, _dup = import_transactions_from_csv(
            path, self.account, mapping={"tutar": 3})
        self.assertEqual((imported, net), (1, -99.0))
