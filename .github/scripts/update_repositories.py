#!/usr/bin/env python3
"""Refresh the repository intelligence panel in the profile README."""
from __future__ import annotations
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timezone

OWNER = "sajad-ghadimi15"
PROFILE_REPO = f"{OWNER}/{OWNER}"
README = "README.md"
START = "<!-- AUTO:REPOSITORIES:START -->"
END = "<!-- AUTO:REPOSITORIES:END -->"
API = "https://api.github.com"

def api_get(path):
    request = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "User-Agent": "sajad-profile-repository-dashboard",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

def safe(value, fallback="Not specified"):
    if value in (None, "", []):
        return fallback
    return str(value).replace("|", "\\|").replace("\n", " ").strip()

def date_only(value):
    if not value:
        return "Not available"
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%Y-%m-%d")
    except ValueError:
        return value

def file_summary(tree):
    files = [item["path"] for item in tree if item.get("type") == "blob"]
    extensions = Counter()
    for path in files:
        name = path.rsplit("/", 1)[-1]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else "[no extension]"
        extensions[ext] += 1
    common = ", ".join(f".{ext} ({count})" if not ext.startswith("[") else f"{ext} ({count})"
                       for ext, count in extensions.most_common(6))
    return len(files), common or "No file types detected"

def collect(repo):
    full_name = repo["full_name"]
    encoded = urllib.parse.quote(full_name, safe="/")
    languages = api_get(f"/repos/{encoded}/languages")
    branches = api_get(f"/repos/{encoded}/branches?per_page=100")
    commits = api_get(f"/repos/{encoded}/commits?per_page=1")
    releases = api_get(f"/repos/{encoded}/releases?per_page=100")
    tree = api_get(f"/repos/{encoded}/git/trees/{urllib.parse.quote(repo['default_branch'], safe='')}?recursive=1")
    file_count, file_types = file_summary(tree.get("tree", []))
    latest = commits[0] if commits else {}
    latest_commit = latest.get("commit", {})
    author_date = latest_commit.get("author", {}).get("date")
    total = max(sum(languages.values()), 1)
    language_text = ", ".join(
        f"{name} ({round(size / total * 100)}%)"
        for name, size in sorted(languages.items(), key=lambda item: item[1], reverse=True)
    ) or safe(repo.get("language"))
    license_info = repo.get("license") or {}
    topics = repo.get("topics") or []
    latest_message = latest_commit.get("message", "").splitlines()[0] if latest_commit.get("message") else "No commits found"
    return {
        "name": repo["name"], "url": repo["html_url"],
        "description": safe(repo.get("description"), "No repository description has been added yet."),
        "created": date_only(repo.get("created_at")), "updated": date_only(repo.get("updated_at")),
        "pushed": date_only(repo.get("pushed_at")), "language": safe(repo.get("language")),
        "languages": language_text, "stars": repo.get("stargazers_count", 0),
        "forks": repo.get("forks_count", 0), "watchers": repo.get("watchers_count", 0),
        "issues": repo.get("open_issues_count", 0), "visibility": repo.get("visibility", "unknown"),
        "branch": repo.get("default_branch", "unknown"), "branch_count": len(branches),
        "release_count": len(releases),
        "license": safe(license_info.get("spdx_id") or license_info.get("name")),
        "topics": ", ".join(topics) if topics else "No topics added",
        "file_count": file_count, "file_types": file_types,
        "latest_commit": safe(latest_message), "latest_commit_date": date_only(author_date),
        "homepage": repo.get("homepage") or "Not specified", "size": repo.get("size", 0),
        "archived": "Yes" if repo.get("archived") else "No",
    }

def render(items):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        '<div align="center">', "",
        "![Repository radar](https://img.shields.io/badge/REPOSITORY_RADAR-LIVE-FF3333?style=for-the-badge&labelColor=090909&logo=github&logoColor=white)",
        "", f"<sub>Automatically collected from GitHub · Last scan: {stamp} · {len(items)} public repositories indexed</sub>",
        "", "</div>", "",
        "This section is generated from repository metadata and file trees. It describes what GitHub can verify; it does not invent a project's purpose, roadmap, or implementation details.", ""
    ]
    if not items:
        lines += ["No public repositories were returned by the GitHub API.", ""]
    for index, item in enumerate(items, 1):
        lines += [
            f'### <span style="color:#FF3333">PROJECT {index:02d}</span> / [{item["name"]}]({item["url"]})',
            "", f'> {item["description"]}', "", "<details>",
            "<summary><b>Open repository intelligence · 20+ live data points</b></summary>", "",
            "| SIGNAL | GITHUB DATA |", "|:--|:--|",
            f'| Repository | [{item["name"]}]({item["url"]}) |',
            f'| Created | {item["created"]} |', f'| Last metadata update | {item["updated"]} |',
            f'| Last push | {item["pushed"]} |', f'| Main language | {item["language"]} |',
            f'| Language distribution | {item["languages"]} |', f'| Visibility | {item["visibility"]} |',
            f'| Default branch | {item["branch"]} |', f'| Branch count (first 100) | {item["branch_count"]} |',
            f'| Stars | {item["stars"]} |', f'| Forks | {item["forks"]} |',
            f'| Watchers | {item["watchers"]} |', f'| Open issues | {item["issues"]} |',
            f'| Published releases (first 100) | {item["release_count"]} |',
            f'| License | {item["license"]} |', f'| Topics | {item["topics"]} |',
            f'| Tracked files | {item["file_count"]} |', f'| Common file types | {item["file_types"]} |',
            f'| Latest commit | {item["latest_commit"]} |', f'| Latest commit date | {item["latest_commit_date"]} |',
            f'| Repository size | {item["size"]} KB (GitHub-reported) |',
            f'| Archived | {item["archived"]} |', f'| Homepage | {item["homepage"]} |',
            "", "</details>", "", f'<div align="right"><a href="{item["url"]}">EXPLORE SOURCE ↗</a></div>',
            "", "---", ""
        ]
    lines += [
        '<div align="center">', "",
        "[![All repositories](https://img.shields.io/badge/EXPLORE-ALL_REPOSITORIES-9B111E?style=for-the-badge&logo=github&labelColor=090909)](https://github.com/sajad-ghadimi15?tab=repositories)",
        "", "</div>"
    ]
    return "\n".join(lines)

def main():
    with open(README, "r", encoding="utf-8") as file:
        readme = file.read()
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise RuntimeError("README must contain exactly one pair of repository markers.")
    repos = api_get(f"/users/{OWNER}/repos?type=owner&sort=updated&per_page=100")
    repos = [repo for repo in repos if not repo.get("fork")
             and repo.get("visibility") == "public" and repo.get("full_name") != PROFILE_REPO]
    repos.sort(key=lambda repo: repo.get("pushed_at") or "", reverse=True)
    items = [collect(repo) for repo in repos]
    generated = START + "\n\n" + render(items) + "\n\n" + END
    updated = re.sub(re.escape(START) + r".*?" + re.escape(END),
                     lambda _: generated, readme, count=1, flags=re.S)
    if updated == readme:
        print("Repository panel is already up to date.")
        return
    with open(README, "w", encoding="utf-8", newline="\n") as file:
        file.write(updated)
    print(f"Updated repository panel with {len(items)} public repositories.")

if __name__ == "__main__":
    try:
        main()
    except (urllib.error.URLError, KeyError, ValueError, RuntimeError) as error:
        print(f"Repository refresh failed: {error}", file=sys.stderr)
        raise
