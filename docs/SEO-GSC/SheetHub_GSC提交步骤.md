# SheetHub GSC 完整提交步骤

## 第一步：生成 Sitemap（5 分钟）

### 方法 1：使用 Next.js 自动生成（推荐）

在 `sheet-site/frontend/` 中创建文件：

**文件路径：** `sheet-site/frontend/src/app/sitemap.ts`

```typescript
import { MetadataRoute } from 'next'

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    {
      url: 'https://pdfsheetly.vip',
      lastModified: new Date(),
      changeFrequency: 'weekly',
      priority: 1,
    },
    {
      url: 'https://pdfsheetly.vip/pricing',
      lastModified: new Date(),
      changeFrequency: 'monthly',
      priority: 0.8,
    },
    {
      url: 'https://pdfsheetly.vip/privacy',
      lastModified: new Date(),
      changeFrequency: 'yearly',
      priority: 0.5,
    },
    {
      url: 'https://pdfsheetly.vip/terms',
      lastModified: new Date(),
      changeFrequency: 'yearly',
      priority: 0.5,
    },
  ]
}
```

**然后在** `sheet-site/frontend/src/app/layout.tsx` **中添加 Sitemap 链接**（在 `<head>` 中）：

```tsx
import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'SheetHub | Bank Statement to Excel',
  description: 'Convert bank statements and PDFs to Excel in seconds',
  // ... 其他 metadata
  alternates: {
    canonical: 'https://pdfsheetly.vip',
  },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <head>
        {/* Sitemap 会自动生成在 /sitemap.xml */}
        <link rel="sitemap" href="https://pdfsheetly.vip/sitemap.xml" />
      </head>
      <body>{children}</body>
    </html>
  )
}
```

### 方法 2：手动生成 XML（如果用不了自动生成）

**文件路径：** `sheet-site/frontend/public/sitemap.xml`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://pdfsheetly.vip</loc>
    <lastmod>2026-11-26</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://pdfsheetly.vip/pricing</loc>
    <lastmod>2026-11-26</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
  <url>
    <loc>https://pdfsheetly.vip/privacy</loc>
    <lastmod>2026-11-26</lastmod>
    <changefreq>yearly</changefreq>
    <priority>0.5</priority>
  </url>
  <url>
    <loc>https://pdfsheetly.vip/terms</loc>
    <lastmod>2026-11-26</lastmod>
    <changefreq>yearly</changefreq>
    <priority>0.5</priority>
  </url>
</urlset>
```

---

## 第二步：生成 robots.txt（2 分钟）

**文件路径：** `sheet-site/frontend/public/robots.txt`

```
User-agent: *
Allow: /

Sitemap: https://pdfsheetly.vip/sitemap.xml
```

**说明：**
- `Allow: /` = 允许所有爬虫爬取所有页面
- `Sitemap:` = 告诉爬虫 Sitemap 在哪里

---

## 第三步：本地验证（3 分钟）

### 确认 Sitemap 能访问

1. **启动本地开发服务器**
   ```bash
   cd sheet-site/frontend
   npm run dev
   ```

2. **在浏览器中访问**
   ```
   http://localhost:3000/sitemap.xml
   ```
   
   应该看到 XML 格式的 Sitemap 内容

3. **检查 robots.txt**
   ```
   http://localhost:3000/robots.txt
   ```
   
   应该看到 robots 规则

---

## 第四步：部署到生产（5 分钟）

### 确认部署完成
```bash
cd sheet-site/frontend
git add .
git commit -m "Add sitemap.xml and robots.txt"
git push origin main
```

### 验证生产环境
1. 访问 `https://pdfsheetly.vip/sitemap.xml`
2. 访问 `https://pdfsheetly.vip/robots.txt`

**两个都能正常访问 ✓**

---

## 第五步：在 Google Search Console 验证和提交（10 分钟）

### 5.1 打开 Google Search Console

1. 访问 [https://search.google.com/search-console](https://search.google.com/search-console)
2. 用你的 Google 账号登录（要和你的 Gmail 一致）

### 5.2 添加网站

1. 点击左上角 **"添加资源"** 或 **"+ 创建"**
2. 选择 **"URL 前缀"** 方式（不要选 Domain）
3. 输入：`https://pdfsheetly.vip`
4. 点 **"继续"**

### 5.3 验证所有权（选择验证方式）

**方式 1：HTML 文件验证（最简单，推荐）**

1. Google 会给你一个 HTML 文件（比如 `googlexxxxxxxxx.html`）
2. 下载这个文件
3. 放到 `sheet-site/frontend/public/` 目录中
4. 部署到生产：
   ```bash
   git add public/googlexxxxxxxxx.html
   git commit -m "Add GSC verification file"
   git push origin main
   ```
5. 在 Google Search Console 中点 **"验证"**
6. 应该显示 ✓ **验证成功**

**方式 2：HTML 标记验证（如果文件方式不行）**

1. Google 给你一个 `<meta>` 标签
2. 把它加到 `sheet-site/frontend/src/app/layout.tsx` 的 `<head>` 中：
   ```tsx
   <meta name="google-site-verification" content="your_code_here" />
   ```
3. 部署后点验证

**方式 3：Google Analytics 验证（如果已有 GA）**

1. 如果 pdfsheetly.vip 已经接入 Google Analytics
2. 点 "使用 Google Analytics 验证"
3. Google 自动验证

---

## 第六步：提交 Sitemap（2 分钟）

### 在 GSC 中提交 Sitemap

1. 验证完成后，进入 **"Sitemaps"** 菜单（左边栏）
2. 点 **"新增 Sitemap"**
3. 输入：`https://pdfsheetly.vip/sitemap.xml`
4. 点 **"提交"**

**应该看到状态变为：** ✓ **成功**

---

## 第七步：检查索引状态（2 分钟）

### 在 GSC 检查 Google 是否抓取了你的站

1. 进入 **"Coverage"**（覆盖范围）
2. 应该显示：
   - 有效 ✓：4 个页面（主页 + 定价 + 隐私 + 条款）
   - 有错误：0
   - 被排除：0

如果显示 0，说明 Google 还没爬。这是正常的，可能需要 1-7 天。

---

## 第八步：添加额外的 SEO 优化（可选，但强烈推荐）

### 在 `layout.tsx` 中补充完整的 Meta 标签

```tsx
import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'SheetHub | Bank Statement to Excel in Seconds',
  description: 'Convert bank statements and PDFs to Excel. Batch process up to 30 files. 95%+ accuracy. Free trial, no card required.',
  keywords: 'bank statement to excel, pdf to excel, convert pdf, table extraction, invoice parser',
  
  // Open Graph（社交分享）
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://pdfsheetly.vip',
    siteName: 'SheetHub',
    title: 'Bank Statement to Excel | SheetHub',
    description: 'Convert PDFs to Excel in seconds with 95%+ accuracy',
    images: [
      {
        url: 'https://pdfsheetly.vip/og-image.png', // 需要创建这个图片
        width: 1200,
        height: 630,
        alt: 'SheetHub - Convert PDF to Excel',
      },
    ],
  },
  
  // Twitter Card
  twitter: {
    card: 'summary_large_image',
    title: 'Bank Statement to Excel | SheetHub',
    description: 'Convert PDFs to Excel in seconds',
    images: ['https://pdfsheetly.vip/og-image.png'],
  },
  
  // Canonical
  alternates: {
    canonical: 'https://pdfsheetly.vip',
  },
}
```

---

## 第九步：每天检查 GSC（建立习惯）

### 建立一个检查清单

```
每周检查 GSC：
- [ ] 新提交的 URLs 有没有被索引
- [ ] 有没有爬虫错误
- [ ] Performance（排名词数、平均排名、点击次数）
- [ ] 移动设备可用性（Mobile Usability）

Google 通常需要：
- 1-7 天：发现你的站
- 1-4 周：索引内容
- 4-12 周：开始排名
```

---

## 检查清单（Copy & Paste）

```
✓ Sitemap 已生成（sitemap.xml）
✓ robots.txt 已生成
✓ 本地验证 Sitemap 和 robots 可访问
✓ 生产部署完成
✓ GSC 验证成功
✓ Sitemap 已提交到 GSC
✓ GSC Coverage 显示 4 个页面
✓ Meta 标签补充完整
✓ 加入 GSC 检查习惯
```

---

## 常见问题

### Q1：多久 Google 会开始抓我的站？
**A：** 通常 1-7 天。如果超过 2 周还是 0，可能是：
- robots.txt 有问题（禁止了爬虫）
- Sitemap XML 格式错误
- 域名太新，Google 还在观察

**解决：** 多发外链（GitHub、Reddit），加快发现速度

### Q2：GSC 显示索引 0，怎么办？
**A：** 这很正常。新站通常需要 1-4 周。可以：
- 在 GSC 中手动请求索引："URL 检查" → "请求编入索引"
- 或者等等，不用急

### Q3：Sitemap 提交后多久会有效果？
**A：** Sitemap 只是告诉 Google 你有哪些页面。真正的排名还需要：
- Google 爬虫访问（1-2 周）
- 索引内容（1-2 周）
- 评估相关性（2-4 周）

总共通常需要 **4-8 周** 才能在搜索结果中看到你

---

## 下一步

✅ **完成 GSC 提交后，立即做：**

1. **添加 GitHub 链接**（今天）
2. **写第一个长尾词页面** `/bank-statement-to-excel`（明天）
3. **在 Reddit 发帖**（后天）

---

## 我来帮你做代码改动

告诉我：
1. 是否需要我直接修改 `layout.tsx` 和生成 `sitemap.ts`？
2. 还是你想自己 copy-paste 代码？
3. 有没有问题？
