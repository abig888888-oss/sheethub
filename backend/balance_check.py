"""
Balance Check Module for SheetHub

Validates that extracted transactions reconcile against the statement's own
balance figures. This is the core differentiator: generic PDF-to-Excel tools
extract tables but never prove the numbers add up.

The check follows standard banking reconciliation:

    opening_balance + sum(credits) - sum(debits) == closing_balance

Three outcomes are reported:
  * verified    — the statement reconciles (within a tolerance)
  * mismatch    — the statement does NOT reconcile; the gap is reported
  * unavailable — no balance anchors could be found in the document

Money parsing is deliberately tolerant: bank statements use parentheses for
negatives, currency symbols, thousands separators, trailing signs and
non-breaking spaces.
"""

from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Tuple
import re

# Amounts are compared with a tolerance so that cent-level rounding in the
# source PDF does not produce a false "mismatch".
BALANCE_TOLERANCE = 0.02

# Row labels that identify the opening / closing balance anchors.
OPENING_PATTERNS = [
    r"opening\s+balance",
    r"beginning\s+balance",
    r"balance\s+forward",
    r"balance\s+brought\s+forward",
    r"b\s*f\s+forward",
    r"start(ing)?\s+balance",
    r"previous\s+balance",
    r"期初余额",
]
CLOSING_PATTERNS = [
    r"closing\s+balance",
    r"ending\s+balance",
    r"balance\s+carried\s+forward",
    r"c\s*f\s+forward",
    r"end(ing)?\s+balance",
    r"new\s+balance",
    r"期末余额",
]

# Balance-type rows are not transactions and must never enter the sums.
BALANCE_ROW_PATTERNS = [
    r"opening\s+balance",
    r"beginning\s+balance",
    r"closing\s+balance",
    r"ending\s+balance",
    r"balance\s+forward",
    r"balance\s+brought\s+forward",
    r"balance\s+carried\s+forward",
    r"b\s*f\s+forward",
    r"c\s*f\s+forward",
    r"期初余额",
    r"期末余额",
]


@dataclass
class BalanceCheck:
    """Result of reconciling extracted transactions against statement balances."""
    status: str = "unavailable"          # verified | mismatch | unavailable
    verified: bool = False
    opening_balance: Optional[float] = None
    closing_balance: Optional[float] = None
    expected_closing: Optional[float] = None
    total_credits: float = 0.0
    total_debits: float = 0.0
    difference: Optional[float] = None
    transaction_count: int = 0
    message: str = ""
    source: str = ""                      # where the anchors came from
    excluded_rows: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _clean(text: Any) -> str:
    if text is None:
        return ""
    s = str(text)
    # Normalise unicode spaces that banks sprinkle into PDFs.
    s = s.replace("\xa0", " ").replace("", "")
    return re.sub(r"\s+", " ", s).strip()


def parse_money(raw: Any) -> Optional[float]:
    """
    Parse a money cell into a float.

    Handles: `$1,234.56`, `(123.45)` (accounting negative), `-123.45`,
    `1234.56-`, `1 234,56`, `USD 100`, and bare numbers.
    """
    if raw is None:
        return None
    txt = _clean(raw)
    if not txt:
        return None

    negative = False

    # Accounting parentheses: (123.45)
    if txt.startswith("(") and txt.endswith(")"):
        negative = True
        txt = txt[1:-1].strip()

    # Currency symbols / codes
    txt = re.sub(r"(?i)\b(usd|eur|gbp|jpy|cny|inr|cad|aud|chf|sgd|hkd|mxn|brl|sek|nzd)\b", "", txt)
    txt = txt.replace("$", "").replace("€", "").replace("£", "").replace("¥", "").replace("₹", "")
    txt = txt.replace("R$", "").replace("kr", "").replace("CHF", "").replace("USD", "")
    txt = txt.replace(",", "").replace(" ", "")

    # Sign conventions. The trailing '-' must be stripped BEFORE the numeric
    # match, otherwise "1234.56-" would lose its decimal point.
    if txt.startswith("-"):
        negative = True
        txt = txt[1:]
    elif txt.startswith("+"):
        txt = txt[1:]
    elif txt.endswith("-"):
        negative = True
        txt = txt[:-1]
    elif txt.endswith("DR"):
        negative = True
        txt = txt[:-2]
    elif txt.endswith("CR"):
        txt = txt[:-2]

    if not txt or not re.search(r"\d", txt):
        return None

    # Keep only the numeric part (drops stray letters). Anchored on a digit
    # boundary so a leading date like "11/01" is not mistaken for the amount.
    m = re.search(r"(?<![\d/])\d+(?:[.,]\d+)?(?![\d/])", txt)
    if not m:
        m = re.search(r"\d+(?:[.,]\d+)?", txt)
    if not m:
        return None
    try:
        val = float(m.group().replace(",", "."))
    except ValueError:
        return None
    return -val if negative else val


def _matches_any(text: str, patterns: List[str]) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in patterns)


def is_balance_row(description: str) -> bool:
    """True when a row is a balance anchor rather than a transaction."""
    return _matches_any(_clean(description), BALANCE_ROW_PATTERNS)


def _find_label_column(table: List[List[str]]) -> int:
    """
    Guess which column holds the row label (date/description).
    Preference order: Description → Date → first column.
    """
    if not table:
        return 0
    header = [ _clean(c).lower() for c in table[0] ]
    for keyword in ("description", "merchant", "payee", "details", "transaction", "particulars"):
        for idx, h in enumerate(header):
            if keyword in h:
                return idx
    for idx, h in enumerate(header):
        if "date" in h:
            return idx
    return 0


def _looks_like_date_column(table: List[List[str]], col: int) -> bool:
    """
    True when a column holds dates rather than money.

    Used to keep date columns out of the balance-column heuristic.
    """
    if not table:
        return False

    header = _clean(table[0][col]).lower() if col < len(table[0]) else ""
    if "date" in header or "time" in header or "posted" in header:
        return True

    # Sample a few rows: a real date has a separator and a plausible length.
    samples = 0
    date_like = 0
    for row in table[1:min(len(table), 8)]:
        if col >= len(row):
            continue
        cell = _clean(row[col])
        if not cell:
            continue
        samples += 1
        if re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}", cell):
            date_like += 1
    return samples > 0 and date_like >= max(1, samples - 1)


def _find_balance_column(table: List[List[str]], exclude: List[int]) -> Optional[int]:
    """
    Guess which column holds the running balance.
    Preference: header contains 'balance' → else the right-most numeric column.
    """
    if not table:
        return None
    header = [ _clean(c).lower() for c in table[0] ]
    for idx, h in enumerate(header):
        if idx in exclude:
            continue
        if "balance" in h:
            return idx

    # Fall back to the last column that parses as money in most rows.
    if len(table) < 3:
        return None
    width = max(len(r) for r in table)
    best_col, best_hits = None, 0
    for col in range(width):
        if col in exclude:
            continue
        # Never treat a date column as the balance column — "11/01/2026"
        # parses as a number and would poison the anchors.
        if _looks_like_date_column(table, col):
            continue
        hits = 0
        for row in table[1:]:
            if col < len(row) and parse_money(row[col]) is not None:
                hits += 1
        if hits > best_hits:
            best_col, best_hits = col, hits
    # Require at least half the rows to look numeric.
    if best_col is not None and best_hits >= max(2, (len(table) - 1) // 2):
        return best_col
    return None


def extract_balance_anchors(
    table: List[List[str]],
    columns: Dict[str, int],
) -> Tuple[Optional[float], Optional[float], int]:
    """
    Pull opening / closing balance out of a statement table.

    Looks for rows whose description reads like "Opening Balance" / "Closing
    Balance" and reads the balance from the running-balance column. Falls back
    to the debit/credit/amount column when no balance column exists.

    Returns (opening, closing, excluded_row_count).
    """
    if not table or len(table) < 2:
        return None, None, 0

    label_col = _find_label_column(table)
    exclude = {i for i in (columns.get("debit"), columns.get("credit"), columns.get("amount")) if i is not None}
    exclude.add(label_col)
    balance_col = _find_balance_column(table, exclude)
    if balance_col is None:
        balance_col = columns.get("balance")
    if balance_col is None:
        # No balance column: read the anchor from the signed amount column.
        balance_col = columns.get("amount")
        if balance_col is None or balance_col == label_col:
            return None, None, 0

    opening = None
    closing = None
    excluded = 0

    for row in table[1:]:
        if label_col >= len(row):
            continue
        label = _clean(row[label_col])
        if not label:
            continue

        if not _matches_any(label, OPENING_PATTERNS + CLOSING_PATTERNS):
            continue

        # Read the anchor from the balance column. When there is no balance
        # column we fall back to the amount column, but we must never read the
        # date column — "11/01/2026" would parse as 11.
        value = None
        if balance_col is not None and balance_col < len(row):
            value = parse_money(row[balance_col])
        if value is None:
            for idx, cell in enumerate(row):
                if idx == label_col:
                    continue
                value = parse_money(cell)
                if value is not None:
                    break
        if value is None:
            continue

        excluded += 1
        if opening is None and _matches_any(label, OPENING_PATTERNS):
            opening = value
        elif closing is None and _matches_any(label, CLOSING_PATTERNS):
            closing = value
        elif opening is None:
            opening = value
        elif closing is None:
            closing = value

    return opening, closing, excluded


def check_balance(
    transactions: List[Dict[str, Any]],
    opening: Optional[float],
    closing: Optional[float],
    excluded_rows: int = 0,
    source: str = "statement",
) -> BalanceCheck:
    """
    Reconcile the transaction list against the statement's own balances.

    `transactions` is the list produced by
    validation.extract_transactions_from_table — each entry has an `amount`
    (negative = money out) and an `is_income` flag.
    """
    result = BalanceCheck(source=source, excluded_rows=excluded_rows)
    result.transaction_count = len(transactions)

    # Only real transactions count towards the sums.
    real = [t for t in transactions if not is_balance_row(t.get("description", ""))]
    result.total_credits = sum(t.get("amount", 0.0) for t in real if t.get("amount", 0.0) > 0)
    result.total_debits = sum(-t.get("amount", 0.0) for t in real if t.get("amount", 0.0) < 0)

    if opening is None or closing is None:
        result.status = "unavailable"
        result.message = (
            "No opening/closing balance found in this statement, so the totals "
            "could not be reconciled."
        )
        return result

    result.opening_balance = round(opening, 2)
    result.closing_balance = round(closing, 2)
    expected = opening + result.total_credits - result.total_debits
    result.expected_closing = round(expected, 2)
    diff = round(closing - expected, 2)
    result.difference = diff

    if abs(diff) <= BALANCE_TOLERANCE:
        result.status = "verified"
        result.verified = True
        result.message = (
            f"Balance verified: opening {opening:,.2f} "
            f"+ credits {result.total_credits:,.2f} "
            f"- debits {result.total_debits:,.2f} "
            f"= closing {closing:,.2f}."
        )
    else:
        result.status = "mismatch"
        result.message = (
            f"Balance mismatch of {abs(diff):,.2f}: the statement closes at "
            f"{closing:,.2f} but the extracted transactions only account for "
            f"{expected:,.2f}. Please review the rows marked below."
        )
    return result


def check_table_balance(
    table: List[List[str]],
    columns: Dict[str, int],
    transactions: List[Dict[str, Any]],
) -> BalanceCheck:
    """
    Convenience wrapper: extract the anchors from `table`, then reconcile.
    """
    opening, closing, excluded = extract_balance_anchors(table, columns)
    return check_balance(transactions, opening, closing, excluded)


def check_multiple_tables(
    tables_and_transactions: List[Tuple[List[List[str]], Dict[str, int], List[Dict[str, Any]]]],
) -> BalanceCheck:
    """
    Reconcile several tables that belong to one statement.

    The first table that carries anchors provides them; the transactions of all
    tables are summed together. This supports statements split across pages.
    """
    opening = None
    closing = None
    excluded = 0
    source = ""

    for table, columns, _t in tables_and_transactions:
        o, c, ex = extract_balance_anchors(table, columns)
        excluded += ex
        if o is not None and opening is None:
            opening = o
            source = "statement"
        if c is not None and closing is None:
            closing = c
            source = "statement"

    all_transactions: List[Dict[str, Any]] = []
    for _table, _columns, txns in tables_and_transactions:
        all_transactions.extend(txns)

    return check_balance(all_transactions, opening, closing, excluded, source or "statement")
