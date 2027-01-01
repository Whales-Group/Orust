"""Exercise the Unix binary installer with isolated, offline command stubs."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

INSTALLER = Path(__file__).resolve().parents[1] / "install-binary.sh"


def executable(path, content):
    path.write_text(content)
    path.chmod(0o755)


@unittest.skipIf(os.name == "nt", "The binary installer requires Bash")
class BinaryInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.commands = self.root / "commands"
        self.commands.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.cargo = self.root / "cargo"
        self.fixtures = self.root / "fixtures"
        self.fixtures.mkdir()
        self.log = self.root / "calls"
        for name in ("bash", "sh", "awk", "sed", "head", "mktemp", "rm", "tar",
                     "gzip", "mkdir", "ln", "grep", "touch", "cp", "chmod",
                     "sha256sum", "shasum"):
            command = shutil.which(name)
            if command:
                (self.commands / name).symlink_to(command)
        executable(self.commands / "uname", """#!/bin/sh
case "$1" in
  -s) echo Darwin ;;
  -m) echo arm64 ;;
esac
""")
        executable(self.commands / "curl", """#!/bin/sh
set -eu
url=
output=
while [ "$#" -gt 0 ]; do
  case "$1" in
    https://*) url=$1 ;;
    -o) shift; output=$1 ;;
  esac
  shift
done
echo "curl $url" >> "$CALL_LOG"
case "$url" in
  https://sh.rustup.rs)
    [ "${FAIL_RUST_DOWNLOAD:-0}" != 1 ] || exit 1
    cp "$FIXTURES/rustup-init.sh" "$output" ;;
  */SHA256SUMS) cp "$FIXTURES/SHA256SUMS" "$output" ;;
  */orust-*.tar.gz) cp "$FIXTURES/release.tar.gz" "$output" ;;
  *) exit 1 ;;
esac
""")
        (self.fixtures / "rustup-init.sh").write_text("""#!/bin/sh
set -eu
echo "rustup-init $*" >> "$CALL_LOG"
mkdir -p "$CARGO_HOME/bin"
for tool in rustc cargo; do
  printf '#!/bin/sh\\necho working\\n' > "$CARGO_HOME/bin/$tool"
  chmod +x "$CARGO_HOME/bin/$tool"
done
""")
        stage = self.root / "stage"
        (stage / "runtime").mkdir(parents=True)
        (stage / "runtime/Cargo.toml").write_text("[package]\n")
        for tool in ("orust", "orust-lsp", "rustplain", "cargo-plain"):
            executable(stage / tool, "#!/bin/sh\necho orust\n")
        archive = self.fixtures / "release.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            for item in stage.iterdir():
                bundle.add(item, arcname=item.name)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        (self.fixtures / "SHA256SUMS").write_text(
            digest + "  orust-1.2.3-macos-aarch64.tar.gz\n"
        )
        self.env = dict(os.environ, HOME=str(self.home), PATH=str(self.commands),
                        SHELL="/bin/bash", CARGO_HOME=str(self.cargo),
                        ORUST_HOME=str(self.root / "orust"), ORUST_VERSION="1.2.3",
                        CALL_LOG=str(self.log), FIXTURES=str(self.fixtures))
        for key in ("ORUST_INSTALL_RUST", "ZDOTDIR", "TMPDIR"):
            self.env.pop(key, None)

    def run_installer(self, **overrides):
        return subprocess.run([str(self.commands / "bash"), str(INSTALLER)],
                              env=dict(self.env, **overrides), text=True,
                              capture_output=True, timeout=30)

    def calls(self):
        return self.log.read_text() if self.log.exists() else ""

    def test_fresh_install_bootstraps_rust(self):
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("rustup-init -y --profile minimal --default-toolchain stable", self.calls())
        self.assertTrue((self.cargo / "bin/rustc").is_file())
        self.assertTrue((self.root / "orust/bin/orust").is_file())
        self.assertIn(str(self.cargo / "bin"), (self.home / ".bashrc").read_text())
        self.assertEqual(self.run_installer().returncode, 0)
        self.assertEqual(self.calls().count("rustup-init -y"), 1)

    def test_existing_toolchain_is_preserved(self):
        for tool in ("rustc", "cargo"):
            executable(self.commands / tool, "#!/bin/sh\necho existing\n")
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("rustup", self.calls())
        self.assertFalse(self.cargo.exists())

    def test_existing_cargo_home_is_discovered(self):
        (self.cargo / "bin").mkdir(parents=True)
        for tool in ("rustc", "cargo"):
            executable(self.cargo / "bin" / tool, "#!/bin/sh\necho existing\n")
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("rustup", self.calls())
        self.assertIn(str(self.cargo / "bin"), (self.home / ".bashrc").read_text())

    def test_opt_out_still_installs_orust(self):
        result = self.run_installer(ORUST_INSTALL_RUST="0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("rustup", self.calls())
        self.assertTrue((self.root / "orust/bin/orust").is_file())
        self.assertIn("Skipping Rust setup", result.stdout)

    def test_bootstrap_failure_leaves_orust_uninstalled(self):
        result = self.run_installer(FAIL_RUST_DOWNLOAD="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("could not download rustup", result.stderr)
        self.assertFalse((self.root / "orust/bin/orust").exists())

    def test_bad_release_checksum_does_not_bootstrap(self):
        (self.fixtures / "SHA256SUMS").write_text(
            "0" * 64 + "  orust-1.2.3-macos-aarch64.tar.gz\n"
        )
        result = self.run_installer()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("checksum verification failed", result.stderr)
        self.assertNotIn("rustup", self.calls())

    def test_existing_rustup_without_toolchain_is_reused(self):
        executable(self.commands / "rustup", """#!/bin/sh
set -eu
echo "rustup $*" >> "$CALL_LOG"
if [ "$1" = default ]; then
  for tool in rustc cargo; do
    printf '#!/bin/sh\\necho working\\n' > "$COMMANDS/$tool"
    chmod +x "$COMMANDS/$tool"
  done
fi
""")
        result = self.run_installer(COMMANDS=str(self.commands))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("rustup toolchain install stable --profile minimal", self.calls())
        self.assertIn("rustup default stable", self.calls())
        self.assertNotIn("https://sh.rustup.rs", self.calls())


if __name__ == "__main__":
    unittest.main()
