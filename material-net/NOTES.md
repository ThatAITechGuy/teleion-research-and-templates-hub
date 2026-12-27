# Material-Net: TRELLIS.2, Neural PBR, Relighting & 3D Binaries Audit

- **Verification Date:** `2026-12-27`
- **Scope:**
  - **37 pinned Hugging Face model manifests** (all 37/37 rechecked against exact commit SHAs; 34 README cards archived locally).
  - **48 GitHub 3D/PBR/upscaler/binary tool repositories** (`19` with downloadable binary release assets, `9` tagged source-only releases, `20` source-only repos without a GitHub latest release).
  - **31 pinned upstream code commits** (including completion of the 4 trailing repos interrupted at 11:35:46 EST: `voyager-so/voyager-trellis`, `TencentARC/Pixal3D@paper`, `DiffusionLight/DiffusionLight-Turbo-diffusers`, plus HTTP 404 confirmation for `ZqlwMatt/UltraTex` → `yiboz2001/UltraTex` and `voyager-so/trellis2-turbo` → `voyager-so/voyager-trellis`).

## Empirical Honesty & Separation of Concerns

1. **Metadata ≠ Execution:** Every byte total, file count, license tag, and gate status was verified directly from public Hugging Face and GitHub manifests on 27 December 2026. **Zero multi-GB checkpoints were downloaded or executed on this Mac.**
2. **Packaging ≠ Base Model:** Repackaged `Comfy-Org/*` repositories (e.g., `Comfy-Org/TRELLIS.2`, `Comfy-Org/UltraTex`, `Comfy-Org/Comfy-Tatami`, `Comfy-Org/marigold-v2-0`) bundle single-file or quantized weights for ComfyUI and may carry different file counts and byte totals than the upstream research repository while inheriting upstream license terms.
3. **Config-Only Hub Listings:** Watch out for hub repos whose file tree contains metadata/configs without weights — e.g. `Jingzhi03/UltraTex` (`0.004 GB`, 0 weight files) and `apple/DepthPro2` (`0.025 GB`, weights live in `apple/DepthPro2-S`, `DepthPro2-focal`, and `DepthPro2-coreml`).
4. **Access Gates & Commercial Terms:** Three listings are gated (`facebook/hyden-mogev2-surface-normal` manual, `facebook/sam-3d-objects` manual, `stabilityai/stable-fast-3d` auto). Several permissive-looking ComfyUI or research packages inherit non-commercial or territorial restrictions (`FLUX non-commercial`, `CC BY-NC 4.0`, `Tencent Hunyuan Community`, `Apple AMLR`, `FAIR non-commercial`). Always inspect the pinned license file before commercial deployment.
