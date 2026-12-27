#!/usr/bin/env python3
"""
OmniLayer Variant Factory — Radically Flexible Compositional Preset Builder,
Parameter-Sweep Calibrator & Genetic 9x Variation Discovery Engine.

Commands:
  1. `compose` — Mix & match modular clothes + hair + eyes/lips + atmosphere + skin + fluid + border + fidelity tier
                 into a schema-valid JSON preset (30,720+ clean combinations!).
  2. `sweep`   — Sweep ANY dot-path JSON parameter (e.g. `fidelity_guard.global_original_mix`, `clothes.lab_lum_lock`,
                 `hair.wet_look`, `clothes.strength`, `skin.metallic`) across N values and render a calibration grid!
  3. `mutate`  — Spawn N controlled variations (hue/sheen/fidelity/eye/lip mutations) from any base preset,
                 save each variant JSON, and render a 3x3 visual discovery contact sheet!
"""
import os
import sys
import copy
import json
import math
import random
import colorsys
import argparse
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw

# Allow importing sibling omnilayer engine cleanly
sys.path.insert(0, str(Path(__file__).resolve().parent))
import omnilayer as ol

ROOT = Path(__file__).resolve().parents[1]
COMP_DIR = ROOT / "presets" / "components"


def load_components() -> dict:
    return json.loads((COMP_DIR / "library.json").read_text(encoding="utf-8"))


def set_nested(d: dict, path: str, val):
    parts = path.split(".")
    cur = d
    for p in parts[:-1]:
        if p not in cur or not isinstance(cur[p], dict):
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = val


def get_nested(d: dict, path: str, default=None):
    cur = d
    for p in path.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return default
        cur = cur[p]
    return cur


def shift_rgb_hue(rgb: list, hue_delta: float, sat_mult: float = 1.0, val_mult: float = 1.0) -> list:
    r, g, b = [c / 255.0 for c in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h = (h + hue_delta) % 1.0
    s = max(0.0, min(1.0, s * sat_mult))
    v = max(0.0, min(1.0, v * val_mult))
    nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
    return [int(round(nr * 255)), int(round(ng * 255)), int(round(nb * 255))]


def compose_preset(args):
    lib = load_components()
    fid = copy.deepcopy(lib["fidelity_tiers"][args.fidelity])
    clothes = copy.deepcopy(lib["clothes"][args.clothes])
    hair = copy.deepcopy(lib["hair"][args.hair])
    el = copy.deepcopy(lib["eyes_lips"][args.eyes_lips])
    atmo = copy.deepcopy(lib["atmosphere"][args.atmosphere])
    skin = copy.deepcopy(lib["skin"][args.skin])

    # Apply fidelity tier mask shaping defaults onto clothes & hair
    for block in (clothes, hair):
        if block.get("enabled"):
            for k, v in fid.get("mask_defaults", {}).items():
                block.setdefault(k, v)
            block["strength"] = round(float(block.get("strength", 0.7)) * float(fid.get("strength_scale", 1.0)), 3)

    preset = {
        "name": args.name or f"{args.clothes} + {args.hair} ({args.fidelity})",
        "subtitle": f"Composed: clothes={args.clothes}, hair={args.hair}, eyes/lips={args.eyes_lips}, bg={args.atmosphere}, fidelity={args.fidelity}",
        "backend": "human_pro",
        "ema_alpha": fid.get("ema_alpha", 0.72),
        "clothes": clothes,
        "hair": hair,
        "skin": skin,
        "eyes": el["eyes"],
        "lips": el["lips"],
        "background": atmo.get("background", {"enabled": False}),
        "aura": atmo.get("aura", {"enabled": False}),
        "rain": atmo.get("rain", {"enabled": False}),
        "sparks": atmo.get("sparks", {"enabled": False}),
        "grade": atmo.get("grade", {"saturation": 1.04, "contrast": 1.03, "exposure": 1.0, "sharpen": 0.18, "vignette": 0.14}),
        "fidelity_guard": fid.get("fidelity_guard", {"enabled": True}),
    }
    if args.fluid != "none":
        fl = copy.deepcopy(lib["fluid_fx"][args.fluid])
        preset[fl["key"]] = fl["cfg"]
    if args.border != "none":
        preset["border"] = copy.deepcopy(lib["borders"][args.border])

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(preset, indent=2), encoding="utf-8")
    print(f"Composed modular preset -> {out_p}")


def render_tile_grid(frame_bgr: np.ndarray, tiles: list, title: str, subtitle: str, out_path: Path, cols: int = 3):
    h, w = frame_bgr.shape[:2]
    is_portrait = h > w
    tw = 360 if is_portrait else 580
    th = int(round(tw * h / w))
    rows = math.ceil(len(tiles) / cols)
    pad, hdr, lbl = 16, 86, 52
    W_tot = pad + cols * (tw + pad)
    H_tot = hdr + rows * (th + lbl + pad) + pad
    canvas = Image.new("RGB", (W_tot, H_tot), "#071019")
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 16), title, font=ol.get_font(23, True), fill="#f3f7fa")
    draw.text((pad, 52), subtitle, font=ol.get_font(13, False), fill="#6ae0cf")
    ft, fs = ol.get_font(14, True), ol.get_font(12, False)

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

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=93)
    print(f"Saved grid ({len(tiles)} tiles, {W_tot}x{H_tot}) -> {out_path}")


def read_target_frame(video_path: str, time_s: float, crop: str) -> np.ndarray:
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(time_s * fps)))
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise RuntimeError(f"Cannot read {video_path} @ {time_s}s")
    if crop == "center_9x16" and frame.shape[1] > frame.shape[0]:
        cw = int(round(frame.shape[0] * 9.0 / 16.0))
        x0 = (frame.shape[1] - cw) // 2
        frame = frame[:, x0:x0 + cw]
    return frame


def run_sweep(args):
    """Sweep any JSON parameter across custom values to calibrate exact fidelity/style balance."""
    base = json.loads(Path(args.base).read_text(encoding="utf-8"))
    frame = read_target_frame(args.input, args.time, args.crop)
    bname = base.get("backend", "human_pro")
    backend = ol.HumanProBackend() if bname == "human_pro" else ol.UniversalDepthBackend()
    layers = backend.extract_layers(frame, ema_alpha=1.0)
    backend.close()

    vals = [float(v) for v in args.values.split(",")]
    tiles = [("00 · ORIGINAL", Path(args.input).name, frame)]
    for idx, val in enumerate(vals, 1):
        p = copy.deepcopy(base)
        for param_path in args.param.split(","):
            set_nested(p, param_path.strip(), val)
        if bname == "human_pro":
            out = ol.apply_human_pro_preset(frame, layers, p, beat=0.75, frame_idx=42)
        else:
            out = ol.apply_universal_preset(frame, layers, p, beat=0.75, frame_idx=42)
        tiles.append((f"{idx:02d} · {args.label or args.param} = {val:.2f}", f"Base: {Path(args.base).stem}", out))

    render_tile_grid(
        frame, tiles,
        args.title or f"OmniLayer Calibration Sweep · {args.param}",
        f"Source: {Path(args.input).name} @ {args.time:.2f}s  |  Values: {args.values}",
        Path(args.out), cols=3
    )


def run_mutate(args):
    """Generate N seeded fidelity-guarded variations from a base preset + save JSONs + 3x3 discovery sheet."""
    base = json.loads(Path(args.base).read_text(encoding="utf-8"))
    frame = read_target_frame(args.input, args.time, args.crop)
    backend = ol.HumanProBackend()
    layers = backend.extract_layers(frame, ema_alpha=1.0)
    backend.close()

    rng = random.Random(args.seed)
    save_dir = Path(args.save_dir) if args.save_dir else None
    if save_dir:
        save_dir.mkdir(parents=True, exist_ok=True)

    # Curated diverse golden-angle hue shifts so all 8 mutated variants look genuinely distinct!
    tiles = [("00 · ORIGINAL INPUT", Path(args.input).name, frame)]
    hue_offsets = [0.0, 0.12, 0.24, 0.37, 0.51, 0.64, 0.77, 0.89]
    hair_offsets = [0.0, 0.22, -0.18, 0.45, -0.32, 0.15, 0.58, -0.44]
    mood_names = [
        "Emerald Silk + Plum", "Teal Velvet + Copper", "Royal Sapphire + Violet",
        "Amethyst Silk + Gold", "Crimson Wine + Espresso", "Rose Satin + Honey",
        "Bronze Silk + Slate", "Jade Velvet + Cherry"
    ]

    for idx in range(min(args.count, len(hue_offsets))):
        p = copy.deepcopy(base)
        if p.get("clothes", {}).get("tint_rgb"):
            p["clothes"]["tint_rgb"] = shift_rgb_hue(p["clothes"]["tint_rgb"], hue_offsets[idx], rng.uniform(0.92, 1.08), rng.uniform(0.94, 1.06))
            p["clothes"]["sheen"] = round(rng.uniform(0.24, 0.44), 2)
        if p.get("hair", {}).get("tint_rgb"):
            p["hair"]["tint_rgb"] = shift_rgb_hue(p["hair"]["tint_rgb"], hair_offsets[idx], rng.uniform(0.85, 1.05), rng.uniform(0.90, 1.08))
            p["hair"]["wet_look"] = round(0.45 if idx in (2, 5, 7) else 0.0, 2)
        if p.get("lips", {}).get("color_rgb"):
            p["lips"]["color_rgb"] = shift_rgb_hue(p["lips"]["color_rgb"], rng.uniform(-0.06, 0.06), rng.uniform(0.9, 1.1), 1.0)
        if p.get("eyes", {}).get("iris_tint_rgb"):
            p["eyes"]["iris_tint_rgb"] = shift_rgb_hue(p["eyes"]["iris_tint_rgb"], hue_offsets[idx] * 0.8, 1.0, 1.0)
        # Keep Fidelity Guard active on every generated mutation!
        fg = p.setdefault("fidelity_guard", {"enabled": True})
        fg["enabled"] = True
        fg["edge_pullback"] = round(rng.uniform(0.52, 0.66), 2)
        fg["detail_restore"] = round(rng.uniform(0.65, 0.78), 2)

        vname = f"{idx+1:02d} · {mood_names[idx]}"
        p["name"] = vname
        p["subtitle"] = f"wet={p['hair'].get('wet_look',0)} · edge_pb={fg['edge_pullback']} · detail={fg['detail_restore']}"
        if save_dir:
            (save_dir / f"mut_{idx+1:02d}_seed{args.seed}.json").write_text(json.dumps(p, indent=2), encoding="utf-8")
        out = ol.apply_human_pro_preset(frame, layers, p, beat=0.70, frame_idx=42)
        tiles.append((vname, p["subtitle"], out))

    render_tile_grid(
        frame, tiles,
        args.title or f"OmniLayer Variant Factory · 9x Fidelity-Guarded Variation Explorer (Seed {args.seed})",
        f"Source: {Path(args.input).name} @ {args.time:.2f}s  |  All variants auto-saved with Guided Edges & Original Pullback",
        Path(args.out), cols=3
    )


def main():
    ap = argparse.ArgumentParser(description="OmniLayer Variant Factory — Compose, Sweep & Mutate Video Profiles")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("compose", help="Compose a custom preset from modular component blocks (30,720+ combos)")
    c.add_argument("--clothes", default="emerald_silk")
    c.add_argument("--hair", default="violet_gloss")
    c.add_argument("--eyes-lips", default="emerald_rose")
    c.add_argument("--atmosphere", default="studio_bokeh_cool")
    c.add_argument("--skin", default="natural_micro")
    c.add_argument("--fluid", default="none")
    c.add_argument("--border", default="none")
    c.add_argument("--fidelity", default="balanced_pro", choices=["ultra_natural", "balanced_pro", "bold_stylized", "wild_mutation"])
    c.add_argument("--name", default="")
    c.add_argument("--out", required=True)

    s = sub.add_parser("sweep", help="Sweep any JSON parameter across values & render a visual calibration grid")
    s.add_argument("--input", required=True)
    s.add_argument("--base", required=True)
    s.add_argument("--param", required=True, help="Dot-path key(s) comma-separated, e.g. fidelity_guard.global_original_mix")
    s.add_argument("--values", required=True, help="Comma-separated float values, e.g. 0.0,0.12,0.25,0.40,0.60")
    s.add_argument("--label", default="")
    s.add_argument("--time", type=float, default=25.9)
    s.add_argument("--crop", default="center_9x16")
    s.add_argument("--title", default="")
    s.add_argument("--out", required=True)

    m = sub.add_parser("mutate", help="Generate N fidelity-guarded genetic variations + 3x3 visual explorer sheet")
    m.add_argument("--input", required=True)
    m.add_argument("--base", required=True)
    m.add_argument("--count", type=int, default=8)
    m.add_argument("--seed", type=int, default=42)
    m.add_argument("--time", type=float, default=25.9)
    m.add_argument("--crop", default="center_9x16")
    m.add_argument("--save-dir", default="")
    m.add_argument("--title", default="")
    m.add_argument("--out", required=True)

    args = ap.parse_args()
    if args.cmd == "compose":
        compose_preset(args)
    elif args.cmd == "sweep":
        run_sweep(args)
    elif args.cmd == "mutate":
        run_mutate(args)


if __name__ == "__main__":
    main()
