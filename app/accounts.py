"""Controllers for accounts, cards and the add-transaction form."""

from __future__ import annotations

import datetime

from PySide6.QtCore import Property, QObject, Signal, Slot

from app.controllers import display_title, format_amount, short_date
from services.background_task_manager import BackgroundTaskManager
from app.language import known_to_services, later, say, tr
from utils.formatters import AmountTooLargeError, parse_amount
from utils.logging_config import get_logger

CHECKING = "checking"
CREDIT_CARD = "credit_card"
GENERIC_FAILURE = later("This could not be saved. Check the values and try again.")
_NETWORKS = ("Visa", "Mastercard", "Troy")


class FormError(ValueError):
    """A problem with what the user typed; the text is already user-facing."""


def user_message(error: Exception) -> str:
    """The catalog's English text for a service refusal, or a safe fallback.

    Service messages are catalog keys. One that is missing from the catalog
    may carry raw input, so it is never shown as it is.
    """
    if isinstance(error, FormError):
        return str(error)
    text = str(error)
    return tr(text) if known_to_services(text) else say(GENERIC_FAILURE)


def is_explained(error: Exception) -> bool:
    """False when `user_message` can only give its general failure text."""
    return isinstance(error, FormError) or known_to_services(str(error))


def read_amount(text: str, label: str, *, optional: bool = False,
                decimals: int = 2) -> float:
    """Typed amount text -> a float, or a FormError the user can act on.

    `decimals` is how many digits may follow the decimal mark: two for money,
    more for a unit price (a coin can cost 0,00001234).
    """
    text = (text or "").strip()
    if not text:
        if optional:
            return 0.0
        raise FormError(say("Enter the {0}.", label))
    try:
        value = parse_amount(text, max_decimals=decimals)
    except AmountTooLargeError:
        raise FormError(say("The {0} is too large.", label)) from None
    except ValueError:
        if "-" in text or "\u2212" in text:
            raise FormError(say("The {0} cannot be negative.", label)) from None
        raise FormError(say("Enter a valid {0}, for example 1.250,50.", label)) from None
    if value == 0 and not optional:
        # Said plainly: a zero used to come back as "could not be saved".
        raise FormError(say("The {0} must be greater than 0.", label))
    return value


# How far from today a typed date may be. A one-digit slip (2016 for 2026,
# 0001 for 2001) used to be accepted and could back-fill a decade of
# automatic payments in one go.
YEARS_BACK = 50
YEARS_AHEAD = 10


def check_date_range(day: datetime.date) -> datetime.date:
    today = datetime.date.today()
    if day.year < today.year - YEARS_BACK:
        raise FormError(say("That date is too far in the past."))
    if day.year > today.year + YEARS_AHEAD:
        raise FormError(say("That date is too far in the future."))
    return day


def parse_day(text: str) -> datetime.date:
    """'DD.MM.YYYY' (also D.M.YYYY, DD/MM/YYYY, DD-MM-YYYY) -> a date."""
    cleaned = (text or "").strip().replace("/", ".").replace("-", ".")
    try:
        day = datetime.datetime.strptime(cleaned, "%d.%m.%Y").date()
    except ValueError:
        raise FormError(say("Enter the date as DD.MM.YYYY, for example 08.10.2026.")) from None
    return check_date_range(day)


def read_date(text: str) -> str | None:
    """'DD.MM.YYYY' -> a full timestamp; empty means now."""
    text = (text or "").strip()
    if not text:
        return None
    day = parse_day(text)
    now = datetime.datetime.now()
    if day == now.date():
        return None
    return f"{day.isoformat()} {now:%H:%M:%S}"


# What a record the application wrote is, and what removing it does.
_RECORD_NOTES = {
    "debt_payment": later(
        "This is a debt payment. Its date can be changed. Removing it gives the "
        "installments back to the debt and the money back to the account."
    ),
    "card_payment": later(
        "This is a card payment. Its date can be changed. Removing it undoes the "
        "payment on both the account and the card."
    ),
    "asset_purchase": later(
        "This is an asset purchase. Its date can be changed. Removing it takes the "
        "asset out of the portfolio and returns the money."
    ),
    "asset_sale": later(
        "This is an asset sale. Its date can be changed. Removing it puts the asset "
        "back in the portfolio and takes the money out again."
    ),
}


class Moment:
    """What a write returns when it finished something worth celebrating."""

    __slots__ = ("kind", "name")

    def __init__(self, kind: str, name: str):
        self.kind, self.name = kind, name


class _Mutating(QObject):
    """Shared plumbing: run a write off the interface thread, report the outcome."""

    messageChanged = Signal()
    busyChanged = Signal()
    saved = Signal()
    dataChanged = Signal()
    # A moment worth more than "Done": (kind, name), e.g. ("debt", "Car loan")
    # when a debt is paid off. The interface celebrates it.
    celebrated = Signal(str, str)

    def __init__(self, tasks: BackgroundTaskManager, parent=None):
        super().__init__(parent)
        self._tasks = tasks
        self._message = ""
        self._busy = False

    @Property(str, notify=messageChanged)
    def message(self):
        return self._message

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Slot()
    def clearMessage(self):
        self._set_message("")

    def _set_message(self, text: str) -> None:
        if text != self._message:
            self._message = text
            self.messageChanged.emit()

    def _set_busy(self, busy: bool) -> None:
        if busy != self._busy:
            self._busy = busy
            self.busyChanged.emit()

    def _mutate(self, work, *, announce: bool = True) -> None:
        if self._busy:
            return
        self._set_busy(True)

        def succeeded(result):
            self._set_busy(False)
            self._set_message("")
            if isinstance(result, Moment):
                self.celebrated.emit(result.kind, result.name)
            elif announce:
                self.saved.emit()
            self.dataChanged.emit()

        def failed(error):
            self._set_busy(False)
            if not isinstance(error, ValueError):
                get_logger().exception(
                    "Kayıt işlemi başarısız.",
                    exc_info=(type(error), error, error.__traceback__),
                )
            self._set_message(user_message(error))

        self._tasks.submit(
            f"mutate-{id(self)}", lambda _cancel: work(),
            on_success=succeeded, on_error=failed, replace=False,
        )


class AccountsController(_Mutating):
    changed = Signal()

    def __init__(self, tasks: BackgroundTaskManager, parent=None):
        super().__init__(tasks, parent)
        self._accounts: list[dict] = []
        self._cash = "—"
        self._debt = "—"
        self._net = "—"
        self._net_direction = 0
        self.dataChanged.connect(self.refresh)

    # -- state ---------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def accounts(self):
        return self._accounts

    @Property("QVariantList", notify=changed)
    def options(self):
        """Every account, for pickers."""
        return [
            {
                "key": account["id"],
                "label": account["name"],
                "kind": account["kind"],
            }
            for account in self._accounts
        ]

    @Property("QVariantList", notify=changed)
    def checkingOptions(self):
        return [option for option in self.options if option["kind"] == CHECKING]

    @Property(str, notify=changed)
    def cashText(self):
        return self._cash

    @Property(str, notify=changed)
    def debtText(self):
        return self._debt

    @Property(str, notify=changed)
    def netText(self):
        return self._net

    @Property(int, notify=changed)
    def netDirection(self):
        return self._net_direction

    @Slot()
    def refresh(self):
        self._tasks.submit(
            "accounts", lambda _cancel: self._load(),
            on_success=self._apply, on_error=self._load_failed, replace=True,
        )

    @staticmethod
    def _load() -> list[dict]:
        from services.account_service import AccountService
        from services.transaction_service import TransactionService

        from services.installment_service import card_installments

        accounts = AccountService.get_accounts()
        for account in accounts:
            account["recent"] = TransactionService.get_recent_for_account(
                account["id"], limit=3
            )
            account["installments"] = (
                card_installments(account["id"])
                if account["account_type"] == CREDIT_CARD else []
            )
            if account["account_type"] == CREDIT_CARD:
                from services.card_service import card_statement

                account["statement"] = card_statement(account)
        return accounts

    def _apply(self, accounts: list[dict]) -> None:
        self._accounts = [self._view(account) for account in accounts]
        cash = sum(a["balance"] for a in accounts if a["account_type"] == CHECKING)
        debt = sum(a["debt"] for a in accounts if a["account_type"] == CREDIT_CARD)
        net = cash - debt
        self._cash = f"{format_amount(cash)} ₺"
        self._debt = f"{format_amount(debt)} ₺"
        self._net = ("−" if net < 0 else "") + f"{format_amount(net)} ₺"
        self._net_direction = (net > 0) - (net < 0)
        self.changed.emit()

    def _load_failed(self, error) -> None:
        get_logger().exception(
            "Hesaplar yüklenemedi.",
            exc_info=(type(error), error, error.__traceback__),
        )
        self._set_message(say("Accounts could not be loaded."))

    @staticmethod
    def _view(account: dict) -> dict:
        credit = account["account_type"] == CREDIT_CARD
        limit = account["credit_limit"]
        if credit:
            summary = say("{0} ₺ available", format_amount(account['available_limit']))
        else:
            summary = f"{format_amount(account['balance'])} ₺"
        network = next(
            (name for name in _NETWORKS if name.lower() in account["network_logo"].lower()),
            "",
        )
        return {
            "id": account["id"],
            "name": account["name"],
            "kind": account["account_type"],
            "typeLabel": tr(account["type_label"]),
            "summary": summary,
            "balanceText": ("−" if account["balance"] < 0 else "")
            + f"{format_amount(account['balance'])} ₺",
            "debtText": f"{format_amount(account['debt'])} ₺",
            "limitText": f"{format_amount(limit)} ₺",
            "availableText": f"{format_amount(account['available_limit'])} ₺",
            "hasDebt": account["debt"] > 0,
            "usage": min(1.0, account["debt"] / limit) if credit and limit > 0 else 0.0,
            "statementDay": account["statement_date"] or 0,
            "lastFour": account["masked_number"][-4:] if account["has_card_number"] else "",
            "network": network,
            "frozen": account["is_frozen"],
            "onlinePayments": account["online_payments_enabled"],
            "recent": [
                {
                    "date": short_date(item["date"]) if item["date"] else "",
                    "title": display_title(item["description"]),
                    "amount": ("+" if item["type"] == "income" else "−")
                    + format_amount(item["amount"]) + " ₺",
                    "income": item["type"] == "income",
                }
                for item in account["recent"]
            ],
            # Purchases in installments that still have something to bill.
            "installments": [
                {
                    "id": plan["transaction_id"] if plan["transaction_id"] is not None else -1,
                    "title": display_title(plan["description"]),
                    "progress": f"{plan['billed_installments']}/{plan['total_installments']}",
                    "monthlyText": f"{format_amount(plan['monthly_amount'])} ₺",
                    "next": short_date(plan["next_date"].isoformat()),
                }
                for plan in account.get("installments", [])
            ],
            "installmentsLeftText": format_amount(
                sum(plan["remaining_amount"] for plan in account.get("installments", []))
            ) + " ₺",
            "dueDay": account.get("due_day") or 0,
            "statementText": AccountsController._statement_text(account.get("statement")),
            "dueSoon": bool(account.get("statement")) and account["statement"]["left_to_pay"] > 0
            and account["statement"]["days_to_due"] <= 3,
        }

    @staticmethod
    def _statement_text(statement) -> str:
        """'Statement 12.300 ₺ · due 15 Dec · minimum 2.460 ₺ · 9.000 ₺ left to pay'."""
        if not statement:
            return ""
        parts = [
            say("Statement {0} ₺", format_amount(statement["statement_debt"])),
            say("due {0}", short_date(statement["due"])),
        ]
        if statement["statement_debt"] > 0:
            parts.append(say("minimum {0} ₺", format_amount(statement["minimum"])))
            parts.append(
                say("{0} ₺ left to pay", format_amount(statement["left_to_pay"]))
                if statement["left_to_pay"] > 0 else say("paid")
            )
        return "  ·  ".join(parts)

    @Slot(int, str)
    def setDueDay(self, card_id, text):
        from services.card_service import set_due_day

        def work():
            value = (text or "").strip()
            if value and not value.isdigit():
                raise FormError(say("Enter the day as a number from 1 to 31."))
            set_due_day(card_id, int(value) if value else None)

        self._mutate(work)

    # -- actions -------------------------------------------------------------
    @Slot(str, str, str, str, str, str)
    def addAccount(self, kind, name, balance_text, limit_text, statement_day, card_number):
        def work():
            from services.account_service import AccountService

            credit = kind == CREDIT_CARD
            balance = read_amount(
                balance_text, say("current debt") if credit else "balance", optional=True
            )
            limit = read_amount(limit_text, say("card limit")) if credit else 0.0
            digits = "".join(ch for ch in (card_number or "") if ch.isdigit())
            if digits and not 12 <= len(digits) <= 19:
                raise FormError(say("Enter the full card number, or leave it empty."))
            AccountService.create_account(
                name=name,
                account_type=kind,
                initial_balance=balance,
                credit_limit=limit,
                statement_date=(statement_day or "").strip() if credit else None,
                card_number_full=digits or None,
            )

        self._mutate(work)

    @Slot(int, bool)
    def setFrozen(self, account_id, frozen):
        from services.account_service import AccountService

        self._mutate(
            lambda: AccountService.set_card_frozen(account_id, frozen), announce=False
        )

    @Slot(int, bool)
    def setOnlinePayments(self, account_id, enabled):
        from services.account_service import AccountService

        self._mutate(
            lambda: AccountService.set_online_payments(account_id, enabled),
            announce=False,
        )

    @Slot(int, int, str)
    def payDebt(self, card_id, source_id, amount_text):
        def work():
            from services.account_service import AccountService

            if source_id < 0:
                raise FormError(say("Choose the account to pay from."))
            amount = read_amount(amount_text, say("amount"))
            card = AccountService.get_account(card_id)
            if card and 0 < card["debt"] < amount:
                raise FormError(
                    say("The payment cannot exceed the current debt of {0} ₺.", format_amount(card['debt']))
                )
            AccountService.pay_credit_card_debt(card_id, source_id, amount)

        self._mutate(work)

    @Slot(int)
    def deleteCard(self, card_id):
        from services.account_service import AccountService

        self._mutate(lambda: AccountService.delete_credit_card(card_id))


class TransactionFormController(_Mutating):
    stateChanged = Signal()
    categoriesChanged = Signal()

    def __init__(self, tasks: BackgroundTaskManager, parent=None):
        super().__init__(tasks, parent)
        self._last_pending = False
        self._category_revision = 0
        self._removed = None
        self.saved.connect(self.stateChanged)
        self.saved.connect(lambda: self.undoChanged.emit())

    @Property(str, notify=stateChanged)
    def todayText(self):
        return datetime.date.today().strftime("%d.%m.%Y")

    @Property(bool, notify=stateChanged)
    def lastWasPending(self):
        return self._last_pending

    @Property(int, notify=categoriesChanged)
    def categoryRevision(self):
        """Changes whenever the category list does; bindings read it to refresh."""
        return self._category_revision

    @Slot()
    def categoriesEdited(self):
        self._category_revision += 1
        self.categoriesChanged.emit()

    @Slot(str, result="QVariantList")
    def categories(self, transaction_type):
        from services.queries import CategoryService

        from services.transaction_edit_service import SYSTEM_CATEGORIES

        rows = CategoryService.get_categories(transaction_type)
        # Categories the application files its own records under are not
        # offered: a record put there by hand would look like one of them.
        options = [
            {"key": row[1], "label": tr(row[1])}
            for row in rows if row[1] not in SYSTEM_CATEGORIES
        ]
        return sorted(options, key=lambda option: option["label"].casefold())

    @Slot(int, result="QVariantMap")
    def details(self, transaction_id):
        """A transaction as the edit form shows it; empty when it is gone."""
        from services.transaction_edit_service import get_transaction

        try:
            found = get_transaction(transaction_id)
        except ValueError:
            return {}
        try:
            day = datetime.date.fromisoformat(found["date"][:10]).strftime("%d.%m.%Y")
        except ValueError:
            day = ""
        fixed = list(found["fixed"])
        return {
            "id": found["id"],
            # The card's side of a payment lowers what the card owes.
            "kind": "expense" if found["type"] == "expense" else "income",
            "accountId": found["account_id"],
            "category": found["category"],
            "categoryLabel": tr(found["category"]),
            "amountText": "" if found["amount"] is None else format_amount(found["amount"]),
            # Wording the application wrote is shown as the lists show it.
            "description": (
                display_title(found["description"]) if "description" in fixed
                else found["description"]
            ),
            "dateText": day,
            "locked": tr(found["locked"]) if found["locked"] else "",
            "fixed": fixed,
            "note": say(_RECORD_NOTES[found["kind"]]) if found["kind"] in _RECORD_NOTES else "",
        }

    @Slot(int, str, str, int, str, str, str)
    def update(self, transaction_id, transaction_type, amount_text, account_id,
               category, description, date_text):
        def work():
            from services.transaction_edit_service import update_transaction

            from services.transaction_edit_service import get_transaction

            # What is fixed on the record is not asked for again.
            fixed = get_transaction(transaction_id)["fixed"]
            if account_id < 0 and "account" not in fixed:
                raise FormError(say("Choose an account."))
            if not category and "category" not in fixed:
                raise FormError(say("Choose a category."))
            amount = 0.0 if "amount" in fixed else read_amount(amount_text, say("amount"))
            stamp = read_date(date_text) or datetime.date.today().isoformat()
            update_transaction(
                transaction_id, amount, category, (description or "").strip(), stamp[:10],
                account_id=account_id, kind=transaction_type,
            )
            self._last_pending = False

        self._mutate(work)

    @Slot(int)
    def remove(self, transaction_id):
        def work():
            from services.transaction_edit_service import PLAIN, delete_transaction

            removed = delete_transaction(transaction_id)
            self._last_pending = False
            # A plain transaction can be put back as it was. One the app
            # wrote (a card payment, a trade) is undone together with its
            # other half, and is entered again from its own screen instead.
            self._removed = removed if removed.get("kind") == PLAIN else None

        self._mutate(work)

    undoChanged = Signal()

    @Property(bool, notify=undoChanged)
    def canUndo(self):
        return getattr(self, "_removed", None) is not None

    @Slot()
    def forgetUndo(self):
        if getattr(self, "_removed", None) is not None:
            self._removed = None
            self.undoChanged.emit()

    @Slot()
    def undoRemove(self):
        """Puts the last deleted plain transaction back, on its own date."""
        removed = getattr(self, "_removed", None)
        if removed is None:
            return

        def work():
            from services.transaction_service import TransactionService

            TransactionService.add_transaction(
                removed["account_id"], removed["amount"], removed["type"],
                removed["category"], removed["description"],
                transaction_date=removed["date"], detect_subscription=False,
                enforce_credit_limit=False,
            )
            self._removed = None

        self._mutate(work)

    @Slot(str, str, int, str, str, str, int)
    def add(self, transaction_type, amount_text, account_id, category,
            description, date_text, installments):
        def work():
            from services.account_service import AccountService
            from services.transaction_service import TransactionService

            if account_id < 0:
                raise FormError(say("Choose an account."))
            if not category:
                raise FormError(say("Choose a category."))
            amount = read_amount(amount_text, say("amount"))
            stamp = read_date(date_text)
            account = AccountService.get_account(account_id)
            on_card = bool(
                account and account["account_type"] == CREDIT_CARD
                and transaction_type == "expense"
            )
            TransactionService.add_transaction(
                account_id, amount, transaction_type, category,
                (description or "").strip(),
                transaction_date=stamp,
                installments=installments if on_card and installments > 1 else None,
            )
            self._last_pending = bool(
                stamp and stamp[:10] > datetime.date.today().isoformat()
            )

        self._mutate(work)

    @Slot(int, int, str, str, str)
    def transfer(self, source_id, target_id, amount_text, description, date_text):
        def work():
            from services.account_service import AccountService

            if source_id < 0:
                raise FormError(say("Choose the account to pay from."))
            if target_id < 0:
                raise FormError(say("Choose the account that receives the money."))
            if source_id == target_id:
                raise FormError(say("Choose two different accounts."))
            amount = read_amount(amount_text, say("amount"))
            stamp = read_date(date_text)
            target = AccountService.get_account(target_id)
            if target and target["account_type"] == CREDIT_CARD and 0 < target["debt"] < amount:
                raise FormError(
                    say(
                        "The payment cannot exceed the current debt of {0} ₺.",
                        format_amount(target["debt"]),
                    )
                )
            AccountService.transfer_between_accounts(
                source_id, target_id, amount,
                description=(description or "").strip(),
                transaction_date=stamp,
            )
            self._last_pending = False

        self._mutate(work)

    @Slot(str, int)
    def quickAdd(self, raw_text, preferred_account_id=-1):
        """Parses a single-line entry such as '250 Market' or '+5000 Salary' and records it."""
        self.quickAddAs(raw_text, preferred_account_id, "")

    @Slot(str, int, str)
    def quickAddAs(self, raw_text, preferred_account_id, category):
        """Quick add with the category the preview was changed to ('' keeps
        the one guessed)."""
        def work():
            from services.account_service import AccountService
            from services.transaction_service import TransactionService

            all_accounts = AccountService.get_accounts()
            parsed = parse_quick_entry(raw_text, all_accounts)
            account_id = int(preferred_account_id)
            if account_id < 0:
                account_id = parsed["account_id"] if parsed["account_id"] is not None else -1
            if account_id < 0:
                if not all_accounts:
                    raise FormError(say("Add an account first."))
                checking = [a for a in all_accounts if a["account_type"] == CHECKING]
                account_id = checking[0]["id"] if checking else all_accounts[0]["id"]
            stamp = None
            if parsed["date"] and parsed["date"] != datetime.date.today().isoformat():
                stamp = f"{parsed['date']} {datetime.datetime.now():%H:%M:%S}"
            TransactionService.add_transaction(
                account_id,
                parsed["amount"],
                parsed["kind"],
                category or parsed["category"],
                parsed["description"],
                transaction_date=stamp,
            )
            self._last_pending = False

        self._mutate(work)

    @Slot(str, result="QVariantMap")
    def quickPreview(self, raw_text):
        """What Enter would record: {ok, kind, amount, category, label,
        account, date, problem}. Shown under the quick-add box as it is typed."""
        from services.account_service import AccountService

        if not (raw_text or "").strip():
            return {"ok": False, "problem": ""}
        try:
            accounts = AccountService.get_accounts()
            parsed = parse_quick_entry(raw_text, accounts)
        except FormError as error:
            return {"ok": False, "problem": str(error)}
        except (ValueError, OSError) as error:  # unreadable profile data
            get_logger().warning("Hızlı ekleme önizlenemedi: %s", type(error).__name__)
            return {"ok": False, "problem": ""}
        account = None
        if parsed["account_id"] is not None:
            account = next((a for a in accounts if a["id"] == parsed["account_id"]), None)
        if account is None:
            checking = [a for a in accounts if a["account_type"] == CHECKING]
            account = checking[0] if checking else (accounts[0] if accounts else None)
        income = parsed["kind"] == "income"
        day = parsed["date"]
        return {
            "ok": True,
            "kind": parsed["kind"],
            "amount": ("+" if income else "−") + format_amount(parsed["amount"]) + " ₺",
            "category": parsed["category"],
            "label": tr(parsed["category"]),
            "account": account["name"] if account else "",
            "date": short_date(day) if day else say("today"),
            "problem": "",
        }


_QUICK_KEYWORDS = {
    "expense": (
        (("market", "migros", "bim", "a101", "sok", "carrefour", "gida", "grocery", "groceries", "supermarket"), "Süpermarket"),
        (("kahve", "starbucks", "kafe", "cafe", "restoran", "yemek", "lunch", "dinner", "coffee", "burger", "pizza"), "Dışarıda Yemek"),
        (("yakit", "benzin", "mazot", "opet", "shell", "petrol", "fuel", "gas"), "Akaryakıt"),
        (("taksi", "uber", "bitaksi", "taxi"), "Taksi"),
        (("otobus", "metro", "ulasim", "akbil", "istanbulkart", "bus", "transit", "train"), "Toplu Taşıma"),
        (("kira", "rent"), "Ev Kirası"),
        (("elektrik", "electric", "electricity"), "Elektrik"),
        (("dogalgaz", "gaz", "heating"), "Doğalgaz"),
        (("internet", "fiber", "wifi", "turknet", "superonline"), "İnternet"),
        (("telefon", "turkcell", "vodafone", "telekom", "mobile", "phone"), "Cep Telefonu"),
        (("netflix", "spotify", "youtube", "disney", "abonelik", "prime"), "Dijital Platformlar"),
        (("eczane", "ilac", "pharmacy", "medicine"), "İlaç/Eczane"),
        (("hastane", "doktor", "hospital", "doctor", "clinic"), "Hastane"),
        (("kiyafet", "giyim", "zara", "lcw", "mavi", "clothes", "shirt", "coat"), "Kıyafet"),
        (("spor", "gym", "fitness"), "Spor Salonu"),
        (("kitap", "kirtasiye", "book"), "Kitap/Kırtasiye"),
    ),
    "income": (
        (("maas", "salary", "payroll", "wage"), "Maaş"),
        (("prim", "bonus"), "Prim"),
        (("freelance", "proje", "danismanlik", "client"), "Freelance"),
        (("kira", "rent"), "Ev Kirası (Gelir)"),
        (("temettu", "dividend"), "Temettü"),
        (("faiz", "interest"), "Faiz Getirisi"),
        (("iade", "refund"), "İade"),
    ),
}


# Endings Turkish adds to a word ("faizi", "marketten", "kirasi"), in the
# folded form `normalize` gives. A keyword matches a word only as itself or
# with one of these after it, so "kira" finds "kirasi" but not "kiraz", and
# "su" never finds "sushi" or "supermarket".
_SUFFIXES = frozenset((
    "i", "u", "a", "e", "si", "su", "sa", "se", "yi", "yu", "ya", "ye",
    "in", "un", "nin", "nun", "na", "ne", "da", "de", "ta", "te", "dan",
    "den", "tan", "ten", "la", "le", "yla", "yle", "lar", "ler", "lari",
    "leri", "ci", "cu", "ciler", "cular", "s",
))
_NUMBER = r"[+\u2212-]?\d[\d.,]*"


def _word_matches(word: str, keyword: str) -> bool:
    return word == keyword or (
        word.startswith(keyword) and word[len(keyword):] in _SUFFIXES
    )


def _phrase_in(words: list[str], phrase: str) -> bool:
    """Whole-word match of a (possibly multi-word) folded phrase."""
    import re

    parts = re.findall(r"[a-z0-9]+", phrase)
    if not parts:
        return False
    for start in range(len(words) - len(parts) + 1):
        window = words[start:start + len(parts)]
        if window[:-1] == parts[:-1] and _word_matches(window[-1], parts[-1]):
            return True
    return False


def _match_category(words, kind, available):
    """The category a note names, by whole words; "" if none does."""
    from services.search_service import normalize

    for cat in available:
        if _phrase_in(words, normalize(cat)) or _phrase_in(words, normalize(tr(cat))):
            return cat
    available_set = set(available)
    for keywords, target_cat in _QUICK_KEYWORDS.get(kind, ()):
        if target_cat in available_set and any(
            _phrase_in(words, keyword) for keyword in keywords
        ):
            return target_cat
    return ""


_DAY_WORDS = {
    "bugun": 0, "today": 0, "dun": 1, "yesterday": 1, "evvelsi": 2,
    "onceki": 2,
}


def _take_tokens(text: str, accounts) -> tuple[str, str | None, int | None]:
    """Strips a date word ("dün", "yesterday", "05.11") and an account name
    from a quick-add line. Returns (rest, iso date or None, account id or None)."""
    import re
    from services.search_service import normalize

    day = None
    account_id = None
    words = text.split()
    kept = []
    for word in words:
        folded = normalize(word).strip(".,")
        if folded in _DAY_WORDS and day is None:
            day = datetime.date.today() - datetime.timedelta(days=_DAY_WORDS[folded])
            continue
        match = re.fullmatch(r"(\d{1,2})[./](\d{1,2})(?:[./](\d{4}))?", word)
        if match and day is None:
            try:
                year = int(match.group(3) or datetime.date.today().year)
                candidate = datetime.date(year, int(match.group(2)), int(match.group(1)))
            except ValueError:
                candidate = None
            if candidate is not None and candidate <= datetime.date.today():
                day = candidate
                continue
        kept.append(word)
    rest = " ".join(kept)
    # An account named in the note ("250 market kart"): the longest name that
    # appears as whole words wins.
    folded_rest = f" {normalize(rest)} "
    for account in sorted(accounts or (), key=lambda a: -len(a["name"])):
        name = normalize(account["name"]).strip()
        if name and f" {name} " in folded_rest:
            account_id = account["id"]
            pattern = re.compile(re.escape(account["name"]), re.IGNORECASE)
            rest = pattern.sub("", rest, count=1).strip() or rest
            break
    return rest, (day.isoformat() if day else None), account_id


def parse_quick_entry(raw_text: str, accounts=None) -> dict:
    """Extracts amount, direction, description and a best-guess category from one line.

    - The amount is the number at the end of the line when there is one
      ("3 kahve 150" is 150), otherwise the one at the start.
    - "+" means income and "-" spending; with neither, a note that names an
      income ("45.000 Maaş") is income and anything else is spending.
    - Categories are matched on whole words (with Turkish endings), so
      "Süpermarket" is no longer the water bill and "kiraz" is not rent.
    """
    import re
    from services.queries import CategoryService
    from services.search_service import normalize
    from services.transaction_edit_service import SYSTEM_CATEGORIES

    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise FormError(say("Enter the {0}.", say("amount")))
    cleaned, day, account_id = _take_tokens(cleaned, accounts)
    if not cleaned:
        raise FormError(say("Enter the {0}.", say("amount")))

    trailing = re.match(rf"^(.*?)\s+({_NUMBER})\s*(?:₺|tl|TL)?$", cleaned)
    leading = re.match(rf"^({_NUMBER})\s*(?:₺|tl|TL)?(?:\s+(.*))?$", cleaned)
    if trailing and re.search(r"\D", trailing.group(1) or ""):
        note, raw_num = trailing.group(1), trailing.group(2)
    elif leading:
        raw_num, note = leading.group(1), leading.group(2) or ""
    elif trailing:
        note, raw_num = trailing.group(1), trailing.group(2)
    else:
        raise FormError(say("Enter a valid {0}, for example 1.250,50.", say("amount")))

    raw_num = raw_num.strip()
    num_text = raw_num.lstrip("+\u2212- ").strip()
    amount = read_amount(num_text, say("amount"))
    description = (note or "").strip()
    words = re.findall(r"[a-z0-9]+", normalize(description))

    def options(kind):
        return [
            row[1] for row in CategoryService.get_categories(kind)
            if row[1] not in SYSTEM_CATEGORIES
        ]

    from services.queries import match_rule

    if raw_num.startswith("+"):
        kind = "income"
    elif raw_num.startswith(("-", "\u2212")):
        kind = "expense"
    else:
        # The user's own rules first, then the built-in guesses.
        as_income = (match_rule(description, "income")
                     or _match_category(words, "income", options("income")))
        as_expense = (match_rule(description, "expense")
                      or _match_category(words, "expense", options("expense")))
        kind = "income" if as_income and not as_expense else "expense"

    available = options(kind)
    chosen = ""
    if words:
        ruled = match_rule(description, kind)
        chosen = ruled if ruled in available else _match_category(words, kind, available)
    if not chosen:
        default_cat = "Maaş" if kind == "income" else (
            "Diğer Gider" if "Diğer Gider" in available else "Süpermarket")
        chosen = default_cat if default_cat in available else (
            available[0] if available else default_cat)

    return {
        "kind": kind,
        "amount": amount,
        "category": chosen,
        "description": description,
        "date": day,
        "account_id": account_id,
    }
