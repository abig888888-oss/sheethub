# SheetHub Chrome 插件 —— 开发与打包

## 目录结构

```
extension/
├── manifest.json              # MV3 清单
├── icons/                     # 16/32/48/128 图标
└── src/
    ├── popup/                 # 弹窗 UI（HTML + CSS + JS）
    │   ├── popup.html
    │   ├── popup.css
    │   └── popup.js           # 状态机：选文件 → 选表 → 提取 → 预览 → 下载
    ├── background/
    │   └── service-worker.js  # 消息路由 + 会话保活
    └── lib/
        └── api.js             # 后端 API 客户端
```

## 本地加载

Chrome 新版会忽略 `--load-extension` 命令行参数。请用图形界面加载：

1. 打开 `chrome://extensions`
2. 右上角开启「开发者模式」
3. 点「加载已解压的扩展程序」，选择 `extension/` 目录

### 自动化测试

仓库里的两个脚本用 CDP 的 `Extensions.loadUnpacked` 接口加载插件，
可在无头环境下跑完整验证：

```bash
python3 scripts/test_extension_load.py   # 加载 + 渲染 + 消息往返 + 后端连通
python3 scripts/test_extension_e2e.py    # 真实银行账单 PDF 全流程
```

`test_extension_e2e.py` 会真实注册账号、上传 `tests/Bank_Statement_1.pdf`、
提取交易、执行余额校验、下载 Excel 文件 —— 全部打真实线上后端，不 mock。

## 架构决策

### 为什么解析放在服务端

PDF 表格解析（pdfplumber）、交易分类、余额对账都在 `backend/` 里。
把 pdfplumber 编译成 WASM 再在浏览器里重写一遍余额校验逻辑，
带来的维护成本远大于收益，而且余额校验是本项目的核心差异化，
两套实现必然漂移。

**代价**：文件会离开用户设备。这与网站版本行为一致
（检测完表格后立即删除 PDF），但商店文案里**不能**声称
「文件永不离开你的电脑」。

### 为什么上传在 popup 而不在 service worker

`chrome.runtime.sendMessage` 使用 JSON 序列化，**无法传输二进制**。
File / ArrayBuffer 传到 worker 会变成空对象 `{}`，导致
`FormData.append()` 抛 `parameter 2 is not of type 'Blob'`。

因此上传动作直接在 popup 页面里完成 —— popup 有 DOM 访问权，
能拿到真正的 File 对象。

### 后端契约（已核对 backend/main.py）

| 接口 | 请求 | 响应关键字段 |
|---|---|---|
| `POST /api/convert/v2` | multipart `file` | `job_id`, `tables[{id,page_number,table_index,rows,cols}]` |
| `POST /api/convert/v2/process` | form `job_id`, `table_indices` | `row_count`, `transactions`, `preview`, `balance_check`, `download_id`, `result_id` |
| `GET /api/download/{download_id}` | `?fmt=xlsx\|csv` | 文件字节 |
| `GET /api/quota` | — | `pages_left`, `max_pages` |

**两个容易踩的坑**：

1. `table_indices` 必须是 `[[page_number, table_index], ...]` **二元组数组**，
   不是扁平索引数组。后端写的是 `for page, table_idx in indices`，
   传扁平数组会报 `cannot unpack non-iterable int object`。
2. 下载用的是 `download_id`（8 位短 id），**不是** `result_id`
   （用于网页分享的长 id）。传错会拿到 404。

API 与站点**同源**（`https://pdfsheetly.vip/api/...`），
nginx 把 `/api` 反代到 FastAPI。没有 `api.` 子域。

## 打包发布

```bash
cd extension
zip -r ../sheethub-extension-v0.1.0.zip . -x ".*"
```

Chrome 商店后台 → 「发布新商品」→ 上传 zip。

## 待办

- [ ] 服务端 `/tmp/sheethub_jobs` 只在处理完成后清理；用户只做检测就放弃的
      job 会残留。加一个 TTL 清理或定时任务。
- [ ] Google 登录（`/api/auth/google`）在插件里还没接 —— 需要 `identity`
      权限和 Google Identity Services 集成。
- [ ] 定价页 / 支付流程在插件里没有入口，需要跳转到网站。
- [ ] 提交 Chrome 商店前需要补：隐私政策页面 URL、权限用途说明、
      商店截图（1280×800 或 640×400）、数据安全表格。
