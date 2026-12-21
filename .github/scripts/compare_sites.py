"""Compare clean Hugo outputs: python3 .github/scripts/compare_sites.py OLD_DIR NEW_DIR."""

import hashlib
import json
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

BASE = "https://liukanglai.github.io/"
DIARY = re.compile(r"(?:^|/)posts/diary(?:/|$|[?#\s\x22\x27<>])", re.I)


def local_path(url, base=BASE):
    if not isinstance(url, str) or not url.strip():
        raise ValueError
    ref = urlsplit(urljoin(base, url.strip()))
    if ref.scheme not in ("http", "https") or ref.hostname != urlsplit(BASE).hostname:
        return None
    return posixpath.normpath(unquote(ref.path, errors="strict")).lstrip("/")


def indexes(root):
    sitemap = ET.parse(root / "sitemap.xml")
    rss = ET.parse(root / "index.xml")
    search = json.loads((root / "index.json").read_bytes())
    groups = {
        "sitemap": [e.findtext("{*}loc") for e in sitemap.findall("{*}url")],
        "rss": [e.findtext("link") for e in rss.findall("channel/item")],
        "search": [e["permalink"] for e in search],
    }
    result = {}
    for name, urls in groups.items():
        paths = {local_path(url) for url in urls}
        if not paths or None in paths:
            raise ValueError
        result[name] = paths
    return result


class Images(HTMLParser):
    def __init__(self, page, root):
        super().__init__()
        self.base = urljoin(BASE, quote(page))
        self.root = root
        self.broken = 0

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            src = dict(attrs).get("src")
            if src and src.strip():
                try:
                    path = local_path(src, self.base)
                    self.broken += path is not None and not (self.root / path).is_file()
                except ValueError:
                    self.broken += 1


def scan(root, label):
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    html = {p for p in files if p.lower().endswith((".html", ".htm"))}
    static = {p for p in files - html if not p.startswith("assets/")}
    groups = indexes(root)
    pages = set().union(*groups.values())
    missing = sum(not (root / p).is_file() and not (root / p / "index.html").is_file() for p in pages)
    diary = sum(bool(DIARY.search(p)) for p in files | pages)
    broken = 0
    for p in files:
        if p in html or p.lower().endswith((".xml", ".json")):
            text = (root / p).read_text(encoding="utf-8", errors="replace")
            diary += bool(DIARY.search(unquote(text)))
            if p in html:
                parser = Images(p, root)
                parser.feed(text)
                parser.close()
                broken += parser.broken
    print(f"{label}: missing_pages={missing} diary_hits={diary} broken_images={broken}")
    return groups, html, static, not (missing or diary or (label == "new" and broken))


def diff(name, old, new):
    removed, added = old - new, new - old
    print(f"{name}: old={len(old)} new={len(new)} missing={len(removed)} added={len(added)}")
    return removed, added


def hashes(root, paths):
    return Counter(hashlib.sha256((root / p).read_bytes()).digest() for p in paths)


def compare(old, new):
    before, old_html, old_static, old_ok = scan(old, "old")
    after, new_html, new_static, new_ok = scan(new, "new")
    for name in before:
        diff(name, before[name], after[name])
    diff("html", old_html, new_html)
    removed, added = diff("static", old_static, new_static)
    moved = hashes(old, removed) & hashes(new, added)
    print(f"static: content_matched_moves={sum(moved.values())}")
    missing_static = any(not (new / p).is_file() for p in removed)
    return 0 if old_ok and new_ok and before == after and not missing_static else 1


if __name__ == "__main__":
    try:
        old, new = map(Path, sys.argv[1:])
        sys.exit(compare(old, new))
    except Exception:
        # Never expose private paths, URLs or document fragments in CI logs.
        print("Invalid arguments, unreadable output or invalid index")
        sys.exit(2)
