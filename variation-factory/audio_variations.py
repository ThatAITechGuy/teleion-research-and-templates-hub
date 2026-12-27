#!/usr/bin/env python3
"""
12-Genre Multi-Layer Procedural Audio Variation Factory.

Features:
  - 12 distinct genre/mood presets loaded from recipes/audio_12_genres.json
  - 6 hot-injectable audio sublayers:
      subharmonic_grit, tape_wow_flutter, octave_ghost_cowbell,
      vinyl_rain_bed, stereo_shimmer, sidechain_pump
  - Deterministic mutate_recipe() and crossbreed_recipes() genetic operators
  - Pure NumPy DSP + stdlib wave (with zero-dependency Python stdlib fallback)
  - Full acoustic verification metrics:
      BPM, RMS dBFS, Peak dBFS, Crest Factor, Spectral Centroid (Hz),
      Sub-Mono Correlation (<140 Hz), Stereo Width, and WAV SHA-256 digest
"""

from __future__ import annotations

import argparse
import array
import cmath
import copy
import hashlib
import io
import json
import math
import random
import struct
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import numpy as np  # type: ignore

    HAS_NUMPY = True
except ImportError:  # pragma: no cover - exercised when running without numpy
    np = None
    HAS_NUMPY = False

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_RECIPES_PATH = ROOT_DIR / "recipes" / "audio_12_genres.json"
DEFAULT_SR = 22050
DEFAULT_DURATION_S = 4.5
TWO_PI = 2.0 * math.pi

SUBLAYER_NAMES: Tuple[str, ...] = (
    "subharmonic_grit",
    "tape_wow_flutter",
    "octave_ghost_cowbell",
    "vinyl_rain_bed",
    "stereo_shimmer",
    "sidechain_pump",
)


def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


def load_recipe_bundle(path: Optional[Path | str] = None) -> Dict[str, Any]:
    recipe_path = Path(path) if path else DEFAULT_RECIPES_PATH
    with recipe_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_presets(path: Optional[Path | str] = None) -> Dict[str, Dict[str, Any]]:
    bundle = load_recipe_bundle(path)
    return {p["id"]: p for p in bundle["presets"]}


def list_preset_ids(path: Optional[Path | str] = None) -> List[str]:
    bundle = load_recipe_bundle(path)
    return [p["id"] for p in bundle["presets"]]


def get_sublayer_catalog(path: Optional[Path | str] = None) -> Dict[str, Dict[str, Any]]:
    bundle = load_recipe_bundle(path)
    return bundle["sublayers"]


def inject_sublayers(
    recipe: Dict[str, Any],
    add: Optional[Sequence[str]] = None,
    remove: Optional[Sequence[str]] = None,
    replace: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Return a copy of recipe with updated hot-injectable audio sublayers."""
    out = copy.deepcopy(recipe)
    if replace is not None:
        current = []
        for name in replace:
            if name not in SUBLAYER_NAMES:
                raise ValueError(f"Unknown sublayer '{name}'. Valid: {', '.join(SUBLAYER_NAMES)}")
            if name not in current:
                current.append(name)
    else:
        current = list(out.get("default_sublayers", []))
        for name in add or []:
            if name not in SUBLAYER_NAMES:
                raise ValueError(f"Unknown sublayer '{name}'. Valid: {', '.join(SUBLAYER_NAMES)}")
            if name not in current:
                current.append(name)
        for name in remove or []:
            if name in current:
                current.remove(name)
    out["default_sublayers"] = current
    return out


def mutate_recipe(
    recipe: Dict[str, Any],
    seed: int = 42,
    intensity: float = 0.25,
) -> Dict[str, Any]:
    """Deterministically mutate continuous DSP parameters, gains, and patterns."""
    rng = random.Random(seed)
    scale = max(0.05, min(1.0, float(intensity)))
    child = copy.deepcopy(recipe)

    def _jitter(val: float, lo: float, hi: float, frac: float) -> float:
        delta = (hi - lo) * frac * scale * rng.uniform(-1.0, 1.0)
        return round(max(lo, min(hi, val + delta)), 3)

    child["bpm"] = _jitter(float(child["bpm"]), 66.0, 162.0, 0.22)
    child["swing"] = _jitter(float(child.get("swing", 0.0)), 0.0, 0.28, 0.45)
    child["distortion"] = _jitter(float(child.get("distortion", 2.0)), 1.0, 4.8, 0.40)
    child["lp_cutoff_hz"] = _jitter(float(child.get("lp_cutoff_hz", 5500.0)), 2200.0, 9600.0, 0.35)
    child["stereo_width"] = _jitter(float(child.get("stereo_width", 0.6)), 0.15, 0.98, 0.35)
    child["reverb_mix"] = _jitter(float(child.get("reverb_mix", 0.22)), 0.05, 0.65, 0.35)

    if rng.random() < 0.6 * scale + 0.2:
        shift = rng.choice([-3, -2, -1, 1, 2, 3])
        child["root_midi"] = max(31, min(48, int(child["root_midi"]) + shift))

    gains = child.get("stem_gains", {})
    for k in list(gains.keys()):
        gains[k] = _jitter(float(gains[k]), 0.15, 1.2, 0.35)
    child["stem_gains"] = gains

    # Mutate 1-2 steps in lead or hat pattern while preserving musical groove
    hats = list(child["hat_pattern"])
    for idx in rng.sample(range(len(hats)), k=max(1, int(round(3 * scale)))):
        hats[idx] = round(max(0.0, min(1.0, float(hats[idx]) + rng.uniform(-0.35, 0.35))), 2)
    child["hat_pattern"] = hats

    lead = list(child["lead_pattern"])
    non_null = [i for i, v in enumerate(lead) if v is not None]
    if non_null:
        pick = rng.choice(non_null)
        lead[pick] = int(lead[pick]) + rng.choice([-2, 2, 3, 5, 7])
    child["lead_pattern"] = lead

    # Optionally flip one sublayer at higher intensity
    subs = list(child.get("default_sublayers", []))
    if rng.random() < 0.35 + 0.4 * scale:
        cand = rng.choice(SUBLAYER_NAMES)
        if cand in subs and len(subs) > 1:
            subs.remove(cand)
        elif cand not in subs:
            subs.append(cand)
    child["default_sublayers"] = subs

    base_id = recipe.get("id", "custom")
    child["id"] = f"{base_id}_mut_s{seed}"
    child["name"] = f"{recipe.get('name', base_id)} (Mutated #{seed})"
    child["lineage"] = {
        "operation": "mutate",
        "parent": base_id,
        "seed": seed,
        "intensity": round(scale, 3),
    }
    return child


def crossbreed_recipes(
    recipe_a: Dict[str, Any],
    recipe_b: Dict[str, Any],
    ratio: float = 0.5,
    seed: int = 42,
) -> Dict[str, Any]:
    """Genetically crossbreed two genre recipes with deterministic ratio blending."""
    rng = random.Random(seed)
    w = max(0.0, min(1.0, float(ratio)))
    inv = 1.0 - w
    child = copy.deepcopy(recipe_a if w <= 0.5 else recipe_b)

    def _blend(key: str, digits: int = 3) -> float:
        return round(float(recipe_a[key]) * inv + float(recipe_b[key]) * w, digits)

    child["bpm"] = _blend("bpm", 2)
    child["swing"] = _blend("swing", 3)
    child["distortion"] = _blend("distortion", 3)
    child["lp_cutoff_hz"] = _blend("lp_cutoff_hz", 1)
    child["stereo_width"] = _blend("stereo_width", 3)
    child["reverb_mix"] = _blend("reverb_mix", 3)
    child["root_midi"] = int(round(int(recipe_a["root_midi"]) * inv + int(recipe_b["root_midi"]) * w))

    # Blend stem gains
    gains = {}
    all_stems = sorted(set(recipe_a["stem_gains"]) | set(recipe_b["stem_gains"]))
    for s in all_stems:
        ga = float(recipe_a["stem_gains"].get(s, 0.5))
        gb = float(recipe_b["stem_gains"].get(s, 0.5))
        gains[s] = round(ga * inv + gb * w, 3)
    child["stem_gains"] = gains

    # Rhythm/melody crossover: drums lean A when w<0.5 else interleaved; melody blends B
    child["kick_pattern"] = [
        round(float(a) * inv + float(b) * w, 2) if (a > 0 and b > 0) else (a if rng.random() >= w else b)
        for a, b in zip(recipe_a["kick_pattern"], recipe_b["kick_pattern"])
    ]
    child["snare_pattern"] = [
        a if rng.random() >= w else b
        for a, b in zip(recipe_a["snare_pattern"], recipe_b["snare_pattern"])
    ]
    child["hat_pattern"] = [
        round(float(a) * inv + float(b) * w, 2)
        for a, b in zip(recipe_a["hat_pattern"], recipe_b["hat_pattern"])
    ]
    child["bass_pattern"] = [
        a if (i % 2 == 0 and w < 0.65) or b is None else b
        for i, (a, b) in enumerate(zip(recipe_a["bass_pattern"], recipe_b["bass_pattern"]))
    ]
    child["lead_pattern"] = [
        b if (i >= 8 and b is not None) or (w >= 0.5 and b is not None) else a
        for i, (a, b) in enumerate(zip(recipe_a["lead_pattern"], recipe_b["lead_pattern"]))
    ]

    # Voice selection from dominant parents
    child["bass_voice"] = recipe_a["bass_voice"] if w <= 0.5 else recipe_b["bass_voice"]
    child["lead_voice"] = recipe_b["lead_voice"] if w >= 0.35 else recipe_a["lead_voice"]

    # Union sublayers (deduped, capped at 4 for headroom clarity)
    merged_subs: List[str] = []
    for s in list(recipe_a.get("default_sublayers", [])) + list(recipe_b.get("default_sublayers", [])):
        if s in SUBLAYER_NAMES and s not in merged_subs:
            merged_subs.append(s)
    child["default_sublayers"] = merged_subs[:4]

    id_a = recipe_a.get("id", "a")
    id_b = recipe_b.get("id", "b")
    pct = int(round(w * 100))
    child["id"] = f"hybrid_{id_a}_x_{id_b}_{pct}"
    child["name"] = f"{recipe_a.get('name', id_a)} x {recipe_b.get('name', id_b)} ({100 - pct}/{pct})"
    child["genre"] = f"{recipe_a.get('genre', 'A')} / {recipe_b.get('genre', 'B')} Hybrid"
    child["lineage"] = {
        "operation": "crossbreed",
        "parent_a": id_a,
        "parent_b": id_b,
        "ratio": round(w, 3),
        "seed": seed,
    }
    return child


# =============================================================================
# Vectorized NumPy DSP Synthesis Engine
# =============================================================================

def _one_pole_lp_np(x: "np.ndarray", cutoff_hz: float, sr: int) -> "np.ndarray":
    alpha = 1.0 - math.exp(-TWO_PI * max(20.0, min(cutoff_hz, sr * 0.45)) / sr)
    # Fast exponential smoothing via block-exact FFT filter approximation for lowpass
    n = x.shape[0]
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    # 1-pole magnitude + smooth phase lowpass transfer H(jw) = 1 / (1 + j*(f/fc))
    fc = max(20.0, float(cutoff_hz))
    h = 1.0 / (1.0 + 1j * (freqs / fc))
    if x.ndim == 1:
        return np.fft.irfft(np.fft.rfft(x) * h, n=n).astype(np.float64)
    out = np.empty_like(x, dtype=np.float64)
    for ch in range(x.shape[1]):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch]) * h, n=n)
    _ = alpha
    return out


def _synthesize_numpy(
    recipe: Dict[str, Any],
    duration_s: float,
    sr: int,
    seed: int,
) -> "np.ndarray":
    n_samples = int(round(duration_s * sr))
    rng = np.random.default_rng(seed)

    bpm = float(recipe["bpm"])
    swing = float(recipe.get("swing", 0.0))
    root_midi = int(recipe.get("root_midi", 38))
    distortion = float(recipe.get("distortion", 2.0))
    lp_cutoff = float(recipe.get("lp_cutoff_hz", 5800.0))
    stereo_width = float(recipe.get("stereo_width", 0.6))
    reverb_mix = float(recipe.get("reverb_mix", 0.22))
    lead_voice = str(recipe.get("lead_voice", "cowbell"))
    bass_voice = str(recipe.get("bass_voice", "808_sub"))
    gains = recipe.get("stem_gains", {})
    sublayers = set(recipe.get("default_sublayers", []))

    step_s = 60.0 / bpm / 4.0  # 16th-note duration
    total_steps = int(math.ceil(duration_s / step_s)) + 2

    kick_bus = np.zeros(n_samples, dtype=np.float64)
    snare_bus = np.zeros((n_samples, 2), dtype=np.float64)
    hat_bus = np.zeros((n_samples, 2), dtype=np.float64)
    bass_mono = np.zeros(n_samples, dtype=np.float64)
    bass_mid_stereo = np.zeros((n_samples, 2), dtype=np.float64)
    lead_bus = np.zeros((n_samples, 2), dtype=np.float64)
    pad_bus = np.zeros((n_samples, 2), dtype=np.float64)
    kick_env = np.zeros(n_samples, dtype=np.float64)

    kick_pat = recipe["kick_pattern"]
    snare_pat = recipe["snare_pattern"]
    hat_pat = recipe["hat_pattern"]
    bass_pat = recipe["bass_pattern"]
    lead_pat = recipe["lead_pattern"]

    def _step_start(idx: int) -> int:
        t0 = idx * step_s
        if idx % 2 == 1:
            t0 += swing * step_s * 0.5
        return int(round(t0 * sr))

    # 1. Step-sequenced Drums, Bass, and Lead
    for step_idx in range(total_steps):
        pos = _step_start(step_idx)
        if pos >= n_samples:
            break
        s16 = step_idx % 16

        # --- KICK ---
        k_vel = float(kick_pat[s16])
        if k_vel > 0.0:
            k_len = min(int(0.24 * sr), n_samples - pos)
            if k_len > 4:
                t = np.arange(k_len, dtype=np.float64) / sr
                f0 = 155.0 + 35.0 * k_vel
                f_end = 42.0 if bass_voice != "warm_sine" else 48.0
                # Exact integral of exponential pitch sweep
                tau = 0.032
                phase = TWO_PI * (f_end * t + (f0 - f_end) * tau * (1.0 - np.exp(-t / tau)))
                env = np.exp(-t / 0.085) * (1.0 - np.exp(-t / 0.0015))
                click = np.exp(-t / 0.004) * np.sin(TWO_PI * 1900.0 * t) * 0.25
                sig = np.tanh((np.sin(phase) * env + click) * (1.1 + 0.35 * distortion)) * k_vel
                kick_bus[pos : pos + k_len] += sig
                # Sidechain ducking trigger envelope
                sc_len = min(int(0.22 * sr), n_samples - pos)
                t_sc = np.arange(sc_len, dtype=np.float64) / sr
                kick_env[pos : pos + sc_len] = np.maximum(
                    kick_env[pos : pos + sc_len],
                    k_vel * np.exp(-t_sc / 0.11),
                )

        # --- SNARE / CLAP ---
        sn_vel = float(snare_pat[s16])
        if sn_vel > 0.0:
            sn_len = min(int((0.18 + 0.14 * reverb_mix) * sr), n_samples - pos)
            if sn_len > 4:
                t = np.arange(sn_len, dtype=np.float64) / sr
                body = np.sin(TWO_PI * (185.0 * np.exp(-t / 0.05) + 125.0) * t) * np.exp(-t / 0.055)
                noise_l = rng.standard_normal(sn_len) * np.exp(-t / (0.075 + 0.06 * reverb_mix))
                noise_r = rng.standard_normal(sn_len) * np.exp(-t / (0.075 + 0.06 * reverb_mix))
                # High-pass snare noise mildly via first-difference mix
                noise_l = noise_l - 0.65 * np.roll(noise_l, 1)
                noise_r = noise_r - 0.65 * np.roll(noise_r, 1)
                snare_bus[pos : pos + sn_len, 0] += sn_vel * (0.55 * body + 0.65 * noise_l)
                snare_bus[pos : pos + sn_len, 1] += sn_vel * (0.55 * body + 0.65 * noise_r)

        # --- HI-HATS ---
        h_vel = float(hat_pat[s16])
        if h_vel > 0.0:
            h_len = min(int(0.065 * sr), n_samples - pos)
            if h_len > 4:
                t = np.arange(h_len, dtype=np.float64) / sr
                decay = 0.014 if (s16 % 4 != 2) else 0.032
                metal = (
                    np.sign(np.sin(TWO_PI * 3420.0 * t))
                    + np.sign(np.sin(TWO_PI * 4890.0 * t))
                    + np.sign(np.sin(TWO_PI * 6310.0 * t))
                ) / 3.0
                n_raw = rng.standard_normal(h_len)
                hp_n = n_raw - 0.82 * np.roll(n_raw, 1)
                sig = (0.45 * metal + 0.55 * hp_n) * np.exp(-t / decay) * h_vel
                pan = 0.5 + 0.25 * math.sin(step_idx * 1.1)
                hat_bus[pos : pos + h_len, 0] += sig * (1.0 - pan * 0.4)
                hat_bus[pos : pos + h_len, 1] += sig * (0.6 + pan * 0.4)

        # --- BASS ---
        b_semi = bass_pat[s16]
        if b_semi is not None:
            note_dur = step_s * (2.6 if bass_voice in ("808_sub", "warm_sine") else 1.45)
            b_len = min(int(note_dur * sr), n_samples - pos)
            if b_len > 4:
                t = np.arange(b_len, dtype=np.float64) / sr
                freq = midi_to_hz(root_midi + int(b_semi))
                att = 1.0 - np.exp(-t / 0.006)
                rel = np.exp(-t / max(0.09, note_dur * 0.72))
                env = att * rel
                sub = np.sin(TWO_PI * freq * t)
                if bass_voice == "808_sub":
                    grit = np.tanh((sub + 0.35 * np.sin(TWO_PI * 2.0 * freq * t)) * (1.2 + 0.5 * distortion))
                    bass_mono[pos : pos + b_len] += grit * env * 0.95
                elif bass_voice == "reese":
                    s1 = 2.0 * ((freq * 1.006 * t) % 1.0) - 1.0
                    s2 = 2.0 * ((freq * 0.994 * t) % 1.0) - 1.0
                    bass_mono[pos : pos + b_len] += sub * env * 0.85
                    bass_mid_stereo[pos : pos + b_len, 0] += np.tanh(s1 * 1.5) * env * 0.38
                    bass_mid_stereo[pos : pos + b_len, 1] += np.tanh(s2 * 1.5) * env * 0.38
                elif bass_voice == "acid_sub":
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    res = np.sin(TWO_PI * freq * (2.5 + 3.5 * np.exp(-t / 0.07)) * t)
                    bass_mono[pos : pos + b_len] += np.tanh((0.8 * sub + 0.5 * saw + 0.35 * res) * 1.8) * env
                elif bass_voice == "saw_arp":
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    bass_mono[pos : pos + b_len] += (0.65 * sub + 0.55 * saw) * env
                    bass_mid_stereo[pos : pos + b_len, 0] += saw * env * 0.25
                    bass_mid_stereo[pos : pos + b_len, 1] -= saw * env * 0.25
                else:  # warm_sine
                    bass_mono[pos : pos + b_len] += (sub + 0.18 * np.sin(TWO_PI * 2.0 * freq * t)) * env * 0.95

        # --- LEAD ---
        l_semi = lead_pat[s16]
        if l_semi is not None:
            l_dur = step_s * (3.5 if lead_voice == "drone_pad" else (2.1 if lead_voice == "rhodes" else 1.25))
            l_len = min(int(l_dur * sr), n_samples - pos)
            if l_len > 4:
                t = np.arange(l_len, dtype=np.float64) / sr
                octave_off = 24 if lead_voice in ("cowbell", "rhodes", "organ_stab") else 12
                freq = midi_to_hz(root_midi + octave_off + int(l_semi))
                pan = 0.5 + 0.32 * math.sin(step_idx * 0.7)

                if lead_voice == "cowbell":
                    sq1 = np.sign(np.sin(TWO_PI * freq * t))
                    sq2 = np.sign(np.sin(TWO_PI * freq * 1.495 * t))
                    env = (1.0 - np.exp(-t / 0.0025)) * np.exp(-t / max(0.055, l_dur * 0.45))
                    sig = np.tanh((0.62 * sq1 + 0.48 * sq2) * (1.1 + 0.35 * distortion)) * env
                    sig_l = sig * (1.0 - 0.35 * pan)
                    sig_r = sig * (0.65 + 0.35 * pan)
                elif lead_voice == "synth_saw":
                    s1 = 2.0 * ((freq * 1.005 * t) % 1.0) - 1.0
                    s2 = 2.0 * ((freq * 0.995 * t) % 1.0) - 1.0
                    s3 = 2.0 * ((freq * 2.0 * t) % 1.0) - 1.0
                    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / (l_dur * 0.65))
                    sig_l = (0.55 * s1 + 0.25 * s3) * env
                    sig_r = (0.55 * s2 + 0.25 * s3) * env
                elif lead_voice == "rhodes":
                    mod = np.sin(TWO_PI * freq * 3.0 * t) * 1.1 * np.exp(-t / 0.14)
                    carrier = np.sin(TWO_PI * freq * t + mod)
                    trem = 0.88 + 0.12 * np.sin(TWO_PI * 4.5 * t)
                    env = (1.0 - np.exp(-t / 0.005)) * np.exp(-t / (l_dur * 0.85))
                    sig_l = carrier * env * trem * (0.95 - 0.25 * pan)
                    sig_r = carrier * env * (1.0 - 0.12 * np.sin(TWO_PI * 4.5 * t)) * (0.7 + 0.25 * pan)
                elif lead_voice == "acid_303":
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    sweep = 2.0 + 6.5 * np.exp(-t / 0.065)
                    squelch = np.sin(TWO_PI * freq * sweep * t)
                    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (l_dur * 0.55))
                    sig = np.tanh((0.65 * saw + 0.55 * squelch) * (1.4 + 0.35 * distortion)) * env
                    sig_l = sig * (1.0 - 0.28 * pan)
                    sig_r = sig * (0.72 + 0.28 * pan)
                elif lead_voice == "organ_stab":
                    sig = (
                        0.60 * np.sin(TWO_PI * freq * t)
                        + 0.32 * np.sin(TWO_PI * freq * 2.0 * t)
                        + 0.20 * np.sin(TWO_PI * freq * 3.0 * t)
                        + 0.12 * np.sin(TWO_PI * freq * 4.0 * t)
                    )
                    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (l_dur * 0.42))
                    sig_l = sig * env * (1.0 - 0.3 * pan)
                    sig_r = sig * env * (0.7 + 0.3 * pan)
                else:  # drone_pad
                    env = np.sin(math.pi * np.linspace(0.0, 1.0, l_len))
                    s1 = np.sin(TWO_PI * freq * t) + 0.45 * np.sin(TWO_PI * freq * 1.5 * t)
                    s2 = np.sin(TWO_PI * freq * 1.004 * t) + 0.45 * np.sin(TWO_PI * freq * 2.0 * t)
                    sig_l = s1 * env * 0.65
                    sig_r = s2 * env * 0.65

                lead_bus[pos : pos + l_len, 0] += sig_l
                lead_bus[pos : pos + l_len, 1] += sig_r

                # Sublayer: octave_ghost_cowbell (+12 st delayed dotted-eighth ghost echo)
                if "octave_ghost_cowbell" in sublayers:
                    delay_pos = pos + int(round(step_s * 1.5 * sr))
                    if delay_pos < n_samples:
                        g_len = min(int(0.11 * sr), n_samples - delay_pos)
                        tg = np.arange(g_len, dtype=np.float64) / sr
                        gf = min(sr * 0.42, freq * 2.0)
                        gsq = 0.55 * np.sign(np.sin(TWO_PI * gf * tg)) + 0.45 * np.sign(
                            np.sin(TWO_PI * min(sr * 0.44, gf * 1.495) * tg)
                        )
                        genv = np.exp(-tg / 0.036) * 0.32
                        lead_bus[delay_pos : delay_pos + g_len, 0] += gsq * genv * (0.35 if s16 % 2 == 0 else 0.95)
                        lead_bus[delay_pos : delay_pos + g_len, 1] += gsq * genv * (0.95 if s16 % 2 == 0 else 0.35)

    # 2. Continuous Stereo Atmospheric Pad (scale chord)
    t_full = np.arange(n_samples, dtype=np.float64) / sr
    pad_intervals = [12, 15, 19, 22] if "major" not in recipe.get("scale", "") else [12, 16, 19, 23]
    lfo_l = 0.72 + 0.28 * np.sin(TWO_PI * 0.35 * t_full)
    lfo_r = 0.72 + 0.28 * np.sin(TWO_PI * 0.35 * t_full + 1.3)
    for idx_i, iv in enumerate(pad_intervals):
        pf = midi_to_hz(root_midi + iv)
        det = 1.0 + (idx_i - 1.5) * 0.0025
        pad_bus[:, 0] += np.sin(TWO_PI * pf * det * t_full) * (0.28 / len(pad_intervals))
        pad_bus[:, 1] += np.sin(TWO_PI * pf / det * t_full + 0.4 * idx_i) * (0.28 / len(pad_intervals))
    pad_bus[:, 0] *= lfo_l
    pad_bus[:, 1] *= lfo_r

    # 3. Sublayer: subharmonic_grit (mono octave-down + asymmetric harmonic saturation)
    if "subharmonic_grit" in sublayers:
        sub_f = midi_to_hz(max(24, root_midi - 12))
        sub_osc = np.sin(TWO_PI * sub_f * t_full)
        bass_env = np.minimum(1.0, np.abs(bass_mono) * 2.5)
        grit_layer = np.tanh((bass_mono * 2.2 + 0.34 * sub_osc * bass_env) + 0.12 * (bass_mono ** 2))
        bass_mono = 0.65 * bass_mono + 0.55 * grit_layer

    # 4. Sublayer: vinyl_rain_bed (deterministic stereo pink rain + sparse vinyl crackle)
    ambience_bus = np.zeros((n_samples, 2), dtype=np.float64)
    if "vinyl_rain_bed" in sublayers:
        white = rng.standard_normal((n_samples, 2))
        rain = _one_pole_lp_np(white, 2400.0, sr)
        rain -= _one_pole_lp_np(rain, 240.0, sr)
        rain /= (np.std(rain) + 1e-9)
        crackle_mask = rng.random((n_samples, 2)) < (14.0 / sr)
        crackles = crackle_mask.astype(np.float64) * rng.uniform(-0.45, 0.45, size=(n_samples, 2))
        ambience_bus = 0.075 * rain + 0.22 * crackles

    # 5. Sublayer: sidechain_pump (duck lead, pad, ambience on kick)
    if "sidechain_pump" in sublayers:
        duck = np.clip(1.0 - 0.68 * kick_env, 0.22, 1.0)[:, None]
        lead_bus *= duck
        pad_bus *= duck
        ambience_bus *= duck

    # 6. Sublayer: stereo_shimmer (high-passed stereo Haas chorus/shimmer tail)
    shimmer_bus = np.zeros((n_samples, 2), dtype=np.float64)
    if "stereo_shimmer" in sublayers:
        src = 0.6 * lead_bus + 0.5 * pad_bus
        hp = src - _one_pole_lp_np(src, 420.0, sr)
        d_l = int(0.017 * sr)
        d_r = int(0.029 * sr)
        mod = np.sin(TWO_PI * 1.8 * t_full)
        shimmer_bus[d_l:, 0] = hp[:-d_l, 0] * (0.75 + 0.25 * mod[d_l:])
        shimmer_bus[d_r:, 1] = hp[:-d_r, 1] * (0.75 - 0.25 * mod[d_r:])
        shimmer_bus *= 0.34

    # 7. Mix stems with gains
    g_kick = float(gains.get("kick", 0.95))
    g_snare = float(gains.get("snare", 0.85))
    g_hats = float(gains.get("hats", 0.50))
    g_bass = float(gains.get("bass", 0.95))
    g_lead = float(gains.get("lead", 0.82))
    g_pad = float(gains.get("pad", 0.40))

    mono_core = g_kick * kick_bus + g_bass * bass_mono
    stereo_mix = np.zeros((n_samples, 2), dtype=np.float64)
    stereo_mix[:, 0] = mono_core
    stereo_mix[:, 1] = mono_core
    stereo_mix += (
        g_snare * snare_bus
        + g_hats * hat_bus
        + g_bass * bass_mid_stereo
        + g_lead * lead_bus
        + g_pad * pad_bus
        + ambience_bus
        + shimmer_bus
    )

    # 8. Simple stereo comb reverb (above 200 Hz to protect mono sub)
    if reverb_mix > 0.01:
        hp_rev = stereo_mix - _one_pole_lp_np(stereo_mix, 200.0, sr)
        rev = np.zeros_like(stereo_mix)
        for d_ms, decay in ((31.0, 0.42), (57.0, 0.28), (89.0, 0.16)):
            dl = int(d_ms * 0.001 * sr)
            dr = int((d_ms + 7.0) * 0.001 * sr)
            if dl < n_samples:
                rev[dl:, 0] += hp_rev[:-dl, 1] * decay
            if dr < n_samples:
                rev[dr:, 1] += hp_rev[:-dr, 0] * decay
        stereo_mix += reverb_mix * 0.55 * rev

    # 9. Master Low-Pass Tone Shaping + M/S Elliptical Sub-Mono Crossover (<160 Hz strictly mono)
    stereo_mix = _one_pole_lp_np(stereo_mix, lp_cutoff, sr)
    mid = 0.5 * (stereo_mix[:, 0] + stereo_mix[:, 1])
    side = 0.5 * (stereo_mix[:, 0] - stereo_mix[:, 1])
    # 4th-order Linkwitz-style high-pass on the Side channel so sub <160 Hz is phase-locked mono
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / sr)
    ratio4 = (freqs / 165.0) ** 4
    side_hp_mask = ratio4 / (1.0 + ratio4)
    side_hp = np.fft.irfft(np.fft.rfft(side) * side_hp_mask, n=n_samples)
    side_scaled = side_hp * (0.45 + 1.05 * stereo_width)
    stereo_mix[:, 0] = mid + side_scaled
    stereo_mix[:, 1] = mid - side_scaled

    # 10. Sublayer: tape_wow_flutter (fractional pitch modulation + warm tape saturation)
    if "tape_wow_flutter" in sublayers:
        idx = np.arange(n_samples, dtype=np.float64)
        mod_samples = (
            (2.6 * 0.001 * sr) * np.sin(TWO_PI * 0.65 * t_full)
            + (0.45 * 0.001 * sr) * np.sin(TWO_PI * 5.8 * t_full)
        )
        read_idx = np.clip(idx - mod_samples - 4.0, 0.0, n_samples - 1.001)
        i0 = read_idx.astype(np.int64)
        frac = read_idx - i0
        for ch in range(2):
            stereo_mix[:, ch] = stereo_mix[i0, ch] * (1.0 - frac) + stereo_mix[i0 + 1, ch] * frac
        stereo_mix = _one_pole_lp_np(stereo_mix, min(lp_cutoff, 6200.0), sr)
        stereo_mix = np.tanh(stereo_mix * 1.28)

    # 11. Smooth edge fades (12 ms in / 35 ms out) + Non-clipping Soft Master Limiter (-0.9 dBFS)
    fade_in = min(int(0.012 * sr), n_samples // 10)
    fade_out = min(int(0.035 * sr), n_samples // 6)
    if fade_in > 1:
        stereo_mix[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    if fade_out > 1:
        stereo_mix[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]

    # Soft bus saturation then peak normalize strictly to -0.9 dBFS (0.9016)
    rms = float(np.sqrt(np.mean(stereo_mix ** 2)) + 1e-9)
    target_rms = 0.20
    stereo_mix = stereo_mix * min(2.2, target_rms / rms)
    stereo_mix = np.tanh(stereo_mix * 1.15)
    peak = float(np.max(np.abs(stereo_mix)) + 1e-9)
    ceiling = 10.0 ** (-0.9 / 20.0)  # -0.9 dBFS (~0.9016)
    stereo_mix = stereo_mix * (ceiling / peak)

    return stereo_mix.astype(np.float32)


# =============================================================================
# Zero-Dependency Pure-Python Stdlib Fallback Engine
# =============================================================================

def _one_pole_lp_py(buf: List[float], cutoff_hz: float, sr: int) -> List[float]:
    a = 1.0 - math.exp(-TWO_PI * max(20.0, min(cutoff_hz, sr * 0.45)) / sr)
    out = [0.0] * len(buf)
    y = 0.0
    for i, x in enumerate(buf):
        y += a * (x - y)
        out[i] = y
    return out


def _synthesize_stdlib(
    recipe: Dict[str, Any],
    duration_s: float,
    sr: int,
    seed: int,
) -> Tuple[List[float], List[float]]:
    n = int(round(duration_s * sr))
    rng = random.Random(seed)
    sin = math.sin
    exp = math.exp
    tanh = math.tanh

    bpm = float(recipe["bpm"])
    swing = float(recipe.get("swing", 0.0))
    root_midi = int(recipe.get("root_midi", 38))
    distortion = float(recipe.get("distortion", 2.0))
    lp_cutoff = float(recipe.get("lp_cutoff_hz", 5800.0))
    stereo_width = float(recipe.get("stereo_width", 0.6))
    reverb_mix = float(recipe.get("reverb_mix", 0.22))
    lead_voice = str(recipe.get("lead_voice", "cowbell"))
    bass_voice = str(recipe.get("bass_voice", "808_sub"))
    gains = recipe.get("stem_gains", {})
    sublayers = set(recipe.get("default_sublayers", []))

    step_s = 60.0 / bpm / 4.0
    total_steps = int(math.ceil(duration_s / step_s)) + 2
    inv_sr = 1.0 / sr

    kick_bus = [0.0] * n
    sn_l = [0.0] * n
    sn_r = [0.0] * n
    hat_l = [0.0] * n
    hat_r = [0.0] * n
    bass_m = [0.0] * n
    lead_l = [0.0] * n
    lead_r = [0.0] * n
    kick_env = [0.0] * n

    kick_pat = recipe["kick_pattern"]
    snare_pat = recipe["snare_pattern"]
    hat_pat = recipe["hat_pattern"]
    bass_pat = recipe["bass_pattern"]
    lead_pat = recipe["lead_pattern"]

    for step_idx in range(total_steps):
        t0 = step_idx * step_s + (swing * step_s * 0.5 if step_idx % 2 == 1 else 0.0)
        pos = int(round(t0 * sr))
        if pos >= n:
            break
        s16 = step_idx % 16

        k_vel = float(kick_pat[s16])
        if k_vel > 0.0:
            k_len = min(int(0.22 * sr), n - pos)
            f0 = 155.0 + 35.0 * k_vel
            f_end = 42.0
            drv = 1.1 + 0.35 * distortion
            for i in range(k_len):
                t = i * inv_sr
                ph = TWO_PI * (f_end * t + (f0 - f_end) * 0.032 * (1.0 - exp(-t / 0.032)))
                env = exp(-t / 0.085) * (1.0 - exp(-t / 0.0015))
                kick_bus[pos + i] += tanh(sin(ph) * env * drv) * k_vel
                sc = k_vel * exp(-t / 0.11)
                if sc > kick_env[pos + i]:
                    kick_env[pos + i] = sc

        sn_vel = float(snare_pat[s16])
        if sn_vel > 0.0:
            sn_len = min(int(0.16 * sr), n - pos)
            prev_l = 0.0
            prev_r = 0.0
            for i in range(sn_len):
                t = i * inv_sr
                body = sin(TWO_PI * 165.0 * t) * exp(-t / 0.05)
                ne = exp(-t / 0.075)
                nl = rng.uniform(-1.0, 1.0) * ne
                nr = rng.uniform(-1.0, 1.0) * ne
                sn_l[pos + i] += sn_vel * (0.55 * body + 0.65 * (nl - 0.65 * prev_l))
                sn_r[pos + i] += sn_vel * (0.55 * body + 0.65 * (nr - 0.65 * prev_r))
                prev_l, prev_r = nl, nr

        h_vel = float(hat_pat[s16])
        if h_vel > 0.0:
            h_len = min(int(0.055 * sr), n - pos)
            dec = 0.014 if (s16 % 4 != 2) else 0.030
            pan = 0.5 + 0.25 * sin(step_idx * 1.1)
            pl = 1.0 - pan * 0.4
            pr = 0.6 + pan * 0.4
            prev = 0.0
            for i in range(h_len):
                t = i * inv_sr
                nr = rng.uniform(-1.0, 1.0)
                val = (nr - 0.8 * prev) * exp(-t / dec) * h_vel
                prev = nr
                hat_l[pos + i] += val * pl
                hat_r[pos + i] += val * pr

        b_semi = bass_pat[s16]
        if b_semi is not None:
            nd = step_s * (2.4 if bass_voice in ("808_sub", "warm_sine") else 1.4)
            b_len = min(int(nd * sr), n - pos)
            freq = midi_to_hz(root_midi + int(b_semi))
            w1 = TWO_PI * freq
            drv = 1.2 + 0.4 * distortion
            dec = max(0.09, nd * 0.7)
            for i in range(b_len):
                t = i * inv_sr
                env = (1.0 - exp(-t / 0.006)) * exp(-t / dec)
                s = sin(w1 * t)
                if bass_voice == "808_sub":
                    val = tanh((s + 0.32 * sin(2.0 * w1 * t)) * drv)
                elif bass_voice == "acid_sub":
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    val = tanh((0.75 * s + 0.55 * saw) * 1.7)
                elif bass_voice == "saw_arp":
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    val = 0.65 * s + 0.5 * saw
                else:
                    val = s + 0.18 * sin(2.0 * w1 * t)
                bass_m[pos + i] += val * env

        l_semi = lead_pat[s16]
        if l_semi is not None:
            ld = step_s * (3.2 if lead_voice == "drone_pad" else 1.35)
            l_len = min(int(ld * sr), n - pos)
            oct_off = 24 if lead_voice in ("cowbell", "rhodes", "organ_stab") else 12
            freq = midi_to_hz(root_midi + oct_off + int(l_semi))
            w1 = TWO_PI * freq
            pan = 0.5 + 0.3 * sin(step_idx * 0.7)
            pl = 1.0 - 0.32 * pan
            pr = 0.68 + 0.32 * pan
            dec = max(0.055, ld * 0.5)
            for i in range(l_len):
                t = i * inv_sr
                env = (1.0 - exp(-t / 0.004)) * exp(-t / dec)
                if lead_voice == "cowbell":
                    sq1 = 1.0 if sin(w1 * t) >= 0.0 else -1.0
                    sq2 = 1.0 if sin(w1 * 1.495 * t) >= 0.0 else -1.0
                    v = tanh((0.6 * sq1 + 0.45 * sq2) * (1.1 + 0.3 * distortion)) * env
                elif lead_voice == "acid_303":
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    sq = sin(w1 * (2.2 + 5.0 * exp(-t / 0.06)) * t)
                    v = tanh((0.65 * saw + 0.55 * sq) * 1.8) * env
                elif lead_voice == "rhodes":
                    v = sin(w1 * t + 0.9 * sin(3.0 * w1 * t) * exp(-t / 0.12)) * env
                elif lead_voice == "drone_pad":
                    v = (sin(w1 * t) + 0.45 * sin(1.5 * w1 * t)) * sin(math.pi * i / max(1, l_len)) * 0.65
                else:
                    saw = 2.0 * ((freq * t) % 1.0) - 1.0
                    v = (0.65 * saw + 0.35 * sin(2.0 * w1 * t)) * env
                lead_l[pos + i] += v * pl
                lead_r[pos + i] += v * pr

            if "octave_ghost_cowbell" in sublayers:
                dp = pos + int(round(step_s * 1.5 * sr))
                if dp < n:
                    gl = min(int(0.095 * sr), n - dp)
                    wg = TWO_PI * min(sr * 0.42, freq * 2.0)
                    gl_w = 0.35 if s16 % 2 == 0 else 0.95
                    gr_w = 0.95 if s16 % 2 == 0 else 0.35
                    for i in range(gl):
                        t = i * inv_sr
                        gs = (0.55 if sin(wg * t) >= 0 else -0.55) + (0.45 if sin(wg * 1.495 * t) >= 0 else -0.45)
                        gv = gs * exp(-t / 0.034) * 0.30
                        lead_l[dp + i] += gv * gl_w
                        lead_r[dp + i] += gv * gr_w

    # Pad + Sublayers + Mix
    pad_f1 = TWO_PI * midi_to_hz(root_midi + 12)
    pad_f2 = TWO_PI * midi_to_hz(root_midi + (16 if "major" in recipe.get("scale", "") else 15))
    pad_f3 = TWO_PI * midi_to_hz(root_midi + 19)
    sub_f = TWO_PI * midi_to_hz(max(24, root_midi - 12))

    has_grit = "subharmonic_grit" in sublayers
    has_rain = "vinyl_rain_bed" in sublayers
    has_sc = "sidechain_pump" in sublayers
    has_shim = "stereo_shimmer" in sublayers
    has_tape = "tape_wow_flutter" in sublayers

    g_kick = float(gains.get("kick", 0.95))
    g_snare = float(gains.get("snare", 0.85))
    g_hats = float(gains.get("hats", 0.50))
    g_bass = float(gains.get("bass", 0.95))
    g_lead = float(gains.get("lead", 0.82))
    g_pad = float(gains.get("pad", 0.40))

    out_l = [0.0] * n
    out_r = [0.0] * n
    rain_lp_l = 0.0
    rain_lp_r = 0.0
    for i in range(n):
        t = i * inv_sr
        bm = bass_m[i]
        if has_grit:
            be = min(1.0, abs(bm) * 2.5)
            bm = 0.65 * bm + 0.55 * tanh(bm * 2.2 + 0.34 * sin(sub_f * t) * be + 0.12 * bm * bm)
        core = g_kick * kick_bus[i] + g_bass * bm

        pl = (sin(pad_f1 * t) + sin(pad_f2 * t * 1.002) + sin(pad_f3 * t)) * 0.14 * (0.72 + 0.28 * sin(TWO_PI * 0.35 * t))
        pr = (sin(pad_f1 * t * 0.998) + sin(pad_f2 * t) + sin(pad_f3 * t * 1.003)) * 0.14 * (0.72 + 0.28 * sin(TWO_PI * 0.35 * t + 1.3))

        al = ar = 0.0
        if has_rain:
            rain_lp_l += 0.22 * (rng.uniform(-1.0, 1.0) - rain_lp_l)
            rain_lp_r += 0.22 * (rng.uniform(-1.0, 1.0) - rain_lp_r)
            cr_l = rng.uniform(-0.4, 0.4) if rng.random() < (14.0 * inv_sr) else 0.0
            cr_r = rng.uniform(-0.4, 0.4) if rng.random() < (14.0 * inv_sr) else 0.0
            al = 0.12 * rain_lp_l + 0.22 * cr_l
            ar = 0.12 * rain_lp_r + 0.22 * cr_r

        duck = max(0.22, 1.0 - 0.68 * kick_env[i]) if has_sc else 1.0
        out_l[i] = core + g_snare * sn_l[i] + g_hats * hat_l[i] + (g_lead * lead_l[i] + g_pad * pl + al) * duck
        out_r[i] = core + g_snare * sn_r[i] + g_hats * hat_r[i] + (g_lead * lead_r[i] + g_pad * pr + ar) * duck

    if has_shim:
        dl = int(0.017 * sr)
        dr = int(0.029 * sr)
        for i in range(max(dl, dr), n):
            out_l[i] += 0.20 * (lead_l[i - dl] - 0.5 * lead_l[i - dl - 1])
            out_r[i] -= 0.20 * (lead_r[i - dr] - 0.5 * lead_r[i - dr - 1])

    if reverb_mix > 0.01:
        dl = int(0.037 * sr)
        dr = int(0.049 * sr)
        rm = reverb_mix * 0.35
        for i in range(max(dl, dr), n):
            out_l[i] += rm * out_r[i - dl]
            out_r[i] += rm * out_l[i - dr]

    # Master lowpass + cascaded 2-pole M/S mono-maker (<160 Hz mono-locked)
    out_l = _one_pole_lp_py(out_l, lp_cutoff, sr)
    out_r = _one_pole_lp_py(out_r, lp_cutoff, sr)
    mid_py = [0.5 * (a + b) for a, b in zip(out_l, out_r)]
    side_py = [0.5 * (a - b) for a, b in zip(out_l, out_r)]
    side_lp1 = _one_pole_lp_py(side_py, 175.0, sr)
    side_hp1 = [a - b for a, b in zip(side_py, side_lp1)]
    side_lp2 = _one_pole_lp_py(side_hp1, 175.0, sr)
    sw = 0.45 + 1.05 * stereo_width
    for i in range(n):
        sh = (side_hp1[i] - side_lp2[i]) * sw
        out_l[i] = mid_py[i] + sh
        out_r[i] = mid_py[i] - sh

    if has_tape:
        tl = [0.0] * n
        tr = [0.0] * n
        for i in range(n):
            t = i * inv_sr
            ms = 2.6 * 0.001 * sr * sin(TWO_PI * 0.65 * t) + 0.45 * 0.001 * sr * sin(TWO_PI * 5.8 * t)
            ri = max(0.0, min(n - 1.001, i - ms - 4.0))
            i0 = int(ri)
            fr = ri - i0
            tl[i] = tanh((out_l[i0] * (1.0 - fr) + out_l[i0 + 1] * fr) * 1.25)
            tr[i] = tanh((out_r[i0] * (1.0 - fr) + out_r[i0 + 1] * fr) * 1.25)
        out_l, out_r = tl, tr

    # Fades + RMS match + Soft Peak Limiter (-0.9 dBFS)
    fi = min(int(0.012 * sr), n // 10)
    fo = min(int(0.035 * sr), n // 6)
    for i in range(fi):
        g = i / max(1, fi)
        out_l[i] *= g
        out_r[i] *= g
    for i in range(fo):
        g = 1.0 - i / max(1, fo)
        out_l[n - fo + i] *= g
        out_r[n - fo + i] *= g

    sq_sum = sum(x * x for x in out_l) + sum(x * x for x in out_r)
    rms = math.sqrt(sq_sum / max(1, 2 * n)) + 1e-9
    gain = min(2.2, 0.20 / rms)
    peak = 1e-9
    for i in range(n):
        vl = tanh(out_l[i] * gain * 1.15)
        vr = tanh(out_r[i] * gain * 1.15)
        out_l[i] = vl
        out_r[i] = vr
        p = max(abs(vl), abs(vr))
        if p > peak:
            peak = p
    ceiling = 10.0 ** (-0.9 / 20.0)
    scale_pk = ceiling / peak
    out_l = [x * scale_pk for x in out_l]
    out_r = [x * scale_pk for x in out_r]
    return out_l, out_r


def synthesize_recipe(
    recipe: Dict[str, Any],
    duration_s: float = DEFAULT_DURATION_S,
    sr: int = DEFAULT_SR,
    seed: int = 2026,
) -> Any:
    """Synthesize a stereo audio buffer for a recipe (NumPy ndarray or (L, R) tuple)."""
    if HAS_NUMPY:
        return _synthesize_numpy(recipe, duration_s=duration_s, sr=sr, seed=seed)
    return _synthesize_stdlib(recipe, duration_s=duration_s, sr=sr, seed=seed)


# =============================================================================
# WAV Encoding & Acoustic Verification Metrics
# =============================================================================

def encode_wav_bytes(stereo: Any, sr: int = DEFAULT_SR) -> bytes:
    """Encode stereo float audio [-1, 1] into 16-bit PCM stereo WAV bytes."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        if HAS_NUMPY and isinstance(stereo, np.ndarray):
            clipped = np.clip(stereo, -1.0, 1.0)
            pcm = np.round(clipped * 32767.0).astype("<i2")
            wf.writeframes(pcm.tobytes())
        else:
            left, right = stereo
            inter = array.array("h")
            for l_val, r_val in zip(left, right):
                inter.append(int(max(-32767, min(32767, round(l_val * 32767.0)))))
                inter.append(int(max(-32767, min(32767, round(r_val * 32767.0)))))
            if struct.pack("=h", 1) != struct.pack("<h", 1):
                inter.byteswap()
            wf.writeframes(inter.tobytes())
    return buf.getvalue()


def write_wav(path: Path | str, stereo: Any, sr: int = DEFAULT_SR) -> Tuple[int, str]:
    """Write 16-bit PCM stereo WAV to disk and return (byte_size, sha256_hex)."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw = encode_wav_bytes(stereo, sr=sr)
    out_path.write_bytes(raw)
    return len(raw), hashlib.sha256(raw).hexdigest()


def _radix2_fft(x: List[complex]) -> List[complex]:
    """Iterative Cooley-Tukey radix-2 FFT for pure-Python spectral analysis."""
    n = len(x)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            x[i], x[j] = x[j], x[i]
    length = 2
    while length <= n:
        ang = -TWO_PI / length
        wlen = complex(math.cos(ang), math.sin(ang))
        half = length // 2
        for i in range(0, n, length):
            w = 1.0 + 0.0j
            for k in range(half):
                u = x[i + k]
                v = x[i + k + half] * w
                x[i + k] = u + v
                x[i + k + half] = u - v
                w *= wlen
        length <<= 1
    return x


def analyze_audio(
    stereo: Any,
    sr: int,
    bpm: float,
    wav_bytes: Optional[bytes] = None,
) -> Dict[str, Any]:
    """Compute RMS dBFS, Peak dBFS, Spectral Centroid, Sub-Mono correlation, and SHA-256."""
    if wav_bytes is None:
        wav_bytes = encode_wav_bytes(stereo, sr=sr)
    sha256 = hashlib.sha256(wav_bytes).hexdigest()

    if HAS_NUMPY and isinstance(stereo, np.ndarray):
        arr = stereo.astype(np.float64)
        n = arr.shape[0]
        left, right = arr[:, 0], arr[:, 1]
        mono = 0.5 * (left + right)
        rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-12)
        peak = float(np.max(np.abs(arr)) + 1e-12)
        mid = mono
        side = 0.5 * (left - right)
        stereo_width = float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mid ** 2)) + 1e-12))

        # Spectral centroid across windowed frames
        n_fft = 2048
        hop = 1024
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
        win = np.hanning(n_fft)
        centroids = []
        for start in range(0, max(1, n - n_fft), hop):
            seg = mono[start : start + n_fft]
            if len(seg) < n_fft:
                seg = np.pad(seg, (0, n_fft - len(seg)))
            mag = np.abs(np.fft.rfft(seg * win))
            s = float(np.sum(mag))
            if s > 1e-9:
                centroids.append(float(np.sum(mag * freqs) / s))
        centroid_hz = float(np.mean(centroids)) if centroids else 0.0

        # Sub-mono correlation (<140 Hz L vs R Pearson correlation via 4th-order sub probe)
        f_sub = np.fft.rfftfreq(n, d=1.0 / sr)
        sub_mask = 1.0 / (1.0 + (f_sub / 140.0) ** 4)
        sub_l = np.fft.irfft(np.fft.rfft(left) * sub_mask, n=n)
        sub_r = np.fft.irfft(np.fft.rfft(right) * sub_mask, n=n)
        denom = float(np.linalg.norm(sub_l) * np.linalg.norm(sub_r))
        sub_corr = float(np.dot(sub_l, sub_r) / denom) if denom > 1e-12 else 1.0
    else:
        left, right = stereo
        n = len(left)
        mono = [0.5 * (a + b) for a, b in zip(left, right)]
        rms = math.sqrt((sum(a * a for a in left) + sum(b * b for b in right)) / max(1, 2 * n)) + 1e-12
        peak = max(max(abs(a) for a in left), max(abs(b) for b in right)) + 1e-12
        mid_rms = math.sqrt(sum(m * m for m in mono) / max(1, n)) + 1e-12
        side_rms = math.sqrt(sum(((a - b) * 0.5) ** 2 for a, b in zip(left, right)) / max(1, n))
        stereo_width = side_rms / mid_rms

        n_fft = 1024
        step = max(1024, n // 12)
        centroids = []
        for start in range(0, max(1, n - n_fft), step):
            seg = [
                complex(mono[start + k] * (0.5 - 0.5 * math.cos(TWO_PI * k / (n_fft - 1))), 0.0)
                for k in range(n_fft)
            ]
            spec = _radix2_fft(seg)[: n_fft // 2 + 1]
            mags = [abs(v) for v in spec]
            msum = sum(mags)
            if msum > 1e-9:
                centroids.append(sum(mags[k] * (k * sr / n_fft) for k in range(len(mags))) / msum)
        centroid_hz = sum(centroids) / len(centroids) if centroids else 0.0

        sub_l = _one_pole_lp_py(left, 140.0, sr)
        sub_r = _one_pole_lp_py(right, 140.0, sr)
        dot = sum(a * b for a, b in zip(sub_l, sub_r))
        nl = math.sqrt(sum(a * a for a in sub_l))
        nr = math.sqrt(sum(b * b for b in sub_r))
        sub_corr = (dot / (nl * nr)) if (nl * nr) > 1e-12 else 1.0

    rms_dbfs = 20.0 * math.log10(max(1e-9, rms))
    peak_dbfs = 20.0 * math.log10(max(1e-9, peak))
    return {
        "bpm": round(float(bpm), 2),
        "duration_s": round(n / float(sr), 3),
        "sample_rate": int(sr),
        "channels": 2,
        "file_bytes": len(wav_bytes),
        "rms_dbfs": round(rms_dbfs, 2),
        "peak_dbfs": round(peak_dbfs, 2),
        "crest_factor_db": round(peak_dbfs - rms_dbfs, 2),
        "spectral_centroid_hz": round(centroid_hz, 1),
        "sub_mono_correlation": round(max(-1.0, min(1.0, sub_corr)), 4),
        "stereo_width": round(stereo_width, 4),
        "sha256": sha256,
    }


def generate_all_presets(
    out_dir: Path | str,
    duration_s: float = DEFAULT_DURATION_S,
    sr: int = DEFAULT_SR,
    seed: int = 2026,
    recipes_path: Optional[Path | str] = None,
) -> Dict[str, Any]:
    """Render all 12 genre presets into WAV files and write variation_matrix.json."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    bundle = load_recipe_bundle(recipes_path)
    entries: List[Dict[str, Any]] = []
    hashes = set()
    total_bytes = 0

    for idx, recipe in enumerate(bundle["presets"]):
        preset_id = recipe["id"]
        stereo = synthesize_recipe(recipe, duration_s=duration_s, sr=sr, seed=seed + idx * 17)
        wav_bytes = encode_wav_bytes(stereo, sr=sr)
        wav_file = out_path / f"{preset_id}.wav"
        wav_file.write_bytes(wav_bytes)
        metrics = analyze_audio(stereo, sr=sr, bpm=recipe["bpm"], wav_bytes=wav_bytes)
        hashes.add(metrics["sha256"])
        total_bytes += metrics["file_bytes"]
        entries.append(
            {
                "id": preset_id,
                "name": recipe["name"],
                "genre": recipe["genre"],
                "mood": recipe["mood"],
                "key_label": recipe["key_label"],
                "lead_voice": recipe["lead_voice"],
                "bass_voice": recipe["bass_voice"],
                "sublayers": list(recipe.get("default_sublayers", [])),
                "wav_file": f"{preset_id}.wav",
                **metrics,
            }
        )

    matrix = {
        "schema_version": "1.0.0",
        "engine": "numpy" if HAS_NUMPY else "stdlib",
        "preset_count": len(entries),
        "unique_sha256_count": len(hashes),
        "all_unique": len(hashes) == len(entries),
        "total_wav_bytes": total_bytes,
        "total_wav_mb": round(total_bytes / (1024 * 1024), 3),
        "max_wav_bytes": max(e["file_bytes"] for e in entries) if entries else 0,
        "sublayers_supported": list(SUBLAYER_NAMES),
        "variations": entries,
    }
    matrix_path = out_path / "variation_matrix.json"
    matrix_path.write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")
    return matrix


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Teleion 12-Genre Multi-Layer Procedural Audio Variation Factory"
    )
    parser.add_argument("--recipes", default=str(DEFAULT_RECIPES_PATH), help="Path to audio_12_genres.json")
    parser.add_argument("--batch", action="store_true", help="Generate all 12 genre presets + variation_matrix.json")
    parser.add_argument("--preset", help="Single preset ID to synthesize")
    parser.add_argument("--recipe-json", help="Path to a custom exported recipe JSON file")
    parser.add_argument("--sublayers", help="Comma-separated sublayers to enable (replaces defaults)")
    parser.add_argument("--add-sublayers", help="Comma-separated sublayers to add to defaults")
    parser.add_argument("--mutate", help="Preset ID to mutate deterministically")
    parser.add_argument("--intensity", type=float, default=0.28, help="Mutation intensity (0.05..1.0)")
    parser.add_argument("--crossbreed", nargs=2, metavar=("PRESET_A", "PRESET_B"), help="Crossbreed two preset IDs")
    parser.add_argument("--ratio", type=float, default=0.5, help="Crossbreed blend ratio toward PRESET_B (0..1)")
    parser.add_argument("--duration", type=float, default=DEFAULT_DURATION_S, help="Render duration in seconds")
    parser.add_argument("--sr", type=int, default=DEFAULT_SR, help="Sample rate in Hz (default 22050)")
    parser.add_argument("--seed", type=int, default=2026, help="Deterministic RNG seed")
    parser.add_argument("--out", default="generated_audio", help="Output directory (batch) or WAV path (single)")
    parser.add_argument("--list", action="store_true", help="List available genre preset IDs and sublayers")
    args = parser.parse_args(argv)

    presets = load_presets(args.recipes)

    if args.list:
        print("Presets (12):")
        for pid, p in presets.items():
            print(f"  - {pid:22s} | {p['bpm']:5.1f} BPM | {p['key_label']:16s} | {p['genre']}")
        print("Sublayers (6):", ", ".join(SUBLAYER_NAMES))
        return 0

    if args.batch:
        matrix = generate_all_presets(
            out_dir=args.out,
            duration_s=args.duration,
            sr=args.sr,
            seed=args.seed,
            recipes_path=args.recipes,
        )
        print(
            f"Generated {matrix['preset_count']} WAV variations ({matrix['unique_sha256_count']} unique SHA-256, "
            f"{matrix['total_wav_mb']} MiB total, engine={matrix['engine']}) -> {args.out}"
        )
        return 0

    recipe: Optional[Dict[str, Any]] = None
    if args.recipe_json:
        recipe = json.loads(Path(args.recipe_json).read_text(encoding="utf-8"))
    elif args.crossbreed:
        a, b = args.crossbreed
        recipe = crossbreed_recipes(presets[a], presets[b], ratio=args.ratio, seed=args.seed)
    elif args.mutate:
        recipe = mutate_recipe(presets[args.mutate], seed=args.seed, intensity=args.intensity)
    elif args.preset:
        recipe = copy.deepcopy(presets[args.preset])
    else:
        parser.print_help()
        return 0

    if args.sublayers is not None:
        names = [s.strip() for s in args.sublayers.split(",") if s.strip()]
        recipe = inject_sublayers(recipe, replace=names)
    elif args.add_sublayers:
        names = [s.strip() for s in args.add_sublayers.split(",") if s.strip()]
        recipe = inject_sublayers(recipe, add=names)

    out_path = Path(args.out)
    if out_path.suffix.lower() != ".wav":
        out_path.mkdir(parents=True, exist_ok=True)
        out_path = out_path / f"{recipe['id']}.wav"

    stereo = synthesize_recipe(recipe, duration_s=args.duration, sr=args.sr, seed=args.seed)
    raw = encode_wav_bytes(stereo, sr=args.sr)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    metrics = analyze_audio(stereo, sr=args.sr, bpm=recipe["bpm"], wav_bytes=raw)
    print(json.dumps({"id": recipe["id"], "wav": str(out_path), **metrics}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
