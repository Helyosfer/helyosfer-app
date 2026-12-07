"""Every transaction, filtered the way the user asks, and exported as such.

Dates, accounts, categories and directions are filtered in SQL (those
columns are plain); text and amounts are encrypted, so they are filtered in
Python after decrypting. A row that cannot be decrypted is still listed,
marked unreadable, and never counted in the totals.
"""

from __future__ import annotations

import csv
import datetime
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from database.db import COMPLETED_TX_T, SECRET_KEY, managed_connection
from utils.crypto import decrypt
from utils.errors import DecryptionError, KeyUnavailableError

MAX_ROWS = 2000


@dataclass
class TransactionFilter:
    date_from: str = ""      # YYYY-MM-DD, inclusive
    date_to: str = ""        # YYYY-MM-DD, inclusive
    account_id: int = -1
    category: str = ""
    kind: str = ""           # "income" | "expense" | ""
    text: str = ""
    amount_min: float | None = None
    amount_max: float | None = None


def list_transactions(flt: TransactionFilter) -> dict:
    """{rows, income, expense, count, truncated} for the filter, newest first."""
    from services.search_service import normalize

    where = [COMPLETED_TX_T]
    params: list = []
    if flt.date_from:
        where.append("date(t.transaction_date) >= ?")
        params.append(flt.date_from)
    if flt.date_to:
        where.append("date(t.transaction_date) <= ?")
        params.append(flt.date_to)
    if flt.account_id is not None and int(flt.account_id) >= 0:
        where.append("t.account_id = ?")
        params.append(int(flt.account_id))
    if flt.category:
        where.append("t.category = ?")
        params.append(flt.category)
    if flt.kind == "income":
        where.append("t.type IN ('income', 'payment')")
    elif flt.kind == "expense":
        where.append("t.type = 'expense'")
    with managed_connection() as conn:
        rows = conn.execute(
            "SELECT t.id, t.account_id, a.name AS account, t.amount, t.type,"
            " t.category, t.description, t.transaction_date"
            " FROM transactions t LEFT JOIN accounts a ON a.id = t.account_id"
            f" WHERE {' AND '.join(where)}"
            " ORDER BY t.transaction_date DESC, t.id DESC",
            params,
        ).fetchall()

    needle = normalize(flt.text).strip() if flt.text else ""
    found = []
    income = expense = 0.0
    for row in rows:
        readable = True
        try:
            amount = float(decrypt(str(row["amount"]), SECRET_KEY))
            description = (
                decrypt(row["description"], SECRET_KEY) if row["description"] else ""
            )
        except KeyUnavailableError:
            raise
        except (DecryptionError, ValueError, TypeError):
            amount, description, readable = None, "", False
        if needle and needle not in normalize(
            f"{description} {row['category'] or ''} {row['account'] or ''}"
        ):
            continue
        if amount is not None:
            if flt.amount_min is not None and amount < flt.amount_min:
                continue
            if flt.amount_max is not None and amount > flt.amount_max:
                continue
        elif flt.amount_min is not None or flt.amount_max is not None:
            continue
        incoming = row["type"] in ("income", "payment")
        if amount is not None:
            if incoming:
                income += amount
            else:
                expense += amount
        found.append({
            "id": row["id"],
            "account_id": row["account_id"],
            "account": row["account"] or "",
            "amount": amount,
            "type": row["type"],
            "income": incoming,
            "category": row["category"] or "",
            "description": description,
            "date": str(row["transaction_date"] or ""),
            "readable": readable,
        })
    return {
        "rows": found[:MAX_ROWS],
        "count": len(found),
        "truncated": len(found) > MAX_ROWS,
        "income": round(income, 2),
        "expense": round(expense, 2),
    }


def export_transactions(flt: TransactionFilter, path) -> tuple[str, int]:
    """Writes the filtered list to a CSV the import can read back."""
    from services.migration_service import escape_csv_text

    result = list_transactions(flt)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, staged = tempfile.mkstemp(prefix=".helyosfer-list-", dir=target.parent)
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerow(["Tarih", "Hesap", "Tür", "Kategori", "Tutar", "Açıklama"])
            for row in result["rows"]:
                if row["amount"] is None:
                    continue
                day = row["date"][:10]
                try:
                    day = datetime.date.fromisoformat(day).strftime("%d.%m.%Y")
                except ValueError:
                    pass
                writer.writerow([
                    day,
                    escape_csv_text(row["account"]),
                    "gelir" if row["income"] else "gider",
                    escape_csv_text(row["category"]),
                    f"{row['amount']:.2f}".replace(".", ","),
                    escape_csv_text(row["description"]),
                ])
        os.replace(staged, target)
    finally:
        if os.path.exists(staged):
            os.unlink(staged)
    return str(target), result["count"]
