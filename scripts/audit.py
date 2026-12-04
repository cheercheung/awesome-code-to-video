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
CASE = re.compile(r'^<a id="case-(\d+)"></a>\n### [^:\n]+ \1: \[([^\n\]]+)\]\((https://[^\s)]+)\) \([^\n()]+ \[(@[^\s\]]+)\]\((https://x\.com/[^\s)]+)\)\)\n', re.M)
CASES_IN_MENU = re.compile(r'^\| \[([^\n\]]+)\]\(#case-(\d+)\) \|', re.M)
FENCE = re.compile(r'^\x60{3,}[^\n]*\n.*?^\x60{3,}\s*$', re.M | re.S)
PROMPT_BYTES = re.compile(r'^\x60{3}\n(.*?)\n\x60{3}$', re.M | re.S)
IMAGES = re.compile(r'<img src="([^"]+)"')
LINKS = re.compile(r'\]\(([^\s)]+)\)|\bhref="([^"]+)"')
BADGES = re.compile(r'\[!\[[^\]]+\]\(https://img\.shields\.io/[^)]+\)\]\((README[^)]+)\)')
ANCHOR = re.compile(r'\bid="([^"]+)"')
POST = re.compile(r"^https://x\.com/([A-Za-z0-9_]+)/status/([0-9]{15,22})$")
POST_VIDEO = re.compile(r"^https://x\.com/[A-Za-z0-9_]+/status/[0-9]{15,22}/video/[1-9][0-9]*$")
MINIMAX_VIDEO = re.compile(r"^https://file\.cdn\.minimax\.io/public/m4-[a-z-]+-[0-9]+\.mp4$")
MINIMAX_SOURCE = "https://www.minimax.io/blog/m4"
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
    post_ids = [row["source_post_id"] for row in rows if row["source_post_id"] is not None]
    require(len(set(post_ids)) == len(post_ids), "Duplicate source post")
    require(len({row["source_url"] for row in rows}) == len(rows), "Duplicate source URL")
    require(data["published_count"] == len(rows), "Published count differs from inventory")
    featured = [row for row in rows if row["featured"]]
    require(data["featured_count"] == len(featured) and featured == rows[:len(featured)],
            "Featured inventory or numbering differs from the published catalog")
    require(data["categories"] == dict(Counter(row["category"] for row in rows)), "Category counts differ from inventory")
    for row in rows:
        official_video = row["source_post_id"] is None
        if official_video:
            require(MINIMAX_VIDEO.fullmatch(row["source_url"]) and row["author"] == "MiniMax_AI"
                    and row.get("evidence_url") == MINIMAX_SOURCE, f'Invalid official source on {row["id"]}')
        else:
            post = POST.fullmatch(row["source_url"])
            require(post and post.groups() == (row["author"], row["source_post_id"]),
                    f'Invalid source attribution on {row["id"]}')
        require(row["author_url"] == "https://x.com/"+row["author"], f'Profile mismatch on {row["id"]}')
        require(date.fromisoformat(row["date"]).isoformat() == row["date"], f'Invalid date on {row["id"]}')
        require(bool(row["media"]), f'No media on {row["id"]}')
        for asset in row["media"]:
            playback = asset["play_at"]
            require(playback == row["source_url"] if official_video else
                    (POST.fullmatch(playback) or
                     (POST_VIDEO.fullmatch(playback) and playback.rsplit("/video/", 1)[0] == row["source_url"])),
                    f'Invalid source playback on {row["id"]}')
            path = urlsplit(asset["preview_url"])
            require(path.scheme=="https" and path.hostname and path.hostname.endswith(".r2.dev")
                    and path.path.startswith(OBJECT_NAMESPACE) and path.path.endswith(".webp"),
                    f'Invalid preview host on {row["id"]}')
        if row["prompt_text"]:
            prompt = (ROOT/row["prompt_path"]).read_text()
            require(PROMPT_BYTES.findall(prompt)==[row["prompt_text"]], f'Prompt data mismatch on {row["id"]}')
            require(row["source_url"] in prompt, f'Prompt source absent on {row["id"]}')
    index = json.loads((ROOT/"data/ingested_tweets.json").read_text())
    require(index == post_ids, "Post ID index differs from inventory")
    with (ROOT/"data/cases.csv").open(newline="") as stream:
        csv_rows = list(csv.DictReader(stream))
    require(len(csv_rows)==len(rows), "Invalid CSV row count")
    for line,row in zip(csv_rows,rows):
        require(all(line[k] == str(row[k] or "") for k in line),
                f'CSV differs from inventory on {row["id"]}')

def check_video_readme(path, lang, rows, banner, manifest):
    text = path.read_text()
    require(text.startswith('<div align="center">') and f'src="{banner}"' in text,
            f"{path.name}: shared centered banner missing")
    require(BADGES.findall(text) == README_FILES, f"{path.name}: language badge order")
    requires = ['id="introduction"', 'id="quick-start"', 'id="news"', 'id="menu"',
                'id="related-repositories"', 'id="acknowledge"']
    indices = [text.find(anchor) for anchor in requires]
    require(all(i >= 0 for i in indices) and indices == sorted(indices), f"{path.name}: Prompt layout section order")
    require(not PROMPT_BYTES.search(text), f"{path.name}: original prompts belong on separate detail pages")
    require(f"**{len(rows)}**" in text[:indices[1]], f"{path.name}: published case count")
    section_pattern = r'<a id="([a-z0-9-]+)"></a>\s*\n## [^\n]+\s*\n(<table>.*?</table>)'
    sections = re.findall(section_pattern, text, re.S)
    require([section for section, _ in sections] == manifest["categories"], f"{path.name}: category order")
    observed = {item["number"]: item for item in rows}
    for category, table in sections:
        group = [row for row in manifest["cases"] if row["category"] == category]
        require(re.search(rf"(?m)^- \[[^\n]+\]\(#{category}\) \({len(group)}\)$", text),
                f"{path.name}: missing category Menu count for {category}")
        card_rows = [re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
                     for row in re.findall(r"<tr>(.*?)</tr>", table, re.S)]
        require(all(len(row) == 3 for row in card_rows), f"{path.name}: expected three cards per row")
        flattened = [cell for row in card_rows for cell in row]
        require(len(flattened) == ((len(group)+2)//3)*3 and not any(flattened[len(group):]),
                f"{path.name}: card or padding counts differ")
        for entry, cell in zip(group, flattened):
            number = entry["number"]
            item = observed[number]
            detail = f'prompts/{"" if lang == "en" else lang+"/"}{entry["slug"]}.md'
            require(ANCHOR.findall(cell) == [f"case-{number}"], f"{path.name}: case {number} anchor")
            require([href for _,href in LINKS.findall(cell) if href] == [detail,item["source_url"],item["author_url"],detail],
                    f"{path.name}: case {number} title, detail or author link")
            require(IMAGES.findall(cell) == [entry["preview"]], f"{path.name}: case {number} preview")
            check_detail(ROOT/detail, path.name, lang, item)

def check_detail(path, readme, lang, item):
    body = path.read_text()
    prefix = "../" if lang == "en" else "../../"
    number = item["number"]
    require(ANCHOR.findall(body) == [f"case-{number}"], f"{path}: missing stable detail anchor")
    refs = {ref for pair in LINKS.findall(FENCE.sub("",body)) for ref in pair if ref}
    require({item["source_url"],item["author_url"],f"{prefix}{readme}#case-{number}"} <= refs,
            f"{path}: invalid original post, creator or back link")
    require(IMAGES.findall(body) == [m["preview_url"] for m in item["media"]], f"{path}: media mismatch")
    require(all(m["play_at"] in refs for m in item["media"]), f"{path}: source playback missing")
    if item.get("evidence_url"):
        require(item["evidence_url"] in refs, f"{path}: production evidence missing")
    require(PROMPT_BYTES.findall(body) == ([item["prompt_text"]] if item["prompt_text"] else []),
            f"{path}: original prompt bytes changed")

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
        if row.get("evidence_url"):
            require(row["evidence_url"] in {url for url, _ in LINKS.findall(case_content)},
                    f"{item}: production evidence missing")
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
    manifest = json.loads((ROOT/"data/content-layout.json").read_text())
    require(manifest["layout"] == "video-gallery" and len(manifest["cases"]) == len(rows), "Incorrect video-gallery routing")
    if presentation.get("card_media_type") == "animated-gif":
        previews = {row["id"]: row.get("preview_gif") for row in rows}
        for asset in manifest["cases"]:
            url = asset["preview"]
            require(url == previews.get(asset["slug"]), f'{asset["slug"]}: GIF differs from inventory')
            parsed = urlsplit(url)
            require(parsed.scheme == "https" and parsed.hostname and parsed.hostname.endswith(".r2.dev")
                    and parsed.path.startswith(OBJECT_NAMESPACE + "gif/") and parsed.path.endswith(".gif"),
                    f'{asset["slug"]}: invalid GIF preview location')
    for lang,name in zip(LOCALES,README_FILES):
        check_video_readme(ROOT/name, lang, rows, presentation["banner_url"], manifest)
        check_gallery(lang,data["categories"],rows)
    links = check_links(sorted(ROOT.rglob("*.md")))
    print(f'PASS: {len(rows)} source-linked cases, {len(LOCALES)} editions, '
          f'{len(LOCALES)*len(rows)} video details, {len(LOCALES)*len(data["categories"])} category galleries, {links} internal references.')

if __name__ == "__main__":
    main()
