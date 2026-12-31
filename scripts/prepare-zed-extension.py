#!/usr/bin/env python3
"""Prepare a local Zed dev extension with a pinned local Tree-sitter repository."""
import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "zed-extension"
TARGET = ROOT / "target"
STAGE = TARGET / "zed-dev"
GRAMMAR_REPO = TARGET / "zed-grammar-repo"
LOCAL_GRAMMAR_MARKER = "# BEGIN GENERATED LOCAL GRAMMAR"


def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(GRAMMAR_REPO), *args], text=True
    ).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grammar-repository")
    parser.add_argument("--grammar-rev")
    args = parser.parse_args()
    if bool(args.grammar_repository) != bool(args.grammar_rev):
        parser.error("provide both --grammar-repository and --grammar-rev")
    if args.grammar_repository:
        repository, rev = args.grammar_repository, args.grammar_rev
    else:
        GRAMMAR_REPO.mkdir(parents=True, exist_ok=True)
        if not (GRAMMAR_REPO / ".git").exists():
            subprocess.run(["git", "init", "-q", str(GRAMMAR_REPO)], check=True)
        # Zed owns zed-extension/grammars/ and checks out its own Git clone there.
        grammar = ROOT / "tree-sitter-orust"
        for name in ("grammar.js", "tree-sitter.json"):
            shutil.copy2(grammar / name, GRAMMAR_REPO / name)
        shutil.copytree(grammar / "src", GRAMMAR_REPO / "src", dirs_exist_ok=True)
        shutil.copy2(ROOT / "LICENSE", GRAMMAR_REPO / "LICENSE")
        git("add", "--all")
        if git("status", "--porcelain"):
            git("-c", "user.name=ORust development", "-c", "user.email=orust@localhost",
                "commit", "-q", "-m", "Prepare ORust grammar")
        repository, rev = GRAMMAR_REPO.as_uri(), git("rev-parse", "HEAD")
    STAGE.mkdir(parents=True, exist_ok=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy2(SOURCE / name, STAGE / name)
    for name in ("src", "languages", "debug_adapter_schemas", "icons", "icon_themes"):
        shutil.copytree(SOURCE / name, STAGE / name, dirs_exist_ok=True)
    manifest_path = SOURCE / "extension.toml"
    manifest = manifest_path.read_text().split(LOCAL_GRAMMAR_MARKER, 1)[0].rstrip()
    import json
    manifest += "\n\n" + LOCAL_GRAMMAR_MARKER
    manifest += "\n[grammars.orust]\nrepository = " + json.dumps(repository)
    manifest += "\nrev = " + json.dumps(rev) + "\n"
    if not args.grammar_repository:
        # Zed may install the source directory directly as a dev extension.
        # Its manifest must register the grammar too.
        if manifest_path.read_text() != manifest:
            manifest_path.write_text(manifest)
    (STAGE / "extension.toml").write_text(manifest)
    print(f"Install Zed dev extension from {STAGE}")
    print(f"Grammar: {repository} at {rev}")


if __name__ == "__main__":
    main()
