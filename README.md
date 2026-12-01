<div align="center">

<img src="extension/icons/icon128.png" width="96" alt="SheetHub logo">

# SheetHub

**Bank statement PDFs to Excel — with the totals verified.**

Most PDF-to-Excel converters extract and hope. You get a spreadsheet and no way
to tell whether rows were dropped. A lossy conversion looks exactly like a
correct one.

SheetHub reconciles the extraction against the statement's own opening and
closing balance, so a missing row surfaces as a mismatch instead of a file that
looks fine and isn't.

[![Live site](https://img.shields.io/badge/site-pdfsheetly.vip-2563eb?style=flat-square)](https://pdfsheetly.vip)
[![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)](LICENSE)
[![Chrome Web Store](https://img.shields.io/badge/chrome-extension-store-4285F4?style=flat-square&logo=googlechrome)](https://chromewebstore.google.com/)

</div>

---

## What it does

- **Finds transaction tables automatically** in a PDF — no drawing boxes, no column mapping
- **Extracts** date, description, amount, direction, and a set of flags
- **Classifies** transactions — payroll, transfer, fee, large amount, and 8 more
- **Reconciles the totals** — opening balance + credits − debits vs. closing balance
- **Exports** formatted `.xlsx` or `.csv`
- Handles both statement layouts: a single amount column with signs, and separate debit/credit columns
- Currency-tolerant money parsing: `$1,234.56`, `(1,234.56)`, `1.234,56`

### Balance verification

Every export carries one of three statuses:

| Status | Meaning |
|---|---|
| `verified` | Opening + credits − debits = closing, to the cent |
| `mismatch` | Does not reconcile — the difference is shown |
| `unavailable` | The PDF had no balance rows to check against |

`verified` means the tool found *consistent internal balances*. It does not
guarantee it understood every row semantically — treat it as a strong error
check, not a substitute for reviewing the output.

---

## Try it

🌐 **Web app** → https://pdfsheetly.vip

Free for your first few pages, no card required.

There is also a **Chrome extension** in this repo — see
[`extension/`](extension/) for the architecture notes and
[`extension/README.md`](extension/README.md) for how to load it.

---

## Pages

| Page | What it covers |
|---|---|
| [Bank Statement to Excel Converter](https://pdfsheetly.vip/bank-statement-to-excel) | The core tool — converting a bank statement PDF to Excel |
| [SheetHub vs Tabula, Parsio & Google Drive](https://pdfsheetly.vip/alternatives) | How it compares to the alternatives people already use |
| [Pricing](https://pdfsheetly.vip/pricing) | Free tier and paid plans |
| [Privacy](https://pdfsheetly.vip/privacy) | What is collected, why, and for how long |
| [Terms](https://pdfsheetly.vip/terms) | Terms of use |

---

## How it works

```
PDF ──► pdfplumber ──► column classifier ──► transaction extraction
                                                    │
                                                    ▼
                                         opening / credits / debits / closing
                                                    │
                                                    ▼
                                            reconciliation ──► verified | mismatch
```

### The parts worth reading

| File | What it does |
|---|---|
| [`backend/balance_check.py`](backend/balance_check.py) | The reconciliation algorithm — money parsing, balance-row detection, multi-table aggregation |
| [`backend/classification.py`](backend/classification.py) | Maps extracted transactions to 12 categories |
| [`backend/validation.py`](backend/validation.py) | Column detection — decides which columns are debit, credit, date, description |
| [`backend/test_balance_check.py`](backend/test_balance_check.py) | 43 unit tests covering the money parser and the balance algorithm |
| [`backend/local_verify.py`](backend/local_verify.py) | End-to-end check against the real sample statements in `tests/` |

### Running it locally

```bash
cd backend
pip install -r requirements.txt
python local_verify.py          # full flow against tests/*.pdf
python test_balance_check.py    # unit tests
```

The frontend is Next.js:

```bash
cd frontend
npm install
npm run dev
```

---

## Chinese / 中文

**银行对账单 PDF 转 Excel —— 而且会验账。**

大多数 PDF 转 Excel 工具是「提取完就算」。你拿到一个表格，但无法判断它是不是漏了行。
一个丢行的转换结果，看起来和一个正确的完全一样。

SheetHub 会用对账单自身的期初余额和期末余额做校验：提取出的每一笔收入、每一笔支出，
加起来必须等于余额差。差多少、差在哪，都会明确告诉你。

**三种校验状态：**

| 状态 | 含义 |
|---|---|
| `verified` | 期初 + 收入 − 支出 = 期末，分毫不差 |
| `mismatch` | 对不上，会显示差额 |
| `unavailable` | PDF 里没有可用的余额行，无法校验 |

**使用：** https://pdfsheetly.vip

免费额度足够试几页，不需要信用卡。

**网页版** | **定价** | **隐私政策**

---

## Privacy

Files are uploaded to the server for processing and the original PDF is deleted
from disk as soon as the tables are detected. The extracted rows are kept so
you can reopen or re-download the result. We never sell your data and never
use statement contents for advertising.

Full details: [privacy policy](https://pdfsheetly.vip/privacy)

---

## Contributing

Issues and pull requests are welcome — especially **real bank statement
layouts that break the parser**. If a PDF layout fails, please attach a
redacted sample and open an issue describing the layout.

---

## License

MIT — see [LICENSE](LICENSE).
