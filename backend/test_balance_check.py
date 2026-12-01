"""Balance check unit tests — run directly: python test_balance_check.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from balance_check import (
    check_balance,
    check_table_balance,
    extract_balance_anchors,
    is_balance_row,
    parse_money,
)

PASS = 0
FAIL = 0


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  ✅ {name}")
    else:
        FAIL += 1
        print(f"  ❌ {name}  {detail}")


print("=" * 60)
print("【A】parse_money")
cases = [
    ("$1,234.56", 1234.56),
    ("(123.45)", -123.45),
    ("-123.45", -123.45),
    ("1234.56-", -1234.56),
    ("$0.99", 0.99),
    ("USD 100", 100.0),
    ("1,000", 1000.0),
    ("€50.00", 50.0),
    ("£25", 25.0),
    ("(1,000.00)", -1000.0),
    ("", None),
    (None, None),
    ("abc", None),
    ("$1,234.56 CR", 1234.56),
    ("$1,234.56 DR", -1234.56),
]
for raw, expected in cases:
    got = parse_money(raw)
    check(f"parse_money({raw!r}) == {expected}", got == expected, f"got {got}")

print()
print("【B】is_balance_row")
check("'Opening Balance' 是余额行", is_balance_row("Opening Balance"))
check("'Closing Balance' 是余额行", is_balance_row("Closing Balance"))
check("'Beginning Balance' 是余额行", is_balance_row("Beginning Balance"))
check("'Ending Balance' 是余额行", is_balance_row("Ending Balance"))
check("'Payroll Deposit' 不是余额行", not is_balance_row("Payroll Deposit"))
check("'Grocery Store' 不是余额行", not is_balance_row("Grocery Store"))

print()
print("【C】check_balance — 平衡正确")
# opening 5000, +3500 credit, +500 credit, -150 -125.50 -200 -65.75 -89.99 debits
txns = [
    {"description": "Payroll Deposit", "amount": 3500.00, "is_income": True},
    {"description": "Transfer In", "amount": 500.00, "is_income": True},
    {"description": "Electricity Bill", "amount": -150.00, "is_income": False},
    {"description": "Grocery Store", "amount": -125.50, "is_income": False},
    {"description": "ATM Withdrawal", "amount": -200.00, "is_income": False},
    {"description": "Restaurant", "amount": -65.75, "is_income": False},
    {"description": "Phone Bill", "amount": -89.99, "is_income": False},
]
opening = 5000.00
expected_closing = opening + 3500 + 500 - (150 + 125.50 + 200 + 65.75 + 89.99)
res = check_balance(txns, opening, expected_closing)
check("status == verified", res.status == "verified", f"got {res.status}")
check("verified is True", res.verified is True)
check(f"expected_closing == {expected_closing}", abs(res.expected_closing - expected_closing) < 0.01,
      f"got {res.expected_closing}")
check("difference 接近 0", res.difference is not None and abs(res.difference) <= 0.02,
      f"got {res.difference}")
check("total_credits == 4000", abs(res.total_credits - 4000) < 0.01, f"got {res.total_credits}")
check("total_debits == 631.24", abs(res.total_debits - 631.24) < 0.01, f"got {res.total_debits}")

print()
print("【D】check_balance — 平衡不符")
res_bad = check_balance(txns, opening, expected_closing + 100)
check("status == mismatch", res_bad.status == "mismatch", f"got {res_bad.status}")
check("verified is False", res_bad.verified is False)
check("difference == 100", res_bad.difference is not None and abs(res_bad.difference - 100) < 0.01,
      f"got {res_bad.difference}")

print()
print("【E】check_balance — 缺少锚点")
res_none = check_balance(txns, None, None)
check("status == unavailable", res_none.status == "unavailable", f"got {res_none.status}")
check("message 非空", len(res_none.message) > 0)

print()
print("【F】余额行不应计入交易")
txns_with_balance_rows = txns + [
    {"description": "Opening Balance", "amount": 5000.00, "is_income": True},
    {"description": "Closing Balance", "amount": 8368.76, "is_income": True},
]
res_filtered = check_balance(txns_with_balance_rows, opening, expected_closing)
check("余额行被排除后仍 verified", res_filtered.status == "verified", f"got {res_filtered.status}")
check("total_credits 未被余额行污染", abs(res_filtered.total_credits - 4000) < 0.01,
      f"got {res_filtered.total_credits}")

print()
print("【G】从真实表格中提取锚点")
table = [
    ["Date", "Description", "Debit", "Credit", "Balance"],
    ["11/01/2026", "Opening Balance", "", "", "$5000.00"],
    ["11/05/2026", "Payroll Deposit", "", "$3500.00", "$8500.00"],
    ["11/06/2026", "Electricity Bill", "$150.00", "", "$8350.00"],
    ["11/26/2026", "Closing Balance", "", "", "$8368.76"],
]
columns = {"date": 0, "description": 1, "debit": 2, "credit": 3, "balance": 4}
o, c, ex = extract_balance_anchors(table, columns)
check(f"opening == 5000.0 (got {o})", o is not None and abs(o - 5000.0) < 0.01)
check(f"closing == 8368.76 (got {c})", c is not None and abs(c - 8368.76) < 0.01)
check(f"excluded == 2 (got {ex})", ex == 2)

res_tbl = check_table_balance(table, columns, txns)
check("表格级校验 verified", res_tbl.status == "verified", f"got {res_tbl.status}")

print()
print("【H】无 Balance 列时从 amount 列读锚点")
table2 = [
    ["Date", "Description", "Amount"],
    ["11/01/2026", "Opening Balance", "$5000.00"],
    ["11/05/2026", "Payroll Deposit", "$3500.00"],
    ["11/26/2026", "Closing Balance", "$8500.00"],
]
cols2 = {"date": 0, "description": 1, "amount": 2}
o2, c2, ex2 = extract_balance_anchors(table2, cols2)
check(f"opening == 5000.0 (got {o2})", o2 is not None and abs(o2 - 5000.0) < 0.01)
check(f"closing == 8500.0 (got {c2})", c2 is not None and abs(c2 - 8500.0) < 0.01)

print()
print("【I】真实 PDF 端到端")
try:
    import pdfplumber
    from validation import identify_transaction_columns, extract_transactions_from_table

    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "Bank_Statement_1.pdf")
    if not os.path.exists(pdf_path):
        pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test_pdfs", "Bank_Statement_1.pdf")

    if os.path.exists(pdf_path):
        with pdfplumber.open(pdf_path) as pdf:
            page = pdf.pages[0]
            tbls = page.extract_tables()
        check("PDF 中提取到表格", bool(tbls))
        if tbls:
            t = tbls[0]
            cols = identify_transaction_columns(t)
            txns, errs = extract_transactions_from_table(t, cols)
            check(f"提取到交易 (got {len(txns)})", len(txns) > 0)
            bc = check_table_balance(t, cols, txns)
            print(f"     → balance status = {bc.status}")
            print(f"     → {bc.message}")
            check("PDF 端到端得到 verified 或 mismatch（而非 unavailable）",
                  bc.status in ("verified", "mismatch"), f"got {bc.status}")
    else:
        print("  ⚠️  未找到测试 PDF，跳过端到端")
except Exception as e:
    print(f"  ⚠️  端到端测试异常: {e}")

print()
print("=" * 60)
print(f"结果: {PASS} 通过 / {FAIL} 失败")
if FAIL:
    sys.exit(1)
print("✅ 全部通过")
