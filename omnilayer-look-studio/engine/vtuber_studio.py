#!/usr/bin/env python3
"""
OmniLayer VTuber Commentator Prototype — Audio-Driven Lip-Sync, Blinking,
Expressive Cyber-VTuber Host Reacting & Joking Over Any Clip!

1. Synthesizes custom voiceover commentary using macOS neural TTS (`say`).
2. Extracts per-frame vocal RMS amplitude + spectral centroid (vowel openness vs width)
   to drive true audio-synced lip movement, blinking, eyebrow emotion raises & head bob.
3. Composites a Picture-in-Picture `LIVE · AI VTUBER` reaction stream with custom neon
   border, live waveform visualizer, auto-captions, and ducked background Phonk music!
"""
import os
import math
import time
import argparse
import subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont


def get_font(sz, bold=False):
    for p in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def synth_voice_and_visemes(script_lines: list, voice: str, fps: float, work_dir: Path):
    """Synthesize spoken commentary via macOS `say` and compute audio-driven lip-sync visemes."""
    full_text = " ".join(script_lines)
    aiff = work_dir / "vtuber_voice.aiff"
    wav = work_dir / "vtuber_voice.wav"
    subprocess.run(["say", "-v", voice, "-r", "195", "-o", str(aiff), full_text], check=True)
    subprocess.run(["ffmpeg", "-y", "-i", str(aiff), "-ac", "1", "-ar", "22050", "-f", "wav", str(wav)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Read raw PCM float32 for exact frame-synced lip-sync envelope
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "22050", "-f", "f32le", "-"], capture_output=True, check=True)
    samples = np.frombuffer(proc.stdout, dtype=np.float32)
    sr = 22050
    dur = len(samples) / sr
    n_frames = max(1, int(math.ceil(dur * fps)))
    hop = max(1, int(sr / fps))

    mouth_open = np.zeros(n_frames, dtype=np.float32)
    mouth_wide = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = samples[i * hop: i * hop + 1024]
        if len(seg) < 64:
            continue
        rms = float(np.sqrt(np.mean(seg ** 2)))
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1.0 / sr)
        centroid = float(np.sum(freqs * spec) / max(1e-6, np.sum(spec)))
        mouth_open[i] = rms
        mouth_wide[i] = np.clip((centroid - 700.0) / 2400.0, 0.0, 1.0)

    p95 = max(1e-4, float(np.percentile(mouth_open, 95)))
    mouth_open = np.clip(mouth_open / p95, 0.0, 1.0)
    # Smooth lip jaw envelope slightly
    for i in range(1, n_frames):
        mouth_open[i] = 0.58 * mouth_open[i] + 0.42 * mouth_open[i - 1]
    return wav, dur, n_frames, mouth_open, mouth_wide


def draw_vtuber_avatar(w: int, h: int, frame_idx: int, fps: float, m_open: float, m_wide: float) -> np.ndarray:
    """Draw a sleek cyber-anime VTuber avatar panel with audio-driven lip-sync, blinks & head bob."""
    canvas = np.zeros((h, w, 3), dtype=np.uint8)
    # Deep violet-cyan studio gradient background
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    canvas[..., 0] = np.uint8(38 + 42 * yy)
    canvas[..., 1] = np.uint8(16 + 26 * (1.0 - yy))
    canvas[..., 2] = np.uint8(28 + 38 * (1.0 - yy))

    t = frame_idx / fps
    bob_y = int(round(math.sin(t * 3.1) * 4.0 + m_open * 3.0))
    tilt_x = int(round(math.sin(t * 1.9) * 5.0))
    cx = w // 2 + tilt_x
    cy = int(h * 0.48) + bob_y

    # Subtle glowing halo ring behind VTuber
    cv2.circle(canvas, (cx, cy), int(w * 0.34), (210, 120, 255), 2, cv2.LINE_AA)
    cv2.circle(canvas, (cx, cy), int(w * 0.37), (185, 245, 55), 1, cv2.LINE_AA)

    # Back hair silhouette (neon violet cyber-bob with gentle sway!)
    sway = int(round(math.sin(t * 2.6) * 5))
    hair_back = np.array([
        [cx - 64, cy - 20], [cx - 74 + sway, cy + 78], [cx - 32 + sway, cy + 92],
        [cx + 32 + sway, cy + 92], [cx + 74 + sway, cy + 78], [cx + 64, cy - 20],
        [cx + 46, cy - 68], [cx, cy - 80], [cx - 46, cy - 68]
    ], np.int32)
    cv2.fillPoly(canvas, [hair_back], (148, 38, 122), cv2.LINE_AA)

    # Cyber jacket shoulders & neon collar
    shoulders = np.array([
        [cx - 88, h], [cx - 66, cy + 68], [cx - 22, cy + 56],
        [cx + 22, cy + 56], [cx + 66, cy + 68], [cx + 88, h]
    ], np.int32)
    cv2.fillPoly(canvas, [shoulders], (32, 26, 44), cv2.LINE_AA)
    cv2.polylines(canvas, [shoulders], False, (195, 245, 55), 2, cv2.LINE_AA)

    # Neck & head
    cv2.rectangle(canvas, (cx - 14, cy + 36), (cx + 14, cy + 66), (205, 212, 242), -1)
    cv2.ellipse(canvas, (cx, cy - 4), (48, 56), 0, 0, 360, (218, 224, 248), -1, cv2.LINE_AA)
    # Soft blush cheeks
    cv2.ellipse(canvas, (cx - 26, cy + 12), (10, 5), 0, 0, 360, (175, 165, 245), -1, cv2.LINE_AA)
    cv2.ellipse(canvas, (cx + 26, cy + 12), (10, 5), 0, 0, 360, (175, 165, 245), -1, cv2.LINE_AA)

    # Natural blink cycle (blinks sharply every ~3.4 seconds)
    blink_phase = (t % 3.4)
    eye_h = 2 if (3.22 < blink_phase < 3.36) else 11
    brow_lift = int(round(m_open * 5.0))

    # Eyes (glowing emerald-cyan anime irises + specular catchlights!)
    for side in (-1, 1):
        ex = cx + side * 20
        ey = cy - 6
        if eye_h <= 2:
            cv2.line(canvas, (ex - 11, ey), (ex + 11, ey), (50, 28, 65), 3, cv2.LINE_AA)
        else:
            cv2.ellipse(canvas, (ex, ey), (12, eye_h), 0, 0, 360, (252, 252, 255), -1, cv2.LINE_AA)
            cv2.circle(canvas, (ex, ey), 8, (185, 245, 55), -1, cv2.LINE_AA)
            cv2.circle(canvas, (ex, ey), 4, (35, 25, 55), -1, cv2.LINE_AA)
            cv2.circle(canvas, (ex - 3, ey - 3), 2, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.ellipse(canvas, (ex, ey - 1), (13, eye_h), 0, 195, 345, (45, 22, 65), 2, cv2.LINE_AA)
        # Expressive eyebrows lifted dynamically when speaking!
        cv2.line(canvas, (ex - 11, ey - 17 - brow_lift), (ex + 11, ey - 19 - brow_lift), (110, 45, 140), 2, cv2.LINE_AA)

    # Front cyber bangs + headset mic!
    bangs = np.array([
        [cx - 50, cy - 28], [cx - 32, cy - 58], [cx, cy - 68], [cx + 32, cy - 58], [cx + 50, cy - 28],
        [cx + 30, cy - 24], [cx + 14, cy - 42], [cx, cy - 22], [cx - 16, cy - 42], [cx - 32, cy - 24]
    ], np.int32)
    cv2.fillPoly(canvas, [bangs], (195, 62, 168), cv2.LINE_AA)
    # Cat-ear cyber headphones
    cv2.ellipse(canvas, (cx - 52, cy - 2), (8, 16), 0, 0, 360, (48, 38, 66), -1, cv2.LINE_AA)
    cv2.ellipse(canvas, (cx + 52, cy - 2), (8, 16), 0, 0, 360, (48, 38, 66), -1, cv2.LINE_AA)
    cv2.ellipse(canvas, (cx - 52, cy - 2), (5, 11), 0, 0, 360, (195, 245, 55), 2, cv2.LINE_AA)
    cv2.ellipse(canvas, (cx + 52, cy - 2), (5, 11), 0, 0, 360, (195, 245, 55), 2, cv2.LINE_AA)
    # Mic boom
    cv2.line(canvas, (cx - 50, cy + 6), (cx - 22, cy + 28), (120, 130, 150), 2, cv2.LINE_AA)
    cv2.circle(canvas, (cx - 20, cy + 28), 4, (55, 245, 210), -1, cv2.LINE_AA)

    # AUDIO-DRIVEN LIP-SYNC MOUTH!
    my = cy + 26
    mw = int(round(10 + 9 * m_wide + 4 * m_open))
    mh = int(round(2 + 14 * m_open))
    if mh <= 3:
        # Confident smirk when silent
        cv2.ellipse(canvas, (cx, my - 2), (mw, 5), 0, 15, 165, (92, 35, 185), 2, cv2.LINE_AA)
    else:
        # Open talking mouth (dark interior + teeth + tongue + glossy lip outline)
        cv2.ellipse(canvas, (cx, my), (mw, mh), 0, 0, 360, (48, 22, 85), -1, cv2.LINE_AA)
        cv2.ellipse(canvas, (cx, my + mh // 2), (max(3, mw - 4), max(2, mh // 2)), 0, 180, 360, (135, 95, 235), -1, cv2.LINE_AA)
        cv2.ellipse(canvas, (cx, my - mh // 2 + 2), (max(3, mw - 3), 3), 0, 0, 180, (245, 248, 255), -1, cv2.LINE_AA)
        cv2.ellipse(canvas, (cx, my), (mw, mh), 0, 0, 360, (112, 48, 220), 2, cv2.LINE_AA)

    # Live Audio EQ Bars at bottom of VTuber card
    for b in range(14):
        bx = 16 + b * ((w - 32) // 14)
        bh = int(4 + (28 * m_open) * (0.45 + 0.55 * abs(math.sin(t * 9.0 + b * 0.7))))
        col = (195, 245, 55) if b % 2 == 0 else (235, 75, 245)
        cv2.rectangle(canvas, (bx, h - 14 - bh), (bx + 7, h - 14), col, -1)

    # LIVE badge + Neon border
    cv2.rectangle(canvas, (10, 10), (138, 34), (16, 12, 26), -1)
    cv2.circle(canvas, (24, 22), 5, (55, 55, 255), -1, cv2.LINE_AA)
    cv2.putText(canvas, "LIVE AI VTUBER", (34, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (245, 250, 255), 1, cv2.LINE_AA)
    cv2.rectangle(canvas, (2, 2), (w - 3, h - 3), (195, 245, 55), 2, cv2.LINE_AA)
    return canvas


def build_vtuber_commentary(args):
    work_dir = Path(args.out).parent / "_vtuber_tmp"
    work_dir.mkdir(parents=True, exist_ok=True)
    fps = 24.0
    lines = [
        "Yo chat, check out this OmniLayer render right now!",
        "Emerald silk dress, violet hair, glowing neon gel, and razor-sharp eye catchlights — zero studio crew needed.",
        "Honestly, if my real webcam looked half this crisp, I would never leave the stream. Drop a fire emoji if we should ship this preset live!"
    ]
    wav, dur, n_frames, m_open, m_wide = synth_voice_and_visemes(lines, args.voice, fps, work_dir)

    cap = cv2.VideoCapture(str(args.clip))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open clip: {args.clip}")

    W, H = 960, 540
    clip_w, clip_h = 304, 540  # Crisp 9:16 vertical clip on left!
    vt_w, vt_h = 260, 320      # Cyber VTuber PiP card on right!

    out_path = Path(args.out)
    tmp_vid = out_path.with_suffix(".tmp_novid.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", f"{fps:.3f}", "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        str(tmp_vid)
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    f_title = get_font(19, True)
    f_cap = get_font(17, True)
    f_sub = get_font(13, False)

    t0 = time.time()
    for i in range(n_frames):
        ok, cframe = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, cframe = cap.read()
        # Crop/fit clip cleanly into left showcase stage
        ch, cw = cframe.shape[:2]
        if cw > ch:
            nw = int(round(ch * 9 / 16))
            cframe = cframe[:, (cw - nw) // 2:(cw - nw) // 2 + nw]
        clip_tile = cv2.resize(cframe, (clip_w, clip_h), interpolation=cv2.INTER_AREA)

        # Build broadcast layout canvas
        bg = np.full((H, W, 3), (18, 12, 10), dtype=np.uint8)
        # Subtle grid on studio backdrop
        for gy in range(0, H, 36):
            cv2.line(bg, (clip_w, gy), (W, gy), (30, 22, 24), 1)
        for gx in range(clip_w, W, 36):
            cv2.line(bg, (gx, 0), (gx, H), (30, 22, 24), 1)

        # Place stylized vertical clip on left with neon frame
        bg[:, 24:24 + clip_w] = clip_tile
        cv2.rectangle(bg, (24, 0), (24 + clip_w, H - 1), (210, 245, 65), 2)

        # Place audio-synced VTuber host on right
        vt = draw_vtuber_avatar(vt_w, vt_h, i, fps, float(m_open[i]), float(m_wide[i]))
        vx, vy = W - vt_w - 28, 72
        bg[vy:vy + vt_h, vx:vx + vt_w] = vt

        # PIL crisp broadcast header + live captions + chat ticker
        pil = Image.fromarray(bg[:, :, ::-1])
        draw = ImageDraw.Draw(pil)
        draw.text((clip_w + 54, 22), "OMNILAYER AI VTUBER · CLIP REACTION", font=f_title, fill="#4af5cf")
        draw.text((clip_w + 54, 46), "Audio-Driven Lip-Sync · Auto-Captions · Live Commentary", font=f_sub, fill="#8eb4cc")

        # Simulated Twitch/TikTok Live Chat Box on middle column
        chat_x, chat_y = clip_w + 54, 86
        draw.rounded_rectangle([chat_x, chat_y, vx - 20, 392], radius=10, fill="#0c1524", outline="#233a54", width=2)
        draw.text((chat_x + 12, chat_y + 10), "LIVE CHAT", font=get_font(13, True), fill="#c77dff")
        msgs = [
            ("@nova_fx", "Emerald silk + violet hair goes CRAZY"),
            ("@phonk_dev", "Wait the eyes have real catchlights?!"),
            ("@pixel3d", "Drop the glowing neon gel preset next!"),
            ("@spartan_vr", "Can we run this on a 360 3D avatar?"),
            ("@taylor_ai", "Running live on OmniLayer v2.0!"),
        ]
        n_vis = min(len(msgs), 1 + int((i / max(1, n_frames)) * (len(msgs) + 1)))
        for idx_m, (user, msg) in enumerate(msgs[:n_vis]):
            my_c = chat_y + 38 + idx_m * 50
            draw.text((chat_x + 12, my_c), user, font=get_font(12, True), fill="#52f2cb")
            draw.text((chat_x + 12, my_c + 16), msg, font=get_font(12, False), fill="#e2eef7")

        # Timed dynamic subtitle banner at bottom right
        frac = i / max(1, n_frames)
        cap_txt = lines[0] if frac < 0.25 else (lines[1] if frac < 0.65 else lines[2])
        draw.rounded_rectangle([clip_w + 54, 412, W - 28, 514], radius=10, fill="#0a121f", outline="#4af5cf", width=2)
        # Word-wrap caption cleanly
        words, row, rows_out = cap_txt.split(), "", []
        for wd in words:
            test = (row + " " + wd).strip()
            if draw.textlength(test, font=f_cap) < (W - 28 - (clip_w + 54) - 28):
                row = test
            else:
                rows_out.append(row)
                row = wd
        if row:
            rows_out.append(row)
        for r_idx, r_txt in enumerate(rows_out[:3]):
            draw.text((clip_w + 68, 426 + r_idx * 26), r_txt, font=f_cap, fill="#ffffff")

        out_bgr = np.array(pil)[:, :, ::-1]
        ff.stdin.write(out_bgr.tobytes())

    ff.stdin.close()
    ff.wait()
    cap.release()

    # Mix VTuber voiceover + gently ducked Phonk background beat!
    if args.music and os.path.exists(args.music):
        subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_vid), "-i", str(wav),
            "-ss", "10", "-t", f"{dur:.3f}", "-i", str(args.music),
            "-filter_complex", "[1:a]volume=1.35[v];[2:a]volume=0.22[m];[v][m]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "0:v:0", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_vid), "-i", str(wav),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out_path)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    tmp_vid.unlink(missing_ok=True)
    print(f"Built AI VTuber Commentary Video ({dur:.1f}s, {n_frames} frames) in {time.time()-t0:.1f}s -> {out_path} ({out_path.stat().st_size/1e6:.2f} MB)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", required=True)
    ap.add_argument("--music", default="")
    ap.add_argument("--voice", default="Samantha")
    ap.add_argument("--out", required=True)
    build_vtuber_commentary(ap.parse_args())
