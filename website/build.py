#!/usr/bin/env python3
"""Build the static ORust documentation site for GitHub Pages."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "_site"
REPOSITORY = "https://github.com/Whales-Group/Orust"

# Each page belongs to one section of the documentation navigation.
SECTIONS = {
    "Start here": [("docs", "Documentation"), ("start", "Installation"),
                   ("first-project", "First project"), ("editors", "Editor setup")],
    "Language": [("language", "Language tour"), ("types", "Types and patterns"),
                 ("classes", "Classes and interfaces"), ("collections", "Collections and strings"),
                 ("ownership", "Ownership"), ("errors", "Errors and results"), ("async", "Async and tasks"),
                 ("modules", "Modules and Cargo"), ("interop", "Rust interoperability"),
                 ("documentation", "Inline documentation")],
    "Reference": [("cli", "CLI commands"), ("diagnostics", "Diagnostics"),
                  ("standard-library", "Standard library"), ("testing", "Testing"),
                  ("rustplain", "Rustplain"), ("code-generation", "Generated Rust"),
                  ("troubleshooting", "Troubleshooting")],
    "Project": [("contributing", "Contributing"), ("publishing", "Publishing"),
                ("collaborators", "Collaborators")],
}
SOURCE_GROUPS = {
    "start": ("start", "first-project", "editors"),
    "language": ("language", "types", "classes", "collections", "ownership", "errors",
                 "async", "modules", "interop", "documentation"),
    "reference": ("cli", "diagnostics", "standard-library", "testing", "rustplain",
                  "code-generation", "troubleshooting"),
    "project": ("contributing", "publishing", "collaborators"),
}
DESCRIPTIONS = {
    "index": "An object-oriented language that compiles to Rust.",
    "docs": "Find installation instructions, language guides, and reference material.",
    "start": "Install ORust and run your first project.",
    "first-project": "Build and test a small ORust application step by step.",
    "editors": "Configure ORust in Visual Studio Code and Zed.",
    "language": "Learn the core constructs of ORust.",
    "types": "Explore records, interfaces, and pattern matching.",
    "classes": "Define classes, constructors, interfaces, and generic types.",
    "collections": "Work with lists, slices, strings, and iterators.",
    "ownership": "Understand moves, borrowing, and cleanup.",
    "errors": "Model expected failures and handle errors in ORust.",
    "async": "Work with futures and Tokio tasks.",
    "modules": "Organize source files and manage Cargo dependencies.",
    "interop": "Call Rust libraries and work with generated Rust.",
    "documentation": "Document declarations with comments and tags.",
    "cli": "Look up commands for the ORust toolchain.",
    "diagnostics": "Read and resolve compiler diagnostics.",
    "standard-library": "Explore the built-in math, environment, and I/O modules.",
    "testing": "Write and run ORust tests and documentation examples.",
    "rustplain": "Explain Rust and Cargo diagnostics with Rustplain.",
    "troubleshooting": "Resolve installation, build, and editor problems.",
    "code-generation": "Inspect and review the Rust produced by ORust.",
    "contributing": "Build and test the ORust toolchain.",
    "publishing": "Prepare releases and publish editor extensions.",
    "collaborators": "Meet the people contributing to ORust on GitHub.",
}


def url(base, page):
    return base + page + "/" if page else base


def link(base, page, label, current=None):
    active = ' aria-current="page"' if page == current else ""
    return f'<a href="{url(base, page)}"{active}>{escape(label)}</a>'


def sidebar(base, current):
    groups = []
    for title, pages in SECTIONS.items():
        items = "".join(link(base, page, label, current) for page, label in pages)
        groups.append(f'<div class="nav-group"><div class="nav-heading">{escape(title)}</div>{items}</div>')
    return "".join(groups)


class Headings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = False

    def handle_starttag(self, tag, attrs):
        if tag == "h2" and (identifier := dict(attrs).get("id")):
            self.items.append([identifier, ""])
            self.current = True

    def handle_data(self, data):
        if self.current:
            self.items[-1][1] += data

    def handle_endtag(self, tag):
        if tag == "h2":
            self.current = False


def render_page(template, page, title):
    home = page == "index"
    base = "./" if home else "../"
    group = next((name for name, pages in SOURCE_GROUPS.items() if page in pages), "")
    content = (ROOT / "pages" / group / f"{page}.html").read_text(encoding="utf-8")
    if not home:
        headings = Headings()
        headings.feed(content)
        toc = "".join(f'<a href="#{escape(identifier, quote=True)}">{escape(label)}</a>'
                      for identifier, label in headings.items)
        menu = sidebar(base, page)
        content = f'''<div class="docs-layout">
          <aside class="docs-sidebar">
            <details class="mobile-sidebar"><summary>Documentation menu</summary>
              <nav aria-label="Documentation">{menu}</nav>
            </details>
            <nav class="desktop-sidebar" aria-label="Documentation">{menu}</nav>
          </aside>
          <div class="docs-content">{content}</div>
          <aside class="page-toc"><nav aria-label="On this page">
            {f'<div class="nav-heading">On this page</div>{toc}' if toc else ''}
          </nav></aside>
        </div>'''
    nav = "".join((
        link(base, "", "Home", "" if home else None),
        link(base, "docs", "Documentation", "docs" if not home and page not in ("editors", "contributing", "publishing") else None),
        link(base, "editors", "Editors", page),
        link(base, "contributing", "Contribute", page),
    ))
    values = {
        "title": escape(title), "description": escape(DESCRIPTIONS[page], quote=True),
        "base": base, "repo": REPOSITORY, "nav": nav, "page_class": "home" if home else "docs",
    }
    # Substitute content first so page sources can use the same base and repo variables.
    result = template.replace("{{content}}", content)
    for key, value in values.items():
        result = result.replace("{{" + key + "}}", value)
    return result


def main():
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir()
    shutil.copytree(ROOT / "assets", OUTPUT / "assets")
    shutil.copy2(ROOT.parent / "vscode-extension/icons/orust.svg", OUTPUT / "assets/orust.svg")
    (OUTPUT / "collaborators.json").write_text(
        json.dumps({"mode": "contributors", "repository": "Whales-Group/Orust"}) + "\n",
        encoding="utf-8",
    )
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    pages = [("index", "Home")] + [entry for section in SECTIONS.values() for entry in section]
    for page, title in pages:
        folder = OUTPUT if page == "index" else OUTPUT / page
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(render_page(template, page, title), encoding="utf-8")
    print(f"Built {len(pages)} pages in {OUTPUT}")


if __name__ == "__main__":
    main()
