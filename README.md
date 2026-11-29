# Open Reachy

An open-source, **fully parameterized, 3D-printable Raspberry Pi 4 desktop companion robot** inspired by the Reachy Mini silhouette—engineered for a **~€238 Europe/AliExpress budget build** (under half the EU price of Reachy Mini Wireless, using an existing Pi 4 & Pi Camera rev 1.3).

![Open Reachy — Three-Quarter CAD Render](outputs/cad/renders/three-quarter.png)

> **Status:** Validated digital engineering candidate (**9/9 CAD checks**, **8/8 mechanical hardware-mount checks**, **39/39 pytest**, **50 Hz MuJoCo simulation**). Print fit coupons on your printer and perform bench power/horn/thermal checks before bulk fabrication. *(Independent open DIY project; not affiliated with Pollen Robotics or Hugging Face. References Pollen Robotics' Apache-2.0 `reachy_mini` SDK.)*

---

## Key Features

- **Full 6-DOF Closed-Chain Stewart Head + ±60° Powered Body Yaw:** Smooth, continuous expressive motion driven by **7× FEETECH SCS0009** serial bus servos on a **single Waveshare Bus Servo Adapter (A)** (one protocol, no U2D2 required).
- **Master-Parameterized 3D-Printable CAD (`cad_v2/` → `outputs/cad/`):** Genuine B-Rep parameter-driven FreeCAD 1.1.4 model (`MasterParameters` drives `ExteriorScale = 1.20`, `ShellWall = 2.4 mm`, `FitClearance`, `YawLimitDeg`)—31 watertight manifold STLs (`~820 cm³`) fitting a **Prusa CORE One+** (`250 × 220 × 270 mm`), plus complete solid STEP.
- **Smooth Antenna-Free Exterior & Zero Stilts:** Mirror-symmetric analytic superellipsoid head (`0.44 mm` median fidelity to the antenna-free silhouette), Stewart mechanism elevated cleanly on `BearingCarrierRiser` so the head seats flush on `NativeNeckCarrier`, 360°-sealed underside behind the compact rear foot interface, and zero outer-shell boss protrusions.
- **Animated Blue 8×8 LED Eyes (`firmware/eyes/`):** Dedicated Raspberry Pi Pico 2 + 74AHCT125 level shifter + dual MAX7219 drivers + LuckyLight KWM-20882CBA blue 8×8 matrices behind dark bezels and `0.8 mm` translucent diffusers (`idle`, `happy`, `curious`, `surprised`, `sleepy`, `listening`, `thinking`, auto-blink).
- **Far-Field Voice & Active Cooling:** Seeed **ReSpeaker Lite** (XMOS XU316 hardware AEC/NS/AGC + built-in 5 W amp, `~€25` EU) behind dual front foot acoustic slots, **Visaton FRS 5 X** front chest speaker, vertical **Raspberry Pi 4** with Official Case Fan + rear vents, and **Pi Camera rev 1.3** chin camera.
- **50 Hz MuJoCo Physics Simulation (`outputs/simulation/`):** Closed-chain 24-second expressive choreography (`0.83 µm` max closure error, `0.36 mm / 0.52°` tracking, `0.34 ms` mean cycle time, explicit SCS0009 torque audit).

![Open Reachy — MuJoCo 6-DOF Expressive Motion Storyboard](outputs/simulation/preview.png)

---

## Quick Links

| Resource | Path |
|---|---|
| **Interactive Illustrated Assembly Guide (HTML)** | [`outputs/assembly-guide/index.html`](outputs/assembly-guide/index.html) *(10 progressive CAD steps, ~€238 BOM, 31 STL links, wiring diagram, 7-stage bench testing)* |
| **Markdown Assembly Guide** | [`outputs/assembly-guide/ASSEMBLY_GUIDE.md`](outputs/assembly-guide/ASSEMBLY_GUIDE.md) |
| **Native Parametric CAD (FreeCAD 1.1.4)** | [`outputs/cad/reachy-mini-parametric.FCStd`](outputs/cad/reachy-mini-parametric.FCStd) *(launch via `cad_v2/open_in_freecad.FCMacro` for live recompute)* |
| **Full Exploded View (Labeled PNG, Clean PNGs & Interactive FCStd)** | [`outputs/cad/renders/exploded-labeled.png`](outputs/cad/renders/exploded-labeled.png), [`exploded-full.png`](outputs/cad/renders/exploded-full.png), [`exploded-side.png`](outputs/cad/renders/exploded-side.png), [`outputs/cad/open-reachy-exploded.FCStd`](outputs/cad/open-reachy-exploded.FCStd) |
| **Printable STLs (31 files) & Complete STEP** | [`outputs/cad/stl/`](outputs/cad/stl/) & [`outputs/cad/reachy-mini-printable.step`](outputs/cad/reachy-mini-printable.step) |
| **Verified EU / CZ Shopping List & Rod Specs** | [`docs/SHOPPING_LIST.md`](docs/SHOPPING_LIST.md) *(exact clickable CZ/EU/AliExpress sample links + measured 85 mm rod & ball dimensions)* |
| **BOM & Validation Reports** | [`outputs/cad/bom.json`](outputs/cad/bom.json), [`outputs/cad/validation-report.json`](outputs/cad/validation-report.json), [`outputs/cad/hardware-mount-audit.json`](outputs/cad/hardware-mount-audit.json) |
| **MuJoCo Motion Video & Diagnostics** | [`outputs/simulation/motion.mp4`](outputs/simulation/motion.mp4), [`outputs/simulation/motion.gif`](outputs/simulation/motion.gif), [`outputs/simulation/diagnostics.json`](outputs/simulation/diagnostics.json) |
| **Pico 2 LED Eye Firmware** | [`firmware/eyes/`](firmware/eyes/) |
| **50 Hz Motion Planner & MuJoCo Backend** | [`robot_runtime/`](robot_runtime/) |
| **Polyglot Interaction & Socratic Tutor** | [`interaction/`](interaction/) & [`docs/INTERACTION_ARCHITECTURE.md`](docs/INTERACTION_ARCHITECTURE.md) *(RU/CS/EN standby/wake, Layers A+B+D chatter filter, Piper TTS + WALL-E chirps, dual child-safety guard)* |
| **Hardware Spec Registry & CAD Guardrails** | [`cad_v2/hardware_specs.json`](cad_v2/hardware_specs.json), [`.github/copilot-instructions.md`](.github/copilot-instructions.md) |
| **Engineering Research History** | [`RESEARCH_REPORT.md`](RESEARCH_REPORT.md) |

---

## Opening, Rebuilding & Verifying

### Open Native CAD in FreeCAD 1.1.4 (with Live `MasterParameters`)
```sh
open -n -a FreeCAD --args "$PWD/cad_v2/open_in_freecad.FCMacro"
```

### Open the Illustrated Assembly Guide & Simulation Video
```sh
open outputs/assembly-guide/index.html
open outputs/simulation/motion.mp4
```

### Rebuild CAD, Run All Automated Mechanical Guardrails & Tests
```sh
python3 scripts/run_freecad.py cad_v2/build.py
python3 scripts/run_freecad.py cad_v2/validate.py
python3 scripts/run_freecad.py cad_v2/check_hardware_mounts.py
uv run python simulation/cad_v2_sim.py
uv run pytest -q
```

---

## Repository Structure

```text
open-reachy/
├── cad_v2/                    # Master-parameterized FreeCAD builders, hardware_specs.json & validators
├── simulation/                # MuJoCo 3.3.0 closed-chain CAD simulation & expressive choreography
├── firmware/eyes/             # Raspberry Pi Pico 2 MicroPython 8x8 blue LED eye controller
├── robot_runtime/             # 50 Hz C2 continuous motion planner, schema & MuJoCo backend
├── outputs/
│   ├── cad/                   # Canonical FCStd, solid STEP, 31 STLs, renders, BOM & audit JSONs
│   ├── simulation/            # Canonical MP4/GIF, storyboard preview, diagnostics & MuJoCo scene
│   └── assembly-guide/        # Interactive HTML & Markdown guide, 10 step PNGs & SVG wiring diagram
├── references/                # Pinned upstream URDF/MuJoCo references, user photos & manufacturer docs
├── research/                  # Requirements, BOM research & bearing selection evidence
├── scripts/ & tooling/        # Isolated FreeCAD CLI runner & tool configuration
├── tests/                     # 39 automated pytest tests (CAD mounts, firmware, runtime, kinematics)
└── .github/                   # Persistent LLM CAD redesign guardrails (copilot-instructions.md)
```
