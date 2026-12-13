#!/usr/bin/env python3
"""Test-gated project delivery. Copies only explicitly mapped source directories."""
from __future__ import annotations
import base64, json, os, pathlib, shutil, subprocess, sys, tempfile, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "registry" / "projects.json"
TOKEN = os.environ.get("PROJECT_DISPATCH_TOKEN", "")
API = "https://api.github.com"

def run(args, cwd=None, env=None):
    subprocess.run(args, cwd=cwd, env=env, check=True)

def api(method, url, payload=None):
    if not TOKEN:
        raise RuntimeError("PROJECT_DISPATCH_TOKEN is required for delivery")
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(API + url, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json"
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        raise RuntimeError(f"GitHub API {method} {url}: HTTP {exc.code}: {detail}") from exc

def deliver(project):
    source = pathlib.Path(project["source_path"]).resolve()
    if not source.is_dir() or ROOT not in source.parents:
        raise ValueError(f"{project['id']}: source_path must be an existing directory inside this checkout")
    commands = project.get("test_commands", [])
    if not commands:
        raise ValueError(f"{project['id']}: no test_commands; refusing untested delivery")
    repo = project["repository"]
    base = project["base_branch"]
    branch = "automation/delivery-" + project["id"] + "-" + os.environ.get("GITHUB_RUN_ID", "local") + "-" + os.environ.get("GITHUB_RUN_ATTEMPT", "1")
    with tempfile.TemporaryDirectory(prefix="project-delivery-") as tmp:
        work = pathlib.Path(tmp) / "repo"
        auth = base64.b64encode(("x-access-token:" + TOKEN).encode()).decode()
        git_env = os.environ.copy()
        git_env["GIT_TERMINAL_PROMPT"] = "0"
        # Keep credentials out of process arguments and Git's persisted config.
        git_env["GIT_CONFIG_COUNT"] = "1"
        git_env["GIT_CONFIG_KEY_0"] = "http.extraheader"
        git_env["GIT_CONFIG_VALUE_0"] = "AUTHORIZATION: basic " + auth
        clone = ["git", "clone", "--depth", "1", "--branch", base,
                 f"https://github.com/{repo}.git", str(work)]
        run(clone, env=git_env)
        for command in commands:
            run(["bash", "-euo", "pipefail", "-c", command], cwd=source)
        dest = (work / project.get("target_path", ".")).resolve()
        if work not in dest.parents and dest != work:
            raise ValueError("target_path escapes repository")
        dest.mkdir(parents=True, exist_ok=True)
        for item in source.iterdir():
            if item.name == ".git":
                continue
            if item.is_symlink():
                raise ValueError(f"refusing to copy source symlink: {item}")
            target = dest / item.name
            if target.is_symlink():
                raise ValueError(f"refusing to overwrite destination symlink: {target}")
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns(".git"))
            else:
                shutil.copy2(item, target)
        run(["git", "checkout", "-b", branch], cwd=work)
        run(["git", "config", "user.name", "project-delivery[bot]"], cwd=work)
        run(["git", "config", "user.email", "project-delivery[bot]@users.noreply.github.com"], cwd=work)
        run(["git", "add", "-A"], cwd=work)
        changed = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=work).returncode != 0
        if not changed:
            print(f"{repo}: no changes; skipped")
            return
        run(["git", "commit", "-m", f"chore(delivery): sync {project['id']}"], cwd=work)
        run(["git", "push", "origin", branch], cwd=work, env=git_env)
    try:
        pr = api("POST", f"/repos/{repo}/pulls", {
            "title": f"Automated delivery: {project['id']}",
            "head": branch, "base": base,
            "body": "Automated test-gated delivery. Tests ran before the branch push. No auto-merge is enabled."
        })
        print(f"{repo}: PR {pr.get('html_url', '(created)')}")
    except RuntimeError as exc:
        if "422" in str(exc):
            print(f"{repo}: branch pushed; PR may already exist or require manual review: {exc}", file=sys.stderr)
        else:
            raise

def main():
    data = json.loads(REGISTRY.read_text())
    selected = [p for p in data["projects"] if p.get("enabled")]
    if not selected:
        print("No projects enabled. Add verified source_path and test_commands before enabling a registry entry.")
        return 0
    failures = []
    for project in selected:
        try:
            deliver(project)
        except Exception as exc:
            failures.append((project["id"], str(exc)))
            print(f"FAILED {project['id']}: {exc}", file=sys.stderr)
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
