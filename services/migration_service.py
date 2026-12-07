"""Data import/export (migration) service.

For users coming from another platform: the existing data is written
decrypted into a single readable CSV, and transactions from an incoming CSV
are taken in through TransactionService.add_transaction -- so that encryption
and the accounts.balance synchronisation both run atomically from one place.

The CSV schema (a single file, with `kayit_turu` as the discriminating column):
    kayit_turu in {islem, varlik, borc, tekrarlanan}
    islem       -> date, type(income/expense), category, amount, description
    varlik      -> date=purchase date, type=asset type, category=symbol,
                   amount=unit purchase price, quantity=count,
                   description=asset name
    borc        -> amount=total debt, description=debt name,
                   detail="aylik_odeme=..;toplam_taksit=..;odenen_taksit=.."
    tekrarlanan -> date=next due, type=frequency, amount, description=name,
                   detail="otomatik=0/1"

The import reads transaction rows only (asset/debt structures differ too much
to carry across platforms one-to-one); it recognises both this file's own
format and generic CSVs with a "Tarih,Tür,Kategori,Tutar,Açıklama" header.

The column and value names above are the literal strings written to and read
from the file, which is why they are not translated.

"""

import csv
import math
from collections import Counter
import os
import tempfile
from pathlib import Path
from datetime import datetime

from database.db import (
    DEFAULT_ACCOUNT_ID,
    SECRET_KEY,
    managed_connection,
)
from utils.crypto import decrypt
from utils.errors import DecryptionError, KeyUnavailableError


CSV_VERSION_COLUMN = "_helyosfer_csv_version"


CSV_ESCAPE_VERSION = 2


SUPPORTED_CSV_VERSIONS = frozenset({2})

CSV_HEADER = [
    CSV_VERSION_COLUMN,
    "kayit_turu", "tarih", "tur", "kategori", "tutar", "miktar", "aciklama",
    "detay",
]


_RECORD_KINDS = frozenset({"islem", "varlik", "borc", "tekrarlanan"})
_MAX_HEADER_SCAN = 40


_COLUMN_ALIASES = {
    "tarih": "tarih", "date": "tarih",
    "islem tarihi": "tarih", "işlem tarihi": "tarih", "transaction date": "tarih",
    "tur": "tur", "tür": "tur", "type": "tur",
    "islem turu": "tur", "işlem türü": "tur",
    "borc/alacak": "tur", "borç/alacak": "tur", "direction": "tur",
    "kategori": "kategori", "category": "kategori", "harcama kategorisi": "kategori",
    "tutar": "tutar", "miktar": "tutar", "amount": "tutar",
    "islem tutari": "tutar", "işlem tutarı": "tutar",
    "tutar (tl)": "tutar", "tutar (try)": "tutar",
    "aciklama": "aciklama", "açıklama": "aciklama", "description": "aciklama",
    "islem aciklamasi": "aciklama", "işlem açıklaması": "aciklama",
}

def _fold_alias(text):
    import unicodedata

    folded = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in folded if not unicodedata.combining(c)).replace(
        "ı", "i")


_FOLDED_ALIASES = {_fold_alias(k): v for k, v in _COLUMN_ALIASES.items()}
_FOLDED_ALIASES.update({
    "islem tutari (tl)": "tutar", "tutar(tl)": "tutar", "islem tutari tl": "tutar",
    "aciklama/islem": "aciklama", "islem": "aciklama", "detay": "aciklama",
    "valor": "tarih", "valor tarihi": "tarih", "tarih/saat": "tarih",
    "b/a": "tur", "borc / alacak": "tur", "islem tipi": "tur",
})
_INCOME_WORDS = {"gelir", "income", "alacak", "credit", "+", "a", "cr",
                 "giris", "para girisi"}
_EXPENSE_WORDS = {"gider", "expense", "harcama", "borc", "borç", "debit", "-",
                  "b", "dr", "cikis", "para cikisi"}
# Statements that put money out and money in into two columns.
_DEBIT_HEADERS = {"borc", "borc tutari", "cikan", "cikis", "para cikisi",
                  "debit", "giden", "harcama tutari", "odenen"}
_CREDIT_HEADERS = {"alacak", "alacak tutari", "giren", "giris", "para girisi",
                   "credit", "gelen", "yatan"}

_BANK_CATEGORY_HINTS = (
    ("expense", ("migros", "carrefour", "bim", "a101", "sok market", "sok",
                 "file market", "market", "bakkal"), "Süpermarket"),
    ("expense", ("starbucks", "kahve", "restoran", "kafe", "cafe"),
     "Dışarıda Yemek"),
    ("expense", ("yemeksepeti", "getiryemek", "trendyol yemek"),
     "Paket Servis"),
    ("expense", ("taksi", "bitaksi", "uber", "marti"), "Taksi"),
    ("expense", ("opet", "shell", "petrol", "bp", "akaryakit", "benzin",
                 "total"), "Akaryakıt"),
    ("expense", ("netflix", "spotify", "youtube", "icloud", "chatgpt",
                 "disney", "exxen", "blutv"), "Dijital Abonelik"),
    ("expense", ("elektrik", "enerjisa", "ck bogazici"), "Elektrik"),
    ("expense", ("iski", "aski", "su faturasi"), "Su"),
    ("expense", ("igdas", "dogalgaz"), "Doğalgaz"),
    ("expense", ("turkcell", "vodafone", "turk telekom", "superonline"),
     "İnternet"),
    ("expense", ("eczane",), "İlaç/Eczane"),
    ("expense", ("hastane", "klinik"), "Hastane"),
    ("expense", ("trendyol", "hepsiburada", "amazon", "n11"), "Pazaryeri"),
    ("income", ("maas", "bordro", "salary"), "Maaş"),
    ("income", ("iade", "refund"), "İade"),
    ("income", ("faiz",), "Faiz Getirisi"),
)
OTHER_CATEGORY = {"expense": "Diğer Gider", "income": "Diğer Gelir"}


def _fold(text):
    from services.search_service import normalize

    return normalize(text)


def _guess_bank_category(description: str, kind: str = "expense",
                         available=None) -> str:
    """A category for a bank row, matched on whole words of its text.

    Only a category that exists for that direction is chosen: the old guess
    gave an "Iade Migros" refund the expense category Groceries, and named
    categories ("Diğer", "Sağlık") that were never created.
    """
    import re

    words = set(re.findall(r"[a-z0-9]+", _fold(description)))
    folded = " ".join(re.findall(r"[a-z0-9]+", _fold(description)))
    for hint_kind, keywords, category in _BANK_CATEGORY_HINTS:
        if hint_kind != kind:
            continue
        if available is not None and category not in available:
            continue
        for keyword in keywords:
            if (" " in keyword and f" {keyword} " in f" {folded} ") or (
                keyword in words
            ):
                return category
    return OTHER_CATEGORY[kind]


_DATE_FORMATS = [
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
    "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d",
    "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y",
    "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y",
    "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%d-%m-%Y",
    "%d.%m.%y", "%d/%m/%y",
]


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


_CSV_ESCAPE_CHAR = "'"


_CSV_TEXT_COLUMNS = ("tur", "kategori", "aciklama", "detay")
_CSV_TEXT_INDEXES = tuple(
    CSV_HEADER.index(column) for column in _CSV_TEXT_COLUMNS
)


def escape_csv_text(value):
    """Makes user text safe to hand to a spreadsheet without it being
    delivered as a formula. On harmless text it is THE IDENTITY -- no cell is
    corrupted for nothing.
    """
    text = "" if value is None else str(value)
    if text.startswith(_FORMULA_PREFIXES) or text.startswith(_CSV_ESCAPE_CHAR):
        return _CSV_ESCAPE_CHAR + text
    return text


def unescape_csv_text(value):
    """The exact inverse of `escape_csv_text`: strips the leading single apostrophe."""
    text = "" if value is None else str(value)
    if text.startswith(_CSV_ESCAPE_CHAR):
        return text[1:]
    return text


def _escape_row(row):
    """Prepares a row for export: the version marker plus text escaping.

    `row` arrives WITHOUT the version column (the callers produce the data
    columns); the marker is added here, in one place, so that no row goes out
    unmarked.
    """
    escaped = [str(CSV_ESCAPE_VERSION)] + list(row)
    for index in _CSV_TEXT_INDEXES:
        escaped[index] = escape_csv_text(escaped[index])
    return escaped


_AMBIGUOUS = object()


def _row_escape_version(raw):
    """Resolves the row's version marker.

    Returns: the supported version number, `None` (no marker), or
    `_AMBIGUOUS` (there is a marker but it cannot be read or is
    unsupported).
    """
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return _AMBIGUOUS
    try:
        version = int(text)
    except ValueError:
        return _AMBIGUOUS
    if version not in SUPPORTED_CSV_VERSIONS:
        return _AMBIGUOUS
    return version


def get_export_path():
    """Returns the export target: the desktop if there is one, otherwise the user-data directory."""
    home = os.path.expanduser("~")
    for candidate in ("Masaüstü", "Desktop"):
        desktop = os.path.join(home, candidate)
        if os.path.isdir(desktop):
            return os.path.join(desktop, "helyosfer_export.csv")


    from utils.app_paths import data_dir
    return os.path.join(data_dir(), "helyosfer_export.csv")


def _dec(value):
    """Decrypts an encrypted column; returns empty for an old or corrupt
    record that cannot be decrypted, so that one broken row does not bring
    down the whole export.
    """
    try:
        return decrypt(str(value), SECRET_KEY)
    except KeyUnavailableError:


        raise
    except (DecryptionError, ValueError, TypeError):
        from utils.logging_config import get_logger
        get_logger().exception(
            "[VERİ BÜTÜNLÜĞÜ] CSV dışa aktarımında bir alan çözülemedi")
        return ""


def export_all_to_csv(path=None):
    """Writes the transactions + active_assets + active_debts +
    recurring_payments tables, decrypted, into a single CSV. Returns
    (path, row_count).
    """
    path = path or get_export_path()
    rows_out = []


    with managed_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT transaction_date, type, category, amount, description "
            "FROM transactions ORDER BY id"
        )
        for r in cursor.fetchall():
            tur = "gelir" if r["type"] in ("income", "Gelir") else "gider"
            rows_out.append([
                "islem", r["transaction_date"] or "", tur, r["category"] or "",
                _dec(r["amount"]), "", _dec(r["description"]), "",
            ])

        cursor.execute(
            "SELECT asset_name, asset_code, asset_type, purchase_price, quantity, purchase_date "
            "FROM active_assets ORDER BY id"
        )
        for r in cursor.fetchall():
            rows_out.append([
                "varlik", r["purchase_date"] or "", r["asset_type"] or "", r["asset_code"] or "",
                _dec(r["purchase_price"]), _dec(r["quantity"]), r["asset_name"] or "", "",
            ])

        cursor.execute(
            "SELECT debt_name, total_amount, monthly_payment, total_installments, "
            "paid_installments FROM active_debts WHERE is_active = 1 ORDER BY id"
        )
        for r in cursor.fetchall():
            detay = (
                f"aylik_odeme={_dec(r['monthly_payment'])};"
                f"toplam_taksit={r['total_installments']};"
                f"odenen_taksit={r['paid_installments']}"
            )
            rows_out.append([
                "borc", "", "", "", _dec(r["total_amount"]), "", _dec(r["debt_name"]), detay,
            ])

        cursor.execute(
            "SELECT name, amount, category, frequency, next_due_date, "
            "recurrence_day, auto_deduct "
            "FROM recurring_payments WHERE is_active = 1 ORDER BY id"
        )
        for r in cursor.fetchall():
            rows_out.append([
                "tekrarlanan", r["next_due_date"] or "", r["frequency"] or "", r["category"] or "",
                _dec(r["amount"]), "", _dec(r["name"]),
                f"otomatik={r['auto_deduct']};gun={r['recurrence_day']}",
            ])


    # Plaintext finance exports are private files, irrespective of umask.
    # Stage beside the target so replace is atomic and never follows an
    # existing symlink target.
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, staged = tempfile.mkstemp(prefix=".helyosfer-export-", dir=target.parent)
    fd_handed_off = False
    try:


        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", newline="", encoding="utf-8-sig") as f:

            fd_handed_off = True
            writer = csv.writer(f)
            writer.writerow(CSV_HEADER)
            writer.writerows(_escape_row(row) for row in rows_out)
            f.flush(); os.fsync(f.fileno())
        os.replace(staged, target)
        if hasattr(os, "fchmod"):
            os.chmod(target, 0o600)


    except Exception:


        if not fd_handed_off:
            try: os.close(fd)
            except OSError: pass
        try: os.unlink(staged)
        except (FileNotFoundError, PermissionError): pass
        raise

    return path, len(rows_out)


def _normalize_date(raw):
    """Converts a date in one of the supported formats into the form the
    database uses; returns None if it is unrecognised (the row is skipped -- we
    do not invent dates).
    """
    raw = (raw or "").strip()
    if not raw:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    return None


class CsvUnreadableError(ValueError):
    """The file has content, but no table with a date and an amount."""


def _read_text(path):
    """The file as text, whatever Windows program wrote it.

    Turkish bank exports are often in Windows-1254 rather than UTF-8; reading
    those as UTF-8 failed the whole import on the first "Ş".
    """
    raw = Path(path).read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1254", errors="replace")


def _pick_delimiter(line):
    counts = {d: line.count(d) for d in (";", ",", "\t", "|")}
    best = max(counts, key=lambda mark: counts[mark])
    return best if counts[best] else ","


def _header_fields(cells):
    """Folded header cell -> the column it stands for."""
    mapping: dict[str, int] = {}
    for index, cell in enumerate(cells):
        key = _fold(cell).strip().replace("\u0307", "")
        if key in _FOLDED_ALIASES:
            mapping.setdefault(_FOLDED_ALIASES[key], index)
        elif key in _DEBIT_HEADERS:
            mapping.setdefault("borc_tutari", index)
        elif key in _CREDIT_HEADERS:
            mapping.setdefault("alacak_tutari", index)
        elif key == "kayit_turu":
            mapping.setdefault("kayit_turu", index)
        elif key == CSV_VERSION_COLUMN:
            mapping.setdefault(CSV_VERSION_COLUMN, index)
    return mapping


def _locate_header(lines):
    """(line index, delimiter, columns) of the header row, or None.

    Bank statements often start with a few lines about the account before
    the table; the header is the first line that names a date and an amount.
    """
    for number, line in enumerate(lines[:_MAX_HEADER_SCAN]):
        if not line.strip():
            continue
        delimiter = _pick_delimiter(line)
        cells = next(csv.reader([line], delimiter=delimiter), [])
        columns = _header_fields(cells)
        has_amount = "tutar" in columns or (
            "borc_tutari" in columns or "alacak_tutari" in columns
        )
        if "tarih" in columns and has_amount:
            return number, delimiter, columns
    return None


def _signed_amount(raw, *, own_format):
    """A cell's amount as a float with its sign, or None if unreadable."""
    from utils.formatters import normalize_number_text

    text = (raw or "").strip().replace("\u2212", "-")
    if not text:
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative, text = True, text[1:-1]
    if text.startswith("-"):
        negative, text = True, text[1:]
    elif text.endswith("-"):
        negative, text = True, text[:-1]
    for token in ("₺", "TRY", "TL", "try", "tl"):
        text = text.replace(token, "")
    try:
        if own_format:
            # Helyosfer's own export writes plain "1500.25".
            value = float(text.strip())
        else:
            value = float(normalize_number_text(text, decimal=","))
    except ValueError:
        return None
    if not math.isfinite(value):
        return None
    return -value if negative else value


def parse_transactions_csv(path, *, positive_is_expense=False,
                           categories=None, rules=None, mapping=None):
    """Extracts the importable transaction rows from a CSV.

    `positive_is_expense`: for a card statement, which lists purchases as
    positive amounts. `categories`: {"income": set, "expense": set} of the
    categories that exist; a guessed category outside them is not used.
    """
    records, skipped = [], 0
    lines = _read_text(path).splitlines()
    located = _locate_header(lines)
    if located is None:
        if any(line.strip() for line in lines):
            raise CsvUnreadableError("CSV dosyasında tarih ve tutar sütunu bulunamadı.")
        return [], 0
    start, delimiter, columns = located
    if mapping:
        # The user's own choice of columns (the import preview); -1 drops one.
        columns = dict(columns)
        for key, index in mapping.items():
            if index is None or int(index) < 0:
                columns.pop(key, None)
            else:
                columns[key] = int(index)
        if "tutar" in mapping and int(mapping["tutar"]) >= 0:
            columns.pop("borc_tutari", None)
            columns.pop("alacak_tutari", None)
    own_format = CSV_VERSION_COLUMN in columns
    reader = csv.reader(lines[start + 1:], delimiter=delimiter)

    def cell(row, key):
        index = columns.get(key)
        if index is None or index >= len(row):
            return ""
        return row[index] or ""

    for row in reader:
        if not any((value or "").strip() for value in row):
            continue
        unescape = False
        if own_format:
            version = _row_escape_version(cell(row, CSV_VERSION_COLUMN))
            if version is _AMBIGUOUS:
                skipped += 1
                continue
            unescape = version is not None

        def text(key):
            raw = cell(row, key)
            return unescape_csv_text(raw) if unescape else raw

        if "kayit_turu" in columns:
            kind = cell(row, "kayit_turu").strip().lower()
            if kind not in _RECORD_KINDS:
                skipped += 1
                continue
            if kind != "islem":
                continue

        date = _normalize_date(cell(row, "tarih"))
        if not date:
            skipped += 1
            continue

        tx_type = None
        if "tutar" in columns:
            parsed_amount = _signed_amount(cell(row, "tutar"),
                                           own_format=own_format)
        else:
            debit = _signed_amount(cell(row, "borc_tutari"), own_format=False)
            credit = _signed_amount(cell(row, "alacak_tutari"),
                                    own_format=False)
            if debit:
                parsed_amount, tx_type = abs(debit), "expense"
            elif credit:
                parsed_amount, tx_type = abs(credit), "income"
            else:
                parsed_amount = None
        if parsed_amount is None or parsed_amount == 0:
            skipped += 1
            continue

        raw_tur = _fold(text("tur")).strip()
        if tx_type is not None:
            amount = parsed_amount
        elif raw_tur:
            if parsed_amount < 0:
                # A direction word AND a minus sign disagree about which
                # way the money went; the row is not guessed at.
                skipped += 1
                continue
            if raw_tur in _INCOME_WORDS:
                tx_type = "income"
            elif raw_tur in _EXPENSE_WORDS:
                tx_type = "expense"
            else:
                skipped += 1
                continue
            amount = abs(parsed_amount)
        elif "tur" in columns and own_format:
            skipped += 1
            continue
        else:
            negative = parsed_amount < 0
            if positive_is_expense:
                tx_type = "income" if negative else "expense"
            else:
                tx_type = "expense" if negative else "income"
            amount = abs(parsed_amount)
        amount = round(amount, 2)
        if amount == 0:
            skipped += 1
            continue

        description = text("aciklama").strip()
        category = text("kategori").strip()
        available = None if categories is None else categories.get(tx_type)
        if (category and not own_format and available is not None
                and category not in available):
            # A bank's own category name that this profile does not have.
            category = ""
        if not category and rules is not None:
            ruled = rules(description, tx_type)
            if ruled and (available is None or ruled in available):
                category = ruled
        if not category:
            category = _guess_bank_category(description, tx_type, available)

        records.append({
            "date": date,
            "type": tx_type,
            "category": category,
            "amount": amount,
            "description": description,
        })

    return records, skipped


def _is_credit_card(account_id):
    with managed_connection() as conn:
        row = conn.execute(
            "SELECT type FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
    return bool(row) and row[0] == "credit_card"


def _user_rules():
    from services.queries import match_rule

    return match_rule


def _known_categories():
    with managed_connection() as conn:
        rows = conn.execute("SELECT name, type FROM categories").fetchall()
    known: dict[str, set[str]] = {"income": set(), "expense": set()}
    for name, kind in rows:
        if kind in known:
            known[kind].add(name)
    return known


def csv_columns(path):
    """(header cells, {column: index}) as the import would read the file."""
    lines = _read_text(path).splitlines()
    located = _locate_header(lines)
    if located is None:
        raise CsvUnreadableError("CSV dosyasında tarih ve tutar sütunu bulunamadı.")
    start, delimiter, columns = located
    cells = next(csv.reader([lines[start]], delimiter=delimiter), [])
    return cells, columns


def preview_csv(path, account_id, positive_is_expense=None, mapping=None,
                limit=15):
    """What an import would do, without doing it.

    {headers, columns, rows: first `limit` [{date, type, category, amount,
    description, duplicate}], count, skipped, duplicates, net}
    """
    headers, columns = csv_columns(path)
    if positive_is_expense is None:
        positive_is_expense = _is_credit_card(account_id)
    records, skipped = parse_transactions_csv(
        path, positive_is_expense=positive_is_expense,
        categories=_known_categories(), rules=_user_rules(), mapping=mapping,
    )
    present = _existing_transaction_keys(account_id) if records else Counter()
    rows: list[dict] = []
    duplicates, net = 0, 0.0
    for rec in records:
        key = _transaction_key(rec["date"], rec["type"], rec["category"],
                               rec["amount"], rec["description"] or rec["category"])
        duplicate = present[key] > 0
        if duplicate:
            present[key] -= 1
            duplicates += 1
        else:
            net += rec["amount"] if rec["type"] == "income" else -rec["amount"]
        if len(rows) < limit:
            rows.append(dict(rec, duplicate=duplicate))
    if mapping:
        columns = {**columns, **{k: int(v) for k, v in mapping.items()}}
    return {
        "headers": headers, "columns": columns, "rows": rows,
        "count": len(records), "skipped": skipped,
        "duplicates": duplicates, "net": round(net, 2),
        "positive_is_expense": bool(positive_is_expense),
    }


def import_transactions_from_csv(path, account_id=DEFAULT_ACCOUNT_ID,
                                 positive_is_expense=None, mapping=None):
    """Imports the transactions in a CSV through TransactionService.

    Because encryption and the accounts.balance update happen atomically
    inside add_transaction, nothing extra is done here -- every back-dated
    record affects the balance in its own direction (income +, expense -).
    A row that is already in the account -- same moment, direction, category,
    amount and description -- is left out, so importing a file twice does not
    double it. Rows that repeat inside the file itself are all kept.

    Returns (imported_count, skipped_count, net_balance_effect, duplicate_count).
    """
    from services.transaction_service import TransactionService

    records, skipped = parse_transactions_csv(
        path,
        positive_is_expense=(
            _is_credit_card(account_id) if positive_is_expense is None
            else positive_is_expense
        ),
        categories=_known_categories(),
        rules=_user_rules(),
        mapping=mapping,
    )
    present = _existing_transaction_keys(account_id) if records else Counter()
    net_delta = 0.0
    imported = 0
    duplicates = 0
    for rec in records:
        key = _transaction_key(
            rec["date"], rec["type"], rec["category"], rec["amount"],
            rec["description"] or rec["category"],
        )
        if present[key] > 0:
            present[key] -= 1
            duplicates += 1
            continue
        TransactionService.add_transaction(
            account_id=account_id,
            amount=rec["amount"],
            transaction_type=rec["type"],
            category=rec["category"],
            description=rec["description"] or rec["category"],
            transaction_date=rec["date"],


            enforce_credit_limit=False,
            # A year-old "Netflix" row is history, not a subscription that
            # fell due a year ago.
            detect_subscription=False,
        )
        net_delta += rec["amount"] if rec["type"] == "income" else -rec["amount"]
        imported += 1

    return imported, skipped, net_delta, duplicates


def _transaction_key(date, kind, category, amount, description):
    return (str(date)[:19], kind, category, round(float(amount), 2), description)


def _existing_transaction_keys(account_id) -> Counter:
    """How many times each transaction already appears in the account."""
    from database.db import SECRET_KEY, get_connection
    from utils.crypto import decrypt
    from utils.errors import DecryptionError

    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT transaction_date, type, category, amount, description"
            " FROM transactions WHERE account_id = ?", (account_id,),
        ).fetchall()
    finally:
        conn.close()
    present: Counter = Counter()
    for row in rows:
        try:
            amount = float(decrypt(row[3], SECRET_KEY))
            description = decrypt(row[4], SECRET_KEY) if row[4] else ""
        except (DecryptionError, ValueError, TypeError):
            continue
        present[_transaction_key(row[0], row[1], row[2], amount, description)] += 1
    return present
