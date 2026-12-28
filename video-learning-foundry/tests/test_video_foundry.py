#!/usr/bin/env python3
"""Comprehensive regression & anti-overfitting unit tests for Teleion Video Learning Foundry v2.0."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import acquire_media
import video_dataset_pipeline as vdp

try:
    import numpy as np
    import cv2
    import video_processor as vp
    import iterative_learning_harness as ilh
    HAS_CV_NP = True
except ImportError:
    HAS_CV_NP = False


class TestVideoLearningFoundryCore(unittest.TestCase):
    def test_source_disjoint_split_zero_leakage(self):
        records = []
        for prov in ("yt_cc", "nasa", "internet_archive", "wikimedia_commons"):
            for i in range(5):
                for frame in range(4):
                    records.append({"source_id": f"{prov}:clip_{i}", "provider": prov, "frame": frame})
        res = vdp.source_disjoint_split(records, train_ratio=0.65, val_ratio=0.15, seed=42)
        self.assertTrue(res["leakage_checks_passed"])
        self.assertEqual(sum(res["counts"].values()), len(records))
        self.assertGreater(res["diversity_entropy_bits"], 1.9)

    def test_causal_temporal_split_gap_enforced(self):
        res = vdp.causal_temporal_split(list(range(120)), gap_frames=12)
        self.assertTrue(res["causality_verified"])
        self.assertGreaterEqual(min(res["val_frames"]) - max(res["train_frames"]), 12)
        self.assertGreaterEqual(min(res["test_frames"]) - max(res["val_frames"]), 12)

    def test_yt_dlp_cc_command_enforces_creative_commons_double_filter(self):
        cmd = acquire_media.build_yt_dlp_cc_command("red fox running", Path("datasets/yt_cc"), max_downloads=3)
        joined = " ".join(cmd)
        self.assertIn("sp=EgIwAQ%253D%253D", joined)
        self.assertIn("creative commons", joined.lower())
        self.assertIn("--match-filter", cmd)
        self.assertIn("--write-info-json", cmd)
        self.assertNotIn("/Users/", joined)

    def test_manifest_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            manifest = {
                "items": [{"source_id": f"yt_cc:v{i}", "provider": "yt_cc"} for i in range(5)]
                + [{"source_id": f"nasa:v{i}", "provider": "nasa"} for i in range(5)]
            }
            mp = td / "PROVENANCE_MANIFEST.json"
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            rc = vdp.main(["--manifest", str(mp), "--out", str(td / "splits")])
            self.assertEqual(rc, 0)
            out = json.loads((td / "splits/source_disjoint_splits.json").read_text(encoding="utf-8"))
            self.assertTrue(out["leakage_checks_passed"])
            self.assertEqual(sum(out["counts"].values()), 10)


@unittest.skipUnless(HAS_CV_NP, "Run with `uv run --with opencv-python-headless --with numpy python3 -m unittest`")
class TestOpenCVProcessingAndLOVO(unittest.TestCase):
    def test_dhash_deduplication_catches_near_identical_frames(self):
        rng = np.random.default_rng(7)
        img = rng.integers(0, 255, size=(120, 160), dtype=np.uint8)
        img_blur = cv2.GaussianBlur(img, (3, 3), 0.5)
        h1 = vp.compute_dhash64(img)
        h2 = vp.compute_dhash64(img_blur)
        self.assertLessEqual(vp.hamming_hex64(h1, h2), 8)
        analyses = [
            {"file": "a.mp4", "ok": True, "primary_dhash64": h1, "reject_reasons": []},
            {"file": "b.mp4", "ok": True, "primary_dhash64": h1, "reject_reasons": []},
        ]
        vp.deduplicate_by_phash(analyses, max_hamming=6)
        self.assertTrue(analyses[0]["ok"])
        self.assertFalse(analyses[1]["ok"])
        self.assertEqual(analyses[1]["near_duplicate_of"], "a.mp4")

    def test_spectral_beta_and_blockiness_sane(self):
        yy, xx = np.indices((256, 256))
        # Natural smooth gradient + multi-scale noise
        rng = np.random.default_rng(11)
        base = (np.sin(xx * 0.04) * 60 + np.cos(yy * 0.05) * 60 + 128).astype(np.float32)
        noisy = np.clip(base + cv2.GaussianBlur(rng.normal(0, 25, (256, 256)).astype(np.float32), (5, 5), 1.5), 0, 255).astype(np.uint8)
        beta, r2 = vp.estimate_spectral_beta(noisy)
        blk = vp.compute_blockiness_ratio(noisy)
        self.assertGreater(beta, 0.5)
        self.assertGreater(r2, 0.5)
        self.assertLess(blk, 1.35)

    def test_physics_augmentation_preserves_window_shapes_and_flips_pan(self):
        rng = np.random.default_rng(99)
        seq = [[i * 0.16, 1.5, -0.2, 0.8 + 0.1 * math.sin(i), 2.1, 0.4, 0.3, 2.5, 120.0] for i in range(25)]
        augs = ilh.augment_sequence(seq, rng)
        self.assertEqual(len(augs), 5)
        self.assertAlmostEqual(augs[1][0][1], -seq[0][1], places=5)
        self.assertAlmostEqual(augs[2][0][3], seq[0][3] * 0.85, places=5)

    def test_lovo_benchmark_zero_leakage_and_active_recommendations(self):
        rng = np.random.default_rng(123)
        clips = []
        for idx in range(5):
            phase = idx * 0.8
            seq = []
            for t in range(30):
                u_pan = 0.6 * math.sin(0.2 * t + phase)
                fg = 0.9 + 0.35 * math.sin(0.55 * t + phase) + float(rng.normal(0, 0.03))
                seq.append([t * 0.16, u_pan, 0.1, fg, fg * 2.4, fg * 0.5, fg * 0.4, 2.6 + 0.2 * math.cos(0.55 * t), 95.0])
            clips.append({
                "ok": True,
                "file": f"synthetic_{idx}.mp4",
                "domain": "quadruped" if idx < 3 else "rain_water",
                "lighting_bucket": "balanced_overcast" if idx % 2 == 0 else "twilight_dark",
                "fg_motion_mean_px": 0.9,
                "motion_sequence": seq,
            })
        rep = ilh.run_lovo_benchmark(clips, seed=42)
        self.assertEqual(rep["total_real_videos_evaluated"], 5)
        self.assertEqual(len(rep["stages"]), 5)
        self.assertGreater(len(rep["active_acquisition_recommendations"]), 0)
        # Augmented full pool must beat single-video unregularized overfit baseline
        self.assertLess(rep["stages"][-1]["unseen_video_test_mae"], rep["stages"][0]["unseen_video_test_mae"])


if __name__ == "__main__":
    unittest.main()
