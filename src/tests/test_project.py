# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Check the snapshot workflow and the agreement between cell, core overlay and soft SIM."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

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

    def test_check_mode_verifies_without_copying(self):
        prepare.assemble("oai", self.entry)
        self.assertFalse((self.root / "stage").exists())

    def test_patches_apply_to_stage_without_touching_snapshot(self):
        patch_dir = self.root / "src/patch/oai"
        patch_dir.mkdir(parents=True)
        (patch_dir / "0001-update.patch").write_text(
            "--- a/original\n+++ b/original\n@@ -1 +1 @@\n-one\n+two\n"
        )
        # Dry-run in check mode succeeds and does not touch the snapshot.
        prepare.assemble("oai", self.entry)
        self.assertEqual((self.upstream / "original").read_text(), "one\n")
        # Full staging applies the patch to the disposable copy only.
        prepare.assemble("oai", self.entry, self.root / "stage")
        self.assertEqual((self.root / "stage/original").read_text(), "two\n")
        self.assertEqual((self.upstream / "original").read_text(), "one\n")
        self.assertEqual(prepare.digest(self.upstream), self.entry["sha256"])

    def test_broken_patch_is_rejected(self):
        patch_dir = self.root / "src/patch/oai"
        patch_dir.mkdir(parents=True)
        (patch_dir / "0001-bad.patch").write_text(
            "--- a/original\n+++ b/original\n@@ -1 +1 @@\n-nonexistent\n+two\n"
        )
        with self.assertRaisesRegex(ValueError, "failed to apply patch"):
            prepare.assemble("oai", self.entry)

    def test_install_preserves_timestamps_for_unchanged_files(self):
        target = self.root / "build/oai-src"
        prepare.assemble("oai", self.entry, self.root / "stage1")
        prepare.install(self.root / "stage1", target)
        orig_mtime = (target / "original").stat().st_mtime_ns
        prepare.assemble("oai", self.entry, self.root / "stage2")
        prepare.install(self.root / "stage2", target)
        self.assertEqual((target / "original").stat().st_mtime_ns, orig_mtime)

    def test_missing_snapshot_rejected(self):
        self.upstream.rename(self.upstream.with_name("moved"))
        with self.assertRaisesRegex(ValueError, "missing or invalid snapshot"):
            prepare.assemble("oai", self.entry, self.root / "copy")


class CoreProfileTests(unittest.TestCase):
    """The 5GC overlay, the gNB cell and the soft SIM must describe one network."""

    root = Path(__file__).resolve().parents[1]
    base = yaml.safe_load((root / "configs/gnb_zmq_n78_20mhz.yml").read_text())
    core = yaml.safe_load((root / "configs/gnb_zmq_with_core.yml").read_text())
    ue = (root / "configs/ue_zmq.conf").read_text()
    subscriber = root.parent / "repo_ocudu/ocudu-main/docker/open5gs/open5gs.env"

    def uicc(self, field):
        return re.search(rf'{field}\s*=\s*"([^"]+)"', self.ue).group(1)

    def test_base_profile_stays_core_free(self):
        # The PHY sweeps rely on the fast no-core timers, so the base config
        # must keep running without an AMF. Only the overlay enables the core.
        self.assertTrue(self.base["cu_cp"]["amf"]["no_core"])
        self.assertFalse(self.core["cu_cp"]["amf"]["no_core"])

    def test_overlay_gives_the_core_time_to_answer(self):
        self.assertGreater(self.core["cu_cp"]["request_pdu_session_timeout"],
                           self.base["cu_cp"]["request_pdu_session_timeout"])
        self.assertGreater(self.core["cu_cp"]["inactivity_timer"],
                           self.base["cu_cp"]["inactivity_timer"])

    def test_tracking_area_matches_the_cell(self):
        area = self.core["cu_cp"]["amf"]["supported_tracking_areas"][0]
        self.assertEqual(area["tac"], self.base["cell_cfg"]["tac"])
        self.assertEqual(area["plmn_list"][0]["plmn"], self.base["cell_cfg"]["plmn"])

    def test_ngu_binds_to_the_signalling_address(self):
        # A 127.0.0.1 NG-U address is unreachable for a containerised UPF.
        self.assertEqual(self.core["cu_up"]["ngu"]["socket"][0]["bind_addr"],
                         self.core["cu_cp"]["amf"]["bind_addrs"])
        self.assertNotEqual(self.core["cu_cp"]["amf"]["bind_addrs"], "127.0.0.1")

    def test_soft_sim_matches_the_plmn_and_slice(self):
        area = self.core["cu_cp"]["amf"]["supported_tracking_areas"][0]
        plmn = area["plmn_list"][0]["plmn"]
        sst = area["plmn_list"][0]["tai_slice_support_list"][0]["sst"]
        imsi = self.uicc("imsi")
        self.assertTrue(imsi.startswith(plmn), f"IMSI {imsi} is outside PLMN {plmn}")
        self.assertIn(f"nssai_sst = {sst}", self.ue)
        self.assertIn('dnn = "internet"', self.ue)

    @unittest.skipUnless((root.parent / "repo_ocudu/ocudu-main/docker/open5gs/open5gs.env").exists(),
                         "OCUDU source snapshot not unpacked")
    def test_subscriber_matches_the_soft_sim(self):
        imsi, key, _op_type, opc, amf, _qci, _ip = \
            re.search(r"^SUBSCRIBER_DB=(\S+)$", self.subscriber.read_text(), re.MULTILINE).group(1).split(",")
        self.assertEqual(self.uicc("imsi"), imsi)
        self.assertEqual(self.uicc("key").lower(), key.lower())
        self.assertEqual(self.uicc("opc").lower(), opc.lower())
        self.assertEqual(self.uicc("amf").lower(), amf.lower())


class PatchListTests(unittest.TestCase):
    """Every patch under src/patch/ must be accounted for in src/patch/README.md."""

    patch_root = Path(__file__).resolve().parents[1] / "patch"

    def test_patch_list_matches_files_on_disk(self):
        readme = (self.patch_root / "README.md").read_text()
        on_disk = {
            path.relative_to(self.patch_root).as_posix()
            for path in self.patch_root.rglob("*.patch")
        }
        listed = set(re.findall(r"\(((?:oai|ocudu)/[^)\s]+\.patch)\)", readme))
        self.assertEqual(listed, on_disk)


if __name__ == "__main__":
    unittest.main()
