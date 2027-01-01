#!/usr/bin/env python3
"""Build a native ORust release, package it, and install its tools by default."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
TARGETS = {
    "aarch64-apple-darwin": "macos-aarch64",
    "x86_64-apple-darwin": "macos-x86_64",
    "x86_64-unknown-linux-gnu": "linux-x86_64",
    "aarch64-unknown-linux-gnu": "linux-aarch64",
    "x86_64-pc-windows-msvc": "windows-x86_64",
    "aarch64-pc-windows-msvc": "windows-aarch64",
}
TOOLS = ("orust", "orust-lsp", "rustplain", "cargo-plain")


def output(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True)


def host_target():
    return next(line.split(": ", 1)[1] for line in output("rustc", "-vV").splitlines()
                if line.startswith("host: "))


def stage_runtime(destination, version):
    source = ROOT / "crates/orust-runtime"
    shutil.copytree(source / "src", destination / "src")
    shutil.copy2(source / "README.md", destination / "README.md")
    shutil.copy2(ROOT / "LICENSE", destination / "LICENSE")
    manifest = (source / "Cargo.toml").read_text()
    values = {
        "version": version,
        "edition": "2021",
        "license": "MIT",
        "repository": "https://github.com/Whales-Group/Orust",
        "homepage": "https://github.com/Whales-Group/Orust",
    }
    for key, value in values.items():
        manifest = manifest.replace(f"{key}.workspace = true", f"{key} = {json.dumps(value)}")
    if ".workspace" in manifest:
        raise ValueError("Runtime manifest still contains workspace references")
    (destination / "Cargo.toml").write_text(manifest)


def make_archive(stage, archive, windows):
    if windows:
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(stage.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(stage))
    else:
        with tarfile.open(archive, "w:gz") as bundle:
            for path in sorted(stage.iterdir()):
                bundle.add(path, arcname=path.name)


def install_tools(stage, home, windows):
    bin_dir = home / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".orust-install-", dir=bin_dir) as temporary:
        temporary = Path(temporary)
        backup = temporary / "backup"
        backup.mkdir()
        shutil.copytree(stage / "runtime", temporary / "runtime")
        names = ["runtime"] + [tool + (".exe" if windows else "") for tool in TOOLS]
        for name in names[1:]:
            shutil.copy2(stage / name, temporary / name)
        saved = []
        installed = []
        try:
            for name in names:
                destination = bin_dir / name
                if destination.exists() or destination.is_symlink():
                    os.replace(destination, backup / name)
                    saved.append(name)
                os.replace(temporary / name, destination)
                installed.append(name)
        except OSError:
            for name in reversed(installed):
                destination = bin_dir / name
                if destination.is_dir() and not destination.is_symlink():
                    shutil.rmtree(destination)
                else:
                    destination.unlink()
            for name in reversed(saved):
                os.replace(backup / name, bin_dir / name)
            raise
    print(f"Installed ORust tools in {bin_dir}")
    if windows:
        quoted = str(bin_dir).replace("'", "''")
        print("For this PowerShell session")
        print(f"  $env:Path = '{quoted};' + $env:Path")
        print("To add it to your user PATH permanently")
        print(f"  $p = [Environment]::GetEnvironmentVariable('Path','User'); "
              f"[Environment]::SetEnvironmentVariable('Path', "
              f"('{quoted};' + (($p -split ';' | Where-Object {{ $_ -ne '{quoted}' }}) -join ';')), 'User')")
    else:
        print("For this shell session")
        print(f"  export PATH={shlex.quote(str(bin_dir))}:\"$PATH\"")
        print("Add that export line to your shell profile to make it permanent.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", help="Rust target triple (defaults to the host)")
    parser.add_argument("--no-install", action="store_true", help="Only build and package")
    parser.add_argument("--with-vscode", action="store_true",
                        help="Also package and install the VS Code extension using npx and code")
    parser.add_argument("--output", type=Path, default=ROOT / "dist", help="Archive output directory")
    args = parser.parse_args()
    host = host_target()
    target = args.target or host
    if target not in TARGETS:
        parser.error(f"unsupported target {target}; supported: {', '.join(TARGETS)}")
    if target != host and not args.no_install:
        parser.error("cross-target builds cannot be installed locally; use --no-install")
    if args.with_vscode and args.no_install:
        parser.error("--with-vscode requires a local installation")
    if args.with_vscode:
        for command in ("npx", "code"):
            if not shutil.which(command):
                parser.error(f"--with-vscode requires {command} on PATH")
    metadata = json.loads(output("cargo", "metadata", "--locked", "--no-deps", "--format-version", "1"))
    version = next(p["version"] for p in metadata["packages"] if p["name"] == "orust-cli")
    subprocess.run(["cargo", "build", "--release", "--locked", "--target", target,
                    "-p", "orust-cli", "-p", "orust-lsp", "-p", "rustplain-cli",
                    "-p", "rustplain-cargo"], cwd=ROOT, check=True)
    binaries = Path(metadata["target_directory"]) / target / "release"
    windows = "windows" in target
    output_dir = args.output.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"orust-{version}-{TARGETS[target]}.{'zip' if windows else 'tar.gz'}"
    with tempfile.TemporaryDirectory(prefix="orust-package-") as temp:
        stage = Path(temp) / "package"
        stage.mkdir()
        for tool in TOOLS:
            name = tool + (".exe" if windows else "")
            shutil.copy2(binaries / name, stage / name)
        stage_runtime(stage / "runtime", version)
        shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
        shutil.copy2(ROOT / "README.md", stage / "README.md")
        (stage / "runtime-version.txt").write_text(version + "\n")
        make_archive(stage, archive, windows)
        if not args.no_install:
            home = Path(os.environ.get("ORUST_HOME", str(Path.home() / ".orust"))).expanduser().resolve()
            install_tools(stage, home, windows)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output_dir / (archive.name + ".sha256")).write_text(f"{digest}  {archive.name}\n")
    print(f"Release archive: {archive}")
    if args.with_vscode:
        vsix = output_dir / "orust-vscode.vsix"
        subprocess.run(["npx", "--yes", "@vscode/vsce", "package", "--out", str(vsix)],
                       cwd=ROOT / "vscode-extension", check=True)
        subprocess.run(["code", "--install-extension", str(vsix), "--force"], check=True)
        print(f"Installed VS Code extension from {vsix}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"error: {error}")
