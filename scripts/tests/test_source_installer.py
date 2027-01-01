import os
from pathlib import Path
import subprocess
import tempfile
import unittest

INSTALLER = Path(__file__).resolve().parents[1] / "install.sh"


@unittest.skipIf(os.name == "nt", "The source installer requires Bash")
class SourceInstallerTests(unittest.TestCase):
    def test_selected_install_and_uninstall(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            commands = root / "commands"
            commands.mkdir()
            git = commands / "git"
            git.write_text("""#!/usr/bin/env bash
set -eu
for destination in "$@"; do :; done
mkdir -p "$destination"
""")
            cargo = commands / "cargo"
            cargo.write_text("""#!/usr/bin/env bash
set -eu
mkdir -p "$CARGO_TARGET_DIR/release"
for argument in "$@"; do
    case "$argument" in
        orust-cli) tools="orust" ;;
        rustplain-cli) tools="rustplain cargo-plain" ;;
        orust-lsp) tools="orust-lsp" ;;
        *) continue ;;
    esac
    for tool in $tools; do
        printf '#!/usr/bin/env bash\\n' > "$CARGO_TARGET_DIR/release/$tool"
        chmod +x "$CARGO_TARGET_DIR/release/$tool"
    done
done
""")
            git.chmod(0o755)
            cargo.chmod(0o755)
            env = dict(os.environ, PATH=str(commands) + os.pathsep + os.environ["PATH"],
                       CARGO_HOME=str(root / "cargo-home"), CARGO_COMMAND=str(cargo))
            subprocess.run(["bash", str(INSTALLER), "--cli", "--non-interactive"],
                           env=env, check=True, capture_output=True)
            bin_dir = root / "cargo-home/bin"
            self.assertTrue((bin_dir / "orust").is_file())
            self.assertTrue((bin_dir / "rustplain").is_file())
            self.assertFalse((bin_dir / "orust-lsp").exists())
            (bin_dir / "orust-lsp").write_text("keep")
            subprocess.run(["bash", str(INSTALLER), "--uninstall", "--cli", "--non-interactive"],
                           env=env, check=True, capture_output=True)
            self.assertFalse((bin_dir / "orust").exists())
            self.assertEqual((bin_dir / "orust-lsp").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
