#!/usr/bin/env python3
"""Rewrite data/views.yaml from Vercel Web Analytics: lifetime pageviews of every post.

  scripts/update-views.py          print the counts, change nothing
  scripts/update-views.py --write  also rewrite data/views.yaml

The Vercel build runs this before hugo (vercel.json), so every deploy shows fresh counts. The
daily deploy hook (.github/workflows/refresh-views.yml) keeps them fresh between posts. If the API
fails, the build keeps the committed data/views.yaml. Old slugs listed in a post's `aliases` count
toward that post. Needs VERCEL_ANALYTICS_TOKEN (a token scoped to this project, set on Vercel) or
VERCEL_TOKEN (environment, else ~/.secrets). Exit 0 ok, 1 API or data error.
"""
import datetime, json, os, re, subprocess, sys, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEAM, PROJECT, SINCE = "team_PpQBzlDxT9O5QltmhwPVMEcN", "evoleinik-com", "2025-12-14"


def token():
    value = os.environ.get("VERCEL_ANALYTICS_TOKEN") or os.environ.get("VERCEL_TOKEN") or subprocess.run(
        ["bash", "-c", "set -a; source ~/.secrets >/dev/null 2>&1; printf %s \"${VERCEL_TOKEN:-}\""],
        capture_output=True, text=True).stdout
    if not value:
        sys.exit("views: VERCEL_ANALYTICS_TOKEN or VERCEL_TOKEN missing (environment or ~/.secrets)")
    return value


def get(tok, path, **query):
    req = urllib.request.Request("https://api.vercel.com" + path + "?" + urllib.parse.urlencode(query),
                                 headers={"Authorization": "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)


def post_paths():
    """URL path -> post slug, for each post's own path and its aliases."""
    paths = {}
    for f in (ROOT / "content/posts").glob("*.md"):
        head = f.read_text().split("\n---", 1)[0]
        if re.search(r"^draft:\s*true", head, re.M):
            continue
        slug = (re.search(r"^slug:\s*['\"]?([^'\"\s]+)", head, re.M) or [None, f.stem])[1]
        paths[f"/posts/{slug}"] = slug
        for alias in re.findall(r"/posts/[a-z0-9-]+", (re.search(r"^aliases:(.*)", head, re.M) or ["", ""])[1]):
            paths[alias] = slug
    return paths


def main():
    tok = token()
    pid = next(p["id"] for p in get(tok, "/v9/projects", teamId=TEAM, limit=100)["projects"] if p["name"] == PROJECT)
    # The API caps a page at 100 rows with no paging, so ask for post paths only (~50 rows).
    rows = get(tok, "/v1/query/web-analytics/visits/aggregate", projectId=pid, teamId=TEAM, by="requestPath",
               filter="startswith(requestPath, '/posts/')", limit=100, since=SINCE,
               until=str(datetime.date.today() + datetime.timedelta(days=1)), environment="production")["data"]
    if len(rows) >= 100:
        sys.exit("views: 100 rows came back, so some posts may be cut; narrow the filter")
    paths, views = post_paths(), Counter()
    for row in rows:
        slug = paths.get(row["requestPath"].rstrip("/"))
        if slug:
            views[slug] += row["pageviews"]
    if len(views) < 3:
        sys.exit(f"views: only {len(views)} posts have views; refusing to write a thin file")
    text = (f"# Written by scripts/update-views.py. Lifetime pageviews since {SINCE}, Vercel Web Analytics.\n"
            f"updated: {datetime.date.today()}\nposts:\n"
            + "".join(f"  {slug}: {count}\n" for slug, count in views.most_common()))
    if "--write" not in sys.argv:
        print(text, end="")
        return
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/views.yaml").write_text(text)
    print(f"views: wrote data/views.yaml, {len(views)} posts, {sum(views.values())} pageviews")


if __name__ == "__main__":
    main()
