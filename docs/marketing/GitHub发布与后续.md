# GitHub 仓库已发布 —— 接下来做什么

> 2026-12-01
> 仓库：https://github.com/abig888888-oss/sheethub

## 已完成

| 项目 | 状态 |
|---|---|
| 仓库创建 | ✅ `abig888888-oss/sheethub`，公开 |
| 描述 | ✅ `Bank statement PDFs to Excel — with the totals verified.` |
| Website | ✅ `https://pdfsheetly.vip` |
| Topics | ✅ pdf, excel, pdf-to-excel, bank-statement, converter, finance, python, nextjs, statements, reconciliation |
| 代码推送 | ✅ 9 次提交，111 个文件 |
| README 渲染 | ✅ 表格 / 徽章 / 中文区块正常 |
| 5 个外链 | ✅ 全部指向真实页面 |
| 泄露扫描 | ✅ 全部 git 对象扫描，**无 token 残留** |

---

## ⚠️ 第一件事：撤销刚才那个 token

那个 token 出现在了聊天记录里。**GitHub 的 API 不允许程序化撤销单个 token**
（`/authorizations` 端点已废弃，返回 404），只能手动删：

1. 打开 **https://github.com/settings/tokens**
2. 找到 Note 为 `SheetHub push` 的那条
3. 点右边的 **Delete** → 确认

推送已经完成了，删掉不影响任何东西。

> 以后要用脚本再推，生成一个新的，同样用完就删。
> 或者更省事：装 `gh` 然后 `gh auth login`，它把凭证存在系统钥匙串里，
> 不需要你手动管理 token。

---

## 第二件事：给仓库加个 Star

在仓库页面右上角点 ⭐ **Star**。

- GitHub 有 1-star 的权重信号
- 让仓库看起来不像空壳（0 star 的新仓库，访客的信任度会低很多）
- 成本 1 秒

---

## 第三件事：把仓库加进 Search Console ⭐

**这一步最容易漏，但很关键。**

GitHub 的页面默认被 `robots.txt` 禁止抓取，所以 **README 里那 5 个指向
pdfsheetly.vip 的链接，默认 Google 根本看不到**。要在 GSC 里主动提交。

### 操作

1. 打开 https://search.google.com/search-console
2. 左侧 **设置**（齿轮）→ **添加资源** → **网址前缀**
3. 填：`https://github.com/abig888888-oss/sheethub`
4. 验证方式选 **标签**（HTML tag）
5. GitHub 会给你一个 meta 标签，形如：
   ```html
   <meta name="google-site-verification" content="..." />
   ```
   把它加到 **`frontend/src/app/layout.tsx`** 的 `metadata` 里，或者
   放到 `frontend/public/` 下作为 `google-github-verification.html`（HTML 文件方式）
6. 提交验证

> **HTML 文件方式更简单**：把 GitHub 给的内容存成
> `frontend/public/gv-github.html`，然后验证时填
> `https://pdfsheetly.vip/gv-github.html`
>
> 但这样验证的是**主域**，不是 GitHub 仓库本身 —— 那就错了。
> GitHub 仓库必须用**标签方式**验证，因为标签要放在 GitHub 那个仓库里。

### 标签方式的具体做法

GitHub 仓库里创建一个文件，比如 `.github/site-verification.html`，
内容是 GitHub 给的完整 HTML 标签；或者更简单：

在 `README.md` 顶部加一行：

```html
<meta name="google-site-verification" content="你的token值" />
```

然后在 GSC 验证。

---

## 第四件事：GitHub 仓库本身不是 SEO 主力

需要说明预期，避免失望：

**GitHub 的外链带 `rel="nofollow"`，不直接传递 SEO 权重。**

但加进 GSC 仍然值得，因为：
1. README 里的链接需要 Google 抓到才能传递任何信号
2. 仓库出现在品牌词搜索结果里
3. 外链数量本身是排名因素之一

**真正的 dofollow 权重来自：**

| 来源 | dofollow | 流量 | 优先级 |
|---|---|---|---|
| Reddit | ✅ 是 | 高 | ⭐⭐⭐⭐⭐ |
| Product Hunt | ✅ 是 | 高 | ⭐⭐⭐⭐⭐ |
| AlternativeTo 等目录 | ✅ 是 | 中 | ⭐⭐⭐⭐ |
| Hacker News | ✅ 是 | 中 | ⭐⭐⭐⭐ |
| GitHub | ❌ nofollow | 低 | ⭐⭐ |

---

## 下一步：Reddit 第一篇

文案在 `docs/marketing/Reddit发贴文案.md`，**按社区分别写好，直接复制**。

第一篇建议发 **r/PDF**：

```
标题: Finally a PDF-to-Excel converter that tells me when the numbers don't add up
```

**发布纪律（很重要）：**
- 新账号先在社区正常参与 1-2 周再发，否则几乎必被 shadowban
- 发完当天每小时回一次评论
- 每篇之间间隔 3-4 天，且改文案改标题
- 不要用 "I'm an accountant" 这类身份伪装（详见文案文件开头的警告）

---

## 观察指标

推送后 48 小时回来查：

```bash
# GitHub 带来的 Googlebot 抓取（仓库本身）
grep Googlebot /var/log/nginx/site_access.log | tail -20

# Reddit 帖子带来的直接访问（看 referer）
grep "reddit.com" /var/log/nginx/site_access.log | tail -20
```

GSC 侧：等凭据配好后

```bash
python3 scripts/gsc_report.py --queries    # 关键词从哪来
python3 scripts/gsc_report.py --indexed    # 哪些页被收录
```

---

## 剩下的待办清单

- [ ] **撤销暴露的 token**（手动，1 分钟）
- [ ] **给仓库 Star**
- [ ] **仓库加进 GSC**（标签方式验证）
- [ ] **Reddit 第一篇（r/PDF）**
- [ ] Product Hunt 素材（og-image.png 已就绪 ✅）
- [ ] Chrome Web Store 上架（等 Reddit 有点反馈再上，先攒口碑）
