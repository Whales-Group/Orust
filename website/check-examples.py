#!/usr/bin/env python3
"""Compile the standalone ORust examples marked with data-orust-check."""
import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


class Examples(HTMLParser):
    def __init__(self):
        super().__init__()
        self.examples = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "pre" and "data-orust-check" in attrs:
            self.current = {
                "dependencies": (attrs.get("data-orust-deps") or "").split(),
                "run_tests": "data-orust-test" in attrs,
                "source": "",
            }

    def handle_data(self, data):
        if self.current is not None:
            self.current["source"] += data

    def handle_endtag(self, tag):
        if tag == "pre" and self.current is not None:
            self.examples.append(self.current)
            self.current = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    binary = ROOT / "target" / "debug" / ("orust.exe" if os.name == "nt" else "orust")
    parser.add_argument("--cli", type=Path, default=binary)
    args = parser.parse_args()
    cli = args.cli.resolve()
    if not cli.is_file():
        raise SystemExit("Build the CLI first with cargo build --locked -p orust-cli")

    examples = []
    for page in sorted((ROOT / "website/pages").rglob("*.html")):
        parsed = Examples()
        parsed.feed(page.read_text(encoding="utf-8"))
        examples.extend((page, index, example) for index, example in enumerate(parsed.examples, 1))
    if not examples:
        raise SystemExit("No marked ORust examples found")

    failures = []
    with tempfile.TemporaryDirectory(prefix="orust-docs-") as directory:
        project = Path(directory).resolve()
        (project / "src").mkdir()
        generated = project / "target/rust"
        # The CLI seeds the generated workspace from the source project's
        # lockfile. Seed that project before invoking the CLI for each example.
        shutil.copy2(ROOT / "Cargo.lock", project / "Cargo.lock")
        env = dict(os.environ, CARGO_TARGET_DIR=os.environ.get("CARGO_TARGET_DIR", str(ROOT / "target")))
        for page, index, example in examples:
            deps = [
                "orust-runtime = { path = " + json.dumps(str(ROOT / "crates/orust-runtime")) + " }"
            ]
            for dependency in example["dependencies"]:
                match = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*)@([0-9][0-9.]*)", dependency)
                if not match:
                    raise SystemExit(f"Invalid example dependency {dependency!r} in {page}")
                deps.append(f"{match[1]} = {json.dumps(match[2])}")
            (project / "Cargo.toml").write_text(
                '[package]\nname = "orust-doc-example"\nversion = "0.1.0"\nedition = "2021"\n'
                + "[dependencies]\n" + "\n".join(deps) + "\n",
                encoding="utf-8",
            )
            source = project / "src/main.or"
            source.write_text(example["source"], encoding="utf-8")
            result = subprocess.run(
                [str(cli), "test" if example["run_tests"] else "check", str(source), "--offline"],
                cwd=project, env=env, text=True, capture_output=True,
            )
            if result.returncode:
                failures.append(f"{page.relative_to(ROOT)} example {index}\n{result.stderr}")
                # Cargo's output includes the underlying Rust diagnostics.
                if (generated / "Cargo.toml").exists():
                    cargo = subprocess.run(
                        ["cargo", "check", "--manifest-path", str(generated / "Cargo.toml"), "--offline"],
                        cwd=project, env=env, text=True, capture_output=True,
                    )
                    failures.append(cargo.stderr)
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Checked {len(examples)} ORust documentation examples")


if __name__ == "__main__":
    main()
