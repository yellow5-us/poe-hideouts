#!/usr/bin/env python3
"""Commit the working tree's changes to a branch through GitHub's API.

Commits made this way are signed by GitHub, which the branch ruleset requires.
The branch is reset to the current HEAD first, so it always holds exactly one
commit on top of it.

Usage: commit_changes.py <branch> <message>
Needs GH_TOKEN and GITHUB_REPOSITORY. Standard library and the gh CLI only.
"""

import base64
import json
import os
import subprocess
import sys


def run(*args, data=None):
    out = subprocess.run(args, input=data, capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f"{' '.join(args[:3])}: {out.stderr.strip()}")
    return out.stdout


def main():
    branch, message = sys.argv[1], sys.argv[2]
    repo = os.environ["GITHUB_REPOSITORY"]
    head = run("git", "rev-parse", "HEAD").strip()

    additions, deletions = [], []
    status = run("git", "status", "--porcelain", "-z", "--untracked-files=all").split("\0")
    for entry in filter(None, status):
        path = entry[3:]
        if entry[1] == "D" or entry[0] == "D":
            deletions.append({"path": path})
        else:
            with open(path, "rb") as f:
                additions.append({"path": path, "contents": base64.b64encode(f.read()).decode()})
    if not additions and not deletions:
        print("nothing to commit")
        return

    try:
        run("gh", "api", "-X", "PATCH", f"repos/{repo}/git/refs/heads/{branch}", "-f", f"sha={head}", "-F", "force=true")
    except RuntimeError:
        run("gh", "api", "-X", "POST", f"repos/{repo}/git/refs", "-f", f"ref=refs/heads/{branch}", "-f", f"sha={head}")

    query = """mutation($input: CreateCommitOnBranchInput!) {
      createCommitOnBranch(input: $input) { commit { oid url } }
    }"""
    body = {"query": query, "variables": {"input": {
        "branch": {"repositoryNameWithOwner": repo, "branchName": branch},
        "expectedHeadOid": head,
        "message": {"headline": message},
        "fileChanges": {"additions": additions, "deletions": deletions},
    }}}
    result = json.loads(run("gh", "api", "graphql", "--input", "-", data=json.dumps(body)))
    print(result["data"]["createCommitOnBranch"]["commit"]["url"])


if __name__ == "__main__":
    main()
