# Seven-actuator smooth-motion concept

## Open / run (macOS)

From `/Users/magom001/Documents/projects/pi-bot`:

```sh
open outputs/simulation/motion.mp4
open outputs/simulation/preview.png
.venv/bin/mjpython outputs/simulation/model/viewer.py
.venv/bin/python -m robot_runtime.run --seconds 36 --retarget-at 14 --blend-seconds 4
.venv/bin/mjpython -m robot_runtime.run --view --seconds 36 --retarget-at 14 --blend-seconds 4
```

`viewer.py` loops **recorded integrated states**; `robot_runtime.run --view`
executes live IK/physics and measured wall-paced 50 Hz control. Neither drives
hardware. Close the viewer to exit. macOS GUI requires `mjpython`.
The replay wrapper resolves all files relative to itself, not the working directory.

## Rerun / verify

```sh
.venv/bin/python -m simulation.motion --render
.venv/bin/python outputs/simulation/model/viewer.py --check
.venv/bin/python -m simulation.validate_outputs --native
.venv/bin/python -m pytest -q --tb=short tests/test_robot_runtime.py tests/test_simulation_reference.py tests/test_simulation_motion.py
```

Exporter uses pinned project packages plus existing ffmpeg/ffprobe. It picks up
final shared CAD head STLs and `outputs/cad/body-layout.json`. `--reuse-model`
keeps the current frozen model/assets while rerunning motion. `--trajectory axes`
provides the older isolated-axis diagnostic, **not the default organic sequence**.
Alternate `--head-definition`, `--head-exterior`, `--head-face`, `--body-layout`
are explicitly estimated concept inputs; altered geometry/load must pass checks.

Default **36-second continuous** XYZ/orientation/independent-body-yaw motion:
C2 lead-in 0–3 s, actual mid-motion moving-sequence retarget requested at 14 s,
completed at 18 s, neutral return 32–34 s, settle 34–36 s. Quintic boundary
conditions match commanded pose/velocity/acceleration in a bounded SO(3) log
chart. Analytical Stewart IK produces all six motor targets; passive joints
and five explicit loop closures remain solver-controlled. **No state resets,
pose teleportation, arbitrary servo sine waves or learned policy.**

## Outputs

- `motion.mp4`, `motion.gif`, `preview.png`: primary rounded exterior.
- `engineering-preview.png`: separate internal-envelope cutaway, not an exterior design.
- `motion-diagnostics.json`: actual closure/tracking/forces/foot invariance, C2 events.
- `sampled-rod-clearance.json`: conservative **721 sampled integrated states**.
- `render-validation.json`: nonblank frames and encoded frame count.
- `../runtime/diagnostics.json`, `cycles.csv`: real host work/cycle/jitter/deadline telemetry.
- `model/robot.xml`: native seven-actuator model with closed-neutral keyframe.
- `model/trajectory.npz`: integrated positions, controls, timestamps, sequence labels,
  desired poses and observed head positions.
- `portable-model.zip`: model, meshes, standalone wrapper and pure eye-pattern helpers.
- `model/adaptation.json`, head/body payload JSONs: provenance/frame/mass policies.

Unzip without changing folder structure, then:

```sh
mjpython /absolute/path/to/model/viewer.py
python /absolute/path/to/model/viewer.py --check
```

Portable playback needs `mujoco==3.3.0`, `numpy==2.2.5`; not SDK/Rust/Pillow/ffmpeg.
XML alone has no time-varying controller: use the wrapper for replay or the
project runtime for live execution. `robot_runtime/README.md` and
`robot_runtime/onnx-interface.json` document the replaceable typed generator,
observation/action schema and future trained-model requirements.

## Geometry / hardware status

Immutable Pollen Robotics `reachy_mini` reference commit
`44ef44873ed3e8cb8052801771b799dd85522b6a`, Apache-2.0, remains **nine actuators**.
Derived model has **seven**: full six-actuator Stewart head plus independent yaw.
Both antenna motor/hinge/body branches, rods, cases and associated hardware are
removed, not hidden/inactive. Selected yaw is **±60° (120° total)**; reference
±160° is provenance only. Conservative demonstrated yaw stays within ±0.2 rad.

One enlarged rounded **306×296×142 mm** torso, 8 mm table shadow gap, encloses
the unchanged fixed foot/horn/pivot and rotating electronics. No side electronics
pod or thick exposed pedestal. Pi/cooler, fan, XVF3800, speaker, U2D2, USB3 hub,
two Pololu regulators and fused distribution rotate inside the torso. Only
mains adapters remain outside. Head and mechanism world poses remain unchanged.
Shared cosmetic meshes are visual-only, never convex colliders falsely filling
their hollow cavities. Old cosmetic/stock speaker visuals are hidden; mechanical
reference interfaces and original collision proxies remain.

Estimated additions: **222 g head**, **1083 g rotating torso** (750 g printed
body/mounts/ducts, 288 g modules, 45 g harness), **21 g fixed entries/harness**.
Shell centroid uses shared CAD solid integration; inertia tensors remain simple
box proxies. Stock lumped cosmetic/electronics mass is deliberately retained,
so this is conservative double-counting, **not measured mass validation**.
Antenna subtraction removes exact 10.5926 g moving branches each plus provisional
16 g fixed case/motor allocation each, with updated head COM/tensor: 53.1852 g total.

Eyes use the **authoritative** `firmware/eyes/eye_patterns.py` 8×8 renderer:
idle/happy/curious/surprised/sleepy/listening/thinking, gaze and blink. Pico
MicroPython/MAX7219 code exists and host tests pass, but physical electrical
validation is pending. Runtime high-level eye JSON protocol v1 is defined, not
sent; no hardware driver/main is executed by the portable viewer. Check blue
common-cathode pinout, 74AHCT125 translation, current setting/brightness,
decoupling and USB power before wiring.

## What checks do NOT prove

Rod screening clips actual mesh triangles at torso cuts, proves containment
inside the declared convex inner ellipsoid and 70 mm shoulder aperture,
checks retained moving/head-cosmetic meshes at the shoulder slab,
and uses exact oriented-rectangle
radial/vertical module separation. It excludes non-geometric harness bookkeeping.
This is **sampled conservative screening**, not complete CAD interference,
full workspace/singularity/torque validation, mounting/deck strength, cable
slack/fatigue, plug routing, acoustics, airflow, physical rated-5 V performance,
thermal/current proof or manufacturing readiness. CAD separately reports its
static/core-yaw tests; two head walls remain native-only in STEP handoff.

Body exceeds the printer bed: quarter-panel joints/fasteners need engineering.
Idealized reference `perfect_actuator` gains/forces are unidentified. Simulated
forces are **not hardware torque/current requirements**. Real host deadline
misses are reported honestly; 50 Hz wall pacing is not physical real-time assurance.
