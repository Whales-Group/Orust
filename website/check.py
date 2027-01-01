#!/usr/bin/env python3
"""Validate generated pages, local links, anchors, and template substitution."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent / "_site"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "h1":
            self.h1 += 1
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])


def main():
    pages = {}
    errors = []
    for file in ROOT.rglob("*.html"):
        source = file.read_text(encoding="utf-8")
        if "{{" in source:
            errors.append(f"{file}: unresolved template expression")
        page = Page()
        page.feed(source)
        if page.h1 != 1:
            errors.append(f"{file}: expected one h1, found {page.h1}")
        pages[file.resolve()] = page
    if not pages:
        raise SystemExit("Build the site before running checks")
    for file, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            if url.path.startswith("/"):
                errors.append(f"{file}: absolute local link {link}")
                continue
            target = (file.parent / unquote(url.path)).resolve() if url.path else file
            if target.is_dir():
                target = target / "index.html"
            if not target.is_relative_to(ROOT.resolve()) or not target.exists():
                errors.append(f"{file}: missing target {link}")
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                errors.append(f"{file}: missing anchor {link}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Validated {len(pages)} pages and their local links")


if __name__ == "__main__":
    main()
