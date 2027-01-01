import importlib.util
from pathlib import Path
import os
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SPEC = importlib.util.spec_from_file_location(
    "build_release", Path(__file__).resolve().parents[1] / "build-release.py"
)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.stage = self.root / "stage"
        (self.stage / "runtime").mkdir(parents=True)
        (self.stage / "runtime/Cargo.toml").write_text("[package]\n")
        for tool in release.TOOLS:
            (self.stage / tool).write_text("new " + tool)

    def test_runtime_is_standalone(self):
        runtime = self.root / "runtime"
        release.stage_runtime(runtime, "0.1.13")
        manifest = (runtime / "Cargo.toml").read_text()
        self.assertNotIn(".workspace", manifest)
        self.assertIn('version = "0.1.13"', manifest)
        self.assertTrue((runtime / "src/lib.rs").is_file())

    def test_archives_contain_tools_and_runtime(self):
        tar = self.root / "release.tar.gz"
        release.make_archive(self.stage, tar, False)
        with tarfile.open(tar) as bundle:
            self.assertIn("runtime/Cargo.toml", bundle.getnames())
            self.assertIn("orust", bundle.getnames())
        archive = self.root / "release.zip"
        release.make_archive(self.stage, archive, True)
        with zipfile.ZipFile(archive) as bundle:
            self.assertIn("runtime/Cargo.toml", bundle.namelist())
            self.assertIn("orust", bundle.namelist())

    def test_install_restores_previous_tools_on_failure(self):
        home = self.root / "home"
        bin_dir = home / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "runtime").mkdir()
        (bin_dir / "runtime/Cargo.toml").write_text("old runtime")
        for tool in release.TOOLS:
            (bin_dir / tool).write_text("old " + tool)
        replace = os.replace

        def fail_once(source, destination):
            source = Path(source)
            if source.name == "orust-lsp" and source.parent.name.startswith(".orust-install-"):
                raise OSError("simulated install failure")
            return replace(source, destination)

        with patch.object(release.os, "replace", side_effect=fail_once):
            with self.assertRaises(OSError):
                release.install_tools(self.stage, home, False)
        self.assertEqual((bin_dir / "runtime/Cargo.toml").read_text(), "old runtime")
        for tool in release.TOOLS:
            self.assertEqual((bin_dir / tool).read_text(), "old " + tool)

    def test_install_replaces_tools(self):
        home = self.root / "home"
        release.install_tools(self.stage, home, False)
        release.install_tools(self.stage, home, False)
        for tool in release.TOOLS:
            self.assertEqual((home / "bin" / tool).read_text(), "new " + tool)


if __name__ == "__main__":
    unittest.main()
