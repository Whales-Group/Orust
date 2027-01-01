import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/prepare-zed-extension.py"


class ZedPublishTests(unittest.TestCase):
    def stage(self, output, *args):
        return subprocess.run(
            ["python3", str(SCRIPT), "--publish", "--output", str(output), *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_publish_stage_contains_only_language_extension(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "extension"
            result = self.stage(output)
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = (output / "extension.toml").read_text()
            self.assertIn('[grammars.orust]', manifest)
            self.assertIn('path = "tree-sitter-orust"', manifest)
            self.assertNotIn('file://', manifest)
            self.assertEqual((output / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
            self.assertTrue((output / "src/lib.rs").is_file())
            self.assertTrue((output / "languages/orust/config.toml").is_file())
            self.assertTrue((output / "debug_adapter_schemas/orust-lldb.json").is_file())
            self.assertFalse((output / "icon_themes").exists())
            self.assertFalse((output / "grammars").exists())
            self.assertFalse((output / "target").exists())

    def test_rejects_invalid_public_grammar(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "extension"
            for url, rev in (("file:///tmp/grammar", "a" * 40),
                             ("https://github.com/example/grammar", "main")):
                result = self.stage(output, "--grammar-repository", url, "--grammar-rev", rev)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())

    def test_does_not_overwrite_existing_publish_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "extension"
            output.mkdir()
            sentinel = output / "keep"
            sentinel.write_text("preserve")
            result = self.stage(output)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(sentinel.read_text(), "preserve")

    def test_icon_theme_is_separate_and_assets_exist(self):
        extension = ROOT / "zed-icon-theme"
        theme = json.loads((extension / "icon_themes/orust.json").read_text())
        for appearance in theme["themes"]:
            self.assertIn("or", appearance["file_suffixes"])
            for icon in appearance["file_icons"].values():
                self.assertTrue((extension / icon["path"]).is_file())
        self.assertTrue((extension / "LICENSE").is_file())
        self.assertFalse((ROOT / "zed-extension/icon_themes").exists())


if __name__ == "__main__":
    unittest.main()
