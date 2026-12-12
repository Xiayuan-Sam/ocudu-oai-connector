# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Check the snapshot verification and staging workflow with a minimal local repository."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare


class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name)
        subprocess.run(["git", "init", "-q", root], check=True)
        mock = patch.object(prepare, "ROOT", root)
        mock.start()
        self.addCleanup(mock.stop)
        self.upstream = root / "repo_oai/example"
        self.upstream.mkdir(parents=True)
        (self.upstream / "original").write_text("one\n")
        self.entry = dict(path="repo_oai/example", sha256=prepare.digest(self.upstream))

    def test_staging_and_install(self):
        prepare.assemble("oai", self.entry, self.root / "stage")
        prepare.install(self.root / "stage", self.root / "build/oai-src")
        self.assertEqual((self.root / "build/oai-src/original").read_text(), "one\n")
        self.assertEqual(prepare.digest(self.upstream), self.entry["sha256"])

    def test_modified_source_rejected(self):
        (self.upstream / "original").write_text("different\n")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            prepare.assemble("oai", self.entry, self.root / "copy")

    def test_unexpected_link_rejected(self):
        (self.upstream / "link").symlink_to(self.root / "outside")
        with self.assertRaisesRegex(ValueError, "outside snapshot"):
            prepare.digest(self.upstream)

    def test_missing_snapshot_rejected(self):
        self.upstream.rename(self.upstream.with_name("moved"))
        with self.assertRaisesRegex(ValueError, "missing or invalid snapshot"):
            prepare.assemble("oai", self.entry, self.root / "copy")


if __name__ == "__main__":
    unittest.main()
