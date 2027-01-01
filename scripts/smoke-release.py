#!/usr/bin/env python3
"""Exercise an ORust release archive on its target platform."""
import argparse
from pathlib import Path
import subprocess
import tarfile
import tempfile
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    archive = parser.parse_args().archive.resolve()
    if archive.is_dir():
        archives = list(archive.glob("*.tar.gz")) + list(archive.glob("*.zip"))
        if len(archives) != 1:
            raise SystemExit("Expected exactly one release archive")
        archive = archives[0]
    with tempfile.TemporaryDirectory(prefix="orust-smoke-") as temp:
        root = Path(temp)
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(root)
        else:
            with tarfile.open(archive) as bundle:
                bundle.extractall(root)
        suffix = ".exe" if archive.suffix == ".zip" else ""
        for name in ("orust", "orust-lsp", "rustplain", "cargo-plain"):
            if not (root / (name + suffix)).is_file():
                raise SystemExit(f"Missing {name}")
        cli = root / ("orust" + suffix)
        version = (root / "runtime-version.txt").read_text().strip()
        actual = subprocess.check_output([str(cli), "--version"], cwd=root, text=True).strip()
        if actual.lower() != f"orust {version}":
            raise SystemExit(f"Unexpected version: {actual}")
        project = root / "smoke"
        subprocess.run([str(cli), "new", str(project)], cwd=root, check=True)
        subprocess.run([str(cli), "run"], cwd=project, check=True)


if __name__ == "__main__":
    main()
