#!/usr/bin/env python3
"""Prepare a local Zed dev extension with a pinned local Tree-sitter repository."""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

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
    parser.add_argument("--publish", action="store_true",
                        help="Stage a clean language extension for a public repository")
    parser.add_argument("--extension-repository", help="Public URL of the extension repository")
    args = parser.parse_args()
    if bool(args.grammar_repository) != bool(args.grammar_rev):
        parser.error("provide both --grammar-repository and --grammar-rev")
    if args.publish:
        if not args.grammar_repository or not args.extension_repository:
            parser.error("--publish requires grammar repository, revision, and extension repository")
        for url in (args.grammar_repository, args.extension_repository):
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.netloc or not parsed.path.strip("/"):
                parser.error("publish repositories must be HTTPS URLs")
        if not re.fullmatch(r"[0-9a-fA-F]{40}", args.grammar_rev):
            parser.error("publish grammar revision must be a full Git commit SHA")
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
    stage = ROOT / "target/zed-publish" if args.publish else STAGE
    if args.publish and stage.exists():
        parser.error(f"{stage} already exists; move or remove it before staging another release")
    stage.mkdir(parents=True, exist_ok=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy2(SOURCE / name, stage / name)
    directories = ("src", "languages", "debug_adapter_schemas")
    if not args.publish:
        directories += ("icons", "icon_themes")
    for name in directories:
        shutil.copytree(SOURCE / name, stage / name, dirs_exist_ok=True)
    manifest_path = SOURCE / "extension.toml"
    manifest = manifest_path.read_text().split(LOCAL_GRAMMAR_MARKER, 1)[0].rstrip()
    manifest += "\n\n" + LOCAL_GRAMMAR_MARKER
    manifest += "\n[grammars.orust]\nrepository = " + json.dumps(repository)
    manifest += "\nrev = " + json.dumps(rev) + "\n"
    if args.publish:
        manifest = "\n".join(
            line for line in manifest.splitlines()
            if not line.startswith("#")
        ).strip() + "\n"
        manifest = re.sub(r'^repository = ".*"$',
                          "repository = " + json.dumps(args.extension_repository),
                          manifest, count=1, flags=re.MULTILINE)
        shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
        (stage / "README.md").write_text("""# ORust for Zed

Language support for `.or` files, including Tree-sitter highlighting,
indentation, outlines, tasks, and language-server formatting.

Install `orust` and `orust-lsp` and make them available on the worktree PATH.
For LLDB debugging, also install `lldb-dap`. Debugging currently targets the
generated Rust files under `target/rust/src/`.

Use Zed's **editor: format** action to format an ORust file through the language
server. See the [ORust project](https://github.com/Whales-Group/Orust) for the
toolchain, language guide, and issue tracker.
""")
    (stage / "extension.toml").write_text(manifest)
    print(f"{'Publish directory' if args.publish else 'Install Zed dev extension from'}: {stage}")
    print(f"Grammar: {repository} at {rev}")


if __name__ == "__main__":
    main()
