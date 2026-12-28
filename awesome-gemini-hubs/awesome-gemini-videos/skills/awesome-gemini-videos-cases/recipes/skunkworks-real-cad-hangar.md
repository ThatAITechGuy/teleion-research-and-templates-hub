# Recipe: Skunk Works Bay 04 Real-CAD SR-71A Blackbird & F-22A Stealth Hangar

> **Source Hub:** `awesome-gemini-videos` · **Guard / QA Verdict:** `90.9 PASS (climbed from 65.9 REJECT in Pass 1)`  
> **Stack:** `Three.js r188` · `SR-71 + F-22 CAD` · `Dual .hdr IBL` · `NASA Real-Photo Setpoints` · `Kodak 2383`  
> **Measured Telemetry:** `353,774 tris · OKLab P90 0.038 · Entropy 7.06b · -14.00 LUFS · 0 QA warnings`

<table>
<tr>
<td width="48%"><img src="../../../media/SkunkWorks_RealCAD_Loop.gif" alt="Skunk Works Bay 04 Real-CAD SR-71A Blackbird & F-22A Stealth Hangar animated preview"></td>
<td width="52%"><img src="../../../media/SkunkWorks_RealCAD_4Shot_Cinema.jpg" alt="Skunk Works Bay 04 Real-CAD SR-71A Blackbird & F-22A Stealth Hangar 4-shot sheet"></td>
</tr>
</table>

## 1. How It Was Made

353,774-tri dual stealth hangar with brushed titanium micro-normal, 2,552 instanced fasteners, 84 iris exhaust petals, 3D Mojave desert ridge outside blast doors, and 6-pass visual ratchet verified against live NASA photography.

**Live Reference Implementation:** [https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/cinema_real_assets/skunkworks_real_cad](https://github.com/ThatAITechGuy/teleion-neural-scene-lab/tree/main/observatory/cinema_real_assets/skunkworks_real_cad)

## 2. Step-by-Step Rebuild Architecture

1. **Ground Geometry in Real Assets (`AP-R01`, `AP-R13`):** Never use bare `BoxGeometry` or stacked primitives for hero subjects, rocks, or flora. Serve real CAD `.glb` and CC0 4K Poly Haven `.gltf` photogrammetry assets via read-only local HTTP routes (`0 B` duplicated across projects).
2. **Layer 3-Frequency 10-Channel PBR (`AP-R10`, `AP-R15`):** Combine macro world-space grime/puddle masks (dropping roughness to `0.03` inside water pools), meso 1K–2K scanned PBR (`Albedo`, `Normal`, `Roughness`, `Metalness`, `AO`, `Displacement`), and micro `12x–24x` tiled normal detail with GPU `dFdx/dFdy` LEADR roughness broadening.
3. **Real HDRI + Cinema EffectComposer (`AP-R14`):** Load a real 32-bit `.hdr` PMREM environment (`0` `AmbientLight`s), attach `RGBA16F RenderPass -> Hardware GTAOPass -> restrained UnrealBloomPass (threshold 1.45–2.05, strength 0.11–0.18) -> ACESFilmic OutputPass -> Kodak2383CinemaShaderPass`, plus planar `Reflector` mirrors where wet.
4. **Broadcast Procedural Audio (Zero Robotic TTS):** Synthesize 48 kHz stereo DSP foley/music in pure NumPy or WebAudio with an acoustic transient in `0.0–0.35s`, mastered via 2-pass FFmpeg `loudnorm` to `-14.0 LUFS / <= -1.5 dBTP` with mono-safe sub-bass (`< 120 Hz`, correlation `>= 0.85`).
5. **Run the Directed Anti-Cartoon Guarding Loop (`AP-R16`):** Capture 4 cinema/gameplay shots + 3 close-up macro crops, visually inspect every image, run `anti_cartoon_guard_graph.py --strict-gate`, iterate until `composite_score >= 82/100` (`0` critical flags), and atomically roll back any pass that drops `> 0.5` points.

## 3. Copyable Starter Prompt

```text
Rebuild "Skunk Works Bay 04 Real-CAD SR-71A Blackbird & F-22A Stealth Hangar" using Three.js r188, SR-71 + F-22 CAD, Dual .hdr IBL, NASA Real-Photo Setpoints, Kodak 2383.
Requirements:
- Ground hero geometry on real CAD/photogrammetry meshes or smooth high-density displaced surfaces (ban bare BoxGeometry / plastic low-poly primitives).
- Layer 3-scale scanned PBR (Macro grime/puddle mask + Meso 2K PBR + Micro 16x LEADR normal) under a real 32-bit .hdr PMREM environment.
- Wire Hardware GTAOPass + planar wet Reflector + restrained bloom (threshold >= 1.55, strength <= 0.16) + Kodak 2383 film print LUT with 50-85mm telephoto lenses.
- Master procedural zero-TTS audio to -14 LUFS / <= -1.5 dBTP with a bright Frame-0 hook (YAVG >= 30).
- Capture 4 shots + 3 macro crops, run anti_cartoon_guard_graph.py, and iterate until Composite >= 85/100 with 0 critical flags and 0 console errors.
```
