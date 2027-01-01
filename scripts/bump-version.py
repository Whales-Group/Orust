#!/usr/bin/env python3
"""Update the workspace version and versioned local crate dependencies."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r"\d+\.\d+\.\d+")
WORKSPACE_VERSION = re.compile(
    r'(?ms)(^\[workspace\.package\]\s*.*?^version\s*=\s*")([^"]+)(")'
)
LOCAL_DEPENDENCY = re.compile(
    r'(?m)^([ \t]*(?:orust|rustplain)-[\w-]+\s*=\s*\{[^\n]*?\bversion\s*=\s*")([^"]+)(")'
)


def bump_version(root, old, new):
    if not VERSION.fullmatch(old) or not VERSION.fullmatch(new) or old == new:
        raise ValueError("Expected distinct X.Y.Z versions")
    changes = {}
    manifest = root / "Cargo.toml"
    source = manifest.read_text(encoding="utf-8")
    match = WORKSPACE_VERSION.search(source)
    if not match or match[2] != old:
        raise ValueError("Workspace version did not match")
    updated = source[:match.start()] + match[1] + new + match[3] + source[match.end():]
    changes[manifest] = updated
    for manifest in sorted((root / "crates").rglob("Cargo.toml")):
        source = manifest.read_text(encoding="utf-8")

        def replace_dependency(match):
            end = source.find("\n", match.start())
            line = source[match.start():end if end != -1 else len(source)]
            if "path =" not in line:
                return match[0]
            previous = match[2]
            if previous != old:
                raise ValueError(f"{manifest}: local dependency version {previous} differs from {old}")
            return match[1] + new + match[3]

        updated = LOCAL_DEPENDENCY.sub(replace_dependency, source)
        if updated != source:
            changes[manifest] = updated
    # This integration fixture consumes the generated local runtime and Cargo
    # refreshes its lockfile during tests.
    fixture_lock = root / "tests/projects/rust-consumer/Cargo.lock"
    if fixture_lock.is_file():
        source = fixture_lock.read_text(encoding="utf-8")
        pattern = re.compile(r'(\[\[package\]\]\nname = "orust-runtime"\nversion = ")' + re.escape(old) + r'(")')
        updated, count = pattern.subn(lambda m: m[1] + new + m[2], source)
        if count != 1:
            raise ValueError(f"{fixture_lock}: expected one matching local runtime version")
        changes[fixture_lock] = updated
    # Validate all manifests before writing any of them.
    for manifest, updated in changes.items():
        manifest.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: bump-version.py OLD NEW")
    try:
        bump_version(ROOT, sys.argv[1], sys.argv[2])
    except ValueError as error:
        raise SystemExit(str(error)) from error
