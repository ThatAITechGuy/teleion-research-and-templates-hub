# OmniLayer v2.0 Blueprint: Creative Mutation, Fluid FX, OpenPose, 3D/360° Asset Merging & Full AI VTuber System

This document captures the modular, multi-layer roadmap covering both **local instant execution** (already built and verified in `<WORKSPACE>/projects/omnilayer-studio/`) and **Google Colab A100/H100/L4 GPU scaling** (`<YOUR_GOOGLE_ACCOUNT>`, `3,341.32 CU`).

---

## 1. Dual-Track Philosophy: Near-Pixel-Perfect vs. Wild Creative Mutation

| Track | Goal | Local Engine (Today) | Colab GPU Upgrade (Phase 2) |
|---|---|---|---|
| **Track A — Near-Pixel-Perfect Enhancement** | Keep exact face, body, folds & lighting while swapping clothes/hair and sharpening skin/eyes/lips | `human_pro` (`01..05` presets): MediaPipe 6-class + 478pt FaceMesh V2 + frequency-separation micro-skin + adaptive silk curve | `facebook/sam2.1-hiera-large` (Apache 2.0) + `depth-anything/DA3-BASE` (Apache 2.0) + ExAvatar / 3DGS-Avatar |
| **Track B — Wild Creative Mutation** | Bold transformations where creativity beats strict identity lock (fantasy skin, glowing gel, wet hair, custom worlds, anime/cel, HUD borders) | `09..13` presets: wet hair, water/gel drips, celestial gold / liquid chrome / Avatar blue skin, full Cyber-Tokyo / Synth-Grid / Ember / Nebula BG swaps, animated borders | ControlNet-OpenPose + Depth + IP-Adapter + Wan2.2 / AnimateDiff / LivePortrait + IC-Light relighting |

---

## 2. Advanced Surface & Fluid FX Stack (Water, Glowing Gel, Wet Hair, Fantasy Skin)

1. **Wet Hair (`hair.wet_look`)**:
   - *Local v2.0*: Darkens hair albedo for water absorption + Sobel directional strand ridges for crisp anisotropic wet speculars.
   - *Colab GPU upgrade*: Normal-map estimation (DSINE / Marigold-Normals) + GGX anisotropic BRDF clearcoat shader.
2. **Water Dripping Off Body (`water_drips`) & Glowing Bioluminescent Gel (`glowing_gel`)**:
   - *Local v2.0*: Deterministic gravity-driven droplets & wavy rivulets strictly masked to the foreground body/clothes/hair matte with dark underside drop-shadow, clear refractive edge (water), or glossy emissive bloom (glowing gel).
   - *Colab GPU upgrade*: Estimate 2.5D surface normals per frame + optical-flow advection (RAFT) so droplets stick to moving shoulders/arms and flow along true 3D gravity gradients, or export the rigged character to **Blender FLIP Fluids / Mantaflow** for cinema-grade splash/gel simulation!
3. **Fantasy Skin Colors, Eye Color & Lip Color Swaps**:
   - *Local v2.0*: Preserves 3D facial shading & skin pores while applying metallic S-curve sheen (Celestial Gold, Liquid Chrome), bioluminescent shimmer (Avatar Blue), surgical 478pt iris recoloring + catchlights, and zero-bleed lip recoloring.
4. **Full Custom Backgrounds & Animated Borders**:
   - *Local v2.0*: Clean foreground alpha matte replaces room backgrounds with animated `cyber_tokyo`, `synth_grid`, `ember_forge`, `starfield_nebula`, or any `--bg-image`, framed by `cyber_hud`, `gold_cinema`, or `neon_pulse` animated borders.
   - *Colab GPU upgrade*: **MODNet / BiRefNet / SAM 2.1 Alpha Matting** (strand-level hair edges!) + **IC-Light** background-consistent neural relighting so neon reflections from Cyber Tokyo actually bounce off skin & wet hair!

---

## 3. Custom Motion, OpenPose, 3D Models, 360° Camera & Male/Female Asset Merging

1. **OpenPose Skeleton & 3D Motion Capture (Working Locally Today!)**:
   - `omnilayer.py openpose` extracts **33 body joints + 42 hand joints + 478 face landmarks** into BOTH a neon OpenPose preview video and `outputs/openpose_motion.json`.
   - Use `openpose_motion.json` to drive:
     - Our offline **360° Three.js 3D Studio** (`Studio3D.html`)
     - **ControlNet OpenPose / MusePose / MimicMotion** on Colab L4/A100 GPU to transfer ANY dance motion onto ANY male, female, Spartan, anime, or animal character!
2. **360° Camera & Merging Public Male/Female 3D Assets with Rigging**:
   - **Browser 360° Interactive Viewer (Ready Today)**: `Studio3D.html` uses local offline Three.js r180 with full 360° orbit camera, Male / Female / Merged Spartan / Cyber VTuber base rigs, live wet-hair / glowing-gel / metallic skin / eye / lip controls, and custom 3D stages.
   - **Production Asset-Merging Pipeline (Public CC0 / Open Assets → Unified Rig)**:
     1. **Base Mesh Sources**: Public **MakeHuman / MPFB2** (CC0), **VRM / VRoid Studio** (open humanoid standard with ARKit 52 blendshapes!), **SMPL-X**, or your existing Google Drive 3D waves (`wave80-tensorart-3d-models`, `wave84-3d-stage-models-vol3`, `teleion_3d_megapack_2026-12-20`).
     2. **Modular Part Merging**: Attach head from Asset A + athletic/dancer body from Asset B + Spartan helmet/cape/shield props onto a single standardized **Mixamo / Humanoid / VRM bone hierarchy** (in Blender Python or Three.js `SkeletonUtils`).
     3. **Motion Retargeting**: Map `openpose_motion.json` (or BVH/FBX mocap) onto the merged rig → render full **360° orbit camera turntables** or **Stereo-VR 180°/360° equirectangular video**!

---

## 4. Full AI VTuber System (Clip Commentary, News, Live Chat, Jokes)

### Working Local Prototype (Built Today!)
- **`engine/vtuber_studio.py`** renders a playable **AI VTuber Clip-Commentator MP4** with:
  - Spoken neural voiceover + jokes reacting to your stylized dance clip
  - Real audio-driven mouth-open & vowel-width lip-sync, natural blinking, eyebrow emotion raises, head bob, live EQ bars, simulated live chat box, auto-captions, and ducked Phonk background music!
- **`Studio3D.html`** also includes live **Browser Web Speech TTS + 3D Jaw/Lip-Sync** so you can type any joke or headline and watch your 360° 3D avatar speak it live!

### Production Live-Streaming AI VTuber Stack (YouTube / TikTok / Twitch Live)
```
[Input Triggers]
  ├─ Live Chat (YouTube / Twitch / TikTok WebSocket)
  ├─ Trending News / RSS / Clip Metadata (Whisper transcript + VLM frame captioning)
  └─ Scheduled Comedy Bits / Soundboard Triggers
          │
          ▼
[Persona & Comedy Brain (LLM)]
  ├─ System Prompt: witty, fast-paced clip reactor persona + safety filter + memory
  └─ Outputs: short punchy text + emotion tag ([laugh], [shocked], [smirk], [hype])
          │
          ▼
[Low-Latency Voice & Lip-Sync (<300 ms)]
  ├─ Streaming Neural TTS: Kokoro-82M (Apache 2.0, ultra-fast) / Chatterbox / ElevenLabs
  └─ Phoneme → ARKit 52-Blendshape Visemes (A/E/I/O/U/M/F + smile/brow/blink)
          │
          ▼
[Real-Time Avatar Renderer (60 fps)]
  ├─ Option 1 (Fastest 3D): Three.js / VRM (`@pixiv/three-vrm`) or Unity/VSeeFace via VMC/OSC
  ├─ Option 2 (Photoreal 2D/Video): LivePortrait / MuseTalk / EchoMimic on Colab A100/L4
  └─ Composited with Custom Neon Reaction Border + PiP Clip + Auto-Captions → OBS Virtual Cam!
```
