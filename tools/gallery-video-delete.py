#!/usr/bin/env python3
# Delete a video entry from kmuse996-bot/video-gallery.
# Usage:
#   gallery-video-delete.py <id> [--dry-run]
#   gallery-video-upload.sh --delete <id> [--dry-run]
# Deletion is permanent. Use --dry-run to preview.
# Env: REPO_DIR=/workspace/video-gallery  NO_PUSH=1 (NO_PUSH keeps remote Releases/tags)
import argparse, json, os, re, subprocess, sys
from pathlib import Path
from urllib.parse import unquote, quote

parser = argparse.ArgumentParser(prog="gallery-video-upload.sh --delete", description="갤러리에서 영상을 영구 삭제합니다.")
parser.add_argument("id")
parser.add_argument("--dry-run", action="store_true", help="삭제하지 않고 대상만 확인")
parser.add_argument("--yes", "-y", action="store_true", help="호환용 옵션")
args = parser.parse_args()
id_ = args.id
if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", id_):
    sys.exit(f"invalid id: {id_}")

repo = Path(os.environ.get("REPO_DIR", "/workspace/video-gallery")).resolve()
slug = "kmuse996-bot/video-gallery"
env_gh = dict(os.environ, GH_REPO=slug)

def run(cmd, check=True):
    p = subprocess.run(cmd, cwd=repo if repo.exists() else None, env=env_gh, text=True, capture_output=True)
    if check and p.returncode:
        sys.exit(f"command failed: {' '.join(cmd)}\n{p.stderr.strip() or p.stdout.strip()}")
    return p

def git(*a, check=True):
    return run(["git", *a], check=check)

def gh(*a, check=False):
    return run(["gh", *a], check=check)

if not (repo / ".git").exists():
    sys.exit(f"repository not found: {repo}")
if git("branch", "--show-current").stdout.strip() != "main":
    sys.exit("repository must be on main branch")

def urls(x):
    out = [x.get("video"), x.get("poster")]
    atts = x.get("attachments")
    if isinstance(atts, list):
        out += [a.get("url") for a in atts if isinstance(a, dict)]
    return [u for u in out if isinstance(u, str) and u]

def release(u):
    m = re.match(r"https://github\.com/([^/]+/[^/]+)/releases/download/([^/]+)/([^/?#]+)", u or "", re.I)
    if m and m.group(1).lower() == slug.lower():
        return unquote(m.group(2))
    return None

def safe(p):
    return isinstance(p, str) and bool(p) and not p.startswith("/") and all(s not in ("", ".", "..") for s in p.split("/"))

def plan():
    data = json.loads((repo / "videos/local.json").read_text(encoding="utf-8"))
    matches = [x for x in data if str(x.get("id")) == id_]
    if not matches:
        sys.exit(f"id not found in videos/local.json: {id_}")
    if len(matches) > 1:
        sys.exit(f"duplicate id in videos/local.json: {id_}")
    removed = matches[0]
    remaining = [x for x in data if str(x.get("id")) != id_]
    used, used_tags = set(), set()
    for x in remaining:
        for u in urls(x):
            used.add(u)
            t = release(u)
            if t: used_tags.add(t)
        if x.get("id") is not None:
            used_tags.add("video-" + str(x["id"]))
    tags = []
    for u in urls(removed):
        t = release(u)
        if t and t.startswith("video-") and t not in used_tags and t not in tags:
            tags.append(t)
    files = []
    tracked = set(git("ls-files", "-z").stdout.split("\0")) - {""}
    def addfile(p):
        if safe(p) and p not in used and p not in files and p in tracked:
            files.append(p)
    for a in removed.get("attachments") or []:
        if isinstance(a, dict) and isinstance(a.get("url"), str) and a["url"].startswith("attachments/"):
            addfile(a["url"])
    for p in sorted(tracked):
        if p.startswith(f"attachments/{id_}/"):
            addfile(p)
    for p, value in [
        (f"videos/{id_}.jpg", removed.get("poster")),
        (f"posters/{id_}.jpg", removed.get("poster")),
        (f"videos/{id_}.mp4", removed.get("video")),
    ]:
        if value == p:
            addfile(p)
    return removed, remaining, files, tags, used_tags

if not args.dry_run:
    git("fetch", "origin", "main", "-q")
    git("pull", "--ff-only", "origin", "main", "-q")

removed, remaining, files, tags, used_tags = plan()
print(f"delete: {id_} ({removed.get('title') or removed.get('file') or id_})")
for p in ["videos/local.json", *files]:
    print(("  update " if p == "videos/local.json" else "  remove ") + p)
for t in tags:
    print(f"  remove release + tag: {t}")
own = release(removed.get("video"))
if own and own not in tags:
    print(f"  keep release: {own} (shared or not a gallery release)")
if args.dry_run:
    print("DRY-RUN: nothing changed")
    sys.exit(0)

paths = ["videos/local.json", *files]
dirty = git("status", "--porcelain", "--", *paths).stdout.strip()
if dirty:
    sys.exit("refusing to overwrite local changes:\n" + dirty)

(repo / "videos/local.json").write_text(json.dumps(remaining, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
if files:
    git("rm", "-q", "--", *files)
git("add", "--", "videos/local.json")
git("-c", "user.name=kmuse996-bot", "-c", "user.email=kmuse996-bot@users.noreply.github.com",
    "commit", "-q", "-m", f"Delete video: {removed.get('title') or id_} ({id_})", "--", *paths)

if os.environ.get("NO_PUSH") == "1":
    print("NO_PUSH=1: commit done, not pushed. Remote Releases and tags were kept.")
    sys.exit(0)

pushed = False
for attempt in range(3):
    p = git("push", "origin", "HEAD:main", check=False)
    if p.returncode == 0:
        pushed = True
        break
    print("push failed; pulling and retrying: " + p.stderr.strip(), file=sys.stderr)
    reb = git("pull", "--rebase", "origin", "main", "-q", check=False)
    if reb.returncode:
        git("rebase", "--abort", check=False)
        sys.exit("rebase failed; remote Releases were not deleted.\n" + reb.stderr)
if not pushed:
    sys.exit("push failed; remote Releases were not deleted.")

git("fetch", "origin", "main", "-q")
latest = json.loads(git("show", "origin/main:videos/local.json").stdout)
warnings = []
if any(str(x.get("id")) == id_ for x in latest):
    warnings.append("the same id was registered again; remote Releases and tags were kept")
    tags = []

def not_found(p):
    return "404" in (p.stderr + p.stdout) or "Not Found" in (p.stderr + p.stdout)

for t in tags:
    shared = any("video-" + str(x.get("id")) == t or any(release(u) == t for u in urls(x)) for x in latest)
    if shared:
        warnings.append(f"release {t} kept because another entry uses it")
        continue
    r = gh("api", f"repos/{slug}/releases/tags/{quote(t, safe='')}")
    if r.returncode == 0:
        rid = json.loads(r.stdout)["id"]
        d = gh("api", "-X", "DELETE", f"repos/{slug}/releases/{rid}")
        if d.returncode and not not_found(d):
            warnings.append(f"release {t} remains: {d.stderr.strip()}")
            continue
    elif not not_found(r):
        warnings.append(f"release {t} remains: {r.stderr.strip()}")
        continue
    d = gh("api", "-X", "DELETE", f"repos/{slug}/git/refs/tags/{quote(t, safe='/')}")
    if d.returncode and not not_found(d):
        check = gh("api", f"repos/{slug}/git/ref/tags/{quote(t, safe='/')}")
        if not (check.returncode and not_found(check)):
            warnings.append(f"tag {t} remains: {d.stderr.strip()}")
    git("tag", "-d", t, check=False)

if own and own in used_tags:
    warnings.append(f"release {own} kept because another entry uses it")
for w in warnings:
    print("warning: " + w, file=sys.stderr)
print(f"deleted: {id_}")
if warnings:
    sys.exit(2)
