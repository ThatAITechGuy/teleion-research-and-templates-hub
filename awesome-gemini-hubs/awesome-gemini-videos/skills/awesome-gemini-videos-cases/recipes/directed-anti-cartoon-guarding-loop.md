# Recipe: 6-Node Directed Anti-Cartoon Guarding Loop & Zero-TTS Audio Pipeline

> **Source Hub:** `awesome-gemini-videos` · **Guard / QA Verdict:** `100% Separation (3/3 Proc REJECT vs 4/4 Cinema PASS)`  
> **Stack:** `Python CV DAG` · `OKLab Chroma` · `1/f^beta PSD` · `Flat-Region Detector` · `Atomic Rollback`  
> **Measured Telemetry:** `4/4 unit tests PASS · 0.5pt rollback trigger · 0 robotic TTS`

<table>
<tr>
<td width="48%"><img src="../../../media/AntiCartoon_Guarding_Loop_Graph_Dashboard.png" alt="6-Node Directed Anti-Cartoon Guarding Loop & Zero-TTS Audio Pipeline animated preview"></td>
<td width="52%"><img src="../../../media/MillionTri_M4_GuardPass_Progression.jpg" alt="6-Node Directed Anti-Cartoon Guarding Loop & Zero-TTS Audio Pipeline 4-shot sheet"></td>
</tr>
</table>

## 1. How It Was Made

Deterministic 6-node verification graph separating blocky procedural baselines (57.9-66.2 REJECT) from real-CAD / 4K photogrammetry cinema (88.9-97.0 PASS), coupled with 2-pass FFmpeg -14 LUFS mastering and append-only JSONL ledgers.

**Live Reference Implementation:** [https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/cinema_real_assets](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/cinema_real_assets)

## 2. Step-by-Step Rebuild Architecture

1. **Ground Geometry in Real Assets (`AP-R01`, `AP-R13`):** Never use bare `BoxGeometry` or stacked primitives for hero subjects, rocks, or flora. Serve real CAD `.glb` and CC0 4K Poly Haven `.gltf` photogrammetry assets via read-only local HTTP routes (`0 B` duplicated across projects).
2. **Layer 3-Frequency 10-Channel PBR (`AP-R10`, `AP-R15`):** Combine macro world-space grime/puddle masks (dropping roughness to `0.03` inside water pools), meso 1K–2K scanned PBR (`Albedo`, `Normal`, `Roughness`, `Metalness`, `AO`, `Displacement`), and micro `12x–24x` tiled normal detail with GPU `dFdx/dFdy` LEADR roughness broadening.
3. **Real HDRI + Cinema EffectComposer (`AP-R14`):** Load a real 32-bit `.hdr` PMREM environment (`0` `AmbientLight`s), attach `RGBA16F RenderPass -> Hardware GTAOPass -> restrained UnrealBloomPass (threshold 1.45–2.05, strength 0.11–0.18) -> ACESFilmic OutputPass -> Kodak2383CinemaShaderPass`, plus planar `Reflector` mirrors where wet.
4. **Broadcast Procedural Audio (Zero Robotic TTS):** Synthesize 48 kHz stereo DSP foley/music in pure NumPy or WebAudio with an acoustic transient in `0.0–0.35s`, mastered via 2-pass FFmpeg `loudnorm` to `-14.0 LUFS / <= -1.5 dBTP` with mono-safe sub-bass (`< 120 Hz`, correlation `>= 0.85`).
5. **Run the Directed Anti-Cartoon Guarding Loop (`AP-R16`):** Capture 4 cinema/gameplay shots + 3 close-up macro crops, visually inspect every image, run `anti_cartoon_guard_graph.py --strict-gate`, iterate until `composite_score >= 82/100` (`0` critical flags), and atomically roll back any pass that drops `> 0.5` points.

## 3. Copyable Starter Prompt

```text
Rebuild "6-Node Directed Anti-Cartoon Guarding Loop & Zero-TTS Audio Pipeline" using Python CV DAG, OKLab Chroma, 1/f^beta PSD, Flat-Region Detector, Atomic Rollback.
Requirements:
- Ground hero geometry on real CAD/photogrammetry meshes or smooth high-density displaced surfaces (ban bare BoxGeometry / plastic low-poly primitives).
- Layer 3-scale scanned PBR (Macro grime/puddle mask + Meso 2K PBR + Micro 16x LEADR normal) under a real 32-bit .hdr PMREM environment.
- Wire Hardware GTAOPass + planar wet Reflector + restrained bloom (threshold >= 1.55, strength <= 0.16) + Kodak 2383 film print LUT with 50-85mm telephoto lenses.
- Master procedural zero-TTS audio to -14 LUFS / <= -1.5 dBTP with a bright Frame-0 hook (YAVG >= 30).
- Capture 4 shots + 3 macro crops, run anti_cartoon_guard_graph.py, and iterate until Composite >= 85/100 with 0 critical flags and 0 console errors.
```
