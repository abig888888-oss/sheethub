# Reddit 发贴文案 — SheetHub

> 发帖原则（reddit 用户对广告味极其敏感，被举报就没了）：
> 1. **标题不写产品名**，写痛点或问题
> 2. **正文第一句就说"我做了什么"，不要写"欢迎使用"**
> 3. **坦白说明是自建工具**，Reddit 接受"我做了个工具"，不接受"求点击"
> 4. **链接放最后**，且必须真的有用
> 5. **每篇按社区调性重写**，不要复制粘贴
> 6. 发之前先看该社区的规则，flair 要选对
>
> ⚠️ **发之前请自行确认账号状态**。新账号 + 立即发外链 = 几乎必被 shadowban。
> 建议：先正常参与该社区 1-2 周，再发。

> 🚫 **不要伪装身份。**
> `docs/推广/Reddit推广计划.md`（旧版）里有几处写法是**不能用的**：
> - "I'm an accountant who got tired of..." —— 我们不是会计师
> - "It's saved my firm 20+ hours per month" —— 没有这个客户
> - "Saves 2-3 hours per month on accounting" —— 没有依据的效果承诺
>
> Reddit 对虚假身份的容忍度是零，一旦被戳穿，帖子会被删、账号会被标记，
> 而且会连累后面所有帖子。下面的文案全部是**"我做了个工具"**的诚实框架，
> 没有冒充从业者，也没有编造效果数据。
> 效果数字只保留工具自己算出来的真实数据（余额校验差额、提取行数）。

---

## 社区规则实况（2026-12-02 核实）

> ⚠️ **下面这张表是核实过的，不要按旧版本发。**
> 原文档把 r/Accounting、r/productivity、r/banking、r/personalfinance 都列为可发，
> **实际规则不允许**。按旧表发 = 帖子秒删 + 账号被标记。

| 社区 | 自我推广政策 | 判定 | 备注 |
|---|---|---|---|
| **r/Excel** | 允许 ≤10% 配额；**仅文字帖可带链接** | ✅ **唯一可直接发** | 发帖前先看当日配额 |
| **r/PDF** | freemium 产品**必须先 ModMail 获批** | ⚠️ **需前置审批** | 见下方 ModMail 模板 |
| r/Accounting | 完全禁止发网站 | ❌ | 只可回答问题 |
| r/productivity | 任何形式自我推广都禁止 | ❌ | 只可回答问题 |
| r/banking | 禁个人网站链接 | ❌ | 只可回答问题 |
| r/personalfinance | 未盈利也禁 | ❌ | 只可回答问题 |
| r/dataisbeautiful | 视觉化要求高 | ❌ | 我们没有可视化 |
| r/selfhosted | 强调自托管 | ❌ | 我们用云服务 |
| r/chrome | 插件还没上架 | ❌ | 上了再考虑 |

**结论：**
1. **r/Excel** —— 直接发（先养号）
2. **r/PDF** —— 先提 ModMail，等批准再发
3. 其余社区 —— **只回答问题，不发链接**（这反而是最可信的养号方式）

---

## r/PDF ModMail 请求模板

> r/PDF 允许 freemium 产品发帖，但**必须先通过 ModMail 申请**。
> 直接发帖 = 30 秒内被移除。
> **现在提申请**，审批期可能几天，正好等 Chrome 商店审核。

**收件人**：`reddit.com/r/PDF` 的 modmail
（ModMail 入口：<https://www.reddit.com/r/PDF/about/message>）

**主题**：`[modmail] Free tool for converting bank statement PDFs to Excel with balance verification`

**正文**：
```
Hi r/PDF mods,

I'd like permission to post a tool I built that converts bank statement PDFs
to Excel (or CSV).

Why I'm asking first: the tool is freemium — free tier with no card required,
paid tier for higher page limits — and I understand r/PDF requires modmail
approval for that.

What the tool does:
- Finds transaction tables in a PDF automatically (no manual column mapping)
- Extracts date, description, amount, and direction
- Reconciles the extracted transactions against the statement's own opening and
  closing balance, and reports one of three statuses: verified / mismatch /
  unavailable
- Exports formatted .xlsx or .csv

The balance check is the differentiator. Most converters extract and hope —
a dropped row looks exactly like a correct spreadsheet. This one tells you
whether the numbers reconcile, and if they don't, shows the difference.

I read the rules that self-promotion should be limited to specific types of
content, and that the post should be genuinely useful rather than an ad. I
believe this fits: the post explains a real problem (how to know whether a
PDF-to-Excel conversion lost anything) and the tool is free to use.

Privacy note, since this sub deals with sensitive documents: PDFs are uploaded
for processing and the original file is deleted from the server as soon as the
tables are detected. Privacy policy: https://pdfsheetly.vip/privacy

Happy to adjust the post, remove the link if you'd prefer, or post a
comment-only version instead. Let me know what works for the sub.

Thanks for your time.
```

**注意事项**：
- 主动说明"我知道规则要求 ModMail 审批" —— 这本身是加分的
- 主动提出"可以不发链接 / 可以改成只评论" —— 大幅提高批准概率
- 附隐私政策链接 —— r/PDF 对隐私敏感
- 拿到批准后再发主帖，**并且在帖子顶部说明"已获 mod 批准"**（可选，但更安全）

---

## 优先级排序（按核实后的规则修正）

| 社区 | 成员 | 匹配度 | 发帖时间建议 |
|---|---|---|---|
| **r/Excel** | 1.3M | ⭐⭐⭐⭐⭐ | 工作日上午，**先养号 2-3 天** |
| **r/PDF** | 1.2M | ⭐⭐⭐⭐⭐ | **ModMail 批准后**，工作日上午 |
| r/Accounting | 300K | ⭐⭐⭐⭐⭐ | ⛔ 禁发链接，**只回答问题** |
| r/productivity | 1.5M | ⭐⭐⭐⭐ | ⛔ 禁发链接，**只回答问题** |
| r/banking | 100K | ⭐⭐⭐⭐ | ⛔ 禁发链接，**只回答问题** |
| r/personalfinance | 3.8M | ⭐⭐⭐ | ⛔ 禁发链接，**只回答问题** |
| r/dataisbeautiful | - | ⭐⭐ | ❌ 不建议 |
| r/selfhosted | - | ❌ | ❌ 不建议，我们用云服务 |
| r/chrome | - | ❌ | 插件上架后再考虑 |

---

## 1. r/PDF — 主帖 ⚠️ **需 ModMail 批准后才能发**

> **不要直接发。** r/PDF 允许 freemium 产品，但要求先走 ModMail 审批。
> 直接发 = 30 秒内被移除。
> **ModMail 申请模板见上方。** 现在就提申请，等审批期间正好让 Chrome 商店过审。

**标题**
```
Finally a PDF-to-Excel converter that tells me when the numbers don't add up
```

**正文**
```
I got tired of PDF-to-Excel tools that silently produce garbage. You upload a bank
statement, you get a spreadsheet, and there's no way to tell if it actually
captured everything. So I built one that checks itself.

What it does:
- Finds transaction tables in a PDF automatically
- Extracts date / description / amount / direction
- Reconciles against the statement's own opening and closing balance

That last part is the important one. If the statement opens at $6,000 and closes
at $9,458.76, it adds up every credit and debit it found and tells you whether
that's consistent. If it isn't, you get a warning instead of a file that looks
right and isn't.

Getting a "verified" badge on the output is the point. It's the difference
between a spreadsheet you can hand to an accountant and one you have to check
row by row.

Free to use, no signup for the first few pages:
https://pdfsheetly.vip

Happy to answer questions or fix edge cases — there are definitely weird bank
PDF layouts out there.
```

**Flair**：`Discussion` 或 `Resource`（看该社区当天可选项）

**评论准备**：有人问"支持 XX 银行吗" → 答"PDF 布局不针对具体银行，通用表格识别，不支持的一般也能出"；有人问隐私 → 答"文件传服务器处理，检测完立刻删原始 PDF，和网站版行为一致"

---

## 2. r/Excel — 主帖 ✅ **可发**

> **这是唯一现在就能发的社区。** 先养号 2-3 天（正常评论、回答问题、不带链接），
> 账号有正常活动记录后再发，否则大概率 shadowban。
> 注意 r/Excel 的 10% 配额 —— 发之前看当日配额还剩多少。

**标题**
```
Built a tool that converts bank statement PDFs to Excel and actually validates them
```

**正文**
```
Most PDF→Excel converters give you a spreadsheet. This one gives you a
spreadsheet plus proof it's correct.

The problem I kept hitting: after converting a bank statement, there was no way
to know if the conversion was complete. A dropped row looks exactly like a
correct spreadsheet. You'd only find out later, when the totals didn't match
what your bank said — and by then you'd already sent it somewhere.

So the tool reconciles as it goes. It reads the statement's opening balance,
sums every debit and credit it extracted, and checks that against the closing
balance. Output comes with a status:

- `verified` — opening + credits − debits = closing, matches to the cent
- `mismatch` — the numbers don't reconcile, and it tells you the difference
- `unavailable` — no balance rows found in this PDF

The `mismatch` case is arguably more useful than `verified`. It tells you the
conversion needs a look before you trust it.

It also flags transactions by type (payroll, transfer, fee, large amount) and
handles the usual currency parsing mess — `$1,234.56`, `(1,234.56)`, `1.234,56`.

https://pdfsheetly.vip

Feedback welcome, especially on bank layouts that break it.
```

**Flair**：`Excel` 或 `Tool`

**评论区预埋**：
- "Does it handle credit/debit in separate columns?" → "Yes, it detects both a single amount column with signs and separate debit/credit columns."
- "What about non-bank PDFs?" → "It works on any PDF with tabular data, but the balance reconciliation is specific to statements."

---

## 3. r/Accounting — 主帖 ⛔ **规则禁止发链接，仅供回答问题时参考**

> **不要发。** r/Accounting 明确禁止自我推广网站链接。
> 但这个社区的人懂行 —— **在这里认真回答别人的问题**（不带链接），
> 是建立账号可信度最好的方式，也是我们最该去的地方。
> 回答里的专业度会被看到，链接放不放反而次要。


**标题**
```
I built a bank statement reconciler that validates PDF-to-Excel extractions
```

**正文**
```
A few words to anyone doing month-end or audit prep on client bank statements:
the hardest part of converting a statement PDF to Excel isn't the conversion.
It's proving the conversion didn't lose anything.

You can check a handful of rows by eye. You can't check two hundred.

So I made the tool do the check itself. It extracts the opening balance, the
credits, the debits, and the closing balance, and reconciles them. Every export
carries one of three statuses:

**verified** — reconciles to the cent
**mismatch** — doesn't reconcile, with the difference shown
**unavailable** — statement had no balance rows to check against

For `unavailable` I'd still eyeball it. For `verified` you can hand it over
without a second pass, which is the actual time saving.

One caveat I'd want you to know upfront: parsing accuracy depends on the
statement layout. If the numbers come out as `verified`, that means the tool
found consistent internal balances — it doesn't guarantee it understood every
row semantically. Treat it as a strong error check, not as a substitute for
looking at the output.

https://pdfsheetly.vip

If you do this regularly, I'd be interested in what breaks it.
```

**Flair**：`Accounting` / `Tools`

**这条最可能带来高质量反馈** —— 这个社区的人会指出真实的坑。

---

## 4. r/productivity — 主帖 ⛔ **规则禁止任何形式自我推广**

> **不要发。** 该社区禁止任何形式的自我推广，连工具分享也不行。
> 同样只用于回答问题养号。


**标题**
```
Small tool: bank statement PDF → Excel in one click, with a sanity check
```

**正文**
```
Made a small web tool for a tedious recurring task: turning bank statement PDFs
into spreadsheets.

The part I cared about was adding a check that most converters skip. It tells
you whether the numbers in the extracted spreadsheet reconcile against the
statement's own opening and closing balance. If they don't, it says so instead
of handing you a file that looks fine.

Useful if you do month-end prep, expense tracking, or just want to see where
your money went without manually retyping a PDF.

https://pdfsheetly.vip

Free tier covers a few pages, no card needed. Feedback appreciated.
```

**Flair**：`工具` / `Software`

---

## 5. r/banking — 主帖 ⛔ **规则禁止个人网站链接**

> **不要发。** 只用于回答问题养号。


**标题**
```
Built a tool that converts bank statement PDFs to Excel and checks the totals
```

**正文**
```
Made something for anyone who downloads a PDF statement and then retypes it
into a spreadsheet (or pays a converter to do it badly).

Upload the PDF, it finds the transaction table, gives you Excel/CSV. It also
reads the opening and closing balance from the statement and tells you if the
transactions it extracted actually add up to that difference.

A "verified" badge means: opening + deposits − withdrawals = closing, exactly.
A "mismatch" means check the file before using it.

https://pdfsheetly.vip

Bank PDF layouts vary a lot, so if yours doesn't work I'd like to hear about it.
```

**Flair**：`Personal Finance` / `Tool`

---

## 6. r/personalfinance — 主帖 ⛔ **规则禁止（含未盈利产品）**

> **不要发。** 该社区连未盈利的工具都不允许分享。
> 只用于回答问题养号。


**标题**
```
[Tool] I built a bank statement PDF converter that double-checks the arithmetic
```

**正文**
```
Not a finance tool — a document tool. But it might be relevant if you track
spending by exporting statements.

It converts a statement PDF to a spreadsheet, and rather than just trusting the
output it verifies the extracted transactions reconcile against the statement's
opening and closing balance. So instead of a spreadsheet that might be missing
a transaction, you get one flagged as verified or not.

https://pdfsheetly.vip

Free for a few pages. No signup required for the first conversion.
```

**Flair**：`Tools` / `Insurance`（不相关时选 Tools）

**注意**：这个社区对自推广容忍度较低，如果收到负面反馈就删帖换下一个社区。

---

## 7. Hacker News — Show HN

**标题**
```
Show HN: I built a bank statement PDF to Excel converter that verifies the totals
```

**正文**
```
Most PDF-to-Excel tools extract and hope. You get a spreadsheet and no way to
tell whether rows were dropped — a lossy conversion looks exactly like a
correct one.

I built one that reconciles the extraction against the statement's own opening
and closing balance. Every export reports verified / mismatch / unavailable.

Technical bits:
- pdfplumber for table extraction, custom column classifier to handle both
  "single amount column with signs" and "separate debit/credit columns"
- Tolerant money parsing ($1,234.56 / (1,234.56) / 1.234,56)
- 43 unit tests around the money parser and the balance algorithm

https://pdfsheetly.vip

Interested in the edge cases where bank statement layouts break the parser.
```

**时机**：美东时间上午 8-10 点发（HN 流量高峰）。发完盯评论区回复，别跑。

---

## 8. Product Hunt — 发布清单

**产品名**：SheetHub
**一句话**：`Bank statement PDFs to Excel — with the totals verified`
**标签**：`Productivity`、`Finance`、`Developer Tools`

**描述**（300 字内）：
```
Convert bank statement PDFs to clean Excel or CSV. Unlike other converters,
SheetHub verifies the extraction: it reconciles every transaction against the
statement's opening and closing balance and tells you if the numbers add up.

Free for your first few pages. No card required.
```

**首条评论**（PM 必发，用来占住置顶）：
```
Hey! We're a small team. The core idea: a PDF converter that doesn't ask you
to trust it.

Most converters extract and hope. SheetHub reconciles the extracted
transactions against the statement's own opening and closing balance, so a
dropped row shows up as a "mismatch" with the difference, rather than a
spreadsheet that looks fine and isn't.

Would love feedback on which statement layouts we handle badly.
```

**素材需求**：
- Logo（128×128）→ 已有 `extension/icons/icon128.png`
- 截图 3 张（1280×800 或 640×400）：
  1. 首页
  2. 上传后选择表格的界面
  3. 结果页带 "Balance verified" 徽章
- 视频 GIF（可选，但能显著提升排名）

---

## 发帖纪律（很重要）

- **不要**同一天在多个社区发同一篇 —— reddit 会识别
- **不要**用同一账号一天发超过 1 篇到不同社区
- 每篇之间**至少间隔 3-4 天**，改文案、改标题
- **回复每一条评论**，哪怕是 "thanks" —— 评论区活跃度直接影响排名
- 如果被移除/举报，**不要重发同样的内容**，换角度
- 优先**先当回答者**：在相关问题下认真回答 10 个问题，建立账号可信度，再发帖

---

## 追踪表

> 状态图例：🟡 养号中　🟢 已发　🔴 被移除/禁止　⚪ 未开始

| 日期 | 社区 | 帖子链接 | 状态 | 点击 | 注册 |
|---|---|---|---|---|---|
| | r/Excel | | 🟡 养号 2-3 天后发 | | |
| | r/PDF | | ⚪ 待 ModMail 批准 | | |
| | r/Accounting | | 🟡 只回答问题，不发链接 | | |
| | r/productivity | | 🟡 只回答问题，不发链接 | | |
| | r/banking | | 🟡 只回答问题，不发链接 | | |
| | r/personalfinance | | 🟡 只回答问题，不发链接 | | |
| | Hacker News | | ⚪ 未开始 | | |
| | Product Hunt | | ⚪ 未开始 | | |
| | Chrome Web Store | | ⚪ 未开始（DR 99 外链） | | |
| | Medium | | ⚪ 未开始 | | |
| | DEV.to | | ⚪ 未开始 | | |
| | AlternativeTo | | ⚪ 未开始（DR 89） | | |
| | G2 | | ⚪ 未开始（DR 91） | | |
| | SlideShare | | ⚪ 未开始（DR 95） | | |
| | Issuu | | ⚪ 未开始（DR 94） | | |

> 发布后 48 小时回来填数据，并在 3 天后回复所有未回的评论。
