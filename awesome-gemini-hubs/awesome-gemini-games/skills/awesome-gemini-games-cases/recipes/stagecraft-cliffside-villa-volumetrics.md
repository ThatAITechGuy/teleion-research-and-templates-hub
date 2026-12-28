# Recipe: StageCraft Cliffside Glass Villa, Volumetric Clouds & Pool Caustics

> **Source Hub:** `awesome-gemini-games` · **Guard / QA Verdict:** `AAA ArchViz Interactive World (0 console errors)`  
> **Stack:** `Three.js WebGL2` · `323K Tris` · `24-Step Raymarched Clouds` · `Voronoi Caustics` · `Interactive Sun`  
> **Measured Telemetry:** `323K tris · 24-step volumetrics · 3 verified macro crops`

<table>
<tr>
<td width="48%"><img src="../../../media/StageCraft_Villa_ArchViz_Loop.gif" alt="StageCraft Cliffside Glass Villa, Volumetric Clouds & Pool Caustics animated preview"></td>
<td width="52%"><img src="../../../media/StageCraft_Villa_4Shot_Capstone.jpg" alt="StageCraft Cliffside Glass Villa, Volumetric Clouds & Pool Caustics 4-shot sheet"></td>
</tr>
</table>

## 1. How It Was Made

Explorable architectural 3D world featuring recessed glazed villa interiors (banning flat box stickers), 24-step raymarched volumetric cloud dome, animated Voronoi underwater pool caustics, and interactive time-of-day lighting.

**Live Reference Implementation:** [https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/aaa_studio/stagecraft_villa_volume](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/aaa_studio/stagecraft_villa_volume)

## 2. Step-by-Step Rebuild Architecture

1. **Ground Geometry in Real Assets (`AP-R01`, `AP-R13`):** Never use bare `BoxGeometry` or stacked primitives for hero subjects, rocks, or flora. Serve real CAD `.glb` and CC0 4K Poly Haven `.gltf` photogrammetry assets via read-only local HTTP routes (`0 B` duplicated across projects).
2. **Layer 3-Frequency 10-Channel PBR (`AP-R10`, `AP-R15`):** Combine macro world-space grime/puddle masks (dropping roughness to `0.03` inside water pools), meso 1K–2K scanned PBR (`Albedo`, `Normal`, `Roughness`, `Metalness`, `AO`, `Displacement`), and micro `12x–24x` tiled normal detail with GPU `dFdx/dFdy` LEADR roughness broadening.
3. **Real HDRI + Cinema EffectComposer (`AP-R14`):** Load a real 32-bit `.hdr` PMREM environment (`0` `AmbientLight`s), attach `RGBA16F RenderPass -> Hardware GTAOPass -> restrained UnrealBloomPass (threshold 1.45–2.05, strength 0.11–0.18) -> ACESFilmic OutputPass -> Kodak2383CinemaShaderPass`, plus planar `Reflector` mirrors where wet.
4. **Broadcast Procedural Audio (Zero Robotic TTS):** Synthesize 48 kHz stereo DSP foley/music in pure NumPy or WebAudio with an acoustic transient in `0.0–0.35s`, mastered via 2-pass FFmpeg `loudnorm` to `-14.0 LUFS / <= -1.5 dBTP` with mono-safe sub-bass (`< 120 Hz`, correlation `>= 0.85`).
5. **Run the Directed Anti-Cartoon Guarding Loop (`AP-R16`):** Capture 4 cinema/gameplay shots + 3 close-up macro crops, visually inspect every image, run `anti_cartoon_guard_graph.py --strict-gate`, iterate until `composite_score >= 82/100` (`0` critical flags), and atomically roll back any pass that drops `> 0.5` points.

## 3. Copyable Starter Prompt

```text
Rebuild "StageCraft Cliffside Glass Villa, Volumetric Clouds & Pool Caustics" using Three.js WebGL2, 323K Tris, 24-Step Raymarched Clouds, Voronoi Caustics, Interactive Sun.
Requirements:
- Ground hero geometry on real CAD/photogrammetry meshes or smooth high-density displaced surfaces (ban bare BoxGeometry / plastic low-poly primitives).
- Layer 3-scale scanned PBR (Macro grime/puddle mask + Meso 2K PBR + Micro 16x LEADR normal) under a real 32-bit .hdr PMREM environment.
- Wire Hardware GTAOPass + planar wet Reflector + restrained bloom (threshold >= 1.55, strength <= 0.16) + Kodak 2383 film print LUT with 50-85mm telephoto lenses.
- Master procedural zero-TTS audio to -14 LUFS / <= -1.5 dBTP with a bright Frame-0 hook (YAVG >= 30).
- Capture 4 shots + 3 macro crops, run anti_cartoon_guard_graph.py, and iterate until Composite >= 85/100 with 0 critical flags and 0 console errors.
```
