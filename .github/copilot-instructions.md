# Repository Engineering Guardrails — Open Reachy CAD & Simulation

These rules are **mandatory** for every future LLM/agent session modifying CAD, hardware mounts, electronics, or simulation in this repository.

## 1. Never Guess Hardware Dimensions or Assume Symmetric Mounting Holes
- **Single source of truth:** `cad_v2/hardware_specs.json` defines every installed electronic/mechanical component, its exact dimensions, asymmetric hole offsets, shaft orientation, and verification status (`datasheet_verified`, `manufacturer_step_verified`, or `provisional_measure_before_print`).
- **Before modifying or adding any mount or servo bay:**
  1. Verify dimensions, hole spacing, asymmetric edge offsets (e.g. Raspberry Pi 4 holes are `3.5 mm` from the USB-C edge, **not centered**; Pi Camera v1.3 lens is `9.46 mm` from the bottom edge, **not centered**; Waveshare Bus Servo Adapter A holes are `37.0 × 28.0 mm`), and **servo shaft exit face & ear plane** (FEETECH SCS0009 shaft exits the `23.2 × 12.1 mm` top face along the `25.25 mm` axis, ears `6.85 mm` below top face at `28.50 mm` M2 pitch) from a primary manufacturer PDF/STEP/URL.
  2. Update `cad_v2/hardware_specs.json` with the exact citation (or explicitly mark unknown breakout outlines as `provisional_measure_before_print` with `provisional_fields`).
  3. Never hardcode unverified hole coordinates in `cad_v2/mechanism.py`, `cad_v2/shells.py`, or `cad_v2/electronics.py`.

## 2. Preserve Original Reachy Mini Proportions & True Parametric Design
- Keep exterior shells genuinely parameter-driven via `MasterParameters` in `outputs/cad/reachy-mini-parametric.FCStd`—never revert to imported STL shells or faceted mesh-to-solid conversions.
- Preserve uniform scaling (`ExteriorScale`) while keeping all purchased hardware, bearings, and linkages at **real size (`k = 1.0`)** and elevating the Stewart mechanism cleanly by `MechanismDZ` so `NativeNeckCarrier` seats flush inside the head (no floating stilts).
- Clip all shell-integrated bosses strictly inside `0.55 * ShellWall` so zero internal features ever protrude through the outer skin.

## 3. Mandatory FreeCAD Assembly Workbench & Verification Gate After ANY CAD Redesign
- **Always use FreeCAD's native Assembly Workbench (`Assembly::AssemblyObject` + `Assembly::JointGroup` + `JointObject` `GroundedJoint`/`Fixed`/`Revolute`/`Slider`, solved via `asm.solve()`)** for all multi-part designs and mechanism prototypes (`https://wiki.freecad.org/Assembly`).
- **Never skip NURBS-to-NURBS shell overlap checks** (`BodyLower↔BodyUpper`, `HeadRear↔HeadFront`).
- Every mating joint MUST pass both static (`d = 0`) AND physical insertion/hinge-swing sweep checks, and every screw MUST pass external screwdriver ray-cast checks.

A CAD change is **not complete** and MUST NOT be presented as validated until **every command below passes with exit code 0**:

```sh
python3 scripts/run_freecad.py cad_v2/build.py
python3 scripts/run_freecad.py cad_v2/validate.py
python3 scripts/run_freecad.py cad_v2/check_hardware_mounts.py
python3 scripts/run_freecad.py cad_v2/check_assembly_and_tooling.py
uv run pytest -q
```

Specifically, these automated gates block regressions on:
- Watertight manifold STLs & Prusa CORE One+ build volume (`250 × 220 × 270 mm`)
- Complete solid STEP round-trip
- Zero outer-shell protrusions
- Smooth continuous antenna-free head wall
- Exact 6-rod-to-head coaxial alignment (`< 0.05 mm`)
- Zero static part-to-part & part-to-hardware clashes
- Full `±60°` body yaw sweep & positive hard-stop engagement
- 19-pose 6-DOF Stewart swept clearance
- Live `MasterParameters` recompute regeneration
- **Exact hardware hole-to-mount coaxiality, asymmetric hole offsets, servo shaft axes, optical centering, and spec-registry provenance (`cad_v2/check_hardware_mounts.py`)**

## 4. Visual Inspection & Honesty Before Sign-Off
- After geometry changes, regenerate studio/step renders (`cad_v2/render_gui.FCMacro`, `cad_v2/render_assembly_steps.FCMacro`) and visually inspect closeups before claiming defects are resolved.
- Always distinguish **datasheet/STEP-verified mounts** from **provisional envelopes** that require caliper checks on delivered parts before bulk printing.
- Keep canonical outputs strictly in `outputs/{cad,simulation,assembly-guide}/`; never leave duplicate/superseded drafts lying around in `outputs/`.
