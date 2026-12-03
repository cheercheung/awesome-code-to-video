"""Validate the catalog, its public editions, and every internal destination."""

from collections import Counter
import csv
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LOCALES = ("en", "es", "pt", "ja", "ko", "de", "fr", "tr", "zh-TW", "zh-CN", "ru")
README_FILES = ["README.md", *(f"README_{x}.md" for x in LOCALES[1:])]
CASE = re.compile(r'^<a id="case-(\d+)"></a>\n### [^:\n]+ \1: \[([^\n\]]+)\]\((https://x\.com/[^\s)]+)\) \([^\n()]+ \[(@[^\s\]]+)\]\((https://x\.com/[^\s)]+)\)\)\n', re.M)
CASES_IN_MENU = re.compile(r'^\| \[([^\n\]]+)\]\(#case-(\d+)\) \|', re.M)
FENCE = re.compile(r'^\x60{3,}[^\n]*\n.*?^\x60{3,}\s*$', re.M | re.S)
PROMPT_BYTES = re.compile(r'^\x60{3}\n(.*?)\n\x60{3}$', re.M | re.S)
IMAGES = re.compile(r'<img src="([^"]+)"')
LINKS = re.compile(r'\]\(([^\s)]+)\)|\bhref="([^"]+)"')
BADGES = re.compile(r'\[!\[[^\]]+\]\(https://img\.shields\.io/[^)]+\)\]\((README[^)]+)\)')
ANCHOR = re.compile(r'\bid="([^"]+)"')
POST = re.compile(r"^https://x\.com/([A-Za-z0-9_]+)/status/([0-9]{15,22})$")
OBJECT_NAMESPACE = "/github-repo-media/awesome-code-to-video/"
BRANDING = re.compile(r'dashboard/keys|utm_campaign', re.I)

def require(condition, description):
    if not condition:
        raise SystemExit(description)

def gallery_path(category, locale):
    leaf = "arena" if category == "10-model-arena" else category
    return ROOT / "gallery" / ("" if locale == "en" else locale) / f"{leaf}.md"

def check_inventory(data, rows):
    numbers = list(range(1, len(rows)+1))
    require([row["number"] for row in rows] == numbers, "Case numbering is not contiguous")
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate candidate identifier")
    require(len({r["source_post_id"] for r in rows}) == len(rows), "Duplicate source post")
    require(data["published_count"] == len(rows), "Published count differs from inventory")
    featured = [row for row in rows if row["featured"]]
    require(data["featured_count"] == len(featured) and featured == rows[:len(featured)],
            "Featured inventory or numbering differs from the published catalog")
    require(data["categories"] == dict(Counter(row["category"] for row in rows)), "Category counts differ from inventory")
    for row in rows:
        post = POST.fullmatch(row["source_url"])
        require(post and post.groups() == (row["author"], row["source_post_id"]),
                f'Invalid source attribution on {row["id"]}')
        require(row["author_url"] == "https://x.com/"+row["author"], f'Profile mismatch on {row["id"]}')
        require(date.fromisoformat(row["date"]).isoformat() == row["date"], f'Invalid date on {row["id"]}')
        require(bool(row["media"]), f'No media on {row["id"]}')
        for asset in row["media"]:
            require(POST.fullmatch(asset["play_at"]), f'Invalid source playback on {row["id"]}')
            path = urlsplit(asset["preview_url"])
            require(path.scheme=="https" and path.hostname and path.hostname.endswith(".r2.dev")
                    and path.path.startswith(OBJECT_NAMESPACE) and path.path.endswith(".webp"),
                    f'Invalid preview host on {row["id"]}')
        if row["prompt_text"]:
            prompt = (ROOT/row["prompt_path"]).read_text()
            require(PROMPT_BYTES.findall(prompt)==[row["prompt_text"]], f'Prompt data mismatch on {row["id"]}')
            require(row["source_url"] in prompt, f'Prompt source absent on {row["id"]}')
    index = json.loads((ROOT/"data/ingested_tweets.json").read_text())
    require(index == [row["source_post_id"] for row in rows], "Post ID index differs from inventory")
    with (ROOT/"data/cases.csv").open(newline="") as stream:
        csv_rows = list(csv.DictReader(stream))
    require(len(csv_rows)==len(rows), "Invalid CSV row count")
    for line,row in zip(csv_rows,rows):
        require(all(line[k] == str(row[k] or "") for k in line),
                f'CSV differs from inventory on {row["id"]}')

def check_readme(path, lang, rows, banner, full_count):
    text = path.read_text()
    raw = FENCE.sub("", text)
    require(text.startswith('<div align="center">') and f'src="{banner}"' in text,
            f"{path.name}: shared centered banner missing")
    require(BADGES.findall(text) == README_FILES, f"{path.name}: language badge order")
    require("[!NOTE]" in text and text.index("[!NOTE]") < text.index('id="quick-start"') < text.index('id="case-1"'),
            f"{path.name}: overview and quick start order")
    check_case_page(path, lang, rows)
    require(f"**{full_count}**" in text[:text.index('id="quick-start"')]
            and f"**{len(rows)}**" in text[:text.index('id="quick-start"')], f"{path.name}: overview counts")
    end = raw[raw.index('id="acknowledge"'):]
    credit = [line for line in end.splitlines() if line.startswith("[@")]
    require(len(credit)==1, f"{path.name}: creator credit is not a single paragraph")
    posted_creators = {r["author_handle"] for r in rows}
    playback_creators = {"@"+POST.fullmatch(m["play_at"])[1] for r in rows for m in r["media"]
                         if POST.fullmatch(m["play_at"])[1] != "i"}
    expected_credits = Counter(posted_creators | playback_creators)
    require(Counter(re.findall(r'\[(@[A-Za-z0-9_]+)\]', credit[0]))==expected_credits,
            f"{path.name}: creator credit coverage")

def check_case_page(path, lang, rows):
    text = path.read_text()
    raw = FENCE.sub("", text)
    numbers = [str(row["number"]) for row in rows]
    markdown = list(CASE.finditer(raw))
    require([x[1] for x in markdown] == numbers, f"{path.name}: case IDs or source heading grammar")
    require(CASES_IN_MENU.findall(raw) == [(x[2],x[1]) for x in markdown], f"{path.name}: case Menu title or ID mismatch")
    for row,head in zip(rows,markdown):
        item=f'{path.name} Case {head[1]}'
        require(head.groups()[2:] == (row["source_url"], row["author_handle"], row["author_url"]), f"{item}: source and author")
        if lang == "en":
            require(head[2] == row["title"], f"{item}: canonical title")
        tail = raw[head.end():]
        limit = re.search(r'^<a id="case-\d+"|^## ',tail,re.M)
        case_content = tail[:limit.start()] if limit else tail
        require(case_content.lstrip().startswith("**"), f"{item}: missing bold takeaway")
        require(f'Type: {row["type"]} | Date: {row["date"]}' in case_content, f"{item}: metadata mismatch")
        require(IMAGES.findall(case_content) == [m["preview_url"] for m in row["media"]], f"{item}: preview inventory mismatch")
        require([href for _,href in LINKS.findall(case_content) if href] == [m["play_at"] for m in row["media"]],
                f"{item}: original playback URLs differ from inventory")
    require(PROMPT_BYTES.findall(text) == [x["prompt_text"] for x in rows if x["prompt_text"]],
            f"{path.name}: prompt bytes or ordering changed")

def check_gallery(lang, categories, rows):
    for category, count in categories.items():
        path = gallery_path(category,lang)
        group = [r for r in rows if r["category"] == category]
        require(len(group) == count, f"{path}: invalid data count")
        check_case_page(path, lang, group)


def check_links(files):
    indices = {}
    count = 0
    for path in files:
        text = FENCE.sub("",path.read_text())
        require(not BRANDING.search(text), f"{path.relative_to(ROOT)} contains unrelated branding or conversion copy")
        for a,b in LINKS.findall(text):
            raw = a or b
            link = urlsplit(raw)
            if link.scheme or link.netloc:
                require(link.scheme in ("https","mailto"), f"{path.relative_to(ROOT)} contains an unsupported URL scheme")
                continue
            dest = (path.parent/unquote(link.path)).resolve() if link.path else path
            require(dest.is_relative_to(ROOT) and dest.exists(), f"{path.relative_to(ROOT)}: nonexistent path {raw}")
            if link.fragment:
                if dest not in indices:
                    indices[dest] = set(ANCHOR.findall(dest.read_text()))
                require(link.fragment in indices[dest], f"{path.relative_to(ROOT)}: nonexistent anchor {raw}")
            count += 1
    return count

def main():
    data = json.loads((ROOT/"data/cases.json").read_text())
    rows = data["items"]
    presentation = json.loads((ROOT/"data/presentation.json").read_text())
    check_inventory(data,rows)
    require(set(p.name for p in ROOT.glob("README*.md")) == set(README_FILES), "Incorrect collection of README editions")
    featured = [row for row in rows if row["featured"]]
    for lang,name in zip(LOCALES,README_FILES):
        check_readme(ROOT/name, lang, featured, presentation["banner_url"],len(rows))
        check_gallery(lang,data["categories"],rows)
    links = check_links(sorted(ROOT.rglob("*.md")))
    print(f'PASS: {len(rows)} source-linked cases, {len(LOCALES)} editions, '
          f'{len(LOCALES)*len(data["categories"])} galleries, {len(featured)} featured cases and {links} internal references.')

if __name__ == "__main__":
    main()
