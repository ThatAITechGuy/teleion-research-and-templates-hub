#!/usr/bin/env python3
"""
OmniLayer Studio v2.0 — Standardized, Parameterized Multi-Layer Video, FX,
OpenPose & Style Mutation Engine.

Backends:
  1. `human_pro`: MediaPipe 6-class segmentation (parts.tflite) + 478pt FaceMesh V2
     + 10 Iris landmarks (face.task) + temporal EMA smoothing + mask-stride speedup.
  2. `universal_depth`: Depth Anything V2 (depth.onnx) + foreground/armor/fur/accent
     decomposition — works on ANY subject (Spartans, dogs, 3D animations, TikTok 3D shows).

v2.0 Creative Mutation Layers (JSON-driven):
  - Independent clothes & hair recolor with luminance-adaptive silk curve
  - Wet hair look (darkened moisture absorption + crisp anisotropic wet-strand speculars)
  - Fantasy / exotic skin colors & metallic/iridescent textures (Gold, Chrome, Avatar Blue, Emerald)
  - 478pt surgical Eye/Iris recolor + catchlight glint + Brow contrast
  - 478pt surgical Lip color swap (zero cheek bleed) + specular gloss
  - Realistic Water Dripping off body (animated specular droplets + downward gravity streaks)
  - Glowing Bioluminescent Liquid Gel dripping off body (glossy neon rivulets + emissive bloom)
  - Full Background Replacement (cyber_tokyo, synth_grid, ember_forge, starfield_nebula, custom_image)
  - Custom Animated Borders (cyber_hud, gold_cinema, neon_pulse, vtuber_live)
  - OpenPose-style 33-joint Body + 42-joint Hands + 478pt Face skeleton extractor & JSON motion exporter
"""
import os
import sys
import json
import math
import time
import argparse
import subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

STUDIO_ROOT = Path(os.environ.get("OMNILAYER_STUDIO_ROOT", str(Path(__file__).resolve().parent.parent)))
_NSL_ROOT = Path(os.environ.get("NEURAL_SCENE_LAB_DIR", str(Path.home() / "Neural-Scene-Lab")))
MODEL_PARTS = _NSL_ROOT / "observatory/human/model/parts.tflite"
MODEL_FACE = _NSL_ROOT / "observatory/human/model/face.task"
MODEL_DEPTH = _NSL_ROOT / "observatory/human/model/depth.onnx"
MODEL_POSE = _NSL_ROOT / "observatory/dance/models/pose_landmarker_full.task"
MODEL_HAND = _NSL_ROOT / "observatory/dance/models/hand_landmarker.task"

# Exact MediaPipe FaceMesh V2 polygon landmark indices
LIPS_OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
LIPS_INNER = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
LEFT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
RIGHT_EYE = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
LEFT_IRIS = [468, 469, 470, 471, 472]
RIGHT_IRIS = [473, 474, 475, 476, 477]
LEFT_BROW = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
RIGHT_BROW = [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]

# Classic OpenPose-style color-coded limb connections (MediaPipe 33-joint indices)
POSE_BONES = [
    (11, 12, (255, 180, 40)),   # Shoulders
    (11, 23, (60, 240, 200)),   # Left torso
    (12, 24, (60, 240, 200)),   # Right torso
    (23, 24, (140, 255, 90)),   # Hips
    (11, 13, (255, 95, 60)),    # Left upper arm
    (13, 15, (255, 155, 40)),   # Left forearm
    (12, 14, (70, 165, 255)),   # Right upper arm
    (14, 16, (100, 225, 255)),  # Right forearm
    (23, 25, (255, 70, 210)),   # Left thigh
    (25, 27, (255, 120, 240)),  # Left shin
    (24, 26, (165, 90, 255)),   # Right thigh
    (26, 28, (205, 140, 255)),  # Right shin
    (0, 11, (255, 220, 80)),    # Neck L
    (0, 12, (255, 220, 80)),    # Neck R
]
HAND_BONES = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (0,9),(9,10),(10,11),(11,12),
    (0,13),(13,14),(14,15),(15,16),
    (0,17),(17,18),(18,19),(19,20),
]


def get_font(sz, bold=False):
    for p in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def extract_beat_envelope(audio_path: str, fps: float, n_frames: int, audio_start: float = 0.0) -> np.ndarray:
    """Compute smooth normalized per-frame bass/onset energy [0..1] via ffmpeg PCM + FFT."""
    if not audio_path or not os.path.exists(audio_path):
        t = np.arange(n_frames, dtype=np.float32) / max(1.0, fps)
        return 0.5 + 0.5 * np.sin(2.0 * math.pi * 2.2 * t)
    sr = 22050
    dur = n_frames / max(1.0, fps) + 0.5
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{audio_start:.3f}", "-t", f"{dur:.3f}",
        "-i", audio_path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0 or len(proc.stdout) < 4096:
        t = np.arange(n_frames, dtype=np.float32) / max(1.0, fps)
        return 0.5 + 0.5 * np.sin(2.0 * math.pi * 2.2 * t)
    wav = np.frombuffer(proc.stdout, dtype=np.float32)
    hop = max(1, int(sr / fps))
    win = 1024
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    bass_idx = (freqs >= 35) & (freqs <= 170)
    vals = np.zeros(n_frames, dtype=np.float32)
    hann = np.hanning(win).astype(np.float32)
    for i in range(n_frames):
        s = i * hop
        seg = wav[s:s + win]
        if len(seg) < win:
            seg = np.pad(seg, (0, win - len(seg)))
        spec = np.abs(np.fft.rfft(seg * hann))
        vals[i] = float(np.sqrt(np.mean(spec[bass_idx] ** 2)))
    p5, p98 = np.percentile(vals, 5), np.percentile(vals, 98)
    norm = np.clip((vals - p5) / max(1e-6, p98 - p5), 0.0, 1.0)
    env = np.zeros_like(norm)
    cur = 0.0
    for i, v in enumerate(norm):
        cur = max(v, cur * 0.78)
        env[i] = cur
    return env


class DepthEstimator:
    """Lazy ONNX Depth Anything V2 inference (fast 224px short-side dynamic multiple-of-14)."""
    def __init__(self, model_path: Path = MODEL_DEPTH):
        self.sess = None
        self.in_name = None
        self.model_path = model_path

    def _ensure(self):
        if self.sess is not None:
            return
        import onnxruntime as ort
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.sess = ort.InferenceSession(str(self.model_path), sess_options=opts, providers=["CPUExecutionProvider"])
        self.in_name = self.sess.get_inputs()[0].name

    def predict(self, bgr: np.ndarray) -> np.ndarray:
        self._ensure()
        h, w = bgr.shape[:2]
        scale = 210.0 / min(h, w)
        nw = max(14, int(round(w * scale / 14.0)) * 14)
        nh = max(14, int(round(h * scale / 14.0)) * 14)
        rgb = cv2.cvtColor(cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], np.float32)
        std = np.array([0.229, 0.224, 0.225], np.float32)
        inp = ((rgb - mean) / std).transpose(2, 0, 1)[None, ...]
        out = self.sess.run(None, {self.in_name: inp})[0]
        d = np.squeeze(out).astype(np.float32)
        p2, p98 = np.percentile(d, 2), np.percentile(d, 98)
        d = np.clip((d - p2) / max(1e-5, p98 - p2), 0.0, 1.0)
        return cv2.resize(d, (w, h), interpolation=cv2.INTER_LINEAR)


class HumanProBackend:
    """MediaPipe Selfie Multiclass (6 classes) + 478pt FaceMesh V2 + 10 Iris Landmarks."""
    def __init__(self):
        import mediapipe as mp
        self.mp = mp
        V = mp.tasks.vision
        self.seg = V.ImageSegmenter.create_from_options(
            V.ImageSegmenterOptions(
                base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_PARTS)),
                running_mode=V.RunningMode.IMAGE,
                output_category_mask=False,
                output_confidence_masks=True,
            )
        )
        self.face = V.FaceLandmarker.create_from_options(
            V.FaceLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_FACE)),
                running_mode=V.RunningMode.IMAGE,
                num_faces=2,
                output_face_blendshapes=False,
                output_facial_transformation_matrixes=False,
            )
        )
        self.ema_masks = None
        self.last_layers = None

    def close(self):
        try:
            self.seg.close()
            self.face.close()
        except Exception:
            pass

    def extract_layers(self, bgr: np.ndarray, ema_alpha: float = 0.65, reuse_if_possible: bool = False) -> dict:
        if reuse_if_possible and self.last_layers is not None and self.last_layers["hair"].shape == bgr.shape[:2]:
            return self.last_layers
        h, w = bgr.shape[:2]
        rgb = np.ascontiguousarray(bgr[:, :, ::-1])
        mp_img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)

        sres = self.seg.segment(mp_img)
        raw = [cv2.resize(m.numpy_view().astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR) for m in sres.confidence_masks]
        cur = {
            "background": np.clip(raw[0], 0.0, 1.0),
            "hair": np.clip(raw[1], 0.0, 1.0),
            "body": np.clip(raw[2], 0.0, 1.0),
            "face": np.clip(raw[3], 0.0, 1.0),
            "clothes": np.clip(raw[4], 0.0, 1.0),
            "other": np.clip(raw[5], 0.0, 1.0),
        }
        if self.ema_masks is not None and self.ema_masks["hair"].shape == (h, w):
            for k in cur:
                cur[k] = ema_alpha * cur[k] + (1.0 - ema_alpha) * self.ema_masks[k]
        self.ema_masks = {k: v.copy() for k, v in cur.items()}

        lips_m = np.zeros((h, w), dtype=np.float32)
        eyes_m = np.zeros((h, w), dtype=np.float32)
        iris_m = np.zeros((h, w), dtype=np.float32)
        brows_m = np.zeros((h, w), dtype=np.float32)
        iris_centers = []

        fres = self.face.detect(mp_img)
        if fres.face_landmarks:
            for lms in fres.face_landmarks:
                pts = np.array([(lm.x * w, lm.y * h) for lm in lms], dtype=np.float32)
                if len(pts) >= 478:
                    cv2.fillPoly(lips_m, [pts[LIPS_OUTER].astype(np.int32)], 1.0)
                    cv2.fillPoly(lips_m, [pts[LIPS_INNER].astype(np.int32)], 0.0)
                    cv2.fillPoly(eyes_m, [pts[LEFT_EYE].astype(np.int32)], 1.0)
                    cv2.fillPoly(eyes_m, [pts[RIGHT_EYE].astype(np.int32)], 1.0)
                    for idxs in (LEFT_IRIS, RIGHT_IRIS):
                        c = pts[idxs[0]]
                        rad = max(2.0, float(np.mean(np.linalg.norm(pts[idxs[1:]] - c, axis=1))))
                        cv2.circle(iris_m, (int(round(c[0])), int(round(c[1]))), int(round(rad)), 1.0, -1, cv2.LINE_AA)
                        iris_centers.append((float(c[0]), float(c[1]), rad))
                    cv2.fillPoly(brows_m, [pts[LEFT_BROW].astype(np.int32)], 1.0)
                    cv2.fillPoly(brows_m, [pts[RIGHT_BROW].astype(np.int32)], 1.0)

        if lips_m.max() > 0:
            lips_m = cv2.GaussianBlur(lips_m, (5, 5), 1.1)
        if eyes_m.max() > 0:
            eyes_m = cv2.GaussianBlur(eyes_m, (5, 5), 0.9)
        if iris_m.max() > 0:
            iris_m = cv2.GaussianBlur(iris_m, (3, 3), 0.7)
        if brows_m.max() > 0:
            brows_m = cv2.GaussianBlur(brows_m, (5, 5), 1.1)

        cur["lips"] = lips_m
        cur["eyes"] = eyes_m
        cur["iris"] = iris_m
        cur["sclera"] = np.clip(eyes_m - iris_m, 0.0, 1.0)
        cur["brows"] = brows_m
        cur["iris_centers"] = iris_centers
        cur["foreground"] = np.clip(1.0 - cur["background"], 0.0, 1.0)
        self.last_layers = cur
        return cur


class UniversalDepthBackend:
    """Subject-agnostic Depth Anything V2 + Chroma/Specular Layer Decomposition."""
    def __init__(self):
        self.depth_est = DepthEstimator()
        self.ema_depth = None
        self.last_layers = None

    def close(self):
        pass

    def extract_layers(self, bgr: np.ndarray, fg_depth_thresh: float = 0.42, ema_alpha: float = 0.65, reuse_if_possible: bool = False) -> dict:
        if reuse_if_possible and self.last_layers is not None and self.last_layers["foreground"].shape == bgr.shape[:2]:
            return self.last_layers
        h, w = bgr.shape[:2]
        d = self.depth_est.predict(bgr)
        if self.ema_depth is not None and self.ema_depth.shape == (h, w):
            d = ema_alpha * d + (1.0 - ema_alpha) * self.ema_depth
        self.ema_depth = d.copy()

        fg = np.clip((d - fg_depth_thresh) / 0.22, 0.0, 1.0)
        fg = cv2.GaussianBlur(fg, (7, 7), 0)
        bg = 1.0 - fg

        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        H_ch, S_ch, V_ch = hsv[..., 0], hsv[..., 1] / 255.0, hsv[..., 2] / 255.0
        red_hue = np.clip(1.0 - np.minimum(H_ch, 180.0 - H_ch) / 18.0, 0.0, 1.0)
        accent_red = fg * red_hue * np.clip((S_ch - 0.25) * 3.0, 0.0, 1.0)
        gold_hue = np.clip(1.0 - np.abs(H_ch - 22.0) / 20.0, 0.0, 1.0)
        warm_gold = fg * gold_hue * np.clip((S_ch - 0.15) * 2.5, 0.0, 1.0) * np.clip((V_ch - 0.15) * 2.0, 0.0, 1.0)
        armor_metal = fg * (1.0 - accent_red) * np.clip(1.0 - S_ch * 1.1, 0.0, 1.0)

        out = {
            "depth": d,
            "foreground": fg,
            "background": bg,
            "accent_red": cv2.GaussianBlur(accent_red, (5, 5), 0),
            "warm_gold": cv2.GaussianBlur(warm_gold, (5, 5), 0),
            "armor_metal": cv2.GaussianBlur(armor_metal, (5, 5), 0),
        }
        self.last_layers = out
        return out


# ---------------------------------------------------------------------------
# Procedural Custom Background Worlds (Full Background Replacement!)
# ---------------------------------------------------------------------------
def render_procedural_background(mode: str, h: int, w: int, frame_idx: int, beat: float, custom_bg_img=None) -> np.ndarray:
    """Generate a rich procedural 3D-feel backdrop (float32 BGR 0..1)."""
    if mode == "custom_image" and custom_bg_img is not None:
        return cv2.resize(custom_bg_img, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    bg = np.zeros((h, w, 3), dtype=np.float32)

    if mode == "cyber_tokyo":
        # Deep indigo-purple atmospheric sky -> neon magenta/cyan mist horizon
        bg[..., 0] = 0.18 + 0.26 * yy + 0.12 * np.sin(xx * 6.0 + frame_idx * 0.02)
        bg[..., 1] = 0.05 + 0.16 * (1.0 - np.abs(yy - 0.65))
        bg[..., 2] = 0.14 + 0.28 * (yy ** 1.2)
        # Neon skyline blocks + bokeh circles
        u8 = np.uint8(np.clip(bg * 255.0, 0, 255))
        rng = np.random.default_rng(701)
        for _ in range(18):
            bx = int(rng.integers(0, w))
            bw = int(rng.integers(max(12, w // 20), max(24, w // 7)))
            bh = int(rng.integers(h // 4, int(h * 0.72)))
            cv2.rectangle(u8, (bx, h - bh), (bx + bw, h), (16, 12, 24), -1)
            # Glowing vertical neon strip on building edge
            col = (245, 220, 40) if rng.random() > 0.45 else (235, 55, 245)
            cv2.line(u8, (bx + 4, h - bh + 12), (bx + 4, h - 20), col, 2)
        # Out-of-focus neon city bokeh orbs pulsing gently with beat
        for k in range(36):
            ox = int((rng.integers(0, w) + math.sin(frame_idx * 0.03 + k) * 14) % w)
            oy = int(rng.integers(int(h * 0.12), int(h * 0.92)))
            rad = int(rng.integers(max(6, w // 55), max(14, w // 22)))
            col = [(255, 195, 45), (245, 65, 235), (85, 245, 195), (255, 110, 70)][k % 4]
            overlay = u8.copy()
            cv2.circle(overlay, (ox, oy), rad, col, -1, cv2.LINE_AA)
            cv2.addWeighted(overlay, 0.22 + 0.12 * beat, u8, 1.0 - (0.22 + 0.12 * beat), 0, u8)
        u8 = cv2.GaussianBlur(u8, (15, 15), 0)
        return u8.astype(np.float32) / 255.0

    elif mode == "synth_grid":
        # Deep violet sky -> glowing neon sunset -> perspective laser floor grid
        horizon = int(h * 0.56)
        bg[:horizon, :, 0] = 0.22 + 0.25 * (yy[:horizon] / 0.56)
        bg[:horizon, :, 1] = 0.03 + 0.08 * (yy[:horizon] / 0.56)
        bg[:horizon, :, 2] = 0.14 + 0.36 * (yy[:horizon] / 0.56)
        bg[horizon:, :, 0] = 0.12
        bg[horizon:, :, 1] = 0.03
        bg[horizon:, :, 2] = 0.08
        u8 = np.uint8(np.clip(bg * 255.0, 0, 255))
        # Retro synthwave glowing sun
        sun_r = int(min(w, h) * (0.19 + 0.015 * beat))
        cv2.circle(u8, (w // 2, horizon - sun_r // 3), sun_r, (90, 145, 255), -1, cv2.LINE_AA)
        cv2.circle(u8, (w // 2, horizon - sun_r // 3), int(sun_r * 0.85), (140, 210, 255), -1, cv2.LINE_AA)
        for s_y in range(horizon - sun_r, horizon + 10, max(6, sun_r // 7)):
            cv2.line(u8, (w // 2 - sun_r, s_y), (w // 2 + sun_r, s_y), (40, 15, 55), 3)
        # Perspective laser grid lines moving toward camera!
        phase = (frame_idx * 0.06) % 1.0
        for i in range(1, 16):
            t = ((i + phase) / 16.0) ** 2.1
            gy = int(horizon + t * (h - horizon))
            cv2.line(u8, (0, gy), (w, gy), (255, 85, 225), 1, cv2.LINE_AA)
        for j in range(-8, 9):
            bx = int(w // 2 + j * w * 0.22)
            cv2.line(u8, (w // 2, horizon), (bx, h), (240, 210, 55), 1, cv2.LINE_AA)
        cv2.line(u8, (0, horizon), (w, horizon), (255, 220, 130), 2)
        glow = cv2.GaussianBlur(u8, (11, 11), 0)
        u8 = cv2.addWeighted(u8, 0.72, glow, 0.45, 0)
        return u8.astype(np.float32) / 255.0

    elif mode == "ember_forge":
        # Dark obsidian forge top -> glowing volcanic magma furnace bottom
        magma = np.clip((yy - 0.35) / 0.65, 0.0, 1.0) ** 1.5
        wave = 0.5 + 0.5 * np.sin(xx * 9.0 + frame_idx * 0.07) * np.cos(yy * 7.0 - frame_idx * 0.05)
        bg[..., 0] = 0.04 + 0.05 * magma
        bg[..., 1] = 0.04 + (0.24 + 0.12 * beat) * magma * (0.7 + 0.3 * wave)
        bg[..., 2] = 0.08 + (0.62 + 0.18 * beat) * magma * (0.75 + 0.25 * wave)
        return np.clip(bg, 0.0, 1.0)

    elif mode == "starfield_nebula":
        # Deep cosmos indigo-teal nebula + twinkling parallax stars
        swirl = 0.5 + 0.5 * np.sin(xx * 5.0 + yy * 4.0 + frame_idx * 0.025)
        swirl2 = 0.5 + 0.5 * np.cos(xx * 3.5 - yy * 6.0 - frame_idx * 0.02)
        bg[..., 0] = 0.14 + 0.26 * swirl + 0.10 * swirl2
        bg[..., 1] = 0.05 + 0.18 * swirl2
        bg[..., 2] = 0.12 + 0.24 * (1.0 - swirl) + 0.10 * beat
        u8 = np.uint8(np.clip(bg * 255.0, 0, 255))
        rng = np.random.default_rng(4242)
        for s in range(95):
            sx = int((rng.integers(0, w) + frame_idx * (0.25 + (s % 4) * 0.18)) % w)
            sy = int(rng.integers(0, h))
            tw = 0.55 + 0.45 * math.sin(frame_idx * 0.18 + s)
            c = int(170 + 85 * tw)
            rad = 2 if s % 9 == 0 else 1
            cv2.circle(u8, (sx, sy), rad, (c, int(c * 0.95), 255), -1, cv2.LINE_AA)
        return u8.astype(np.float32) / 255.0

    return bg


# ---------------------------------------------------------------------------
# Advanced Fluid & Surface Shaders (Wet Hair, Water Drips, Glowing Gel, Exotic Skin)
# ---------------------------------------------------------------------------
def apply_wet_hair_shader(f: np.ndarray, hair_mask: np.ndarray, wet_amt: float) -> np.ndarray:
    """Darken hair slightly for moisture absorption & add sharp anisotropic wet-strand speculars."""
    if wet_amt <= 0 or hair_mask.max() < 1e-4:
        return f
    lum = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    # High-pass directional strand ridges (anisotropic vertical/diagonal shine)
    gx = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
    strand_spec = np.clip(np.abs(gx) * 2.2 + np.maximum(0.0, lum - 0.36) * 1.4, 0.0, 1.0)
    strand_spec = np.power(strand_spec, 1.8) * (0.65 + 0.35 * np.clip(np.abs(gy) * 2.0, 0.0, 1.0))
    # Wet hair looks deeper/glossier with crisp cool-white specular highlights
    wet = np.clip(f * (1.0 - 0.24 * wet_amt) + strand_spec[..., None] * (0.62 * wet_amt) * np.array([1.0, 0.97, 0.94], np.float32), 0.0, 1.0)
    hm = (hair_mask * np.clip(wet_amt, 0.0, 1.0))[..., None]
    return np.clip(f * (1.0 - hm) + wet * hm, 0.0, 1.0).astype(np.float32)


def apply_body_fluid_drips(f: np.ndarray, body_mask: np.ndarray, cfg: dict, frame_idx: int, beat: float, is_gel: bool = False) -> np.ndarray:
    """
    Physics-inspired animated Water Droplets OR Glowing Viscous Gel dripping down the subject's
    body/skin/silhouette! Clings strictly inside the subject mask with gravity motion & specular sheen.
    """
    if not cfg or not cfg.get("enabled", False) or body_mask.max() < 0.05:
        return f
    h, w = f.shape[:2]
    ys, xs = np.where(body_mask > 0.35)
    if len(xs) < 60:
        return f
    x_min, x_max = int(xs.min()), int(xs.max())
    y_min, y_max = int(ys.min()), int(ys.max())
    span_y = max(20, y_max - y_min)

    count = int(cfg.get("count", 42 if is_gel else 58))
    speed = float(cfg.get("speed", 2.8 if is_gel else 5.2))
    alpha = float(cfg.get("alpha", 0.85 if is_gel else 0.72))
    rgb = cfg.get("color_rgb", [35, 250, 210] if is_gel else [225, 245, 255])
    col_bgr = np.array([rgb[2], rgb[1], rgb[0]], dtype=np.float32) / 255.0

    # Render drop body, glossy highlight, and dark refractive underside
    drop_mask = np.zeros((h, w), dtype=np.float32)
    spec_mask = np.zeros((h, w), dtype=np.float32)
    shadow_mask = np.zeros((h, w), dtype=np.float32)

    for idx in range(count):
        rng = np.random.default_rng((5100 if is_gel else 3100) + idx)
        # Seed X distributed across body bounding box
        rx_norm = float(rng.uniform(0.05, 0.95))
        phase = float(rng.uniform(0.0, span_y))
        spd_i = speed * float(rng.uniform(0.65, 1.45))
        cx = int(x_min + rx_norm * max(1, x_max - x_min) + math.sin(frame_idx * 0.05 + idx) * (2.5 if is_gel else 1.2))
        cy = int(y_min + ((phase + frame_idx * spd_i) % span_y))
        if not (0 <= cx < w and 0 <= cy < h):
            continue
        if body_mask[cy, cx] < 0.32:
            continue

        # Thick viscous rivulet for gel vs sleek teardrop + trail for water
        rad = int(rng.integers(3, 7) if is_gel else rng.integers(2, 5))
        trail_len = int(rng.integers(22, 68) if is_gel else rng.integers(14, 42))
        trail_top = max(y_min, cy - trail_len)

        # Wavy gravity trail
        pts = []
        for s in range(6):
            ty = int(trail_top + (cy - trail_top) * (s / 5.0))
            tx = int(cx + math.sin(ty * 0.09 + idx) * (2.6 if is_gel else 1.2))
            pts.append((tx, ty))
        for k in range(len(pts) - 1):
            thick = max(1, int(rad * (0.45 + 0.55 * (k / len(pts)))))
            cv2.line(drop_mask, pts[k], pts[k + 1], 0.72, thick, cv2.LINE_AA)
            cv2.line(spec_mask, (pts[k][0] - 1, pts[k][1]), (pts[k + 1][0] - 1, pts[k + 1][1]), 0.55, max(1, thick // 2), cv2.LINE_AA)

        # Teardrop bulb at tip
        cv2.circle(shadow_mask, (cx + 1, cy + 2), rad + 1, 0.45, -1, cv2.LINE_AA)
        cv2.circle(drop_mask, (cx, cy), rad, 1.0, -1, cv2.LINE_AA)
        cv2.circle(spec_mask, (cx - max(1, rad // 3), cy - max(1, rad // 3)), max(1, rad // 2), 1.0, -1, cv2.LINE_AA)

    # Mask strictly to subject + slight boundary drip overhang!
    dilated_body = cv2.dilate(body_mask, np.ones((7, 7), np.uint8), iterations=1)
    drop_mask = cv2.GaussianBlur(drop_mask, (3, 3), 0.7) * dilated_body
    spec_mask = cv2.GaussianBlur(spec_mask, (3, 3), 0.5) * dilated_body
    shadow_mask = cv2.GaussianBlur(shadow_mask, (5, 5), 1.0) * dilated_body

    # Darken slightly underneath drops for realistic 3D thickness
    f = f * (1.0 - shadow_mask[..., None] * 0.32)

    if is_gel:
        # Glossy translucent neon gel + radiant bioluminescent bloom!
        glow = cv2.GaussianBlur(drop_mask, (0, 0), 7.5) * (0.75 + 0.55 * beat)
        gel_body = np.clip(col_bgr.reshape(1, 1, 3) * (0.85 + 0.35 * beat), 0.0, 1.0)
        dm = (drop_mask * alpha)[..., None]
        f = f * (1.0 - dm * 0.65) + gel_body * (dm * 0.85)
        f = np.clip(f + glow[..., None] * col_bgr.reshape(1, 1, 3) * 0.62 + spec_mask[..., None] * 0.85, 0.0, 1.0)
    else:
        # Clear refractive water droplets (bright cool edge + crisp white specular highlight!)
        dm = (drop_mask * alpha)[..., None]
        f = np.clip(f * (1.0 + dm * 0.14) + dm * col_bgr.reshape(1, 1, 3) * 0.18 + spec_mask[..., None] * 0.82, 0.0, 1.0)

    return f.astype(np.float32)


def apply_custom_border(f: np.ndarray, border_cfg: dict, beat: float, frame_idx: int) -> np.ndarray:
    """Render stylized animated HUD / Luxury Gold / Beat-Neon / VTuber custom borders."""
    if not border_cfg or not border_cfg.get("enabled", False):
        return f
    style = border_cfg.get("style", "cyber_hud")
    h, w = f.shape[:2]
    u8 = np.uint8(np.clip(f * 255.0, 0, 255))
    overlay = np.zeros_like(u8)
    m = max(10, min(w, h) // 34)
    c1_rgb = border_cfg.get("primary_rgb", [55, 245, 210])
    c2_rgb = border_cfg.get("secondary_rgb", [185, 75, 255])
    c1 = (int(c1_rgb[2]), int(c1_rgb[1]), int(c1_rgb[0]))
    c2 = (int(c2_rgb[2]), int(c2_rgb[1]), int(c2_rgb[0]))

    if style == "cyber_hud":
        # Thin outer glow rail + bold neon L-brackets in all 4 corners + subtle beat bar
        cv2.rectangle(overlay, (m, m), (w - m, h - m), c2, 1, cv2.LINE_AA)
        arm = max(24, min(w, h) // 10)
        th = 3
        for (x0, y0, dx, dy) in [(m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)]:
            cv2.line(overlay, (x0, y0), (x0 + dx * arm, y0), c1, th, cv2.LINE_AA)
            cv2.line(overlay, (x0, y0), (x0, y0 + dy * arm), c1, th, cv2.LINE_AA)
        # Animated subtle scan-dot traveling along top rail
        sx = int(m + ((frame_idx * 9) % max(1, w - 2 * m)))
        cv2.circle(overlay, (sx, m), 3, (255, 255, 255), -1, cv2.LINE_AA)
        # Bottom-right beat energy gauge
        bar_w = int(64 * (0.25 + 0.75 * beat))
        cv2.rectangle(overlay, (w - m - 74, h - m - 14), (w - m - 74 + bar_w, h - m - 8), c1, -1)
        glow = cv2.GaussianBlur(overlay, (9, 9), 0)
        u8 = np.clip(u8.astype(np.int32) + overlay.astype(np.int32) + (glow.astype(np.int32) * 8 // 10), 0, 255).astype(np.uint8)

    elif style == "gold_cinema":
        gold = (72, 198, 248)
        gold_hi = (165, 232, 255)
        cv2.rectangle(overlay, (m, m), (w - m, h - m), gold, 2, cv2.LINE_AA)
        cv2.rectangle(overlay, (m + 6, m + 6), (w - m - 6, h - m - 6), gold_hi, 1, cv2.LINE_AA)
        for (cx, cy) in [(m + 3, m + 3), (w - m - 3, m + 3), (m + 3, h - m - 3), (w - m - 3, h - m - 3)]:
            pts = np.array([[cx, cy - 7], [cx + 7, cy], [cx, cy + 7], [cx - 7, cy]], np.int32)
            cv2.fillPoly(overlay, [pts], gold_hi)
        glow = cv2.GaussianBlur(overlay, (7, 7), 0)
        u8 = np.clip(u8.astype(np.int32) + overlay.astype(np.int32) + glow.astype(np.int32) // 2, 0, 255).astype(np.uint8)

    elif style == "neon_pulse":
        th = max(2, int(2 + 3 * beat))
        cv2.rectangle(overlay, (m, m), (w - m, h - m), c1, th, cv2.LINE_AA)
        cv2.rectangle(overlay, (m + 5, m + 5), (w - m - 5, h - m - 5), c2, 1, cv2.LINE_AA)
        glow = cv2.GaussianBlur(overlay, (13, 13), 0)
        u8 = np.clip(u8.astype(np.int32) + overlay.astype(np.int32) + glow.astype(np.int32), 0, 255).astype(np.uint8)

    return u8.astype(np.float32) / 255.0


def guided_refine_mask(guide_bgr: np.ndarray, mask: np.ndarray, radius: int = 8, eps: float = 1e-3) -> np.ndarray:
    """Fast O(N) edge-aware Guided Filter (He et al.) snapping coarse neural masks to true image edges."""
    if radius <= 0 or mask.max() < 1e-4:
        return mask
    I = cv2.cvtColor(guide_bgr.astype(np.float32) / 255.0, cv2.COLOR_BGR2GRAY)
    p = mask.astype(np.float32)
    k = (radius * 2 + 1, radius * 2 + 1)
    mean_I = cv2.boxFilter(I, cv2.CV_32F, k)
    mean_p = cv2.boxFilter(p, cv2.CV_32F, k)
    mean_Ip = cv2.boxFilter(I * p, cv2.CV_32F, k)
    cov_Ip = mean_Ip - mean_I * mean_p
    mean_II = cv2.boxFilter(I * I, cv2.CV_32F, k)
    var_I = mean_II - mean_I * mean_I
    a = cov_Ip / (var_I + eps)
    b = mean_p - a * mean_I
    mean_a = cv2.boxFilter(a, cv2.CV_32F, k)
    mean_b = cv2.boxFilter(b, cv2.CV_32F, k)
    return np.clip(mean_a * I + mean_b, 0.0, 1.0).astype(np.float32)


def shape_mask(guide_bgr: np.ndarray, mask: np.ndarray, cfg: dict) -> np.ndarray:
    """Apply optional guided edge refinement, inward erosion, and smooth boundary feathering."""
    if not cfg:
        return mask
    m = mask.astype(np.float32, copy=True)
    gr = int(cfg.get("guided_radius", 0))
    if gr > 0:
        m = guided_refine_mask(guide_bgr, m, radius=gr, eps=float(cfg.get("guided_eps", 1.5e-3)))
    erode_px = int(cfg.get("edge_erode_px", 0))
    if erode_px > 0:
        ek = erode_px * 2 + 1
        m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ek, ek)))
    feather_px = int(cfg.get("feather_px", 0))
    if feather_px > 0:
        fk = (feather_px * 2 + 1) | 1
        m = cv2.GaussianBlur(m, (fk, fk), 0)
    return np.clip(m, 0.0, 1.0).astype(np.float32)


def apply_fidelity_guard(edited_f: np.ndarray, orig_f: np.ndarray, layers: dict, fg_cfg: dict) -> np.ndarray:
    """
    Selective Original-Pullback Restoration Pass (v2.1):
    Goes back toward the original video in sensitive zones (mask edges, face flow,
    deep shadows/highlights, high-frequency sharpness) to eliminate over-editing artifacts!
    """
    if not fg_cfg or not fg_cfg.get("enabled", False):
        return edited_f
    f = edited_f.astype(np.float32, copy=True)
    orig = orig_f.astype(np.float32, copy=False)

    # 1. Edge-transition pullback: soften/restore uncertain boundary bands (4*m*(1-m) peaks at m=0.5!)
    edge_pb = float(fg_cfg.get("edge_pullback", 0.0))
    if edge_pb > 0:
        edge_band = np.zeros(f.shape[:2], dtype=np.float32)
        for k in ("clothes", "hair", "foreground"):
            if k in layers and isinstance(layers[k], np.ndarray):
                m = layers[k]
                edge_band = np.maximum(edge_band, 4.0 * m * (1.0 - m))
        edge_band = cv2.GaussianBlur(edge_band, (7, 7), 0)
        em = np.clip(edge_band * edge_pb, 0.0, 0.85)[..., None]
        f = f * (1.0 - em) + orig * em

    # 2. Face natural-flow pullback (preserves surgical eyes & lips while keeping skin organic!)
    face_pb = float(fg_cfg.get("face_pullback", 0.0))
    if face_pb > 0 and "face" in layers:
        face_zone = layers["face"].copy()
        if "eyes" in layers:
            face_zone = np.clip(face_zone - layers["eyes"] * 1.2, 0.0, 1.0)
        if "lips" in layers:
            face_zone = np.clip(face_zone - layers["lips"] * 1.2, 0.0, 1.0)
        face_zone = cv2.GaussianBlur(face_zone, (9, 9), 0)
        fm = np.clip(face_zone * face_pb, 0.0, 0.90)[..., None]
        f = f * (1.0 - fm) + orig * fm

    # 3. Deep shadow & specular highlight pullback (stops blacks turning muddy green/violet!)
    sh_pb = float(fg_cfg.get("shadow_pullback", 0.0))
    if sh_pb > 0:
        lum = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
        dark = np.clip((0.16 - lum) / 0.16, 0.0, 1.0)
        bright = np.clip((lum - 0.86) / 0.14, 0.0, 1.0)
        ext_m = np.clip(np.maximum(dark, bright) * sh_pb, 0.0, 0.85)[..., None]
        f = f * (1.0 - ext_m) + orig * ext_m

    # 4. High-frequency original sharpness & micro-texture restoration!
    det_res = float(fg_cfg.get("detail_restore", 0.0))
    if det_res > 0:
        orig_blur = cv2.GaussianBlur(orig, (0, 0), 1.35)
        edit_blur = cv2.GaussianBlur(f, (0, 0), 1.35)
        orig_hf = orig - orig_blur
        edit_hf = f - edit_blur
        # Replace blurred/over-processed detail with crisp original high-frequency texture
        f = np.clip(f + (orig_hf - edit_hf) * det_res, 0.0, 1.0)

    # 5. Global original harmony pullback ("dial back toward original" master fader)
    gmix = float(fg_cfg.get("global_original_mix", 0.0))
    if gmix > 0:
        f = f * (1.0 - gmix) + orig * gmix

    return np.clip(f, 0.0, 1.0).astype(np.float32)


def recolor_material(f_bgr: np.ndarray, mask: np.ndarray, cfg: dict, guide_bgr: np.ndarray = None) -> np.ndarray:
    """Physics-inspired material recolor with optional guided edge refinement, feathering & Lab luminance-flow lock."""
    if not cfg or not cfg.get("enabled", False):
        return f_bgr
    strength = float(cfg.get("strength", 0.82))
    if strength <= 0.0 or mask.max() < 1e-4:
        return f_bgr
    m_work = shape_mask(guide_bgr, mask, cfg) if guide_bgr is not None else mask
    rgb = cfg.get("tint_rgb", [60, 210, 120])
    tint_bgr = np.array([rgb[2], rgb[1], rgb[0]], dtype=np.float32).reshape(1, 1, 3) / 255.0
    f32 = f_bgr.astype(np.float32, copy=False)
    lum = cv2.cvtColor(f32, cv2.COLOR_BGR2GRAY)[..., None]
    contrast = float(cfg.get("contrast", 1.35))
    ambient = float(cfg.get("ambient", 0.10))
    sheen = float(cfg.get("sheen", 0.35))
    specular_thresh = float(cfg.get("specular_thresh", 0.48))

    low_lum = cv2.GaussianBlur(lum, (0, 0), 2.5)[..., None]
    hi_detail = (lum - low_lum) * float(cfg.get("detail_boost", 1.35))

    lum_curve = np.power(np.clip(lum, 0.0, 1.0), 0.78)
    lum_soft = lum_curve * contrast / (1.0 + 0.42 * lum_curve * contrast) + ambient
    base = np.clip(lum_soft * tint_bgr * 1.18, 0.0, 1.0)
    spec = np.maximum(0.0, lum - specular_thresh) * sheen * (0.45 + 0.55 * tint_bgr)
    shaded = np.clip(base + spec + hi_detail * 0.45, 0.0, 1.0).astype(np.float32)

    # Optional CIE-Lab Luminance-Flow Lock: preserves original lighting gradients & smooth color flow!
    lum_lock = float(cfg.get("lab_lum_lock", 0.0))
    if lum_lock > 0:
        orig_lab = cv2.cvtColor(np.uint8(np.clip(f32 * 255.0, 0, 255)), cv2.COLOR_BGR2Lab).astype(np.float32)
        shad_lab = cv2.cvtColor(np.uint8(np.clip(shaded * 255.0, 0, 255)), cv2.COLOR_BGR2Lab).astype(np.float32)
        shad_lab[..., 0] = shad_lab[..., 0] * (1.0 - lum_lock) + orig_lab[..., 0] * lum_lock
        shaded = cv2.cvtColor(np.uint8(np.clip(shad_lab, 0, 255)), cv2.COLOR_Lab2BGR).astype(np.float32) / 255.0

    m = (m_work * strength)[..., None]
    return np.clip(f32 * (1.0 - m) + shaded * m, 0.0, 1.0).astype(np.float32)


def apply_human_pro_preset(bgr: np.ndarray, layers: dict, preset: dict, beat: float, frame_idx: int, custom_bg_img=None) -> np.ndarray:
    """Apply standardized multi-layer Human Pro preset + v2.1 Guided Edge Refinement & Selective Original-Pullback."""
    h, w = bgr.shape[:2]
    orig_f = bgr.astype(np.float32) / 255.0
    f = orig_f.copy()
    skin = np.clip(layers["face"] + layers["body"], 0.0, 1.0)
    fg = layers["foreground"]
    bg = layers["background"]

    # Optional global guided edge refinement on foreground/bg masks!
    fg_guard = preset.get("fidelity_guard", {})
    if fg_guard.get("guided_fg_radius", 0) > 0:
        fg = guided_refine_mask(bgr, fg, radius=int(fg_guard["guided_fg_radius"]), eps=1.5e-3)
        bg = np.clip(1.0 - fg, 0.0, 1.0)

    # 1. Background: Bokeh Grade OR Full Custom Background Replacement!
    bg_cfg = preset.get("background", {})
    if bg_cfg.get("enabled", True):
        bg_mode = bg_cfg.get("mode", "bokeh")
        if bg_mode in ("cyber_tokyo", "synth_grid", "ember_forge", "starfield_nebula", "custom_image"):
            bg_img = render_procedural_background(bg_mode, h, w, frame_idx, beat, custom_bg_img=custom_bg_img)
            # Clean soft alpha edge for seamless background replacement
            fg_matte = np.clip((fg - 0.18) / 0.58, 0.0, 1.0)
            fg_matte = cv2.GaussianBlur(fg_matte, (5, 5), 0)[..., None]
            # Subtle ambient spill wrap from new background onto subject edges!
            f = bg_img * (1.0 - fg_matte) + f * fg_matte
        else:
            blur_k = int(bg_cfg.get("bokeh_radius", 19)) | 1
            bg_img = cv2.GaussianBlur(f, (blur_k, blur_k), 0) if blur_k >= 3 else f.copy()
            btint = bg_cfg.get("tint_rgb", [215, 225, 245])
            bg_gain = float(bg_cfg.get("brightness", 0.80))
            bg_img = np.clip(bg_img * (np.array([btint[2], btint[1], btint[0]], np.float32) / 255.0).reshape(1, 1, 3) * bg_gain, 0.0, 1.0)
            bm = (bg * float(bg_cfg.get("strength", 0.72)))[..., None]
            f = f * (1.0 - bm) + bg_img * bm

    # 2. Clothes Layer Mutation (with optional guided edge refinement + feathering + Lab flow lock!)
    f = recolor_material(f, layers["clothes"], preset.get("clothes"), guide_bgr=bgr)

    # 3. Hair Layer Mutation + Optional Wet-Hair Gloss Shader!
    hair_cfg = preset.get("hair", {})
    f = recolor_material(f, layers["hair"], hair_cfg, guide_bgr=bgr)
    if hair_cfg and float(hair_cfg.get("wet_look", 0.0)) > 0:
        f = apply_wet_hair_shader(f, layers["hair"], float(hair_cfg["wet_look"]))

    # 4. Skin & Subskin SSSS + Frequency-Separation Micro-Detail + Optional Fantasy Skin Color/Chrome/Gold!
    sk_cfg = preset.get("skin", {})
    if sk_cfg.get("enabled", True) and skin.max() > 0:
        skin_clean = np.clip(skin - layers["eyes"] - layers["lips"], 0.0, 1.0)
        sss_amt = float(sk_cfg.get("ssss_warmth", 0.18))
        detail_amt = float(sk_cfg.get("micro_detail", 0.38))
        low_f = cv2.GaussianBlur(f, (0, 0), 6.0)
        med_f = cv2.GaussianBlur(f, (0, 0), 1.6)
        hi_freq = f - med_f

        if sk_cfg.get("tint_rgb") and float(sk_cfg.get("tint_strength", 0.0)) > 0:
            # Fantasy / Exotic Skin Color & Metallic/Iridescent Shader (preserves 3D shading & pores!)
            f = f.astype(np.float32, copy=False)
            srgb = sk_cfg["tint_rgb"]
            stint = np.array([srgb[2], srgb[1], srgb[0]], np.float32).reshape(1, 1, 3) / 255.0
            lum = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[..., None]
            metallic = float(sk_cfg.get("metallic", 0.0))
            if metallic > 0:
                # Metallic chrome / celestial gold S-curve specular sheen!
                spec_curve = np.clip(np.power(lum, 1.15) * 1.18 + np.maximum(0.0, lum - 0.52) * (1.35 * metallic), 0.0, 1.0)
                fantasy = np.clip(spec_curve * stint + np.maximum(0.0, lum - 0.68) * metallic * 0.75 + hi_freq * detail_amt, 0.0, 1.0)
            else:
                fantasy = np.clip((lum * 1.12 + 0.06) * stint + hi_freq * detail_amt, 0.0, 1.0)
            # Optional bioluminescent shimmer micro-texture
            if sk_cfg.get("texture_mode") == "biolum_shimmer":
                yy, xx = np.ogrid[:h, :w]
                shimmer = (0.5 + 0.5 * np.sin(xx * 0.18 + yy * 0.12 + frame_idx * 0.15)).astype(np.float32)
                fantasy = np.clip(fantasy + shimmer[..., None] * stint * 0.12, 0.0, 1.0)
            tstr = float(sk_cfg["tint_strength"])
            skin_enhanced = f * (1.0 - tstr) + fantasy * tstr
        else:
            warm_sss = low_f * np.array([0.96, 0.99, 1.07], np.float32).reshape(1, 1, 3)
            skin_enhanced = np.clip(f * (1.0 - sss_amt) + warm_sss * sss_amt + hi_freq * detail_amt, 0.0, 1.0)
            skin_enhanced = np.clip(skin_enhanced * float(sk_cfg.get("luminance_lift", 1.03)), 0.0, 1.0)

        sm = skin_clean[..., None]
        f = (f * (1.0 - sm) + skin_enhanced * sm).astype(np.float32)

    # 5. 478-Point FaceMesh Surgical EYES & IRIS Color/Clarity Enhancement!
    eye_cfg = preset.get("eyes", {})
    if eye_cfg.get("enabled", True) and layers["eyes"].max() > 0:
        sclera_lift = float(eye_cfg.get("sclera_brighten", 0.14))
        sc = layers["sclera"][..., None]
        f = np.clip(f + sc * sclera_lift * np.array([1.0, 0.99, 0.97], np.float32), 0.0, 1.0)

        ir = layers["iris"][..., None]
        if ir.max() > 0:
            ir_blur = cv2.GaussianBlur(f, (3, 3), 0.8)
            ir_sharp = np.clip(f + (f - ir_blur) * float(eye_cfg.get("iris_clarity", 1.45)), 0.0, 1.0)
            ir_sharp = np.clip(ir_sharp * float(eye_cfg.get("iris_brightness", 1.18)), 0.0, 1.0)
            if eye_cfg.get("iris_tint_rgb"):
                trgb = eye_cfg["iris_tint_rgb"]
                tcol = np.array([trgb[2], trgb[1], trgb[0]], np.float32).reshape(1, 1, 3) / 255.0
                it_str = float(eye_cfg.get("iris_tint_strength", 0.25))
                # Vivid jewel iris recoloring preserving pupil darkness
                ir_lum = cv2.cvtColor(ir_sharp.astype(np.float32), cv2.COLOR_BGR2GRAY)[..., None]
                ir_jewel = np.clip((ir_lum * 1.4 + 0.18) * tcol, 0.0, 1.0)
                ir_sharp = np.clip(ir_sharp * (1.0 - it_str) + ir_jewel * it_str, 0.0, 1.0)
            f = f * (1.0 - ir) + ir_sharp * ir

            glint_str = float(eye_cfg.get("catchlight", 0.55))
            if glint_str > 0 and layers.get("iris_centers"):
                glint_layer = np.zeros((h, w), dtype=np.float32)
                for cx, cy, rad in layers["iris_centers"]:
                    gx = int(round(cx - rad * 0.32))
                    gy = int(round(cy - rad * 0.30))
                    gr = max(1, int(round(rad * 0.24)))
                    cv2.circle(glint_layer, (gx, gy), gr, 1.0, -1, cv2.LINE_AA)
                glint_layer = cv2.GaussianBlur(glint_layer, (3, 3), 0.6)
                f = np.clip(f + glint_layer[..., None] * glint_str, 0.0, 1.0)

        br = layers["brows"][..., None]
        if br.max() > 0:
            br_dark = np.clip(f * (1.0 - float(eye_cfg.get("brow_contrast", 0.14))), 0.0, 1.0)
            f = f * (1.0 - br) + br_dark * br

    # 6. 478-Point FaceMesh Surgical LIPSTICK Color Swap + Specular Gloss!
    lip_cfg = preset.get("lips", {})
    if lip_cfg.get("enabled", True) and layers["lips"].max() > 0:
        f = f.astype(np.float32, copy=False)
        lrgb = lip_cfg.get("color_rgb", [210, 42, 92])
        ltint = np.array([lrgb[2], lrgb[1], lrgb[0]], np.float32).reshape(1, 1, 3) / 255.0
        lum = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[..., None]
        lip_shaded = np.clip((lum * 1.15 + 0.08) * ltint, 0.0, 1.0)
        gloss = np.maximum(0.0, lum - 0.48) * float(lip_cfg.get("gloss", 0.55))
        lip_final = np.clip(lip_shaded + gloss, 0.0, 1.0)
        lm = (layers["lips"] * float(lip_cfg.get("strength", 0.52)))[..., None]
        f = f * (1.0 - lm) + lip_final * lm

    # 7. Realistic Water Dripping & Glowing Bioluminescent Liquid Gel Dripping off Body!
    body_drip_zone = np.clip(layers["body"] + layers["clothes"] * 0.65 + layers["hair"] * 0.45, 0.0, 1.0)
    f = apply_body_fluid_drips(f, body_drip_zone, preset.get("water_drips"), frame_idx, beat, is_gel=False)
    f = apply_body_fluid_drips(f, body_drip_zone, preset.get("glowing_gel"), frame_idx, beat, is_gel=True)

    # 8. Shared FX (Cel, Beat Aura, Rain, Sparks, Grade, Micro-Zoom, Custom Animated Border)
    f = apply_shared_fx(f, fg, bg, preset, beat, frame_idx)

    # 9. v2.1 Selective Original-Pullback & Sharpness Restoration Pass (Fidelity Guard!)
    f = apply_fidelity_guard(f, orig_f, layers, preset.get("fidelity_guard"))
    return np.uint8(np.clip(f * 255.0, 0, 255))


def apply_universal_preset(bgr: np.ndarray, layers: dict, preset: dict, beat: float, frame_idx: int, custom_bg_img=None) -> np.ndarray:
    """Apply standardized multi-layer Universal Depth preset + v2.1 Fidelity Guard."""
    h, w = bgr.shape[:2]
    orig_f = bgr.astype(np.float32) / 255.0
    f = orig_f.copy()
    fg = layers["foreground"]
    bg = layers["background"]

    bg_cfg = preset.get("background", {})
    if bg_cfg.get("enabled", True):
        bg_mode = bg_cfg.get("mode", "bokeh")
        if bg_mode in ("cyber_tokyo", "synth_grid", "ember_forge", "starfield_nebula", "custom_image"):
            bg_img = render_procedural_background(bg_mode, h, w, frame_idx, beat, custom_bg_img=custom_bg_img)
            fg_m = fg[..., None]
            f = bg_img * (1.0 - fg_m) + f * fg_m
        else:
            blur_k = int(bg_cfg.get("bokeh_radius", 17)) | 1
            bg_img = cv2.GaussianBlur(f, (blur_k, blur_k), 0) if blur_k >= 3 else f.copy()
            btint = bg_cfg.get("tint_rgb", [205, 220, 235])
            bg_img = np.clip(bg_img * (np.array([btint[2], btint[1], btint[0]], np.float32) / 255.0).reshape(1, 1, 3) * float(bg_cfg.get("brightness", 0.85)), 0.0, 1.0)
            bm = (bg * float(bg_cfg.get("strength", 0.65)))[..., None]
            f = f * (1.0 - bm) + bg_img * bm

    f = recolor_material(f, layers["accent_red"], preset.get("accent_red"))
    f = recolor_material(f, layers["warm_gold"], preset.get("warm_gold"))
    f = recolor_material(f, layers["armor_metal"], preset.get("armor_metal"))

    fg_detail = float(preset.get("foreground_detail", 0.42))
    if fg_detail > 0:
        med = cv2.GaussianBlur(f, (0, 0), 1.8)
        f = np.clip(f + (f - med) * fg_detail * fg[..., None], 0.0, 1.0)

    f = apply_body_fluid_drips(f, fg, preset.get("water_drips"), frame_idx, beat, is_gel=False)
    f = apply_body_fluid_drips(f, fg, preset.get("glowing_gel"), frame_idx, beat, is_gel=True)
    f = apply_shared_fx(f, fg, bg, preset, beat, frame_idx)
    f = apply_fidelity_guard(f, orig_f, layers, preset.get("fidelity_guard"))
    return np.uint8(np.clip(f * 255.0, 0, 255))


def apply_shared_fx(f: np.ndarray, fg: np.ndarray, bg: np.ndarray, preset: dict, beat: float, frame_idx: int) -> np.ndarray:
    """Shared beat-reactive silhouette aura, rain/mist, glowing embers, cel-anime style, micro-zoom, filmic grade & border."""
    h, w = f.shape[:2]

    cel_cfg = preset.get("cel_style", {})
    if cel_cfg.get("enabled", False):
        u8 = np.uint8(np.clip(f * 255.0, 0, 255))
        smooth = cv2.bilateralFilter(u8, 7, 60, 60)
        q = np.floor(smooth.astype(np.float32) / 24.0) * 24.0 + 12.0
        gray = cv2.cvtColor(u8, cv2.COLOR_BGR2GRAY)
        edges = cv2.adaptiveThreshold(cv2.medianBlur(gray, 5), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 7)
        ink = (edges.astype(np.float32) / 255.0)[..., None]
        cel = np.clip((q / 255.0) * (0.28 + 0.72 * ink), 0.0, 1.0)
        cstr = float(cel_cfg.get("strength", 0.80))
        f = f * (1.0 - cstr) + cel * cstr

    aura_cfg = preset.get("aura", {})
    if aura_cfg.get("enabled", False):
        pulse = float(aura_cfg.get("base_intensity", 0.55)) + float(aura_cfg.get("beat_gain", 0.65)) * beat
        fg_u8 = np.uint8(np.clip(fg * 255.0, 0, 255))
        edges = cv2.Canny(fg_u8, 45, 130).astype(np.float32) / 255.0
        outer_r = float(aura_cfg.get("outer_radius", 11.0))
        inner_r = float(aura_cfg.get("inner_radius", 2.5))
        g_out = cv2.GaussianBlur(edges, (0, 0), outer_r) * 2.5 * pulse
        g_in = cv2.GaussianBlur(edges, (0, 0), inner_r) * 1.8 * pulse
        c1 = aura_cfg.get("outer_rgb", [185, 60, 255])
        c2 = aura_cfg.get("inner_rgb", [65, 245, 190])
        col1 = np.array([c1[2], c1[1], c1[0]], np.float32).reshape(1, 1, 3) / 255.0
        col2 = np.array([c2[2], c2[1], c2[0]], np.float32).reshape(1, 1, 3) / 255.0
        glow = g_out[..., None] * col1 + g_in[..., None] * col2
        f = np.clip(1.0 - (1.0 - f) * (1.0 - np.clip(glow, 0.0, 0.92)), 0.0, 1.0)

    rain_cfg = preset.get("rain", {})
    if rain_cfg.get("enabled", False):
        mist_amt = float(rain_cfg.get("mist", 0.28))
        if mist_amt > 0:
            y_grad = np.linspace(0.0, 1.0, h, dtype=np.float32).reshape(h, 1, 1)
            mist = mist_amt * (y_grad ** 1.4) * (0.35 + 0.65 * bg[..., None])
            f = f * (1.0 - mist) + np.array([0.62, 0.52, 0.42], np.float32).reshape(1, 1, 3) * mist
        rng = np.random.default_rng(1337 + frame_idx)
        rain = np.zeros((h, w, 3), dtype=np.uint8)
        for _ in range(int(rain_cfg.get("drops", 160))):
            rx = int(rng.integers(0, w))
            ry = int(rng.integers(0, h))
            rlen = int(rng.integers(18, 52))
            br = int(rng.integers(110, 230))
            cv2.line(rain, (rx, ry), (rx - rlen // 6, ry + rlen), (br, int(br * 0.94), int(br * 0.88)), 1, cv2.LINE_AA)
        rain_f = cv2.GaussianBlur(rain, (3, 3), 0).astype(np.float32) / 255.0
        f = np.clip(f + rain_f * float(rain_cfg.get("alpha", 0.48)), 0.0, 1.0)

    sp_cfg = preset.get("sparks", {})
    if sp_cfg.get("enabled", False):
        sc = sp_cfg.get("color_rgb", [255, 145, 40])
        sbgr = (int(sc[2]), int(sc[1]), int(sc[0]))
        sp_img = np.zeros((h, w, 3), dtype=np.uint8)
        for s_id in range(int(sp_cfg.get("count", 45))):
            rng = np.random.default_rng(9000 + s_id)
            x0 = float(rng.uniform(0, w))
            y0 = float(rng.uniform(0, h))
            spd = float(rng.uniform(2.5, 7.0))
            phase = float(rng.uniform(0, 6.28))
            rad = int(rng.integers(1, 4))
            px = int((x0 + math.sin(frame_idx * 0.08 + phase) * 24.0 + frame_idx * 0.7) % w)
            py = int((y0 - frame_idx * spd) % h)
            cv2.circle(sp_img, (px, py), rad, sbgr, -1, cv2.LINE_AA)
        sp_glow = cv2.GaussianBlur(sp_img, (7, 7), 0).astype(np.float32) / 255.0
        f = np.clip(f + sp_glow * (0.65 + 0.55 * beat), 0.0, 1.0)

    g_cfg = preset.get("grade", {})
    sat = float(g_cfg.get("saturation", 1.08))
    contrast = float(g_cfg.get("contrast", 1.05))
    exposure = float(g_cfg.get("exposure", 1.0)) + float(g_cfg.get("beat_flash", 0.0)) * beat
    f = np.clip((f - 0.5) * contrast + 0.5, 0.0, 1.0)
    f = np.clip(f * exposure, 0.0, 1.0)
    if abs(sat - 1.0) > 1e-3:
        gray = cv2.cvtColor(f.astype(np.float32), cv2.COLOR_BGR2GRAY)[..., None]
        f = np.clip(gray + (f - gray) * sat, 0.0, 1.0).astype(np.float32)

    sh_amt = float(g_cfg.get("sharpen", 0.25))
    if sh_amt > 0:
        blur = cv2.GaussianBlur(f, (0, 0), 1.0)
        f = np.clip(f + (f - blur) * sh_amt, 0.0, 1.0)

    vig = float(g_cfg.get("vignette", 0.20))
    if vig > 0:
        yy, xx = np.ogrid[:h, :w]
        r2 = ((xx - w / 2.0) / (w / 2.0)) ** 2 + ((yy - h / 2.0) / (h / 2.0)) ** 2
        vmask = np.clip(1.0 - vig * np.clip(r2 - 0.45, 0.0, 1.5), 0.55, 1.0).astype(np.float32)
        f = f * vmask[..., None]

    bz = float(preset.get("audio_sync", {}).get("beat_zoom", 0.0))
    if bz > 0 and beat > 0.15:
        z = 1.0 + bz * beat
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), 0.0, z)
        f = cv2.warpAffine(f, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)

    # Custom animated borders sit cleanly on top of zoom!
    f = apply_custom_border(f, preset.get("border"), beat, frame_idx)
    return f


def interpolate_presets(p_a: dict, p_b: dict, alpha: float) -> dict:
    """Smoothly interpolate numeric & RGB parameters between two JSON presets (0.0=A -> 1.0=B)."""
    t = float(np.clip(alpha, 0.0, 1.0))
    if t <= 0.0:
        return p_a
    if t >= 1.0:
        return p_b
    out = {}
    keys = set(p_a.keys()) | set(p_b.keys())
    for k in keys:
        va, vb = p_a.get(k), p_b.get(k)
        if isinstance(va, dict) and isinstance(vb, dict):
            out[k] = interpolate_presets(va, vb, t)
        elif isinstance(va, list) and isinstance(vb, list) and len(va) == len(vb) and all(isinstance(x, (int, float)) for x in va + vb):
            out[k] = [int(round(a * (1.0 - t) + b * t)) if isinstance(a, int) and isinstance(b, int) else round(a * (1.0 - t) + b * t, 4) for a, b in zip(va, vb)]
        elif isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
            val = va * (1.0 - t) + vb * t
            out[k] = int(round(val)) if isinstance(va, int) and isinstance(vb, int) else round(val, 4)
        else:
            out[k] = vb if t >= 0.5 and vb is not None else (va if va is not None else vb)
    return out


def apply_region_mask_blend(edited_u8: np.ndarray, orig_u8: np.ndarray, region_cfg: dict, custom_region_img=None) -> np.ndarray:
    """
    Spatial Region-Control Blend: selectively apply edits inside a chosen zone or painted mask PNG
    (white=keep edit, black=restore 100% original) with smooth feathering!
    """
    if custom_region_img is None and (not region_cfg or not region_cfg.get("enabled", False)):
        return edited_u8
    h, w = edited_u8.shape[:2]
    if custom_region_img is not None:
        rm = cv2.resize(custom_region_img, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    else:
        mode = region_cfg.get("mode", "full")
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        if mode == "upper_body":
            rm = np.clip((0.68 - yy) / 0.22, 0.0, 1.0) * np.ones((1, w), np.float32)
        elif mode == "lower_body":
            rm = np.clip((yy - 0.36) / 0.22, 0.0, 1.0) * np.ones((1, w), np.float32)
        elif mode == "center_spotlight":
            r2 = ((xx - 0.5) / 0.42) ** 2 + ((yy - 0.48) / 0.46) ** 2
            rm = np.clip(1.25 - r2, 0.0, 1.0)
        elif mode == "left_half":
            rm = np.clip((0.55 - xx) / 0.12, 0.0, 1.0) * np.ones((h, 1), np.float32)
        elif mode == "right_half":
            rm = np.clip((xx - 0.45) / 0.12, 0.0, 1.0) * np.ones((h, 1), np.float32)
        else:
            return edited_u8
    fpx = int((region_cfg or {}).get("feather_px", 15))
    if fpx > 0:
        fk = (fpx * 2 + 1) | 1
        rm = cv2.GaussianBlur(rm, (fk, fk), 0)
    m = np.clip(rm, 0.0, 1.0)[..., None]
    out = orig_u8.astype(np.float32) * (1.0 - m) + edited_u8.astype(np.float32) * m
    return np.uint8(np.clip(out, 0, 255))


def render_video(args):
    preset = json.loads(Path(args.preset).read_text(encoding="utf-8"))
    preset_b = json.loads(Path(args.preset_b).read_text(encoding="utf-8")) if getattr(args, "preset_b", "") else None
    backend_name = args.backend or preset.get("backend", "human_pro")
    backend = HumanProBackend() if backend_name == "human_pro" else UniversalDepthBackend()
    custom_bg = cv2.imread(args.bg_image) if args.bg_image and os.path.exists(args.bg_image) else None
    custom_region = cv2.imread(args.region_mask, cv2.IMREAD_GRAYSCALE) if getattr(args, "region_mask", "") and os.path.exists(args.region_mask) else None

    cap = cv2.VideoCapture(str(args.input))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {args.input}")
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    out_fps = float(args.fps or min(24.0, src_fps))
    step = max(1, int(round(src_fps / out_fps)))
    start_f = int(round(args.start * src_fps))
    n_frames = int(round(args.duration * out_fps))
    if total_src > 0:
        n_frames = min(n_frames, max(1, (total_src - start_f) // step))

    crop_mode = args.crop or preset.get("crop", "none")
    if crop_mode == "center_9x16" and src_w > src_h:
        cw = int(round(src_h * 9.0 / 16.0))
        x0 = (src_w - cw) // 2
        proc_w, proc_h = cw, src_h
    else:
        x0, proc_w, proc_h = 0, src_w, src_h

    # Cap resolution cleanly for fast CPU iteration without losing crisp detail
    max_h = int(args.max_height)
    if proc_h > max_h:
        sc = max_h / proc_h
        proc_w = int(round(proc_w * sc))
        proc_h = max_h
    if args.side_by_side and proc_w > 640:
        sc = 640.0 / proc_w
        proc_w = 640
        proc_h = int(round(proc_h * sc))
    proc_w = max(2, proc_w & ~1)
    proc_h = max(2, proc_h & ~1)

    out_w = proc_w * 2 if args.side_by_side else proc_w
    out_h = proc_h

    beat_env = extract_beat_envelope(args.audio, out_fps, n_frames, args.audio_start)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_vid = out_path.with_suffix(".tmp_novid.mp4")

    ff = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{out_w}x{out_h}", "-r", f"{out_fps:.3f}", "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
        str(tmp_vid)
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    cap.set(cv2.CAP_PROP_POS_FRAMES, start_f)
    t0 = time.time()
    rendered = 0
    stride = max(1, int(args.mask_stride))
    for i in range(n_frames):
        ok, frame = cap.read()
        if not ok or frame is None:
            break
        for _ in range(step - 1):
            cap.grab()
        if x0 > 0:
            frame = frame[:, x0:x0 + int(round(src_h * 9.0 / 16.0))]
        if frame.shape[1] != proc_w or frame.shape[0] != proc_h:
            frame = cv2.resize(frame, (proc_w, proc_h), interpolation=cv2.INTER_AREA)

        reuse = (i % stride != 0) and (i > 0)
        # Support smooth temporal morphing between Preset A <-> Preset B or Original -> Edit!
        active_preset = preset
        morph_mode = getattr(args, "morph", "none")
        if preset_b is not None and morph_mode in ("sweep", "pingpong", "beat"):
            if morph_mode == "sweep":
                m_t = i / max(1, n_frames - 1)
            elif morph_mode == "pingpong":
                m_t = 0.5 - 0.5 * math.cos(2.0 * math.pi * i / max(1, n_frames - 1))
            else:
                m_t = float(beat_env[i])
            active_preset = interpolate_presets(preset, preset_b, m_t)

        if backend_name == "human_pro":
            layers = backend.extract_layers(frame, ema_alpha=float(active_preset.get("ema_alpha", 0.68)), reuse_if_possible=reuse)
            styled = apply_human_pro_preset(frame, layers, active_preset, float(beat_env[i]), i, custom_bg_img=custom_bg)
        else:
            layers = backend.extract_layers(frame, fg_depth_thresh=float(active_preset.get("fg_depth_thresh", 0.40)), ema_alpha=float(active_preset.get("ema_alpha", 0.68)), reuse_if_possible=reuse)
            styled = apply_universal_preset(frame, layers, active_preset, float(beat_env[i]), i, custom_bg_img=custom_bg)

        if morph_mode == "original_to_edit":
            ramp = min(1.0, (i / max(1, n_frames * 0.45)))
            styled = np.uint8(np.clip(frame.astype(np.float32) * (1.0 - ramp) + styled.astype(np.float32) * ramp, 0, 255))

        styled = apply_region_mask_blend(styled, frame, active_preset.get("region_paint"), custom_region_img=custom_region)

        if args.side_by_side:
            comp = np.hstack([frame, styled])
            cv2.rectangle(comp, (0, 0), (out_w, 32), (8, 14, 22), -1)
            cv2.putText(comp, "ORIGINAL", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (235, 245, 250), 1, cv2.LINE_AA)
            cv2.putText(comp, f"{preset.get('name', Path(args.preset).stem)[:34]}", (proc_w + 10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (110, 245, 210), 1, cv2.LINE_AA)
            cv2.line(comp, (proc_w, 0), (proc_w, out_h), (80, 220, 200), 2)
            ff.stdin.write(comp.tobytes())
        else:
            ff.stdin.write(styled.tobytes())
        rendered += 1
        if rendered % 45 == 0:
            print(f"  [{out_path.name}] {rendered}/{n_frames} frames ({time.time()-t0:.1f}s)", flush=True)

    ff.stdin.close()
    ff.wait()
    cap.release()
    backend.close()

    if args.audio and os.path.exists(args.audio):
        dur_s = rendered / out_fps
        subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_vid),
            "-ss", f"{args.audio_start:.3f}", "-t", f"{dur_s:.3f}", "-i", str(args.audio),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tmp_vid.unlink(missing_ok=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_vid), "-c:v", "copy", "-movflags", "+faststart", str(out_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tmp_vid.unlink(missing_ok=True)

    print(f"Rendered {rendered} frames ({out_w}x{out_h} @ {out_fps:.1f}fps) in {time.time()-t0:.1f}s -> {out_path} ({out_path.stat().st_size/1e6:.2f} MB)", flush=True)


def extract_openpose(args):
    """Extract MediaPipe 33-joint Pose + 42-joint Hands + 478pt Face -> OpenPose Neon Video + 3D Motion JSON!"""
    import mediapipe as mp
    V = mp.tasks.vision
    pose = V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_POSE)),
        running_mode=V.RunningMode.IMAGE, num_poses=1
    ))
    hand = V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_HAND)),
        running_mode=V.RunningMode.IMAGE, num_hands=2
    ))
    face = V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_FACE)),
        running_mode=V.RunningMode.IMAGE, num_faces=1
    ))

    cap = cv2.VideoCapture(str(args.input))
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_fps = float(args.fps or 24.0)
    step = max(1, int(round(src_fps / out_fps)))
    start_f = int(round(args.start * src_fps))
    n_frames = int(round(args.duration * out_fps))

    if args.crop == "center_9x16" and src_w > src_h:
        cw = int(round(src_h * 9.0 / 16.0))
        x0 = (src_w - cw) // 2
        proc_w, proc_h = cw, src_h
    else:
        x0, proc_w, proc_h = 0, src_w, src_h

    if proc_h > 640:
        sc = 640.0 / proc_h
        proc_w = int(round(proc_w * sc)) & ~1
        proc_h = 640
    out_w, out_h = proc_w * 2, proc_h

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_vid = out_path.with_suffix(".tmp_novid.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{out_w}x{out_h}", "-r", f"{out_fps:.3f}", "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        str(tmp_vid)
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    motion_frames = []
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_f)
    t0 = time.time()
    for i in range(n_frames):
        ok, frame = cap.read()
        if not ok or frame is None:
            break
        for _ in range(step - 1):
            cap.grab()
        if x0 > 0:
            frame = frame[:, x0:x0 + int(round(src_h * 9.0 / 16.0))]
        frame = cv2.resize(frame, (proc_w, proc_h), interpolation=cv2.INTER_AREA)

        rgb = np.ascontiguousarray(frame[:, :, ::-1])
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        pres = pose.detect(mp_img)
        hres = hand.detect(mp_img)
        fres = face.detect(mp_img)

        # Dark cyber-grid OpenPose skeleton canvas
        sk = np.full((proc_h, proc_w, 3), (12, 10, 18), dtype=np.uint8)
        for gy in range(0, proc_h, 32):
            cv2.line(sk, (0, gy), (proc_w, gy), (26, 22, 42), 1)
        for gx in range(0, proc_w, 32):
            cv2.line(sk, (gx, 0), (gx, proc_h), (26, 22, 42), 1)

        rec = {"t": round(i / out_fps, 3), "pose": []}
        if pres.pose_landmarks:
            lms = pres.pose_landmarks[0]
            pts = [(int(lm.x * proc_w), int(lm.y * proc_h)) for lm in lms]
            rec["pose"] = [[round(lm.x, 4), round(lm.y, 4), round(lm.z, 4)] for lm in lms]
            for a, b, col in POSE_BONES:
                cv2.line(sk, pts[a], pts[b], col, 4, cv2.LINE_AA)
            for idx_p in [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]:
                cv2.circle(sk, pts[idx_p], 5, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(sk, pts[idx_p], 7, (90, 240, 220), 1, cv2.LINE_AA)

        if hres.hand_landmarks:
            for hlms in hres.hand_landmarks:
                hpts = [(int(lm.x * proc_w), int(lm.y * proc_h)) for lm in hlms]
                for a, b in HAND_BONES:
                    cv2.line(sk, hpts[a], hpts[b], (80, 255, 180), 2, cv2.LINE_AA)
                for hp in hpts:
                    cv2.circle(sk, hp, 2, (255, 240, 120), -1, cv2.LINE_AA)

        if fres.face_landmarks:
            flms = fres.face_landmarks[0]
            fpts = np.array([(int(lm.x * proc_w), int(lm.y * proc_h)) for lm in flms], np.int32)
            cv2.polylines(sk, [fpts[FACE_OVAL]], True, (240, 120, 255), 1, cv2.LINE_AA)
            cv2.polylines(sk, [fpts[LEFT_EYE]], True, (90, 250, 255), 1, cv2.LINE_AA)
            cv2.polylines(sk, [fpts[RIGHT_EYE]], True, (90, 250, 255), 1, cv2.LINE_AA)
            cv2.polylines(sk, [fpts[LIPS_OUTER]], True, (255, 85, 160), 2, cv2.LINE_AA)

        # Neon bloom on skeleton!
        glow = cv2.GaussianBlur(sk, (11, 11), 0)
        sk = np.clip(sk.astype(np.int32) + glow.astype(np.int32) * 7 // 10, 0, 255).astype(np.uint8)
        motion_frames.append(rec)

        comp = np.hstack([frame, sk])
        cv2.rectangle(comp, (0, 0), (out_w, 32), (8, 14, 22), -1)
        cv2.putText(comp, "SOURCE DANCE VIDEO", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (235, 245, 250), 1, cv2.LINE_AA)
        cv2.putText(comp, "OPENPOSE 3D RIG + 42-HAND + 478-FACE", (proc_w + 10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 250, 220), 1, cv2.LINE_AA)
        cv2.line(comp, (proc_w, 0), (proc_w, out_h), (80, 220, 200), 2)
        ff.stdin.write(comp.tobytes())

    ff.stdin.close()
    ff.wait()
    cap.release()
    pose.close()
    hand.close()
    face.close()

    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps({"fps": out_fps, "frames": motion_frames}), encoding="utf-8")

    if args.audio and os.path.exists(args.audio):
        dur_s = len(motion_frames) / out_fps
        subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_vid),
            "-ss", f"{args.audio_start:.3f}", "-t", f"{dur_s:.3f}", "-i", str(args.audio),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tmp_vid.unlink(missing_ok=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", str(tmp_vid), "-c:v", "copy", "-movflags", "+faststart", str(out_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tmp_vid.unlink(missing_ok=True)

    print(f"OpenPose extracted {len(motion_frames)} frames in {time.time()-t0:.1f}s -> {out_path} + {args.json_out}", flush=True)


def compare_presets(args):
    """Render a high-res contact sheet comparing Original + N presets on a target video frame."""
    cap = cv2.VideoCapture(str(args.input))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(args.time * fps)))
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise RuntimeError(f"Could not read frame at {args.time}s from {args.input}")

    if args.crop == "center_9x16" and frame.shape[1] > frame.shape[0]:
        cw = int(round(frame.shape[0] * 9.0 / 16.0))
        x0 = (frame.shape[1] - cw) // 2
        frame = frame[:, x0:x0 + cw]

    custom_bg = cv2.imread(args.bg_image) if getattr(args, "bg_image", "") and os.path.exists(args.bg_image) else None
    cache = {}
    tiles = [("00 · ORIGINAL INPUT", Path(args.input).name, frame)]
    for ppath in args.presets:
        preset = json.loads(Path(ppath).read_text(encoding="utf-8"))
        bname = preset.get("backend", "human_pro")
        if bname not in cache:
            b = HumanProBackend() if bname == "human_pro" else UniversalDepthBackend()
            if bname == "human_pro":
                cache[bname] = b.extract_layers(frame, ema_alpha=1.0)
            else:
                cache[bname] = b.extract_layers(frame, fg_depth_thresh=float(preset.get("fg_depth_thresh", 0.40)), ema_alpha=1.0)
            b.close()
        if bname == "human_pro":
            out = apply_human_pro_preset(frame, cache[bname], preset, beat=0.85, frame_idx=42, custom_bg_img=custom_bg)
        else:
            out = apply_universal_preset(frame, cache[bname], preset, beat=0.85, frame_idx=42, custom_bg_img=custom_bg)
        tiles.append((preset.get("name", Path(ppath).stem), preset.get("subtitle", ""), out))

    h, w = frame.shape[:2]
    is_portrait = h > w
    cols = min(len(tiles), 3 if is_portrait else 2)
    rows = math.ceil(len(tiles) / cols)
    tw = 360 if is_portrait else 640
    th = int(round(tw * h / w))
    pad, hdr, lbl = 16, 86, 52
    W_tot = pad + cols * (tw + pad)
    H_tot = hdr + rows * (th + lbl + pad) + pad
    canvas = Image.new("RGB", (W_tot, H_tot), "#071019")
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 16), args.title or "OmniLayer Studio v2.0 · Multi-Preset Comparison", font=get_font(24, True), fill="#f3f7fa")
    draw.text((pad, 52), f"Source: {Path(args.input).name} @ {args.time:.2f}s  |  OmniLayer v2.0 Standardized Creative Mutation Engine", font=get_font(13, False), fill="#6ae0cf")
    ft, fs = get_font(14, True), get_font(12, False)

    def fit_text(txt, font, max_w):
        if draw.textlength(txt, font=font) <= max_w:
            return txt
        while len(txt) > 4 and draw.textlength(txt + "…", font=font) > max_w:
            txt = txt[:-1]
        return txt.rstrip() + "…"

    for idx, (name, sub, bgr) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = hdr + r * (th + lbl + pad)
        rgb = cv2.cvtColor(cv2.resize(bgr, (tw, th), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        canvas.paste(Image.fromarray(rgb), (x, y))
        draw.rectangle([x, y + th, x + tw, y + th + lbl], fill="#0f1e2e")
        draw.text((x + 8, y + th + 7), fit_text(name, ft, tw - 16), font=ft, fill="#ffffff")
        draw.text((x + 8, y + th + 28), fit_text(sub, fs, tw - 16), font=fs, fill="#8ab5c9")

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_p, quality=93)
    print(f"Saved comparison grid ({len(tiles)} tiles, {W_tot}x{H_tot}) -> {out_p}", flush=True)


def main():
    ap = argparse.ArgumentParser(description="OmniLayer Studio v2.0 — Standardized Multi-Layer Video & FX Engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="Render a stylized posting-ready video or side-by-side comparison")
    r.add_argument("--input", required=True)
    r.add_argument("--preset", required=True)
    r.add_argument("--preset-b", default="", help="Optional second preset for temporal morphing (--morph sweep|pingpong|beat)")
    r.add_argument("--morph", default="none", choices=["none", "sweep", "pingpong", "beat", "original_to_edit"])
    r.add_argument("--region-mask", default="", help="Optional grayscale mask PNG (white=apply edit, black=keep 100%% original)")
    r.add_argument("--out", required=True)
    r.add_argument("--audio", default="")
    r.add_argument("--audio-start", type=float, default=0.0)
    r.add_argument("--bg-image", default="")
    r.add_argument("--start", type=float, default=0.0)
    r.add_argument("--duration", type=float, default=6.0)
    r.add_argument("--fps", type=float, default=24.0)
    r.add_argument("--max-height", type=int, default=640)
    r.add_argument("--mask-stride", type=int, default=2)
    r.add_argument("--backend", default="")
    r.add_argument("--crop", default="")
    r.add_argument("--side-by-side", action="store_true")

    c = sub.add_parser("compare", help="Generate multi-preset visual comparison grid for a video frame")
    c.add_argument("--input", required=True)
    c.add_argument("--presets", nargs="+", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--bg-image", default="")
    c.add_argument("--time", type=float, default=5.0)
    c.add_argument("--crop", default="")
    c.add_argument("--title", default="")

    op = sub.add_parser("openpose", help="Extract OpenPose 33-joint + 42-hand + 478-face skeleton video & 3D motion JSON")
    op.add_argument("--input", required=True)
    op.add_argument("--out", required=True)
    op.add_argument("--json-out", default="")
    op.add_argument("--audio", default="")
    op.add_argument("--audio-start", type=float, default=0.0)
    op.add_argument("--start", type=float, default=0.0)
    op.add_argument("--duration", type=float, default=6.0)
    op.add_argument("--fps", type=float, default=24.0)
    op.add_argument("--crop", default="")

    args = ap.parse_args()
    if args.cmd == "render":
        render_video(args)
    elif args.cmd == "compare":
        compare_presets(args)
    elif args.cmd == "openpose":
        extract_openpose(args)


if __name__ == "__main__":
    main()
