import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "bump_version", Path(__file__).resolve().parents[1] / "bump-version.py"
)
bump = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bump)


class VersionBumpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "Cargo.toml"
        self.manifest.write_text('[workspace.package]\nversion = "1.2.3"\n')
        self.crate = self.root / "crates/one/Cargo.toml"
        self.crate.parent.mkdir(parents=True)
        self.crate.write_text(
            '[dependencies]\norust-two = { version = "1.2.3", path = "../two" }\n'
            'serde = { version = "1.2.3" }\n'
        )

    def test_updates_only_workspace_and_local_dependencies(self):
        bump.bump_version(self.root, "1.2.3", "1.2.4")
        self.assertIn('version = "1.2.4"', self.manifest.read_text())
        self.assertIn('orust-two = { version = "1.2.4"', self.crate.read_text())
        self.assertIn('serde = { version = "1.2.3"', self.crate.read_text())

    def test_mismatch_does_not_partially_update(self):
        self.crate.write_text('orust-two = { version = "1.0.0", path = "../two" }\n')
        with self.assertRaises(ValueError):
            bump.bump_version(self.root, "1.2.3", "1.2.4")
        self.assertIn('version = "1.2.3"', self.manifest.read_text())

    def test_updates_local_runtime_fixture_lock(self):
        lock = self.root / "tests/projects/rust-consumer/Cargo.lock"
        lock.parent.mkdir(parents=True)
        lock.write_text('[[package]]\nname = "orust-runtime"\nversion = "1.2.3"\n')
        bump.bump_version(self.root, "1.2.3", "1.2.4")
        self.assertIn('version = "1.2.4"', lock.read_text())


if __name__ == "__main__":
    unittest.main()
