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
        "curl", "-s", "--max-time", "45", "--retry", "2", "--retry-delay", "2",
        "-X", method,
        "-H", "Accept: application/vnd.github+json",
        "-H", "X-GitHub-Api-Version: 2022-11-28",
        "-H", f"Authorization: Bearer {TOKEN}",
    ]
    if data is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(data)]
    args.append(f"{API}{path}")

    # The network to GitHub drops connections intermittently.  Retry a
    # few times before giving up, otherwise a single blip aborts a push
    # that has already uploaded most of its blobs.
    last = ""
    for attempt in range(4):
        try:
            out = subprocess.run(args, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            last = "timeout"
            continue

        body = out.stdout or ""
        if not body.strip():
            last = out.stderr[:200] or "empty response"
            continue
        try:
            resp = json.loads(body)
        except json.JSONDecodeError:
            last = body[:200]
            continue

        # A 5xx or a rate-limit response is worth another attempt; a 4xx
        # means the request itself is wrong, so return it as is.
        if isinstance(resp, dict) and resp.get("message") in (
            "Internal Server Error", "Bad gateway", "Service Unavailable"
        ):
            last = resp["message"]
            continue
        return resp

    return {"message": last or "request failed"}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def remote_head_sha():
    """
    The SHA the remote branch currently points at.

    Read through the API rather than from the local origin/main ref,
    because the git transport is unreliable on this network and the
    local ref can be stale — or missing the objects entirely — after a
    failed fetch.
    """
    resp = api("GET", f"/repos/{REPO}/commits/{BRANCH}")
    return resp.get("sha")


def main():
    head = remote_head_sha()
    if not head:
        print("Could not read the remote branch head.")
        return 1

    # Only the local commits that are not already on the remote.  The
    # remote head may be an API-created commit that has no local
    # counterpart, so this cannot rely on the local origin/main ref
    # alone.
    pending = git("rev-list", "--reverse", f"{head}..HEAD").split()
    if not pending and not git("diff", "--quiet", head, "HEAD"):
        pending = [git("rev-parse", "HEAD").split()[0]]
    if not pending:
        print("Nothing to push.")
        return 0

    print(f"Pushing {len(pending)} commit(s) to {REPO}:{BRANCH}\n")

    # Blobs already on the remote do not need uploading again.  GitHub
    # keeps every blob it has ever seen, so anything reachable from the
    # remote branch is safe to reference by sha without a POST.
    #
    # The remote tree is read through the API because the remote head
    # may be a commit this repository does not have objects for.
    known = set()
    remote_tree = api("GET", f"/repos/{REPO}/git/trees/{head}?recursive=1")
    for entry in remote_tree.get("tree", []):
        if entry.get("type") == "blob":
            known.add(entry["sha"])

    print(f"  {len(known)} blob(s) already on the remote")

    for sha in pending:
        # 1. Upload every blob the tree references.
        tree_sha = git("rev-parse", f"{sha}^{{tree}}")
        entries = []
        listed = git("ls-tree", "-r", tree_sha).splitlines()
        uploaded = 0
        for line in listed:
            meta, path = line.split("\t", 1)
            mode, otype, blob_sha = meta.split()
            if otype != "blob":
                continue
            if blob_sha not in known:
                content = subprocess.run(
                    ["git", "cat-file", "blob", blob_sha],
                    capture_output=True,
                ).stdout
                import base64
                resp = api("POST", f"/repos/{REPO}/git/blobs", {
                    "content": base64.b64encode(content).decode(),
                    "encoding": "base64",
                })
                if resp.get("sha"):
                    blob_sha = resp["sha"]
                uploaded += 1
            entries.append({
                "path": path,
                "mode": mode,
                "type": "blob",
                "sha": blob_sha,
            })
        print(f"  {sha[:8]}: {len(entries)} entries, {uploaded} blob(s) uploaded")

        # 2. Create the tree.
        tree = api("POST", f"/repos/{REPO}/git/trees", {"tree": entries})
        if not tree.get("sha"):
            print(f"  ❌ tree failed: {tree.get('message')}")
            return 1

        # 3. Create the commit.
        #
        # The parent has to be whatever the remote branch currently points
        # at, not the local parent.  The API path creates commits with
        # their own SHAs, so a local parent that only exists in this
        # repository is rejected with "Parent SHA does not exist".
        remote_head = api("GET", f"/repos/{REPO}/commits/{BRANCH}")
        parent = remote_head.get("sha")
        if not parent:
            print(f"  ❌ could not read the remote head: {remote_head.get('message')}")
            return 1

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
