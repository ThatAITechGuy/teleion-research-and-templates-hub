# Awesome Gemini Videos — Reproducible Build Recipes

Step-by-step recipes showing exact real-CAD / 4K photogrammetry assets, lighting rigs, audio mastering, and Guarding-Loop pass criteria for 5 visually audited builds.

| Recipe | Guard Verdict | Stack | Preview |
| :--- | :--- | :--- | :--- |
| [**2.85M-Tri Real-CAD BMW M4 & 4K Photogrammetry Mossy Canyon**](million-tri-bmw-m4-canyon.md) | `90.5 PASS (Shot 3: 97.0 · Pass 0 Blocky: 11.7 REJECT)` | Three.js r188, Real CAD (m4.glb), 4K Photogrammetry | [GIF](../../../media/MillionTri_M4_Cinema_Loop.gif) · [4-Shot](../../../media/MillionTri_M4_4Shot_Cinema.jpg) |
| [**830K-Tri Photogrammetry Pacific Northwest Forest Stream & Brass Lantern**](photogrammetry-forest-stream-dusk.md) | `93.4 PASS (0.0% blocky on hero macro)` | Three.js r188, Poly Haven 4K Scans, mossy_forest_2k.hdr | [GIF](../../../media/Photogrammetry_Forest_Dusk_Loop.gif) · [4-Shot](../../../media/Photogrammetry_Forest_Dusk_4Shot_Cinema.jpg) |
| [**Skunk Works Bay 04 Real-CAD SR-71A Blackbird & F-22A Stealth Hangar**](skunkworks-real-cad-hangar.md) | `90.9 PASS (climbed from 65.9 REJECT in Pass 1)` | Three.js r188, SR-71 + F-22 CAD, Dual .hdr IBL | [GIF](../../../media/SkunkWorks_RealCAD_Loop.gif) · [4-Shot](../../../media/SkunkWorks_RealCAD_4Shot_Cinema.jpg) |
| [**Wet-Noir Real-CAD Coupe in Brutalist Rain Colonnade**](wet-noir-real-cad-coupe.md) | `88.9 PASS (climbed from 67.0 Pass 1)` | Three.js r188, coupe.glb (193K verts), shanghai_bund_2k.hdr | [GIF](../../../media/WetNoir_RealCAD_Coupe_Loop.gif) · [4-Shot](../../../media/WetNoir_RealCAD_Coupe_4Shot_Cinema.jpg) |
| [**6-Node Directed Anti-Cartoon Guarding Loop & Zero-TTS Audio Pipeline**](directed-anti-cartoon-guarding-loop.md) | `100% Separation (3/3 Proc REJECT vs 4/4 Cinema PASS)` | Python CV DAG, OKLab Chroma, 1/f^beta PSD | [GIF](../../../media/AntiCartoon_Guarding_Loop_Graph_Dashboard.png) · [4-Shot](../../../media/MillionTri_M4_GuardPass_Progression.jpg) |
