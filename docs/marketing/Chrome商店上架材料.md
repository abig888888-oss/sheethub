# Chrome Web Store 上架材料

> SheetHub 扩展上架所需的全部文案与说明。
> 逐项复制粘贴即可。
> 参考：droidHZ《如何上架 chrome 插件带来高质量外链》—— chromewebstore 的 DR 是 99。

---

## 1. 商店基本信息

| 字段 | 值 |
|---|---|
| 商品名称（45 字符内） | `SheetHub — Bank Statement to Excel` |
| 简短说明（132 字符内） | `Convert bank statement PDFs to Excel with balance verification. Free for first pages.` |
| 类别 | `Productivity` |
| 语言 | English |

---

## 2. 详细说明（最多 10000 字符）

```
Turn a bank statement PDF into a spreadsheet you can trust.

Most PDF-to-Excel converters extract and hope. You get a file, and no way to
tell whether rows were dropped — a lossy conversion looks exactly like a
correct one.

SheetHub reconciles the extraction against the statement's own opening and
closing balance. If the numbers don't add up, you get told the difference
instead of a file that looks right and isn't.

WHAT IT DOES
• Finds transaction tables in a PDF automatically — no drawing boxes, no
  column mapping
• Extracts date, description, amount, and direction
• Reconciles opening balance + credits − debits against the closing balance
• Exports a formatted .xlsx or .csv
• Handles both statement layouts: a single amount column with signs, and
  separate debit/credit columns
• Currency-tolerant parsing: $1,234.56, (1,234.56), 1.234,56

THE THREE CHECK RESULTS
• verified — opening + credits − debits = closing, to the cent
• mismatch — does not reconcile; the difference is shown
• unavailable — the PDF had no balance rows to check against

"verified" means the tool found consistent internal balances. It is a
strong error check, not a substitute for reviewing your own output.

WORKS ON
Chase, Wells Fargo, Bank of America, Citi, Capital One, and most other
bank statement layouts. The parser is layout-based rather than
bank-specific, so unusual statements usually still work.

PRIVACY
PDFs are uploaded for processing and the original file is deleted from the
server as soon as the tables are detected. Extracted rows are kept so you
can reopen or re-download the result. Your data is never sold and never
used for advertising.

Free for the first few pages, no card required.
```

---

## 3. 权限用途说明（商店必填，逐条对应 manifest）

| 权限 | 用途说明（英文，商店用） |
|---|---|
| `storage` | Stores the last conversion result locally so you can reopen or re-download it without re-uploading your file. |
| `activeTab` | Reads the PDF you explicitly select from your own device. Only runs when you click the extension icon. |
| `downloads` | Saves the generated Excel file to your downloads folder. |
| `alarms` | Schedules cleanup of stale conversion jobs. |
| `host_permissions: https://pdfsheetly.vip/*` | Sends your selected PDF to pdfsheetly.vip for parsing, and downloads the result. This is the only domain contacted. |

**Data Safety 表单要点**：

| 问题 | 答案 |
|---|---|
| 是否收集用户数据？ | 是 —— 用户主动选择的 PDF 内容会传输到 pdfsheetly.vip 处理 |
| 收集什么？ | 用户选择上传的 PDF 文件内容及其提取出的交易行 |
| 收集目的 | 应用的单一功能（转换文件） |
| 是否出售？ | 否 |
| 是否用于广告？ | 否 |
| 是否加密传输？ | 是（HTTPS） |
| 用户能否删除数据？ | 是 —— 提取后的行保存在服务器，可通过删除账户请求移除；原始 PDF 处理后立即删除 |

隐私政策 URL：`https://pdfsheetly.vip/privacy`

---

## 4. 商店截图

需要 **5 张**（1280×800 或 640×400）。以下是从网站可复用的素材：

| # | 内容 | 建议 |
|---|---|---|
| 1 | **主界面** —— popup 已选好文件的状态 | 展示品牌 + 核心动作 |
| 2 | **表格检测结果** —— 列出检测到的表和页码 | 证明"自动识别" |
| 3 | **交易预览** —— 前若干行，带分类标签 | 证明"提取准确" |
| 4 | **verified 徽章** —— 三种状态里挑 verified | **最重要的一张** —— 差异化点 |
| 5 | **下载** —— 拿到 .xlsx 的状态 | 闭环 |

**缺的素材**（要补）：
- [ ] 4 张截图（1280×800）—— 用 `browser_take_screenshot` 就能截
- [ ] 小图标 128×128 —— `extension/icons/icon128.png` 已有，需确认尺寸合规

---

## 5. 上架步骤

1. 登录 <https://chrome.google.com/webstore/devconsole>
2. **注册开发者账号** —— **一次性 $5 费用**
   - 账号类型选 **交易者（Trader）** —— 我们有 freemium 定价
   - 需要：地址（**要地址证明材料**）、手机号
3. **「发布新商品」** → 上传 zip
4. 填上面的基本信息 + 详细说明 + 权限说明 + 隐私政策
5. 上传 5 张截图
6. 填数据安全表格
7. 提交审核 —— **一般等 5-6 天**
8. 通过后商店页面会展示你的网站链接 → **DR 99 的 dofollow 外链**

### 打包命令

```bash
cd extension
zip -r ../sheethub-extension-v0.1.0.zip . -x ".*"
```

---

## 6. 商店文案里的关键约束 ⚠️

**不能写**：
- ❌ "files never leave your computer" —— 解析在服务端做，文件确实上传了
  （`extension/README.md` 里明确记了这个坑）
- ❌ "100% accurate" —— verified 只代表内部余额自洽
- ❌ "works with every bank" —— 没有验证过所有银行

**应该写**：
- ✅ "Balance-verified output" —— 这是差异化
- ✅ 隐私政策如实说明："PDFs are uploaded for processing and the original file
  is deleted from the server as soon as the tables are detected"
- ✅ 三种状态都列出，包括 `unavailable` —— 诚实

---

## 7. 提交前 checklist

- [ ] zip 打包完成
- [ ] 5 张截图（1280×800）
- [ ] 隐私政策页线上可访问（`https://pdfsheetly.vip/privacy`）
- [ ] 权限用途说明填好
- [ ] 数据安全表格填好
- [ ] 开发者账号已注册（$5）
- [ ] 详细说明里的银行列表只写确认过的
- [ ] manifest version 递增（0.1.0 → 上架版建议 1.0.0）
- [ ] 商店链接里包含 `pdfsheetly.vip`（这是拿外链的关键）
