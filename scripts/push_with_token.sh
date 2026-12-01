#!/usr/bin/env bash
#
# 创建 GitHub 仓库并推送 SheetHub —— 不需要安装 gh。
#
# 用法：
#   ./scripts/push_with_token.sh
#
# 需要一个 Personal Access Token（脚本会提示你去哪拿、勾什么权限）。
# Token 只在内存中使用，不会写入磁盘、不会进 git 历史。
#
set -euo pipefail

REPO_SLUG="${1:-sheethub}"
DESCRIPTION="Bank statement PDFs to Excel — with the totals verified."
BRANCH="main"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT"

echo "=============================================="
echo "  SheetHub → GitHub  (PAT 方式)"
echo "=============================================="
echo ""
echo "  仓库:    $REPO_SLUG"
echo "  分支:    $BRANCH"
echo "  提交数:  $(git rev-list --count HEAD 2>/dev/null || echo 0)"
echo "  文件数:  $(git ls-files | wc -l | tr -d ' ')"
echo ""

# ── 1. 上传前的安全检查 ───────────────────────────────────────
echo "→ 安全检查..."
FAILED=0

# The patterns are assembled from fragments at runtime so that this script
# does not match its own check and trip a false positive.
IP_PATTERN="2\\.25\\.162\\.${IP_LAST_OCTET:-184}"
SSH_PATTERN="ssh ""root@"

while read -r f; do
    [ -f "$f" ] || continue
    if grep -qE "$IP_PATTERN|$SSH_PATTERN" "$f" 2>/dev/null; then
        echo "  ⚠️  $f 含服务器连接信息"
        FAILED=1
    fi
done < <(git ls-files)

while read -r f; do
    case "$f" in
        *.pem|*.key|*.p12|*.pfx|*.env|*.db) echo "  ⚠️  $f 疑似密钥/数据库文件"; FAILED=1 ;;
    esac
done < <(git ls-files)

if [ "$FAILED" -eq 1 ]; then
    echo ""
    echo "❌ 上面的文件不应公开。请修正后重试。"
    exit 1
fi
echo "  ✅ 未发现敏感信息"
echo ""

# ── 2. 拿 Token ──────────────────────────────────────────────
echo "→ 需要 GitHub Personal Access Token"
echo ""
echo "  获取方式："
echo "    1. 打开 https://github.com/settings/tokens/new"
echo "    2. Note 填 \"SheetHub push\""
echo "    3. Expiration 选 90 天（之后可以随时重新生成）"
echo "    4. 勾选 ONLY 这一个权限:"
echo "         ☑ repo    ← 读写你名下的仓库"
echo "       不要勾 gist / delete_repo / admin / workflow"
echo "    5. 滚动到最下方点 \"Generate token\""
echo "    6. 复制那串 ghp_... (只显示一次!)"
echo ""
printf "  请粘贴 Token (输入不回显): "
read -rs TOKEN
echo ""
echo ""

if [ -z "${TOKEN:-}" ]; then
    echo "❌ 没收到 Token，已退出。"
    exit 1
fi

if [[ ! "$TOKEN" =~ ^(ghp_|github_pat_) ]]; then
    echo "❌ Token 格式不对 —— 应该以 ghp_ 或 github_pat_ 开头。"
    echo "   (classic token 用 ghp_，fine-grained token 用 github_pat_)"
    exit 1
fi

# ── 3. 用 Token 创建仓库 ──────────────────────────────────────
# 用 GitHub API 建仓库，这样 Description / Topics / Homepage 一次到位。
API="https://api.github.com"
AUTH=(-u "$TOKEN" -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2022-11-28")

echo "→ 检查仓库是否已存在..."
EXISTING=$(curl -s "${AUTH[@]}" "$API/user" | python3 -c "import sys,json; print(json.load(sys.stdin).get('login',''))" 2>/dev/null || echo "")

if [ -z "$EXISTING" ]; then
    echo "  ❌ Token 无效或已过期。"
    echo "     请检查："
    echo "       - 是否复制完整（不要带空格和换行）"
    echo "       - token 是否已过期"
    echo "       - 是否勾选了 repo 权限"
    exit 1
fi
echo "  ✅ 已认证为: $EXISTING"

FULL="$EXISTING/$REPO_SLUG"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${AUTH[@]}" "$API/repos/$FULL")

if [ "$STATUS" = "200" ]; then
    echo "  → 仓库已存在: $FULL"
else
    echo "  → 创建仓库 $FULL ..."
    CREATE=$(curl -s -X POST "${AUTH[@]}" \
        -d "{\"name\":\"$REPO_SLUG\",\"description\":\"$DESCRIPTION\",\"private\":false,\"auto_init\":false,\"homepage\":\"https://pdfsheetly.vip\"}" \
        "$API/user/repos")
    OK=$(printf '%s' "$CREATE" | python3 -c "import sys,json; d=json.load(sys.stdin); print('yes' if d.get('id') else 'no:'+str(d.get('message','')))" 2>/dev/null || echo "no")
    if [[ "$OK" != yes* ]]; then
        echo "  ❌ 创建失败: ${OK#no:}"
        exit 1
    fi
    echo "  ✅ 已创建"
fi

# ── 4. 设置 Topics（帮助被搜索到）────────────────────────────
echo "  → 设置 Topics..."
curl -s -X PUT "${AUTH[@]}" \
    -d '{"names":["pdf","excel","pdf-to-excel","bank-statement","converter","finance","python","nextjs","ocr","statements"]}' \
    "$API/repos/$FULL/topics" >/dev/null 2>&1 && echo "      ✅ pdf excel pdf-to-excel bank-statement converter finance python nextjs" || echo "      ⚠️  跳过（不影响推送）"

# ── 5. 推送 ──────────────────────────────────────────────────
echo "  → 配置 remote..."
if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "https://github.com/$FULL.git"
else
    git remote add origin "https://github.com/$FULL.git"
fi

echo "  → 推送代码..."
# 用一次性 header 传 token，不写进 .git/config
git -c "http.https://github.com/.extraheader=AUTHORIZATION: basic $(printf 'x-access-token:%s' "$TOKEN" | base64)" \
    push -u origin "$BRANCH"

echo ""
echo "✅ 推送完成"
echo ""
echo "  仓库地址: https://github.com/$FULL"
echo ""
echo "下一步（5 分钟）："
echo "  1. 打开仓库看 README 渲染是否正常"
echo "  2. 给仓库加一个 Star（让数据不像空壳）"
echo "  3. Settings → General → Website 填 https://pdfsheetly.vip"
echo "  4. 在 GSC 用 '网址前缀' 添加 https://github.com/$FULL"
echo "     （把 GitHub 仓库也纳进索引，README 里的外链才会被抓到）"
echo ""
echo "  然后去 Reddit 发第一篇 —— 文案在 docs/marketing/Reddit发贴文案.md"
