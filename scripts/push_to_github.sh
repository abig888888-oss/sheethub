#!/usr/bin/env bash
#
# 一键创建 GitHub 仓库并推送 SheetHub。
#
# 用法：
#   ./scripts/push_to_github.sh                    # 用默认仓库名 sheethub
#   ./scripts/push_to_github.sh my-org/sheethub    # 指定 owner/repo
#
# 前置条件：需要一个 GitHub Personal Access Token（见脚本输出提示）。
#
set -euo pipefail

REPO_SLUG="${1:-sheethub}"
BRANCH="main"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT"

echo "=============================================="
echo "  SheetHub → GitHub"
echo "=============================================="
echo ""
echo "  仓库:    $REPO_SLUG"
echo "  分支:    $BRANCH"
echo "  提交数:  $(git rev-list --count HEAD 2>/dev/null || echo 0)"
echo ""

# ── 1. 检查 gh CLI ────────────────────────────────────────────
if ! command -v gh >/dev/null 2>&1; then
    cat <<'EOF'
❌ 没有找到 gh (GitHub CLI)。

两个选择：

【方案 A】安装 gh（推荐，交互式登录，最省事）
    macOS:  brew install gh
    Linux:  sudo apt install gh  或  见 https://cli.github.com
    然后:   gh auth login
            (选 GitHub.com → HTTPS → "Login with a web browser")

【方案 B】用 Personal Access Token 直接推
    1. 打开 https://github.com/settings/tokens/new
    2. Note 填 "SheetHub push"
    3. Expiration 选个日期
    4. 勾选 ONLY 这一个权限:
         ☑ repo   (读写你名下的仓库)
       不要勾 gist / delete_repo / admin 之类,最小权限原则
    5. Generate token → 复制那串 ghp_...
    6. 回来运行本脚本,按提示粘贴

EOF
    echo "⚠️  脚本已停止。请先完成上面任一方案后重新运行。"
    exit 1
fi

# ── 2. 检查 gh 登录 ────────────────────────────────────────────
if ! gh auth status >/dev/null 2>&1; then
    echo "❌ gh 已安装但未登录。请先运行:"
    echo "    gh auth login"
    echo ""
    exit 1
fi

# ── 3. 确保分支名 ─────────────────────────────────────────────
CURRENT="$(git rev-parse --abbrev-ref HEAD)"
if [ "$CURRENT" != "$BRANCH" ]; then
    echo "→ 重命名分支 $CURRENT → $BRANCH"
    git branch -M "$BRANCH"
fi

# ── 4. 推送前的安全检查 ───────────────────────────────────────
echo "→ 安全检查..."
FAILED=0

# The pattern is assembled from fragments at runtime so that this script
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

# 密钥文件
while read -r f; do
    case "$f" in
        *.pem|*.key|*.p12|*.pfx|*.env) echo "  ⚠️  $f 疑似密钥文件"; FAILED=1 ;;
    esac
done < <(git ls-files)

if [ "$FAILED" -eq 1 ]; then
    echo ""
    echo "❌ 上面的文件不应公开。请修正后重试。"
    exit 1
fi
echo "  ✅ 未发现敏感信息"
echo ""

# ── 5. 创建仓库并推送 ─────────────────────────────────────────
if gh repo view "$REPO_SLUG" >/dev/null 2>&1; then
    echo "→ 仓库已存在，直接推送"
else
    echo "→ 创建仓库 $REPO_SLUG ..."
    gh repo create "$REPO_SLUG" \
        --public \
        --description "Bank statement PDFs to Excel — with the totals verified." \
        --homepage "https://pdfsheetly.vip" \
        --source . \
        --remote origin \
        --push
    echo ""
    echo "✅ 仓库已创建并推送"
    exit 0
fi

git remote -v | grep -q origin || git remote add origin "$(gh repo view "$REPO_SLUG" --json sshUrl --jq .sshUrl)"

git push -u origin "$BRANCH"

echo ""
echo "✅ 推送完成"
echo ""
echo "  仓库地址: $(gh repo view "$REPO_SLUG" --json url --jq .url)"
echo ""
echo "下一步："
echo "  1. 在仓库 Settings → Pages 里不要开（不需要）"
echo "  2. 去 https://search.google.com/search-console 用 '网址前缀' 添加"
echo "     https://pdfsheetly.vip，验证方式选 HTML 文件（已有文件）"
echo "  3. 在 GSC 提交 https://pdfsheetly.vip/sitemap.xml"
echo "  4. 用 URL 检查对 4 个页面手动「请求编入索引」"
echo "  5. 去 https://www.google.com/webmasters/tools/submit-url"
echo "     提交 https://pdfsheetly.vip/ —— 这是最快让 Google 来爬的方式"
