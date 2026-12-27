#!/usr/bin/env python3
"""Regression & anti-overfitting unit tests for Teleion Video Learning Foundry."""

import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import acquire_media
import video_dataset_pipeline as vdp


class TestVideoLearningFoundry(unittest.TestCase):
    def test_source_disjoint_split_zero_leakage(self):
        records = []
        for prov in ("nasa", "internet_archive", "wikimedia_commons"):
            for i in range(6):
                for frame in range(5):
                    records.append(
                        {
                            "source_id": f"{prov}:clip_{i}",
                            "provider": prov,
                            "frame": frame,
                        }
                    )
        res = vdp.source_disjoint_split(records, train_ratio=0.67, val_ratio=0.17, seed=42)
        self.assertTrue(res["leakage_checks_passed"])
        self.assertEqual(sum(res["counts"].values()), len(records))
        self.assertGreater(res["diversity_entropy_bits"], 1.4)
        self.assertGreater(res["unique_sources"]["train"], 0)
        self.assertGreater(res["unique_sources"]["val"], 0)
        self.assertGreater(res["unique_sources"]["test"], 0)

    def test_causal_temporal_split_gap_enforced(self):
        frames = list(range(100))
        res = vdp.causal_temporal_split(frames, gap_frames=10)
        self.assertTrue(res["causality_verified"])
        self.assertGreaterEqual(min(res["val_frames"]) - max(res["train_frames"]), 10)
        self.assertGreaterEqual(min(res["test_frames"]) - max(res["val_frames"]), 10)

    def test_yt_dlp_cc_command_enforces_creative_commons_filter(self):
        cmd = acquire_media.build_yt_dlp_cc_command("red fox running", Path("out_cc"), max_downloads=3)
        joined = " ".join(cmd)
        self.assertIn("creative commons", joined.lower())
        self.assertIn("--match-filter", cmd)
        self.assertIn("--write-info-json", cmd)

    def test_manifest_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            manifest = {
                "items": [
                    {"source_id": f"nasa:vid_{i}", "provider": "nasa"} for i in range(5)
                ] + [
                    {"source_id": f"archive:vid_{i}", "provider": "internet_archive"} for i in range(5)
                ]
            }
            mp = td / "PROVENANCE_MANIFEST.json"
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            rc = vdp.main(["--manifest", str(mp), "--out", str(td / "splits")])
            self.assertEqual(rc, 0)
            out = json.loads((td / "splits/source_disjoint_splits.json").read_text(encoding="utf-8"))
            self.assertTrue(out["leakage_checks_passed"])
            self.assertEqual(sum(out["counts"].values()), 10)


if __name__ == "__main__":
    unittest.main()
