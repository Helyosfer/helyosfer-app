"""Controller for the full, filterable list of transactions."""

from __future__ import annotations

import datetime

from PySide6.QtCore import Property, Signal, Slot

from app.accounts import FormError, _Mutating, parse_day
from app.controllers import display_title, format_amount, short_date
from app.language import later, say, tr
from services.background_task_manager import BackgroundTaskManager
from utils.logging_config import get_logger

KINDS = (("", later("All")), ("expense", later("Spending")), ("income", later("Income")))


class TransactionListController(_Mutating):
    changed = Signal()
    noticeChanged = Signal()

    def __init__(self, tasks: BackgroundTaskManager, parent=None):
        super().__init__(tasks, parent)
        self._rows: list[dict] = []
        self._summary = ""
        self._filter = {}
        self._notice = ""
        self._generation = 0

    @Property("QVariantList", notify=changed)
    def rows(self):
        return self._rows

    @Property(str, notify=changed)
    def summary(self):
        return self._summary

    @Property(str, notify=noticeChanged)
    def notice(self):
        return self._notice

    @Property("QVariantList", constant=True)
    def kinds(self):
        return [{"key": key, "label": say(label)} for key, label in KINDS]

    def _build(self, date_from, date_to, account_id, category, kind, text,
               amount_min, amount_max):
        from services.transaction_list_service import TransactionFilter
        from utils.formatters import parse_amount

        def day(value):
            return parse_day(value).isoformat() if (value or "").strip() else ""

        def amount(value):
            if not (value or "").strip():
                return None
            try:
                return parse_amount(value)
            except ValueError:
                raise FormError(say("Enter a valid {0}, for example 1.250,50.",
                                    say("amount"))) from None

        return TransactionFilter(
            date_from=day(date_from), date_to=day(date_to),
            account_id=int(account_id), category=category or "",
            kind=kind or "", text=(text or "").strip(),
            amount_min=amount(amount_min), amount_max=amount(amount_max),
        )

    @Slot(str, str, int, str, str, str, str, str)
    def apply(self, date_from, date_to, account_id, category, kind, text,
              amount_min, amount_max):
        try:
            self._filter = self._build(date_from, date_to, account_id, category,
                                       kind, text, amount_min, amount_max)
        except FormError as error:
            self._set_message(str(error))
            return
        self._set_message("")
        self.refresh()

    @Slot()
    def refresh(self):
        from services.transaction_list_service import (
            TransactionFilter, list_transactions,
        )

        flt = self._filter or TransactionFilter(
            date_from=(datetime.date.today() - datetime.timedelta(days=90)).isoformat())
        self._generation += 1
        generation = self._generation

        def loaded(result):
            if generation != self._generation:
                return
            self._rows = [self._row(item) for item in result["rows"]]
            text = say("{0} transactions", result["count"])
            if result["truncated"]:
                text += say(" (the newest {0} are shown)", len(result["rows"]))
            text += "  ·  " + say("in {0} ₺", format_amount(result["income"]))
            text += "  ·  " + say("out {0} ₺", format_amount(result["expense"]))
            self._summary = text
            self.changed.emit()

        def failed(error):
            get_logger().exception(
                "İşlem listesi yüklenemedi.",
                exc_info=(type(error), error, error.__traceback__))
            self._set_message(say("The transactions could not be loaded."))

        self._tasks.submit(
            "transaction-list", lambda _cancel: list_transactions(flt),
            on_success=loaded, on_error=failed, replace=True,
        )

    @staticmethod
    def _row(item: dict) -> dict:
        if item["readable"]:
            amount = ("+" if item["income"] else "−") + format_amount(item["amount"]) + " ₺"
            title = display_title(item["description"] or item["category"])
        else:
            amount, title = "—", say("Unreadable record")
        return {
            "id": item["id"],
            "date": short_date(item["date"]) + " " + item["date"][:4],
            "title": title,
            "category": tr(item["category"]),
            "account": item["account"],
            "amount": amount,
            "income": item["income"],
            "readable": item["readable"],
        }

    @Slot(str)
    def exportCsv(self, url):
        from app.settings import local_path
        from services.transaction_list_service import (
            TransactionFilter, export_transactions,
        )

        flt = self._filter or TransactionFilter()

        def work():
            return export_transactions(flt, local_path(url, ".csv"))

        def done(result):
            import os

            self._notice = say(
                "Exported {0} rows to {1}. The file is not encrypted; store it carefully.",
                result[1], os.path.basename(result[0]))
            self.noticeChanged.emit()

        self._set_busy(True)

        def finished(result):
            self._set_busy(False)
            done(result)

        def failed(error):
            self._set_busy(False)
            get_logger().warning("Liste dışa aktarılamadı: %s", type(error).__name__)
            self._set_message(say(
                "The file could not be saved there. Choose another location."))

        self._tasks.submit("transaction-list-export", lambda _cancel: work(),
                           on_success=finished, on_error=failed)
