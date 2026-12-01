#!/usr/bin/env python3
"""
Push commits to GitHub through the REST API instead of the git HTTP
protocol.

The git transport intermittently hangs on this network while the REST
API stays responsive, so this uploads the objects explicitly:

  blobs -> tree -> commit -> ref

Only commits that are on the local branch but not on the remote are
sent.  Existing objects are skipped, since GitHub deduplicates by SHA.

Usage:
  export GH_TOKEN=ghp_...
  python3 scripts/api_push.py
"""
import json
import os
import subprocess
import sys
import urllib.request
import urllib.error

TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
if not TOKEN:
    sys.exit("Set GH_TOKEN first.")

REPO = os.environ.get("GH_REPO", "abig888888-oss/sheethub")
BRANCH = os.environ.get("GH_BRANCH", "main")
API = "https://api.github.com"

# This box's Python has no CA bundle, so verification is done through
# curl instead of urllib.  These wrappers keep the API calls readable.
def api(method, path, data=None):
    args = [
        "curl", "-s", "-X", method,
        "-H", "Accept: application/vnd.github+json",
        "-H", "X-GitHub-Api-Version: 2022-11-28",
        "-H", f"Authorization: Bearer {TOKEN}",
    ]
    if data is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(data)]
    args.append(f"{API}{path}")
    out = subprocess.run(args, capture_output=True, text=True, timeout=60)
    try:
        return json.loads(out.stdout or "{}")
    except json.JSONDecodeError:
        return {"message": out.stdout[:200] or out.stderr[:200]}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def main():
    pending = git("rev-list", "--reverse", f"origin/{BRANCH}..HEAD").split()
    if not pending:
        print("Nothing to push.")
        return 0

    print(f"Pushing {len(pending)} commit(s) to {REPO}:{BRANCH}\n")

    for sha in pending:
        # 1. Upload every blob the tree references.
        tree_sha = git("rev-parse", f"{sha}^{{tree}}")
        entries = []
        listed = git("ls-tree", "-r", tree_sha).splitlines()
        for line in listed:
            meta, path = line.split("\t", 1)
            mode, otype, blob_sha = meta.split()
            if otype != "blob":
                continue
            # Upload the blob content.
            content = subprocess.run(
                ["git", "cat-file", "blob", blob_sha],
                capture_output=True,
            ).stdout
            import base64
            resp = api("POST", f"/repos/{REPO}/git/blobs", {
                "content": base64.b64encode(content).decode(),
                "encoding": "base64",
            })
            if resp.get("sha") and resp["sha"] != blob_sha:
                blob_sha = resp["sha"]
            entries.append({
                "path": path,
                "mode": mode,
                "type": "blob",
                "sha": blob_sha,
            })

        # 2. Create the tree.
        tree = api("POST", f"/repos/{REPO}/git/trees", {"tree": entries})
        if not tree.get("sha"):
            print(f"  ❌ tree failed: {tree.get('message')}")
            return 1

        # 3. Create the commit.
        parent = git("rev-parse", f"{sha}^")
        msg = git("log", "-1", "--format=%B", sha)
        author = git("log", "-1", "--format=%an", sha)
        email = git("log", "-1", "--format=%ae", sha)
        date = git("log", "-1", "--format=%aI", sha)

        commit = api("POST", f"/repos/{REPO}/git/commits", {
            "message": msg,
            "tree": tree["sha"],
            "parents": [parent],
            "author": {"name": author, "email": email, "date": date},
        })
        if not commit.get("sha"):
            print(f"  ❌ commit failed: {commit.get('message')}")
            return 1

        # 4. Move the branch pointer.
        ref = api("PATCH", f"/repos/{REPO}/git/refs/heads/{BRANCH}", {
            "sha": commit["sha"],
            "force": True,
        })
        if not ref.get("object"):
            print(f"  ❌ ref failed: {ref.get('message')}")
            return 1

        print(f"  ✅ {commit['sha'][:8]}  {msg.splitlines()[0][:64]}")

    head = api("GET", f"/repos/{REPO}/commits/{BRANCH}")
    print(f"\nRemote {BRANCH} is now {head.get('sha', '?')[:8]}")
    print(f"  {head.get('commit', {}).get('message', '').splitlines()[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
