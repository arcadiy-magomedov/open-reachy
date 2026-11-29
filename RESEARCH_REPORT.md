# DIY Reachy Mini: research and setup report

**Date:** 22 November 2026

## Bottom line

**Approval status:** only the corrected appearance sketch is approved. The
actual CAD remains a draft awaiting user inspection and explicit sign-off;
there is no final-design or manufacturing approval.

We have a working foundation for designing and simulating a full-motion
Reachy-style robot. We do **not** yet have a complete, verified set of parts
ready to print and assemble.

The project remains technically plausible, but complete manufacturing geometry,
precision parts, motor sourcing, and safe electrical power are the main
uncertainties. These do not prevent an explicitly provisional assembly/layout
model, but must be resolved before manufacturing approval or purchasing the
full motor set.

The user has authorised parallel implementation of the first full concept CAD
and viewable motion simulation. The deliverables must include an editable
FreeCAD assembly, a solid-geometry STEP export, a runnable MuJoCo model with its
assets, and a rendered animation that can be viewed without programming.
Reference mesh geometry and provisional electronics envelopes must remain
distinguishable from verified manufacturing parts.

## The robot we are targeting

The target retains the full head/body mechanism, not a simplified two-axis head:

- A head that moves forward/back, sideways, and up/down, and also turns and tilts.
  Six motors work together through a Stewart-platform linkage.
- A powered rotating body on a separate stationary, rounded table support.
- No antennas: both antenna mechanisms and motors are explicitly omitted.
- A camera, microphone array, and speaker.
- Two animated monochrome blue LED-matrix eyes in the initial build.
- Local hardware control, with conversational AI running on the home server.

**Appearance requirement:** preserve the original Reachy Mini's rounded,
ovoid/tapered body/base and softly rounded head. A cubic base or rectangular
pedestal is not acceptable. Rectangular electronics envelopes belong inside
the shell and may be shown in a separate engineering/cutaway view, not as the
robot's exterior. The primary design and simulation previews must show the
rounded exterior. Packaging conflicts must be reported rather than silently
changing the silhouette or reducing motion.

**Body rotation is a separate mechanical axis, not just head turning.** A
stationary foot supports a bearing/pivot arrangement, while the rounded torso
turns above it under its dedicated actuator. The CAD must distinguish these
assemblies and show the drive interface; the simulation must move the torso
relative to the fixed support, not rotate the whole robot in the scene.

Our selected body travel is **120 degrees total: 60 degrees left and right**,
not the original reference's approximately +/-160 degrees and not continuous
spinning. Route external cables into the stationary support and
provide strain-relieved service loops at rotating interfaces. Stationary
electronics placement remains conditional: the rotating shell, vents and
mechanism must not sweep through boards or block fixed microphone/airflow paths.
The custom body actuator and exact precision interfaces remain unresolved and
must be labelled as provisional where represented.

There are nine motors in the original reference, but **seven in our variant**:
six for the head and one for body rotation. Only the two antenna axes are removed.
The head movements are coupled:
the robot cannot necessarily reach the maximum of every axis at the same time.
Preserve the reference head mechanism. The user authorizes proportional overall
exterior size adjustment to fit electronics while retaining the original Reachy
head/body ratios, silhouette and width/height/depth proportions.
The earlier 15-20 cm size is not a requirement.

**Proportion correction:** mount the Pi 4 vertically and optimize internal
placement. Any exterior enlargement must preserve the original proportions;
selective torso elongation and widening into a garden-pot shape are rejected.
Do not scale real motors, boards or linkage dimensions as though they were
cosmetic geometry. Provide valid internal mounts and recheck centre of gravity
and tipping stability. The elongated sketch sheet is superseded by
`outputs/sketches/original-proportion-concept.png`; sketches are not fit proofs.
The user approved this corrected sketch as the visual direction, then explicitly
resumed CAD work with a requirement for a detailed, documented rotation
mechanism. Simulation/runtime work remains paused. Appearance approval does not
establish hardware fit or manufacturing readiness.

The subsequent CAD body was rejected. The latest instruction is to use the
**original Reachy Mini body design and shape, including its original rotation
platform**, not reinterpret them. Preserve original contours and architecture;
only previously permitted proportional overall exterior enlargement is
allowed. Internal electronics fit conflicts must be reported rather than
changing the body shape or substituting a new platform.

Three user-supplied original-design images are preserved under
`references/design/`: dimensioned front/side/sleeping views, the rear interface,
and disassembled major parts. The drawing gives a **300 mm upright height
excluding antennas** and **155 mm body width/depth**; the 200 mm sleeping-view
annotation is pose-specific, not normal body depth. These original references
take precedence over generated styling interpretations.

Preserve the original compact rear interface in the thin dark lower support:
USB-C, separate power input, on/off control and status LED. Include their
mounts and plug/wire access; electrical ratings and safe power behavior still
need verification. Use the disassembled photo and assembly guides to reproduce
the original shell/base/head parts division, supports and attachments, adapting
only the necessary electronics mounting.

The user also supplied the original SDK `robot_no_collision.urdf`. Its current
revision matches our pinned SDK commit
`44ef44873ed3e8cb8052801771b799dd85522b6a`. A source copy is preserved at
`references/design/original-robot-no-collision.urdf`; its 41 unique STL
references live in the upstream adjacent `urdf/assets` directory. It supplies
original shell, platform, bearing and linkage geometry with assembly transforms,
so these shapes should be reused rather than approximated. This is a mesh-based
assembly reference, not editable manufacturing CAD or collision validation.

## What is working now

| Item | What we established | What that means |
| --- | --- | --- |
| FreeCAD 1.1.4 | A script creates an editable test assembly, saves it, reopens it, changes a dimension, and exports STEP and STL. | The LLM can generate and revise engineering CAD through repeatable code. |
| CAD export checks | The STEP assembly preserves both test components; the STL is a closed mesh. | Basic file generation works. This does not establish robot-part fit or strength. |
| Reference simulation | The official Reachy model loads with its nine actuators and closed-chain linkage constraints. | We can use the real mechanism as a starting point instead of animating an invented robot. |
| Neutral-position simulation | A two-second hold completed with very small calculated linkage error and about 0.1 mm of simulated head displacement. | A basic simulation check passes under the reference assumptions. Full motion and real-hardware accuracy are not proven. |
| Reproducibility | Source revisions and software versions are pinned; twelve automated checks pass together. | The current setup can be repeated and future changes can be checked for regressions. |
| Printer research | The Prusa CORE One+ and its published slicer profiles were identified. | Printer-specific preparation can follow once the installed nozzle and available materials are confirmed. |

The FreeCAD test assembly is an automation demonstration, **not a robot part**.
The simulated Reachy is an upstream reference model, **not our completed
manufacturing design**.

![Official reference model in the local simulation](.artifacts/simulation-smoke/neutral-hold.png)

## What the hardware research found

### 1. The original CAD link is not a usable source yet

The official robot-model configuration links to this
[Onshape assembly](https://cad.onshape.com/documents/7836ed39be931c6ece17e007/w/39d557f31a0ba179c9e7bd5b/e/c82436d68c7d00e142abc581).

Automated access returned an application/sign-in page, and opening the link
interactively led to the user's personal page rather than the robot assembly.
The link therefore does not establish usable access to the robot's CAD.

**Onshape is not required for this project.** FreeCAD remains the design tool.
The link was only a potential source of original engineering geometry. There
is no reason to buy Onshape or upload the project there.

Simulation meshes alone are not a substitute: they may omit manufacturing
tolerances, fastening details, or other information needed to build the robot.

### 2. Some parts will not simply come from the printer

The documented reference uses:

- Six Dynamixel XL330-M288-T motors for the head.
- Two XL330-M077-T motors for the antennas.
- A custom XC330-based motor for the rotating body.

The custom motor's sourcing and equivalent alternatives are not established.
Precision linkage components, joints, bearings, and their exact interfaces also
need authoritative drawings and purchasing information.

The two antenna motors above describe the original reference, not our active
shopping list. Our antenna-free version must remove their geometry and mass
from the derived CAD/simulation while retaining the pinned reference unchanged.

The BOM currently contains 23 evidence-qualified entries. That is a research
inventory, **not a complete shopping list**.

### 3. Motor power needs an explicit engineering decision

The robot documentation gives an input around 7.5 V, and the reference controller
acknowledges a similar servo supply. The listed stock motors have a maximum rated
input of 6 V.

Limiting a motor's drive through software PWM does not make an excessive supply
voltage compliant with the electronics' input rating.

We should not copy that arrangement without resolving it. A regulated supply or
different rated hardware may be possible, but either choice requires checking
performance and compatibility before approval.

### 4. Licensing is partly established

The SDK software's Apache-2.0 licence is verified. The hardware README states a
noncommercial, attribution/share-alike licence, but its exact version, scope,
and treatment of supplier components remain unresolved.

We should retain attribution and verify the licence of the actual CAD exports
before modifying or redistributing them.

### 5. Manufacturing and structural tools are not fully configured

PrusaSlicer was not detected on PATH or at its standard application location.
FreeCAD's structural-analysis API is available, but a working CalculiX solver
has not been verified.

Neither issue prevents initial assembly inspection or motion simulation.
Both matter before claiming printer-specific preparation or structural
validation.

## Recommended next steps

### Step 1: establish the missing engineering geometry

Seek a complete reference-design export from the manufacturer or another
authorised source; do not rely on the unusable Onshape link. The useful package is:

- The complete assembly and individual solid parts in STEP format.
- Available native design access, dimensioned drawings, and assembly instructions.
- A BOM identifying purchased, printed, and machined parts.
- Licence and attribution information.

**Success condition:** we can account for every load-bearing component and
critical interface, rather than guessing them from a render.

If that information is unavailable, reconstruction can proceed in FreeCAD
using the published model, component drawings and measurements. This is a
separate engineering task: inferred dimensions must remain labelled as such,
and critical interfaces need physical fit tests before manufacturing approval.

### Step 2: freeze the mechanical and electrical reference

Confirm the exact motor models, joint components, controller, camera, audio
hardware, and power arrangement. Approve any substitutions explicitly.

**Success condition:** the CAD, BOM, and simulation describe the same mechanism
and the power supply is compatible with component ratings.

Do not buy the full seven-motor set before the custom body motor and supply conflict are
resolved.

### Step 3: assemble the full digital model in FreeCAD

Import verified purchased-part geometry and implement the printed/custom parts
as editable models. Include fasteners, electronics, connector access, and cable
routing space.

**Success condition:** the full assembly is inspectable, its dimensions are
traceable, and its parameters feed the simulation consistently.

### Step 4: extend simulation beyond holding still

Test individual axes and combined movements, workspace boundaries, smooth
trajectories, collisions, awkward linkage positions, and actuator loads.

Include realistic component masses and conservative cable-routing envelopes.
Check results against manufacturing geometry, not only simplified collision
meshes.

**Success condition:** an agreed motion and load test set passes with documented
assumptions and margins. An attractive animation alone is not sufficient.

### Step 5: prepare small printer-specific fit tests

The reported printer has its factory-standard nozzle and PLA/PETG available.
Use the stock 0.4 mm CORE One+ profile unless a nozzle replacement is identified.
The design is wired; finalise its external power arrangement and configure the
correct slicer profile.

Print small representative features first: a bearing seat, a motor mounting
interface, and the selected fastener arrangement.

**Success condition:** measured fits agree with the design. Correct the relevant
parameters before printing the complete robot.

### Step 6: release a prototype package

Only after the earlier gates pass, produce the final printable parts, material
and orientation recommendations, assembly guide, sourcing BOM, and simulation
report.

Call this **prototype-manufacture-ready**, not hardware-validated. Physical
testing must still establish strength, wiring durability, motor heating,
microphone/speaker quality, and safe operation.

## My recommendation

Prioritise **critical geometry verification and the motor/power decision**. They are more
important right now than additional rendering, cosmetic modelling, or AI
conversation software.

The existing local CAD and simulation tools are sufficient to begin checking
the mechanism once those inputs are available.

## Reference links

- [Official Reachy Mini project](https://github.com/pollen-robotics/reachy_mini)
- [Official hardware datasheet](https://huggingface.co/docs/reachy_mini/platforms/reachy_mini_lite/hardware)
- [Official motion limits](https://github.com/pollen-robotics/reachy_mini/blob/44ef44873ed3e8cb8052801771b799dd85522b6a/docs/source/SDK/core-concept.md)
- [Configuration linking the CAD assembly](https://github.com/pollen-robotics/reachy_mini/blob/44ef44873ed3e8cb8052801771b799dd85522b6a/src/reachy_mini/descriptions/reachy_mini/mjcf/config.json)

## Updated hardware direction: wired Raspberry Pi design

The user has selected a wired design with USB-C access from a Mac or PC for
network setup and future updates. This does not yet specify that one cable must
power the entire robot.

### Raspberry Pi is a compatible architectural choice

Reachy Mini Wireless already uses a Raspberry Pi Compute Module 4. Reachy Mini
Lite instead connects to an external computer. Our selected Pi 4 differs in its physical
board, ports and cooling, not in the general idea of a Pi-based robot.

Selected computing baseline: **Pi 4 with one native CSI camera**. Other
component choices are detailed in the selected-electronics section below.

- Pi 4 in the stationary lower base, if the fit study allows, with the official
  Raspberry Pi 4 Case Fan kit and its heatsink.
- One original Raspberry Pi Camera Module rev 1.3 (OV5647, 5 megapixels,
  fixed focus) in the head, connected to the Pi 4's native CSI port with a
  standard 15-pin to 15-pin ribbon.
- A USB ReSpeaker XVF3800 microphone/audio board.
- A matching speaker connected to that board's amplified speaker output.
- A USB Dynamixel interface such as U2D2, with separately engineered motor power.
- No sensor HAT in the initial design. It is an optional future accessory, not
  required for the conversational assistant or the selected motion goal.
- Home-server AI over LAN; hardware motion and stop handling remain local.

The Pi 5 and Pi Zero need not be installed in the first robot. More computers
would add wiring, power, and software coordination without a demonstrated need.
Reconsider Pi 5 only if testing shows a performance need or two native cameras
become a firm requirement. The full-motion mechanism is unchanged.

### USB-C access and power must be treated separately

Raspberry Pi's current official USB gadget package supports Pi 4 networking
through its USB-C port. It can provide a direct network link for login, file
transfer, network setup and software maintenance without existing Wi-Fi.
Windows requires the official gadget driver.

The same Pi USB-C port also receives power. Do not assume that a laptop provides
enough power, and do not connect multiple power sources together without a
validated power-management arrangement.

The simplest product requirement is separate external robot power and a USB-C
service connection. The electrical implementation still needs a suitable
power/data arrangement and a bench test. A powered hub is a candidate, not an
automatic solution: the official Pi USB 3 Hub accepts 5 V at 3 A, which does not
establish the complete Pi 4/peripheral power budget. A separate USB serial console
is an alternative, but is not equivalent to a USB network interface.

### Eyes, cameras and sensors

The reference's official sensor diagram places its single camera between/below
the decorative eye shapes; the four microphone openings are on top of the
head. Two visible eyes do not imply two cameras or built-in animated displays.

Our version now requires **two animated eyes in the first build**, rather than
leaving them as a later upgrade. They are additional displays, not replacements
for the camera. The selected hardware and design requirements are below.

A second camera is deferred from the initial Pi 4 design. The single camera
can be aimed at a person or the desk using the moving head. A future USB camera
or Pi 5 upgrade could provide separate person-facing and desk-facing views.
The selected camera is now identified as the original rev 1.3 module. Its
physical mounting dimensions and readability at the intended desk distance
still need checking; it does not have autofocus.

Stereo vision is another option, but requires compatible cameras, fixed
separation, calibration and suitable synchronization. Two camera ports alone
do not provide a finished depth camera.

The sensor HAT is excluded from the initial design to reduce packaging and
wiring complexity. It could later support weather/science experiments,
motion/tilt reactions, or status lighting if its actual hardware provides those
features. Temperature readings inside a warm robot are not room temperature
measurements; environmental sensors would need appropriate placement and
ventilation.

### Audio connections

Use the selected USB variant of ReSpeaker XVF3800 without XIAO.
Connect its USB port to a Pi USB-A host port. Its four microphones are already
built into the board. A compatible passive speaker connects to its amplified
speaker connector; an active speaker can use its 3.5 mm output instead.

Keeping playback on the same audio board enables its acoustic echo cancellation
to use the robot's output as a reference. This is preferable to an unrelated USB
microphone and separate audio output for a conversational prototype.

Exact module dimensions, speaker impedance/rating, mounting and cable routing
must be captured before finishing the base CAD. Microphone inlets must remain
unobstructed and acoustically isolated from speaker vibration and fan noise.

### What is needed before detailed CAD

1. Verify the selected rev 1.3 camera's mounting geometry and test image quality
   at conversational and desk-viewing distances.
2. Approve a main Pi, the USB audio module, speaker, and motor interface; obtain
   manufacturer dimensions and drawings.
3. Bench-test USB-C access, power stability, audio, cameras and the HAT.
4. Resolve rated motor power and custom motor/linkage interfaces in parallel.
5. Start the FreeCAD component fit study using verified hardware envelopes.
   Keep optional sensors/camera mounts modular; do not change the Stewart
   platform geometry just to fit electronics.

These inputs are sufficient to start a meaningful layout study. Full physical
hardware approval and manufacturing geometry are still required before a
print-ready release.

### Confirmed printing setup and initial material plan

The printer is a Prusa CORE One+ with its standard nozzle, and both PLA and PETG
are available. Start with the factory 0.4 mm nozzle profile.

- **PLA:** initial fit coupons, layout prototypes and suitable cosmetic shells.
- **PETG:** a candidate for electronics mounts and parts exposed to base heat;
  evaluate stiffness, creep and dimensional fit rather than assuming it is
  stronger in every application.
- **Loaded mechanism parts:** select material after reviewing loads, tolerances
  and print orientation. Precision metal linkages are not automatically replaced
  with printed plastic.

Flexible TPU parts cannot be assumed available. Use purchased rubber pads or
other approved alternatives where appropriate; do not print a flexible feature
in PLA merely to avoid another material.

## Selected electronics for the wired prototype

The user has authorised choosing the missing electronics. The following is now
the prototype baseline, not a list of interchangeable suggestions.

**Sourcing preference:** AliExpress is now preferred, but not mandatory. The
specialist selections below are retained as the compatibility baseline until
documented, suitable substitutes are identified. This is not yet a
purchase-ready AliExpress shopping list.

| Function | Selection | Rationale |
| --- | --- | --- |
| Cooling | Official Raspberry Pi 4 Case Fan kit, including heatsink | Pi 4-specific, temperature-controlled and documented. Adapt its mounting to the printed base. |
| Microphone and audio | Seeed ReSpeaker XVF3800 USB 4-Mic Array, without XIAO | Four microphones, echo cancellation, sound-direction detection, hardware mute and speaker output through one USB device. |
| Speaker | Visaton FRS 5 X, 8 Ohm, article 2235 | Documented compact speech-capable driver with mechanical drawing. Use the ReSpeaker amplified output, not the Pi headphone jack. |
| Motor communication | ROBOTIS U2D2, TTL interface | Documented Dynamixel interface; avoids adding a GPIO motor HAT. It does not power motors. |
| Pi power and service link | Raspberry Pi USB 3 Hub plus official 15 W USB-C supply | Prototype the manufacturer-recommended externally powered USB gadget arrangement instead of relying on laptop power. |
| Motor adapter | Mean Well GST120A12-R7B, 12 V, 8.5 A | Certified external adapter; no mains-voltage circuitry in the printed robot. |
| Motor regulators | Two Pololu D42V110F5 fixed 5 V modules | Separate head and body branches at rated stock-motor voltage instead of the reference's approximately 7.5 V. Antenna motors are omitted. |
| Animated eyes | Two blue 8 x 8 common-cathode LED matrices with MAX7219 drivers | Simple light-shape expressions, not detailed colour screens. AliExpress-first module candidate; exact board remains unverified. |
| Eye animation controller | One Raspberry Pi Pico 2, non-wireless | Renders both eyes locally and receives expression/gaze commands from the Pi over USB. |
| Eye logic translation | 74AHCT125 | Proper 3.3 V to 5 V control-signal translation for the MAX7219 drivers. |

### Physical layout decision

Fit the Pi, fan, microphone board, speaker and U2D2 inside one rounded monolithic
body, with the Pi mounted vertically and only proportional exterior enlargement
permitted. The table-contacting stationary
support and pivot are hidden inside this body; no thick exposed platform or
separate Pi/audio pod is approved. Stationary/rotating component mounts require
swept-clearance, microphone, airflow and wiring checks.
Keep the camera, both eye displays, their Pico controller and the reference
mechanism in the moving head. The standard
USB microphone board has a significantly different envelope from Reachy's
custom audio board; do not assume it fits the original head.

The microphone needs an unobstructed acoustic deck, the speaker a separate
front baffle, and the fan rear airflow with vibration isolation where possible.
Mechanical envelope measurements and the fit study still determine the final
base dimensions.

The speaker's 8 Ohm load will generally draw less output power than a 4 Ohm load
from the same amplifier. We are targeting tabletop speech, not maximum music
volume. Confirm the actual amplifier wiring and performance on the bench.

### Power arrangement

Use two independent external supplies for the initial prototype:

1. The official Pi USB-C supply powers the USB hub. A hub downstream data cable
   connects to the Pi 4 USB-C port. The hub upstream connection provides Mac/PC
   service access, using USB gadget networking. Audio, motor communication and
   the Pico eye controller connect to the Pi's USB-A host ports. The eye
   electronics add to the Pi supply and USB peripheral current budget.
2. The Mean Well adapter feeds an enclosed, ventilated low-voltage power box.
   Two 5 V regulators supply the head-motor and body-motor groups separately.
   Do not apply the adapter's raw 12 V output to the motors.

Add a DC-rated latching motor-power stop and fused distribution. The stop must
remove motor power while leaving the Pi available for reporting and recovery.
Do not route the complete motor current through the Pi or a single unverified
servo cable. Connector, cable and fuse ratings must follow the final harness.

The regulator's advertised current is not a blanket guarantee in every
enclosure: output current depends on input voltage, cooling and temperature.
The adapter's total power also bounds the combined branches.

### Validation still required

These are component selections, **not an already-tested electrical system**.
Before freezing the connector/power-box CAD:

- Check the powered hub's per-port current capability and whether it keeps the
  Pi running when the computer is disconnected.
- Test the complete Pi, camera, fan, audio and eye-electronics load for
  undervoltage and USB peripheral current limits, especially during simultaneous
  speech playback, eye animation and CPU activity.
- Check USB-C service access on the intended Mac/PC.
- Check regulator output, transients and temperatures at representative motor
  loads, with branch protection and correct wiring.
- Revalidate motion speed and torque at 5 V; a safer supply does not establish
  identical performance to the higher-voltage reference.

If a selected component fails a gate, report the failed criterion and replace
that component explicitly; do not silently relax the requirement.

The unverified custom body motor and precision mechanism sourcing remain
separate mechanical gaps. The selected electronics are enough to begin a
component layout study, but do not make the full robot print-ready.

## Animated eyes: included from the start

**Revised selection:** two monochrome blue 8 x 8 common-cathode LED matrices,
each with a [MAX7219 driver](https://www.analog.com/en/products/MAX7219.html),
and one [Raspberry Pi Pico 2](https://www.raspberrypi.com/products/raspberry-pi-pico-2/).
The user prefers simple expressive light shapes over LCDs; the previous
Waveshare LCD selection is removed. Use a dark face and thin diffusers to soften
the pixels. Eight-by-eight matrices support simple ovals, squints and blinking,
but do not promise film-like smooth curves or detailed graphics.

AliExpress has indexed listings for this module family and blue variants.
Verify that a listing includes the driver rather than only a bare matrix,
and that the blue matrix has the common-cathode wiring required by MAX7219.
Exact board, matrix, connector and diffuser dimensions are not yet established;
the first concept must label those envelopes as provisional.

The Pico lives in the head and renders both eyes over short local serial
connections. The Pi sends small expression and gaze commands over a single USB
connection; it does not need to stream every animation frame. This separates
animation timing from Linux scheduling and home-server response times. It
requires dedicated firmware. Pico firmware source is now implemented in
`firmware/eyes/`, including shared
expression masks, command validation, a dual MAX7219 driver, local blinking,
timeout-to-idle and watchdog behavior. Focused host tests pass; physical Pico,
USB timing and power validation are still pending.

MAX7219 is a 5 V driver whose specified input-high threshold is not guaranteed
by a Pico's 3.3 V output. Include proper logic translation, such as 74AHCT125;
do not assume a generic 74HC125 is equivalent. Supply the LED modules from the
rated 5 V peripheral rail, not a GPIO or the Pico's 3.3 V rail. Verify the driver
current-setting resistors and worst-case load, as well as dimming settings.

Initial behaviors are coordinated gaze and blinking, plus happy, curious,
surprised, sleepy, listening and thinking expressions. Brightness must be
adjustable. On command timeout, show an explicit non-interactive idle expression
rather than falsely suggesting active listening.

The first head CAD must include both recessed matrix mounts, protected
replaceable diffusers/bezels, driver boards, Pico and logic-translator mounting,
connector access and cable strain relief.
Retain the separate camera with an unobstructed view. Keep the reference motion
geometry; if packaging conflicts occur, report them rather than silently
reducing the motion range.

Add display/controller/mount masses and centres of gravity to the head
simulation. Check combined-motion clearance and the camera/USB service loops,
including motion limits. Physical testing must verify synchronized animations,
brightness, display supply ratings, USB current consumption and cable fatigue.
The previously completed neutral-hold simulation does not validate this modified
head.

## Procurement: AliExpress preferred

Prefer components that can be readily obtained on AliExpress, with identifiable
models and documented dimensions. Availability is a design criterion alongside
compatibility, reliability and cost; a familiar-looking board is not necessarily
the same component.

| Category | Sourcing approach |
| --- | --- |
| Eye displays | Search `MAX7219 blue 8x8 common cathode LED matrix module`. Verify blue colour, driver inclusion, current-setting resistor and actual board dimensions; many listings default to red or sell only the bare matrix. |
| Eye controller | Search `Raspberry Pi Pico 2 RP2350`. Prefer the genuine non-wireless board matching the selected model; a Pico 1 or another RP2350 board is not the same mechanical part. |
| Cables, fasteners and pads | Prefer AliExpress parts with exact connector, conductor, dimension and material specifications. Verify current ratings for power wiring. |
| Cooler and speaker | Review documented equivalents if the original selections are difficult to obtain. Fan control, speaker impedance and mounting dimensions must remain compatible. |
| Audio, motor interface and regulators | Verify exact models or properly qualified alternatives; marketplace availability has not yet been established for the selected specialist products. |
| Mains power adapters and precision actuators | Prefer traceable/authorised sources if marketplace seller identity or compliance evidence is unclear. AliExpress preference does not override safety or actuator compatibility. |

Do not replace Dynamixel motors with inexpensive Feetech or hobby servos as a
shopping shortcut: that would change electrical interfaces, mounting, control
and motion performance and require a separately approved redesign. Likewise,
generic buck-converter headline current ratings do not establish sustained
motor-load capability.

The previous BOM was not selected specifically for AliExpress availability.
ReSpeaker XVF3800, U2D2, Pololu regulators, the powered hub and branded mechanical
parts need a sourcing/substitution review before a final shopping list. Retain
their current requirements during that review.

AliExpress search results are evidence of listings, not confirmation of live
stock, seller authenticity or delivery to the user's destination. Freeze the
exact supplied revision and dimensions before final CAD; do not design a mount
around one board and purchase a differently shaped generic replacement.

## Local reaction and control timing

The user prefers Microduck-like responsive local handling. Target a **50 Hz
motor-control loop**, meaning one update every **20 milliseconds**, with local
cycle work finishing inside that period and measurable headroom.

This is independent of whether motion uses geometric inverse kinematics or an
optional learned policy. Keep trajectories, motor coordination and feedback on
the robot; network and LLM requests must not block them. The Pico animates the
eyes locally from expression commands.

A 50 Hz update rate is not evidence that complete reactions take less than
20 ms. Camera processing, USB transport, mechanical movement and server replies
have separate delays. Actual timing remains unverified: measure cycle time,
jitter, missed deadlines and command-to-output latency under concurrent camera,
audio, network and LED activity before claiming performance. Define watchdog,
fault reporting and safe hold/stop behavior independently of the LLM.

## Continuous expressive motion

The desired behavior is continuous combined head translation/rotation and
seamless transitions between sequences, not only static poses or isolated
tilts. The initial simulation must demonstrate this, including a transition
while a previous movement is still running.

Inverse kinematics alone does not provide expressive timing. A local motion
generator must produce smooth pose trajectories, blending from the current
position, velocity and acceleration, then check actuator and coupled workspace
limits. Coordinate body yaw and LED reactions on the same timeline.

An ONNX motion generator can be added above this constrained execution layer.
Microduck's learned motor policies target a different robot, actuator layout,
observations and physical task; its weights are not a drop-in Reachy head
controller. Its MuJoCo/training/deployment approach is useful prior art, but a
robot-specific policy would require adapted training and validation. No such
policy has yet been trained.

## Detailed body rotation mechanism

The revised CAD must show the hidden stationary table support, mechanically
supported rotating carrier, motor and transmission, retention, fasteners,
travel stops and cable crossings as separately named components. A cosmetic
cylinder or yaw axis alone is not sufficient.

**Bearings are conditional, not mandatory.** Select the rotary support based on
load, friction, stiffness, wear and assembly requirements. If it uses bearings,
include and document them; if not, model the chosen alternative and justify it.

The original reference identifies an **85 mm bore, 110 mm outside diameter,
13 mm wide** bearing. This matches the catalogue envelope of the
[SKF 61817 family](https://www.skf.com/ca/en/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-61817)
and AliExpress listings for **6817** variants. It is an optional bearing
candidate, not a mandatory selection or approval of a complete support design.

If bearings are used, the mechanism documentation must specify their quantities/variants,
source dimensions, load path, mounting fits, axial retention and assembly
order. Any bearings used by the transmission must also appear in the BOM and
CAD. Do not assume an unbranded bearing shares SKF's load ratings, and do not
invent internal ball/cage details. Purchased-bearing geometry may be simplified
for viewing while preserving the actual envelope and mounting interfaces.

Bearing friction, printed fits, motor torque, backlash, stops and cable
clearances must be checked before fabrication approval. The motor supplies
drive torque; the selected rotary support carries the rotating body.

## Electronics models and attachment detail

The CAD must contain sourced electronics reference models with their
mechanically relevant geometry, not only bounding boxes. Include mounting
holes or actual clip/cradle interfaces, connector keepouts and access features.
Model the corresponding screws, standoffs, brackets, inserts or nuts and
document their sizes, lengths, quantities and mating placements.

Official references have now been downloaded:

- **Pico 2:** manufacturer STEP model and its MIT licence, under
  `references/hardware/electronics/pico-2-official/`.
- **Pi 4:** manufacturer mechanical drawing in PDF and DXF, under
  `references/hardware/electronics/`. Use these for a traceable 3D reconstruction
  where an official complete STEP is unavailable.

Source URLs, document revisions and hashes are in
`references/hardware/electronics/source-inventory.json`. The manufacturer's
model is guidance, not a substitute for checking the actual board. Other
electronics require equivalent sourced references or explicitly labelled
reconstructions; unknown attachment dimensions remain unresolved.

## Motor attachments and printable bays

All seven motors need complete attachment assemblies in CAD: motor-to-frame
bays/brackets and fasteners, output horns/hubs/couplings and retention, head
arm/link connections and body-drive attachments. Motor case models alone are
not sufficient.

Custom bays and brackets are good **3D-printing candidates**, modelled as
editable features with mounting holes, cable exits, tool access, ribs and
fit allowances. Prefer supported inner-shell features where they reduce part
count; separate brackets only where strength, movement or service access needs
them. Purchased motors and precision interfaces remain distinct.
Unverified shaft/spline or mounting dimensions cannot be guessed into a
manufacturing-approved design.

Start with PLA fit coupons. Choose final PLA/PETG or another justified solution
after checking loads, stiffness, temperature and creep; PETG is not automatically
the stronger option. Record fastener sizes/lengths/quantities, attachment
placements, material candidates, assembly order and print-orientation notes.
These requirements do not imply the current parts are ready to print.

### Keep the mounting architecture simple

Consider attaching electronics directly to the inside faces of the body/head
using integrated bosses, ribs, standoff seats and cable clips. Avoid redundant
internal frames and stacked brackets. Consult original Reachy Mini assembly
photos, diagrams and instructions before finalizing the layout and document
the reference design principles used.

Use Pollen Robotics' [Reachy Mini LITE assembly guide](https://www.youtube.com/watch?v=PC5Yx950nMY),
provided by the user, as a primary assembly reference. Cite observed steps and
timestamps where applicable. It shows the Lite configuration, so its mounting
architecture does not by itself establish that our internal Pi 4 and modified
electronics fit.

The companion [interactive assembly guide](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_LITE_Assembly_Guide)
is accessible through its [direct static app](https://pollen-robotics-reachy-mini-lite-assembly-guide.static.hf.space).
Its public source inventory contains 47 step photographs. The CAD agent must
inspect relevant steps and cite them for motor, rotary support and shell
attachments; photo interpretation is not a substitute for dimensioned drawings.

The user additionally identified the [BETA assembly guide](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_BETA_Assembly_Guide)
as a reference for internal layout and attachments. Its
[direct app](https://pollen-robotics-reachy-mini-beta-assembly-guide.static.hf.space)
and public source inventory are accessible. Use this as the primary internal
layout reference, recording exact steps and checking revision/component
differences rather than assuming Beta hardware matches our selected parts.

This does not mean fastening heavy motor or pivot loads to thin cosmetic
walls: retain properly supported load paths where needed. Verify access,
disassembly order and rotating-shell/stationary-core clearances.

Additional sources:

- [Raspberry Pi USB gadget networking](https://www.raspberrypi.com/news/usb-gadget-mode-in-raspberry-pi-os-ssh-over-usb/)
- [ReSpeaker XVF3800 connections and audio features](https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/)
- [ROBOTIS U2D2 interface and external-power requirements](https://emanual.robotis.com/docs/en/parts/interface/u2d2/)
