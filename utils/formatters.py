"""Masking and parsing for amount text the user types.

WHY A SEPARATE MODULE: live thousands-separator masking turns the input text
into `"250.000"`. Handing that text to `float()` produces **250.0** -- that
is, 250 thousand lira silently becomes 250 lira. Because money is involved,
this class of error has to be solved in one place, with tests.

THE AMBIGUITY AND HOW IT IS RESOLVED
------------------------------------
On its own `"250.000"` can be two things: Turkish grouping (250 thousand) or
English decimal (250.0). The module resolves this in two layers:

1. A masked input field keeps the CANONICAL numeric value alongside the
   visible text (`canonical_amount_text`); the save path reads that and never
   guesses. No ambiguity remains on masked fields.
2. For hand-written or legacy text, `parse_amount` looks for a strict
   grouping pattern (exact three-digit blocks after the first group, as in
   `1.234.567`); if the pattern holds it treats the separators as grouping,
   otherwise it falls back to the "the last separator is the decimal one"
   heuristic.

NOTE: parsing of exchange/currency API prices is DELIBERATELY kept
separate. That code reads machine text from exchange/currency APIs
("1,500,000.0000"); there, `"250.000"` really can mean 250.0. The two
contexts have different rules, so they were not merged.

"""

import re


DECIMAL_SEPARATOR = ","
GROUP_SEPARATOR = "."


MAX_DECIMALS = 2


_GROUPED_PATTERN = re.compile(r"^\d{1,3}(?:\.\d{3})+$")


MAX_INTEGER_DIGITS = 12


def _digits_and_decimal(text):
    """Turns text into (integer_digit_string, decimal_digit_string | None)."""
    raw = str(text or "")
    mark = current_decimal_separator()

    if mark in raw:
        integer_part, _, decimal_part = raw.partition(mark)
        return (
            re.sub(r"\D", "", integer_part),
            re.sub(r"\D", "", decimal_part)[:MAX_DECIMALS],
        )
    return re.sub(r"\D", "", raw), None


class AmountTooLargeError(ValueError):
    """More integer digits than any real amount has (see MAX_INTEGER_DIGITS).

    Floats lose whole lira above about 15 digits; an amount past the limit
    made later small entries vanish from the balance.
    """


_STRICT_GROUPS = {
    ".": re.compile(r"^[1-9]\d{0,2}(?:\.\d{3})+$"),
    ",": re.compile(r"^[1-9]\d{0,2}(?:,\d{3})+$"),
}


def normalize_number_text(text, *, decimal=DECIMAL_SEPARATOR):
    """Hand-typed number text -> a plain "1234.56" string, or ValueError.

    One set of rules for every field (amounts, prices, quantities, quick add,
    CSV), so the same text can no longer mean 1 in one box and 1000 in the
    box next to it. `decimal` is the user's decimal separator ("," for
    1.234,56 and "." for 1,234.56); the other mark is the grouping one.

    - Both marks present: the LAST one is the decimal separator.
    - Only the decimal mark, once: decimal ("0,125" -> 0.125).
    - Only the grouping mark, once: grouping when it is followed by exactly
      three digits and the part before it is 1-3 digits not starting with 0
      ("1.000" -> 1000, "250.000" -> 250000); otherwise it was meant as a
      decimal mark ("12.50" -> 12.5, "0.500" -> 0.5).
    - The same mark several times: only valid as grouping ("1.234.567").
    """
    group = "." if decimal == "," else ","
    raw = str(text or "").strip()
    cleaned = (
        raw.replace("₺", "").replace("TL", "").replace("TRY", "")
        .replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
        .replace("'", "")
    )
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    if not cleaned:
        raise ValueError("Tutar boş olamaz.")
    if not re.fullmatch(r"[\d.,]+", cleaned) or not re.search(r"\d", cleaned):
        raise ValueError(f"Geçersiz tutar: {text!r}")

    dots, commas = cleaned.count("."), cleaned.count(",")
    if dots and commas:
        last = "." if cleaned.rfind(".") > cleaned.rfind(",") else ","
        other = "," if last == "." else "."
        integer_part, _, fraction = cleaned.rpartition(last)
        if last in integer_part or not _STRICT_GROUPS[other].fullmatch(
            integer_part
        ) and other in integer_part:
            raise ValueError(f"Geçersiz tutar: {text!r}")
        integer = integer_part.replace(other, "")
    elif dots + commas == 0:
        integer, fraction = cleaned, ""
    else:
        mark = "." if dots else ","
        if (dots or commas) > 1:
            if not _STRICT_GROUPS[mark].fullmatch(cleaned):
                raise ValueError(f"Geçersiz tutar: {text!r}")
            integer, fraction = cleaned.replace(mark, ""), ""
        elif mark == group and _STRICT_GROUPS[mark].fullmatch(cleaned):
            integer, fraction = cleaned.replace(mark, ""), ""
        else:
            integer, _, fraction = cleaned.partition(mark)
    integer = integer.lstrip("0") or "0"
    if len(integer) > MAX_INTEGER_DIGITS:
        raise AmountTooLargeError("Tutar çok büyük.")
    return f"{integer}.{fraction}" if fraction else integer


def parse_amount(text, *, max_decimals=None, decimal=None):
    """Converts user amount text to a float; raises ValueError if unreadable.

    Accepted formats:
      "1.500,50"   -> 1500.5   (Turkish: dot grouping, comma decimal)
      "15,000.00"  -> 15000.0  (English: comma grouping, dot decimal)
      "250.000"    -> 250000.0 (strict grouping pattern: three-digit blocks)
      "250.5"      -> 250.5    (does not match the grouping pattern -> decimal)
      "0,125"      -> 0.125    (a single comma is always the decimal mark)
      "1500"       -> 1500.0

    `max_decimals`: refuse text with more digits after the decimal mark
    (money has two; "0,001" used to be read as one lira).
    """
    raw = str(text or "").strip()
    if not raw:
        raise ValueError("Tutar boş olamaz.")
    if "-" in raw or "\u2212" in raw:
        raise ValueError("Tutar negatif olamaz.")
    normalized = normalize_number_text(
        raw, decimal=decimal or current_decimal_separator())
    if max_decimals is not None and "." in normalized:
        if len(normalized.partition(".")[2]) > max_decimals:
            raise ValueError("Çok fazla ondalık basamak.")
    try:
        return float(normalized)
    except ValueError:
        raise ValueError(f"Geçersiz tutar: {text!r}") from None


_decimal_separator = DECIMAL_SEPARATOR


def current_decimal_separator():
    """The decimal mark of the number format the user chose."""
    return _decimal_separator


def current_group_separator():
    return "." if _decimal_separator == "," else ","


def set_decimal_separator(mark):
    global _decimal_separator
    _decimal_separator = "." if mark == "." else ","


def parse_amount_to_float(text, default=0.0):
    """The never-raising variant of `parse_amount`.

    Not used on the save path (there the user has to be told "Invalid
    amount"); this is for places such as previews and live calculations where
    a value must always be present.
    """
    try:
        return parse_amount(text)
    except (ValueError, TypeError):
        return default


def format_amount_input(text):
    """Masks input text live: "250000" -> "250.000".

    To avoid disrupting typing order the decimal part is preserved AS IS:
    when the user types "1500," the comma is not removed (otherwise they
    could never start typing the kurus), and "1500,5" is not completed to
    "1.500,50".
    """
    integer_digits, decimal_digits = _digits_and_decimal(text)


    integer_digits = integer_digits.lstrip("0") or ("0" if integer_digits else "")
    integer_digits = integer_digits[:MAX_INTEGER_DIGITS]

    grouped = ""
    if integer_digits:
        grouped = f"{int(integer_digits):,}".replace(",", current_group_separator())

    if decimal_digits is None:
        return grouped

    return f"{grouped or '0'}{current_decimal_separator()}{decimal_digits}"


def format_amount_value(value):
    """Converts a numeric value into text writable to a masked field.

    1500.5 -> "1.500,50",  250000 -> "250.000,00"

    REQUIRED for programmatic assignments: writing `field.text = f"{1500.0:.2f}"`
    puts `"1500.00"` in the field; because the mask sees no decimal separator
    (comma) there, it counts every digit as an integer and produces
    `"150.000"` -- the value grows a hundredfold. This function supplies the
    decimal with a comma, so the mask preserves it.
    """
    number = float(value or 0)
    if number < 0:
        raise ValueError("Tutar negatif olamaz.")
    return group_number(f"{number:,.{MAX_DECIMALS}f}")


def group_number(english_text):
    """'1,234.50' (Python's own grouping) in the user's number format."""
    return english_text.replace(",", "X").replace(
        ".", current_decimal_separator()).replace("X", current_group_separator())


def canonical_amount_text(text):
    """The canonical, parse-ready form of masked text ("1500.5")."""
    integer_digits, decimal_digits = _digits_and_decimal(text)
    if not integer_digits and not decimal_digits:
        return ""
    base = integer_digits.lstrip("0") or "0"
    if decimal_digits:
        return f"{base}.{decimal_digits}"
    return base


def filter_amount_keystroke(substring, existing_text=""):
    """Input filter for amount fields: digits and a SINGLE decimal separator only.

    Letters, signs and other symbols are dropped immediately. If the user
    types '.' out of English habit, that counts as DECIMAL intent and is
    converted to ',' -- otherwise it could not be told apart from the
    grouping dots the mask produces, and "1500.5" would silently become
    15005.
    """
    text = str(substring or "")
    current = str(existing_text or "")
    mark = current_decimal_separator()
    already_has_decimal = mark in current


    integer_part = current.split(mark)[0]
    integer_digits = sum(1 for char in integer_part if char.isdigit())

    result = []
    for char in text:
        if char.isdigit():
            if not already_has_decimal and integer_digits >= MAX_INTEGER_DIGITS:
                continue
            if not already_has_decimal:
                integer_digits += 1
            result.append(char)
        elif char in (".", ","):
            if not already_has_decimal:
                result.append(mark)
                already_has_decimal = True

    return "".join(result)


