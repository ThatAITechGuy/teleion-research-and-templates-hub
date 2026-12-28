# Recipe: 2.85M-Tri Real-CAD BMW M4 & 4K Photogrammetry Mossy Canyon

> **Source Hub:** `awesome-gemini-videos` · **Guard / QA Verdict:** `90.5 PASS (Shot 3: 97.0 · Pass 0 Blocky: 11.7 REJECT)`  
> **Stack:** `Three.js r188` · `Real CAD (m4.glb)` · `4K Photogrammetry` · `Hardware GTAO` · `Kodak 2383` · `-14 LUFS`  
> **Measured Telemetry:** `2.85M tris · OKLab P90 0.035 · Flat 5.1-15.1% · -13.99 LUFS · 0 QA warnings`

<table>
<tr>
<td width="48%"><img src="../../../media/MillionTri_M4_Cinema_Loop.gif" alt="2.85M-Tri Real-CAD BMW M4 & 4K Photogrammetry Mossy Canyon animated preview"></td>
<td width="52%"><img src="../../../media/MillionTri_M4_4Shot_Cinema.jpg" alt="2.85M-Tri Real-CAD BMW M4 & 4K Photogrammetry Mossy Canyon 4-shot sheet"></td>
</tr>
</table>

### Guarding-Loop Pass Progression (`Pass 0 -> Pass 3`)

![Guard Pass Progression](../../../media/MillionTri_M4_GuardPass_Progression.jpg)

## 1. How It Was Made

2,852,448 real non-primitive triangles (BMW M4 CAD + 4K Poly Haven mossy boulders, 162K-tri pine roots, 2K ferns, 320x320 displaced wet canyon road), 10-channel weathering, planar Reflector puddles, and rain-in-pines NumPy DSP score.

**Live Reference Implementation:** [https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/cinema_real_assets/million_tri_m4_cinema](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/cinema_real_assets/million_tri_m4_cinema)

## 2. Step-by-Step Rebuild Architecture

1. **Ground Geometry in Real Assets (`AP-R01`, `AP-R13`):** Never use bare `BoxGeometry` or stacked primitives for hero subjects, rocks, or flora. Serve real CAD `.glb` and CC0 4K Poly Haven `.gltf` photogrammetry assets via read-only local HTTP routes (`0 B` duplicated across projects).
2. **Layer 3-Frequency 10-Channel PBR (`AP-R10`, `AP-R15`):** Combine macro world-space grime/puddle masks (dropping roughness to `0.03` inside water pools), meso 1K–2K scanned PBR (`Albedo`, `Normal`, `Roughness`, `Metalness`, `AO`, `Displacement`), and micro `12x–24x` tiled normal detail with GPU `dFdx/dFdy` LEADR roughness broadening.
3. **Real HDRI + Cinema EffectComposer (`AP-R14`):** Load a real 32-bit `.hdr` PMREM environment (`0` `AmbientLight`s), attach `RGBA16F RenderPass -> Hardware GTAOPass -> restrained UnrealBloomPass (threshold 1.45–2.05, strength 0.11–0.18) -> ACESFilmic OutputPass -> Kodak2383CinemaShaderPass`, plus planar `Reflector` mirrors where wet.
4. **Broadcast Procedural Audio (Zero Robotic TTS):** Synthesize 48 kHz stereo DSP foley/music in pure NumPy or WebAudio with an acoustic transient in `0.0–0.35s`, mastered via 2-pass FFmpeg `loudnorm` to `-14.0 LUFS / <= -1.5 dBTP` with mono-safe sub-bass (`< 120 Hz`, correlation `>= 0.85`).
5. **Run the Directed Anti-Cartoon Guarding Loop (`AP-R16`):** Capture 4 cinema/gameplay shots + 3 close-up macro crops, visually inspect every image, run `anti_cartoon_guard_graph.py --strict-gate`, iterate until `composite_score >= 82/100` (`0` critical flags), and atomically roll back any pass that drops `> 0.5` points.

## 3. Copyable Starter Prompt

```text
Rebuild "2.85M-Tri Real-CAD BMW M4 & 4K Photogrammetry Mossy Canyon" using Three.js r188, Real CAD (m4.glb), 4K Photogrammetry, Hardware GTAO, Kodak 2383, -14 LUFS.
Requirements:
- Ground hero geometry on real CAD/photogrammetry meshes or smooth high-density displaced surfaces (ban bare BoxGeometry / plastic low-poly primitives).
- Layer 3-scale scanned PBR (Macro grime/puddle mask + Meso 2K PBR + Micro 16x LEADR normal) under a real 32-bit .hdr PMREM environment.
- Wire Hardware GTAOPass + planar wet Reflector + restrained bloom (threshold >= 1.55, strength <= 0.16) + Kodak 2383 film print LUT with 50-85mm telephoto lenses.
- Master procedural zero-TTS audio to -14 LUFS / <= -1.5 dBTP with a bright Frame-0 hook (YAVG >= 30).
- Capture 4 shots + 3 macro crops, run anti_cartoon_guard_graph.py, and iterate until Composite >= 85/100 with 0 critical flags and 0 console errors.
```
