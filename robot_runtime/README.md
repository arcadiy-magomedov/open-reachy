# Smooth-motion execution (simulator only)

The reusable `robot_runtime` package is used by the rendered simulation and the
actual wall-paced runner. It contains **no physical-servo backend** and executes
no robot/USB/SPI actions. The selected 5 V hardware, firmware on a Pico, and
physical real-time behavior remain unvalidated.

## Run

From `/Users/magom001/Documents/projects/pi-bot`:

```sh
.venv/bin/python -m robot_runtime.run --seconds 36 --retarget-at 14 --blend-seconds 4
.venv/bin/mjpython -m robot_runtime.run --view --seconds 36 --retarget-at 14 --blend-seconds 4
.venv/bin/python -m simulation.motion --reuse-model --render
.venv/bin/python -m pytest -q tests/test_robot_runtime.py tests/test_simulation_motion.py tests/test_simulation_reference.py
```

Runner output: `outputs/runtime/diagnostics.json` and `cycles.csv`. The runner
samples at 50 Hz, holds each accepted high-level command for ten actual 2 ms
MuJoCo physics steps, and paces absolute wall-clock cycle deadlines. Measured
work, cycle intervals, wake lateness, jitter and deadline misses are reported.
**Wall pacing is not a hardware real-time guarantee.** Simulator time advances
by integration steps; host wall time can lag or jitter. A run can complete
motion validation while recording missed deadlines.
Simulator timestamps catch up after host delays; a future physical backend
requires its own missed-deadline/safe-hold policy, not compressed catch-up pulses.

The viewer requires `mjpython` on macOS. `--view` uses the real running backend,
not video replay. Closing its window ends the bounded run. Invalid commands or
generator errors abort and hold current simulated joint positions, never apply
invalid targets and never drive hardware.

## Interface and retargeting

`schema.MotionGenerator.generate(timestamp_s, observation=None) -> MotionCommand`
is the replaceable local generator interface. A command contains:

- monotonic control timestamp, XYZ world position in metres;
- normalized WXYZ quaternion and independent body yaw in radians;
- high-level `LEDState(expression, gaze, brightness, blink)`.

`LEDState.usb_message()` matches the parent-owned eye protocol v1:
`{"version":1,"type":"eyes","expression":"idle","gaze":[0,0],"brightness":2,"blink":false}`.
Brightness is limited to integer 0..5. Expressions are idle, happy, curious,
surprised, sleepy, listening and thinking. Host/simulator rendering imports
`firmware.eyes.eye_patterns.eye_rows`; **no duplicate eye artwork or streamed
pixel protocol is used**. Protocol messages are defined, not transmitted by
this runner. Electrical/physical MAX7219 validation remains pending.

`RetargetableGenerator.retarget(time, target, duration)` accepts a static
`MotionCommand` or another differentiable `OrganicGenerator`. It snapshots the
**executing commanded pose, velocity and acceleration**, then solves quintic
boundary conditions to the target pose or moving target's endpoint derivatives.
Chained retargets do not return to neutral or reset simulator state. Rotations
use a bounded SO(3) logarithm chart, interpolated chart jets and exponential
mapping; valid near-identity rotations are never linearized as matrices or
unnormalized quaternion endpoints. Derivative extraction is a declared
five-point numerical stencil, with measured C2 error tests.

Actual plant state is supplied separately in `MotionObservation` and monitored
for tracking. It is **not teleported to the desired pose** or silently substituted
for the commanded jet; simulated lag is reported.

The demo genuinely requests a moving A-to-moving-B retarget at 14 s, completing
at 18 s. XYZ, orientation and independent body yaw stay in motion throughout.
It smoothly starts at 0–3 s, returns to neutral at 32–34 s and settles until 36 s.

The backend validates finite shapes, quaternion normalization, eye commands,
conservative task-space position/orientation/speed limits, native hinge ranges,
analytical six-rod IK, joint command speed and all five closed-chain equalities.
Defaults are a **bounded simulator demonstration domain**, not hardware workspace
or torque ratings. Selected body hinge travel is ±60° (120° total), not the immutable baseline ±160°;
the conservative command domain is ±0.2 rad.

## Future learned generator contract — no model supplied

`onnx-interface.json` defines a future replaceable **high-level pose** interface:
float32 observation `[1,22]`, optional timestamp `[1,1]`, float32 pose action
`[1,8]`. Eye intent uses the separate high-level eye command. A trained model
must be trained/verified for this seven-actuator morphology, wrap outputs in
`MotionCommand`, and pass the same planner/backend validators. A causal learned
provider should request high-level targets, then use the retargeter; it should
not pretend to supply future analytic derivative jets.

There is **no ONNX adapter claiming a working policy, no random/untrained model,
no downloaded weights and no training**. Microduck weights are the wrong
morphology and must not be mapped directly to these servo commands.

## Packaging status

The updated approved target is one enlarged rounded monolithic torso enclosing
the stationary table-contacting core, pivot and all selected robot electronics,
with no side electronics pod or thick exposed pedestal. CAD/simulation geometry
shares CAD world-neutral transforms and estimated allocations: 1083 g rotating
torso addition, 21 g fixed entries/harness, unchanged 222 g head addition.
The 306×296×142 mm skin has an 8 mm shadow gap; all nine module keepouts
rotate internally. No side pod. `outputs/simulation/sampled-rod-clearance.json`
screens actual coupled motion, not a complete physical workspace or cable proof.
Stock lumped electronics/cosmetic masses remain conservatively double-counted.
