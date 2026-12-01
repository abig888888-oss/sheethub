"""
Transaction Enrichment Module for SheetHub

Deliberately minimal.  An earlier version of this module guessed a
`category` (12 classes) and a `merchant` for every transaction, but:

  * keyword classification tops out around 70-80% accuracy because bank
    descriptions are wildly inconsistent;
  * the "merchant" heuristic returned the first whitespace-separated word,
    which for "POS DEBIT CARD PURCHASE" is the useless string "POS";
  * the competitor that reaches $40K MRR in this niche does not offer
    categorisation at all — users want an *accurate table*, then they apply
    their own rules in Excel.

SheetHub's differentiator is the balance check (see balance_check.py), not
category guessing.  So this module now only adds facts that can be derived
with certainty:

  * `direction`  — "income" / "expense", taken from the statement's own
    Debit/Credit columns when present, otherwise from the amount sign;
  * `flags`      — factual markers such as "fee", "transfer", "large_amount"
    that a bookkeeper can filter on;
  * `balance`    — the running balance when the statement provides one.

Nothing here guesses.  If we are not sure, the field stays empty.
"""

from dataclasses import dataclass, asdict
from typing import List, Tuple, Dict, Any
import re

# Fee markers — unambiguous, high precision.
FEE_PATTERNS = [
    r"\bfee\b", r"\bfees\b", r"service charge", r"overdraft", r"\batm\b",
    r"atm (withdrawal|fee)", r"monthly maintenance", r"maintenance fee",
    r"interest charge", r"late fee", r"wire fee", r"foreign transaction fee",
]
# Transfer markers — money moving between the customer's own accounts.
TRANSFER_PATTERNS = [
    r"\btransfer\b", r"\bzelle\b", r"\bvenmo\b", r"\bcash ?app\b",
    r"\bpaypal\b", r"payment to self", r"online transfer", r"\bto savings\b",
    r"\bfrom savings\b", r"\bfrom checking\b", r"\bto checking\b",
    r"account transfer", r"self transfer",
]

# Amounts above this get a "large_amount" marker so bookkeepers can filter.
LARGE_AMOUNT_THRESHOLD = 1000.0

# Direction values used across the API and the Excel/CSV export.
DIRECTION_INCOME = "income"
DIRECTION_EXPENSE = "expense"


@dataclass
class Transaction:
    """A single transaction row."""
    date: str
    description: str
    amount: float
    direction: str = DIRECTION_EXPENSE          # income | expense
    flags: List[str] = None
    balance: float = None                       # running balance, when known

    def __post_init__(self):
        if self.flags is None:
            self.flags = []

    @property
    def is_income(self) -> bool:
        """Backwards-compatible alias for `direction == income`."""
        return self.direction == DIRECTION_INCOME


def detect_flags(description: str, amount: float) -> List[str]:
    """
    Attach factual markers to a transaction.

    Only high-precision, factual markers are used — no category guessing.
    """
    desc = (description or "").lower()
    flags: List[str] = []

    if any(re.search(p, desc) for p in FEE_PATTERNS):
        flags.append("fee")
    if any(re.search(p, desc) for p in TRANSFER_PATTERNS):
        flags.append("transfer")
    if abs(amount or 0.0) > LARGE_AMOUNT_THRESHOLD:
        flags.append("large_amount")

    return flags


def determine_direction(transaction: Dict[str, Any]) -> Tuple[str, float]:
    """
    Decide whether a transaction is income or an expense.

    The statement's Debit/Credit columns are authoritative — that is how
    `validation.extract_transactions_from_table` resolved the sign.  We only
    fall back to the amount sign when the flag is missing.
    """
    amount = float(transaction.get("amount", 0.0) or 0.0)

    is_income = transaction.get("is_income")
    if is_income is not None:
        return (DIRECTION_INCOME if is_income else DIRECTION_EXPENSE), amount

    return (DIRECTION_INCOME if amount > 0 else DIRECTION_EXPENSE), amount


def enrich_transactions(
    transactions: List[Dict[str, Any]]
) -> Tuple[List[Transaction], Dict[str, Any]]:
    """
    Enrich raw transactions with direction, flags and an optional balance.

    Args:
        transactions: list of dicts from
                     validation.extract_transactions_from_table, each with
                     keys `date`, `description`, `amount` and optionally
                     `is_income` / `balance`.

    Returns:
        (list of Transaction, metadata dict)
    """
    enriched: List[Transaction] = []
    metadata = {
        "total_income": 0.0,
        "total_expense": 0.0,
        "transaction_count": 0,
        "flags_count": {},
    }

    for trans in transactions:
        date = trans.get("date", "")
        description = (trans.get("description", "") or "").strip()
        direction, amount = determine_direction(trans)

        balance = trans.get("balance")
        try:
            balance = float(balance) if balance is not None else None
        except (TypeError, ValueError):
            balance = None

        obj = Transaction(
            date=date,
            description=description,
            amount=amount,
            direction=direction,
            flags=detect_flags(description, amount),
            balance=balance,
        )
        enriched.append(obj)

        if direction == DIRECTION_INCOME:
            metadata["total_income"] += amount
        else:
            metadata["total_expense"] += abs(amount)
        metadata["transaction_count"] += 1

        for flag in obj.flags:
            metadata["flags_count"][flag] = metadata["flags_count"].get(flag, 0) + 1

    return enriched, metadata


def transactions_to_dict(transactions: List[Transaction]) -> List[Dict[str, Any]]:
    """Convert Transaction objects to dictionaries for JSON serialisation."""
    out = []
    for t in transactions:
        d = {
            "date": t.date,
            "description": t.description,
            "amount": t.amount,
            "direction": t.direction,
            "flags": t.flags,
        }
        # Keep the legacy keys so older front-ends and saved results still work.
        d["is_income"] = t.direction == DIRECTION_INCOME
        if t.balance is not None:
            d["balance"] = t.balance
        out.append(d)
    return out


# --- Backwards-compatible shims -----------------------------------------
# The old API exposed `classify_transactions` / `transactions_to_dict` and
# returned `category` / `merchant` / `confidence` keys.  External callers
# (and the Phase 1 docs) reference them, so keep the names alive.

def classify_transactions(
    transactions: List[Dict[str, Any]]
) -> Tuple[List[Transaction], Dict[str, Any]]:
    """Deprecated alias for enrich_transactions()."""
    return enrich_transactions(transactions)
