# IndexNow —— 主动推送页面更新

> 2026-12-02 配置完成
> 依据：droidHZ《新页面自动 IndexNow》、哥飞《Google没排名也能月入千刀》

---

## 这是什么

| | 含义 |
|---|---|
| Submit URL | 手动告诉 Bing：这个 URL 你来看看 |
| **IndexNow** | 网站主动推送：这些页面变了，请更新索引 |

**支持方**：Bing、Yandex（**Google 暂不支持**）

**为什么重要**：新站早期 Google 给排名慢，但 Bing 快 —— 蓝星空的 Markdown 工具站第一个月 Google 几乎没流量，**Bing 从第 11 天开始每天 100+ 次点击**。早期反馈能帮你判断方向对不对，而不是对着后台猜。

---

## 当前状态 ✅

```
密钥文件:  https://pdfsheetly.vip/1adb61e9...5831.txt   → HTTP 200, text/plain
首次提交:  4 个 URL → HTTP 200 Accepted
```

已推送的 URL：
```
https://pdfsheetly.vip/
https://pdfsheetly.vip/bank-statement-to-excel
https://pdfsheetly.vip/pricing
https://pdfsheetly.vip/alternatives
```

---

## 服务器配置

**密钥文件**（nginx 直接返回，不经过 Next.js）：
```
/var/www/html/<KEY>.txt
```

**nginx location**（`/etc/nginx/sites-enabled/sheethub`）：
```nginx
location = /<KEY>.txt {
    root /var/www/html;
    default_type text/plain;
    add_header Cache-Control "no-store";
}
```

⚠️ **两个坑**：
1. 文件名必须**就是密钥本身** + `.txt`，不能叫 `indexnow_key.txt`（location 用 `=` 精确匹配）
2. 站点所有路径都 proxy 到 Next.js，所以必须显式加 location，否则 404

---

## 日常使用

```bash
export INDEXNOW_KEY=$(cat docs/SEO-GSC/indexnow_key.txt)

# 提交 sitemap 里全部 URL
python3 scripts/indexnow.py --all

# 提交单个 URL（新页面发布后）
python3 scripts/indexnow.py --url https://pdfsheetly.vip/new-page
```

**新页面发布后立刻跑一次** —— 这就是"主动通知"，不用等爬虫慢慢发现。

---

## 还没做的

- [ ] **注册 Bing Webmaster Tools** —— 必做，否则看不到 IndexNow 日志
      <https://www.bing.com/webmasters/>
- [ ] 在 Bing Webmaster 提交 sitemap
- [ ] 看 **Bing Webmaster → Recommendations** —— 会列出基础 SEO 问题
      （标题、描述、页面质量、链接结构、收录状态），早修早好
- [ ] **开启 Cloudflare Crawler Hints（IndexNow）** —— Cloudflare 原生支持，
      开启后自动推送，不用跑脚本
      控制台 → 选择域名 → 缓存 → 配置 → Crawler Hints → 打开
      <https://blog.cloudflare.com/cloudflare-now-supports-indexnow/>

> Cloudflare 开启后，上面那个脚本就变成可选了。两者不冲突。

---

## 注意

**Google 不吃 IndexNow。** 这套机制只加速 Bing/Yandex。

对 Google 而言，加速手段是：
1. GSC 手动「请求索引」
2. GSC 「网址检查」+ 确认已编入索引
3. sitemap（已有）

**别把 IndexNow 当成 Google 的解药** —— 它的价值是**早期反馈**，用来验证方向，不是拿来排名的。
