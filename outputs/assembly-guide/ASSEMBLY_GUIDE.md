# Open Reachy — Illustrated Assembly Guide (~€238 Budget Edition)

> **Design Status:** Fully parameterized CAD v2 (`outputs/cad/reachy-mini-parametric.FCStd`, uniform scale `k = 1.20`, `186 × 186 × 331 mm`, `33` printable parts, `9/9` automated geometric checks passed).
> **Before bulk printing:** Print fit test coupons on your Prusa CORE One+ (`0.4 mm` nozzle) to verify `FitClearance` (`0.25 mm` nominal) for the `85×110×13` bearing seat, M2/M2.5/M3 nut pockets, and shell seam lips. Verify exact delivered hardware revisions before freezing final purchases.

![Step 01 — Completed Reachy Mini Pi-4 Overview](images/step01_overview.png)

**Color Legend in Step Illustrations:**
- **Blue** = Newly installed 3D-printed parts for this step
- **Amber / Orange** = Newly installed screws & nuts for this step
- **Green / Dark Charcoal** = Purchased electronics, motors & bearings
- **Translucent White / Dark** = Enclosing shells shown transparent for internal visibility

---

## 1. Tools, Print Settings & Pre-Build Checklist

### Recommended Prusa CORE One+ Print Settings (`0.4 mm` stock nozzle)
- **Structural / Load-Bearing / Heat-Adjacent Parts (PETG recommended):** `ParametricFoot`, `ParametricBodyLower`, `FixedTurnHub`, `BearingClip0/120/240`, `BearingCarrierRiser`, `YawMotorCassette`, `NativeMainplate`, `NativeTricap`, `NativeNeckCarrier`, `NativeSpeakerCradle`, `Pi4FanCarrier`, `NativeFanShroud`, `LowerBoardTray`, `HeadElectronicsTray`, `AudioEdgeClamp1–4`, `Matrix*Cassette`, `Matrix*BackRetainer`, `CameraBackRetainer`
  - `0.20 mm` layer height, `3–4` perimeters, `20–25%` gyroid infill.
- **Cosmetic Shells & Bezels (PLA or PETG):** `ParametricBodyUpper`, `ParametricHeadRear`, `ParametricHeadFront`, `ParametricGlasses`, `EyeBezelLeft/Right`
  - `0.16–0.20 mm` layer height, `3` perimeters, `15%` gyroid infill, organic supports only where overhanging rims require them.
- **Eye Diffusers (Translucent / Natural PLA or PETG):** `EyeDiffuserLeft`, `EyeDiffuserRight`
  - `0.8 mm` total thickness (`0.16 mm` layers × `5` solid layers, `100%` concentric infill) for soft, even blue LED pixel glow.
- **Total Print Volume:** `~825.8 cm³` across `33` watertight STL files in `outputs/cad/stl/`. Every part fits the `250 × 220 × 270 mm` CORE One+ build volume.

### Required Tools
- Hex drivers / Allen keys for **M2**, **M2.5**, **M3**, and **M4** socket/countersunk screws
- Tweezers / needle-nose pliers (for seating captive hex nuts into pockets)
- Flush cutters & small file (for trimming the included FEETECH SCS0009 POM cross horn)
- Multimeter (verify `5.0 V` regulated motor rails and polarity **before** plugging in servos or Pi!)

---

## 2. Bill of Materials

### A. Purchased Mechanical & Electronic Hardware
| Qty | Component | Role / Location | Notes / Sourcing |
|---:|---|---|---|
| 1 | **Raspberry Pi 4 Model B** | Main computer (rotating torso) | Vertical on `Pi4FanCarrier` |
| 1 | **Official Pi 4 Case Fan Kit** (25×25 fan + 18×18×10 heatsink) | Pi 4 active cooling | Bare fan in `NativeFanShroud` (no Pi plastic lid) |
| 1 | **Seeed ReSpeaker Lite (XMOS XU316, 35×86 mm, ~€24.76) USB 4-Mic Array (no XIAO)** | 360° far-field audio + amp | Clamped in `ParametricFoot` behind 4 acoustic slots |
| 1 | **Visaton FRS 5 X, 8 Ω** (art. 2235) | Front-facing torso speaker | Bolted into `NativeSpeakerCradle` |
| 6 | **ROBOTIS FEETECH SCS0009 (~€10.90 EU, compact 25 mm crank arms)** + horns, arms, 6× 85 mm rods & ball joints | 6-DOF Stewart head actuators | Real-size geometry inside `NativeMainplate` / `NativeTricap` |
| 1 | **Waveshare Bus Servo Adapter (A) (~€5.75, unified bus for all 7 SCS0009 servos)** | TTL DYNAMIXEL bus USB interface | Lower shelf of `LowerBoardTray` |
| 1 | **FEETECH SCS0009** + included POM cross horn | Body yaw actuator (`±60°`) | EU (GoTronic) / AliExpress; conservative `60°/s, 90°/s²` limits |
| 1 | **Waveshare Bus Servo Adapter (A)** | Dedicated SC/SCS USB serial bus | Upper standoffs of `LowerBoardTray` |
| 1 | **Thin-Section Ball Bearing 85×110×13 mm** (`61817` / `6817`) | Body rotation platform bearing | Seated between `ParametricFoot` & `ParametricBodyLower` |
| 1 | **Original Raspberry Pi Camera Module rev 1.3** (OV5647) + 15-pin CSI ribbon | Head chin camera | Seated in `ParametricHeadFront` + `CameraBackRetainer` |
| 1 | **Raspberry Pi Pico 2** (non-wireless) | Local animated eye controller | Mounted on `HeadElectronicsTray` (`firmware/eyes/`) |
| 2 | **LuckyLight KWM-20882CBA** (Adafruit 956) blue 8×8 LED matrix | Left & right eye displays | Common-cathode, `20×20×5.9 mm`, `2.5 mm` pitch |
| 2 | **MAX7219** LED matrix driver PCBs (`≤32×32 mm`) | Eye LED matrix drivers | Slide into `MatrixLeft/RightBackRetainer` rails |
| 1 | **74AHCT125** 3.3 V → 5 V logic level shifter breakout | Pico → MAX7219 SPI translation | Seated in `HeadElectronicsTray` cradle |
| 1 set | **Rear Panel Interface:** USB-C bulkhead, rated DC power jack, on/off switch, 5 mm status LED | Stationary rear foot panel | Verify current rating; on/off switch is separate from motor-power stop |
| Ext. | **External Power & Hub:** Mean Well GST60A05-P1J (5 V 6 A, ~€19.26) + dual fused branches, powered RPi USB 3 Hub + 15 W USB-C PSU, latching motor-stop | External desk power box | No mains inside robot; never parallel USB & external power |

### B. Fastener Summary
| Size | Qty | Where Used |
|---|---:|---|
| **M3 × 18 mm** + M3 hex nuts | 6 | Upper Stewart ball joints → `NativeNeckCarrier` |
| **M4 × 12 mm** + M4 hex nuts | 2 | Visaton FRS 5 X speaker lugs → `NativeSpeakerCradle` |
| **M2.5 × 16 mm** + M2.5 hex nuts | 3 | `FixedTurnHub` → `ParametricFoot` bearing core |
| **M2.5 × 10 mm** + M2.5 hex nuts | 15 | `BearingClip` (3), `BearingCarrierRiser` bottom (3) & top (3), `YawMotorCassette` (2), `HeadRear`/`HeadTray` → `NeckCarrier` (4) |
| **M2.5 × 8 mm** + M2.5 hex nuts | 20 | `AudioEdgeClamp` (4), `Pi4FanCarrier` (4), `NativeTricap` (6), `NativeSpeakerCradle` (2), `BodyLower↔BodyUpper` seam (4) |
| **M2.5 × 6 mm** (countersunk) | 2 | `ParametricHeadFront` → `ParametricHeadRear` underside seam |
| **M2 × 12 mm / M2 × 10 mm** | 8 | `ParametricGlasses` & `MatrixCassette` → `ParametricHeadFront` |
| **M2 × 8 mm** + M2 nuts | 7 | `SCS0009` ears (2), POM horn arm coupling + washer (1), `MatrixBackRetainer` (4) |
| **M2 × 6 mm** | 6 | `Pico 2` → `HeadElectronicsTray` (4), `CameraBackRetainer` (2) |
| **M2 × 4 mm** | 1 | `SCS0009` central output shaft screw (supplied with servo) |

### C. Complete 3D-Printed Parts BOM (33 STLs — All Fit Prusa CORE One+)

| STL File | Assembly Step | Material | Printed Size (X × Y × Z mm) | Solid Volume |
|---|---|---|---|---:|
| `../cad/stl/ParametricFoot.stl` | Step 02 | PETG | 136.8 × 151.2 × 23.5 | 80.72 cm³ |
| `../cad/stl/ParametricBodyLower.stl` | Step 03 | PETG | 184.5 × 187.2 × 68.0 | 142.93 cm³ |
| `../cad/stl/ParametricBodyUpper.stl` | Step 07 | PLA/PETG | 185.0 × 187.3 × 132.0 | 154.80 cm³ |
| `../cad/stl/ParametricHeadRear.stl` | Step 10 | PLA/PETG | 86.4 × 181.7 × 114.9 | 122.88 cm³ |
| `../cad/stl/ParametricHeadFront.stl` | Step 09 | PLA/PETG | 28.2 × 181.1 × 114.4 | 62.52 cm³ |
| `../cad/stl/ParametricGlasses.stl` | Step 09 | PLA/PETG | 5.2 × 131.0 × 59.0 | 9.04 cm³ |
| `../cad/stl/EyeBezelLeft.stl` | Step 09 | PLA | 3.0 × 47.5 × 47.5 | 4.07 cm³ |
| `../cad/stl/EyeDiffuserLeft.stl` | Step 09 | Translucent PLA/PETG | 0.8 × 46.4 × 46.5 | 1.36 cm³ |
| `../cad/stl/MatrixLeftCassette.stl` | Step 09 | PETG | 7.4 × 58.0 × 58.0 | 6.27 cm³ |
| `../cad/stl/MatrixLeftBackRetainer.stl` | Step 09 | PETG | 12.1 × 38.8 × 36.0 | 3.89 cm³ |
| `../cad/stl/EyeBezelRight.stl` | Step 09 | PLA | 3.0 × 35.5 × 35.5 | 1.72 cm³ |
| `../cad/stl/EyeDiffuserRight.stl` | Step 09 | Translucent PLA/PETG | 0.8 × 34.5 × 34.5 | 0.75 cm³ |
| `../cad/stl/MatrixRightCassette.stl` | Step 09 | PETG | 7.4 × 45.9 × 46.0 | 3.92 cm³ |
| `../cad/stl/MatrixRightBackRetainer.stl` | Step 09 | PETG | 12.1 × 38.8 × 36.0 | 3.89 cm³ |
| `../cad/stl/CameraBackRetainer.stl` | Step 09 | PETG | 2.2 × 31.0 × 18.0 | 0.97 cm³ |
| `../cad/stl/AudioEdgeClamp1.stl` | Step 02 | PETG | 10.0 × 8.5 × 2.2 | 0.10 cm³ |
| `../cad/stl/AudioEdgeClamp2.stl` | Step 02 | PETG | 8.5 × 10.0 × 2.2 | 0.10 cm³ |
| `../cad/stl/AudioEdgeClamp3.stl` | Step 02 | PETG | 9.4 × 10.4 × 2.2 | 0.10 cm³ |
| `../cad/stl/AudioEdgeClamp4.stl` | Step 02 | PETG | 10.4 × 9.4 × 2.2 | 0.10 cm³ |
| `../cad/stl/FixedTurnHub.stl` | Step 03 | PETG | 89.8 × 89.8 × 9.6 | 28.17 cm³ |
| `../cad/stl/BearingClip0.stl` | Step 03 | PETG | 8.0 × 10.0 × 2.4 | 0.17 cm³ |
| `../cad/stl/BearingClip120.stl` | Step 03 | PETG | 11.2 × 10.5 × 2.4 | 0.17 cm³ |
| `../cad/stl/BearingClip240.stl` | Step 03 | PETG | 11.2 × 10.5 × 2.4 | 0.17 cm³ |
| `../cad/stl/BearingCarrierRiser.stl` | Step 04 | PETG | 124.8 × 132.0 × 37.2 | 33.29 cm³ |
| `../cad/stl/YawMotorCassette.stl` | Step 04 | PETG | 106.0 × 17.6 × 10.1 | 6.08 cm³ |
| `../cad/stl/NativeMainplate.stl` | Step 06 | PETG | 139.5 × 149.3 × 26.3 | 47.55 cm³ |
| `../cad/stl/NativeTricap.stl` | Step 06 | PETG | 129.3 × 149.3 × 27.8 | 32.28 cm³ |
| `../cad/stl/NativeNeckCarrier.stl` | Step 08 | PETG | 50.3 × 103.4 × 28.4 | 36.84 cm³ |
| `../cad/stl/NativeSpeakerCradle.stl` | Step 06 | PETG | 26.0 × 54.0 × 75.0 | 9.75 cm³ |
| `../cad/stl/Pi4FanCarrier.stl` | Step 05 | PETG | 60.4 × 45.5 × 69.9 | 13.22 cm³ |
| `../cad/stl/NativeFanShroud.stl` | Step 05 | PETG | 43.7 × 37.6 × 50.6 | 6.16 cm³ |
| `../cad/stl/LowerBoardTray.stl` | Step 05 | PETG | 59.2 × 48.0 × 72.0 | 18.39 cm³ |
| `../cad/stl/HeadElectronicsTray.stl` | Step 10 | PETG | 15.0 × 64.0 × 58.0 | 13.01 cm³ |

**Total solid volume:** `845.4 cm³` (`33` watertight manifold STLs; complete solid STEP at `outputs/cad/reachy-mini-printable.step`).

---

## 3. Step-by-Step Assembly Instructions

### Step 1 — Print Verification & Subassembly Prep
![Step 01 — Overview](images/step01_overview.png)
1. Print all `33` STLs from `outputs/cad/stl/` and clean any support material from internal registration lips and captive hex nut slots.
2. Pre-seat all captive M2.5 and M3 hex nuts into their pockets (`ParametricFoot`, `ParametricBodyLower`, `BearingCarrierRiser`, `NativeTricap`, `NativeNeckCarrier`, `Pi4FanCarrier`) before beginning assembly—verify each screw threads smoothly without cross-threading.
3. **Pre-configure servo IDs on the bench** before installation: assign unique IDs `1–6` to the six XL330 head motors (via U2D2) and center the **FEETECH SCS0009** yaw servo to `0°` (via Waveshare Bus Servo Adapter A).

---

### Step 2 — Stationary Foot, Rear Interface & ReSpeaker Lite (XMOS XU316, 35×86 mm, ~€24.76) Audio Deck
![Step 02 — Stationary Foot & Audio Deck](images/step02_foot_audio.png)

**Parts:** `ParametricFoot`, `AudioEdgeClamp1–4`, `HW_ReSpeaker_XVF3800` (no-XIAO), Rear panel USB-C / DC jack / power switch / status LED, `4× M2.5×8` screws + `4× M2.5` captive nuts.

1. Install the **USB-C bulkhead**, **rated DC power jack**, **on/off switch**, and **5 mm status LED** into the flat rear panel of `ParametricFoot`. Connect their internal leads with generous slack to route upward through the central bore.
2. Seat the **4× M2.5 captive nuts** into the perimeter clamp pads inside `ParametricFoot`.
3. Drop the **ReSpeaker Lite (XMOS XU316, 35×86 mm, ~€24.76)** (component side down, 4 MEMS microphones facing **up**) into the foot cavity—shifted `+6.5 mm` forward toward the front skirt so the rear interface connectors have full plug clearance. Confirm the 4 MEMS microphones align with the 4 radial acoustic slots around the foot perimeter (`45°, 135°, 225°, 315°`).
4. Pre-plug the short flexible USB-C data cable and 2-pin speaker lead into the underside of the XVF3800, routing both cables toward the center.
5. Secure the board perimeter using `AudioEdgeClamp1–4` and `4× M2.5×8` screws—snug gently without flexing the PCB.

---

### Step 3 — Bearing Platform, FixedTurnHub & Lower Rotating Body
![Step 03 — Bearing Base & Lower Body](images/step03_bearing_base.png)

**Parts:** `85×110×13` (`61817/6817`) bearing, `FixedTurnHub`, `ParametricBodyLower`, `BearingClip0/120/240`, `3× M2.5×16` + `3× M2.5` nuts, `3× M2.5×10` screws.

1. Press the **85×110×13 thin-section bearing** squarely onto the `Ø84.9 mm` stationary inner-race collar of `ParametricFoot` until it seats cleanly on the axial land (`Z = 16.8 mm`).
2. Route the stationary power, USB-C, ReSpeaker USB, and speaker wires upward through the open twin channels of `FixedTurnHub`.
3. Place `FixedTurnHub` onto the top of the bearing inner race, aligning its 3 bolt bosses (`0°, 120°, 240°`) with the captive M2.5 nuts in `ParametricFoot`, and tighten `3× M2.5×16` screws evenly to clamp the inner race.
4. Lower `ParametricBodyLower` over the bearing outer race (`Ø110.3 mm` pocket), orienting its underside stop lug (`0°` front) squarely between the two `±62°` hard-stop sectors on `ParametricFoot`.
5. Attach `BearingClip0`, `BearingClip120`, and `BearingClip240` underneath the bearing pocket using `3× M2.5×10` screws to retain the outer race axially.
6. **Check:** Spin `ParametricBodyLower` gently by hand—verify smooth low-friction rotation across the full `±60°` (`120°` total) sweep and crisp positive contact against both hard stops without rubbing `ParametricFoot`.

---

### Step 4 — BearingCarrierRiser & FEETECH SCS0009 Yaw Drive
![Step 04 — Riser & SCS0009 Yaw Drive](images/step04_yaw_drive.png)

**Parts:** `BearingCarrierRiser`, `YawMotorCassette`, `FEETECH SCS0009`, trimmed stock POM cross horn, `3× M2.5×10` + nuts, `2× M2.5×10` + nuts, `2× M2×8` + nuts, `1× M2×4` shaft screw, `1× M2×8` + washer + nut.

1. Bolt `BearingCarrierRiser` to the 3 lower mounting bosses inside `ParametricBodyLower` (`0°, 120°, 240°`) using `3× M2.5×10` screws and captive M2.5 nuts.
2. **Prepare the SCS0009 POM horn** (following the Pollen AmazingHand method): trim the included stock cross horn cleanly to a single drive arm and ream/tap the `R = 5.0 mm` hole for `M2` hardware. **Do not 3D-print the fine 20T spline.**
3. With the **FEETECH SCS0009** electrically centered (`0°`), mount it shaft-down into `YawMotorCassette` using `2× M2×8` screws and M2 nuts.
4. Attach the trimmed POM horn to the SCS0009 output shaft with the supplied `M2×4` center screw, aligning the arm along `-X` (`(-5, 0)`).
5. Lower `YawMotorCassette` onto the `X = ±48 mm` pads of `BearingCarrierRiser`, align the POM horn's `R = 5.0 mm` hole over the `FixedTurnHub` anchor bore at `(-5, 0)`, secure the horn coupling (`M2×8` + `0.3 mm` washer + M2 nut), and bolt `YawMotorCassette` down with `2× M2.5×10` screws.
6. Leave a loose **S-shaped cable service loop** (`±60°` slack) for all wires crossing from `FixedTurnHub` up into the rotating lower bay.

---

### Step 5 — Rotating Body Electronics (Pi 4, Case Fan, U2D2 & Servo Adapter)
![Step 05 — Rotating Body Electronics](images/step05_body_electronics.png)

**Parts:** `Pi4FanCarrier`, `NativeFanShroud`, `LowerBoardTray`, `Raspberry Pi 4`, `18×18×10` heatsink, `Official 25×25 Case Fan`, `Waveshare Bus Servo Adapter (A) (~€5.75, unified bus for all 7 SCS0009 servos)`, `Waveshare Bus Servo Adapter (A)`, `4× M2.5×8` + nuts, `4× M2.5×8` riser bolts, `2× M2×10` shroud screws.

1. Apply the thermal pad and press the **`18×18×10 mm` heatsink** firmly onto the Raspberry Pi 4 SoC.
2. Mount the **Raspberry Pi 4** vertically onto `Pi4FanCarrier`'s 4 M2.5 standoffs (ports & heatsink facing **inward**, microSD accessible, USB-C at the lower edge) using `4× M2.5×8` screws and captive M2.5 nuts.
3. Slide the bare **`25×25` Official Case Fan** (removed from its plastic Pi lid) into `NativeFanShroud` (airflow blowing toward the heatsink/rear vents) and bolt `NativeFanShroud` to the two top tabs of `Pi4FanCarrier` (`2× M2×10` screws).
4. Bolt the assembled `Pi4FanCarrier` onto the `+120°` lower pad of `BearingCarrierRiser` (`2× M2.5×8` screws).
5. Seat the **Waveshare Bus Servo Adapter (A) (~€5.75, unified bus for all 7 SCS0009 servos)** into the lower shelf of `LowerBoardTray` and mount the **Waveshare Bus Servo Adapter (A)** onto the upper standoffs (`4× M2.5` screws). Bolt `LowerBoardTray` onto the `-120°` lower pad of `BearingCarrierRiser` (`2× M2.5×8` screws).
6. Connect short flexible USB leads from the Pi 4 USB-A ports to the **U2D2**, **Waveshare Bus Servo Adapter (A)**, and **ReSpeaker Lite (XMOS XU316, 35×86 mm, ~€24.76)** (keeping one USB-A port free for the head Pico 2), connect the fan leads to Pi GPIO, and wire the `5 V` body-yaw power branch to the Waveshare Adapter & SCS0009.

---

### Step 6 — 6-Actuator Stewart Motor Cage & Visaton Speaker
![Step 06 — Stewart Motor Cage & Speaker](images/step06_stewart_cage_speaker.png)

**Parts:** `NativeMainplate`, `NativeTricap`, `NativeSpeakerCradle`, `6× FEETECH SCS0009 (~€10.90 EU, compact 25 mm crank arms)` motors + horns/arms, `Visaton FRS 5 X` speaker, `3× M2.5×10` + nuts, `6× M2.5×8`, `2× M2.5×8`, `2× M4×12` + M4 nuts.

1. Bolt `NativeMainplate` onto the 3 top mounting ears of `BearingCarrierRiser` (`0°, 150°, -150°`) using `3× M2.5×10` screws and captive M2.5 nuts—verify the `120°` radial notch clears `NativeFanShroud`.
2. Seat all **6× FEETECH SCS0009 (~€10.90 EU, compact 25 mm crank arms)** motors into the 3 paired capture slots (`180°, +60°, -60°`), routing each motor's 3-pin TTL daisy-chain cable cleanly out through the side wire slots toward the U2D2 and the regulated `5 V` head-motor power branch.
3. Lower `NativeTricap` over the top of all 6 motors (verifying the open arm relief windows face inward) and fasten with `6× M2.5×8` screws.
4. Attach the 6 Stewart servo horns & crank arms (`mp01062_stewart_arm_3`) at their calibrated neutral zero angles, checking free swing with zero arm-to-Tricap contact.
5. Mount the **Visaton FRS 5 X** speaker into `NativeSpeakerCradle` (cone facing **`+X` front**) using `2× M4×12` screws and captive M4 nuts, connect its 2-pin speaker wire to the ReSpeaker amplifier output, and bolt `NativeSpeakerCradle` to the front ears of `NativeTricap` (`2× M2.5×8` screws).

---

### Step 7 — Upper Body Shell Closure & Head Harness Routing
![Step 07 — Upper Body Shell Closure](images/step07_body_upper.png)

**Parts:** `ParametricBodyUpper`, `4× M2.5×8` seam screws (with captive nuts in `ParametricBodyLower`).

1. Feed the three moving-head leads upward through the central Tricap opening before closing the shell:
   - **15-pin CSI camera ribbon** (from Pi 4 CSI port, gently folded without sharp creases)
   - **Flexible USB micro/C cable** (from Pi 4 USB-A to head Pico 2)
   - **Regulated 5 V / GND twisted pair** (for the two MAX7219 LED matrices—never powered from Pico 3.3 V or GPIO!)
2. Align `ParametricBodyUpper` so its front perforated speaker grille faces `+X` (directly in front of the Visaton speaker) and its 4 rear-side cooling vents align with the `+120°` Pi 4 / Case Fan bay.
3. Slide `ParametricBodyUpper` cleanly down onto `ParametricBodyLower`'s interlocking registration step-lip until the seam sits flush all around, and fasten the 4 internal seam bosses (`30°, 150°, 210°, 330°`) with `4× M2.5×8` screws.
4. *(Service tip: because all body electronics mount to the internal frame, you can lift `ParametricBodyUpper` straight off anytime for Pi 4 servicing without disconnecting any boards.)*

---

### Step 8 — Stewart Linkages & NeckCarrier Assembly
![Step 08 — Stewart Linkages & NeckCarrier](images/step08_neck_linkages.png)

**Parts:** `NativeNeckCarrier`, `6× 85 mm` Stewart link rods, `6×` lower ball joints, `6×` upper spherical ball inserts, `6× M3×18` screws + `6× M3` captive hex nuts.

1. Insert all **6× M3 captive hex nuts** upward into the bottom-access hex nut slots of `NativeNeckCarrier`.
2. Snap or thread the lower rod ends onto the 6 lower crank-arm ball joints (`stewart_link_ball`).
3. Route the CSI ribbon, Pico USB cable, and 5 V eye power leads cleanly up through `NativeNeckCarrier`'s central `Ø22 mm` cable bore, leaving enough service-loop slack for full `±20°` pitch/roll/yaw head articulation.
4. Seat all **6 upper spherical ball inserts** (`stewart_link_ball__2`) against the 3 paired flats of `NativeNeckCarrier` and fasten every joint with an **`M3×18` screw** threading cleanly into its captive M3 nut.
5. **Check:** Move `NativeNeckCarrier` gently by hand through pitch, roll, yaw, and heave—confirm all 6 ball joints articulate smoothly without binding or pinching cables.

---

### Step 9 — Head Front Optical Subassembly (Blue 8×8 Eyes & Pi Camera)
![Step 09 — Head Optical Subassembly](images/step09_head_optics.png)

**Parts:** `ParametricHeadFront`, `ParametricGlasses`, `EyeBezelLeft/Right`, `EyeDiffuserLeft/Right`, `MatrixLeft/RightCassette`, `MatrixLeft/RightBackRetainer`, `2× LuckyLight KWM-20882CBA` blue 8×8 matrices, `2× MAX7219` driver boards, `Pi Camera rev 1.3`, `CameraBackRetainer`, M2 screws.

1. Seat `ParametricGlasses` into the recessed front pocket of `ParametricHeadFront` and fasten from inside using `4× M2×12` screws into the backing rings.
2. Press `EyeBezelLeft` and `EyeBezelRight` cleanly into the left (`Ø48 mm`) and right (`Ø36 mm`) apertures, followed by the `0.8 mm` translucent `EyeDiffuserLeft` and `EyeDiffuserRight` lenses flush behind the bezels.
3. Insert each **LuckyLight KWM-20882CBA** blue 8×8 LED matrix into `MatrixLeftCassette` and `MatrixRightCassette` (note pin-1 orientation so left/right matrices match `firmware/eyes/max7219.py`!), and bolt both cassettes to the internal backing rings (`4× M2×10` screws).
4. Fasten `MatrixLeftBackRetainer` and `MatrixRightBackRetainer` behind the cassettes (`4× M2×8` screws), letting the `2×8` matrix pins pass cleanly through the central cutout, then slide the two **MAX7219** driver PCBs into the rear retainer rails and wire each matrix + daisy-chain interconnect.
5. Seat the **Original Pi Camera rev 1.3** into the chin guide pocket of `ParametricHeadFront` (lens centered in the front aperture), connect the 15-pin CSI ribbon cleanly through the lower FFC slot, and retain with `CameraBackRetainer` + `2× M2×6` screws.

---

### Step 10 — Head Electronics Tray, Head Closure & First Bring-Up
![Step 10 — Head Electronics & Final Closure](images/step10_head_final.png)

**Parts:** `HeadElectronicsTray`, `ParametricHeadRear`, `Raspberry Pi Pico 2`, `74AHCT125` level shifter, `4× M2×6` screws, `4× M2.5×10` screws, `2× M2.5×6` countersunk seam screws.

1. Bolt the **Raspberry Pi Pico 2** onto the left vertical standoffs of `HeadElectronicsTray` (`4× M2×6` screws) and slide the **74AHCT125** logic translator into the right cradle.
2. Wire the short head harness:
   - Pico 2 SPI0 (`GPIO18 SCK`, `GPIO19 MOSI`, `GPIO17 CS`) → **74AHCT125** (`3.3 V → 5 V`) → Left (`near`) MAX7219 → Right (`far`) MAX7219.
   - Regulated `5 V` / GND rail → both MAX7219 boards + 74AHCT125 `VCC` (verify `RSET` current limit before power-on!).
   - Pi 4 USB cable → Pico 2 USB port (flashed with `firmware/eyes/main.py`, `max7219.py`, `eye_patterns.py`).
3. Seat `HeadElectronicsTray` onto the rear posts of `NativeNeckCarrier`, lower `ParametricHeadRear` **flush** over `NativeNeckCarrier` (zero exposed stilts!), and secure with `4× M2.5×10` screws into the captive nuts.
4. Connect the CSI ribbon and eye SPI leads cleanly inside the head cavity, slide `ParametricHeadFront` onto `ParametricHeadRear`'s continuous interlocking registration lip, and fasten the **2 hidden underside `M2.5×6` countersunk screws**.

---

## 4. Electronic Assembly, Wiring & Pinouts

![Electrical & Signal Architecture](images/wiring-architecture.svg)

### Critical Electrical Safety Rules
- **Never parallel power sources:** Pi 4 USB-C power (from the powered USB 3 Hub) and the two regulated `5.0 V` motor rails (Pololu D42V110F5) share **GND only**—never bridge their `+5 V` lines.
- **Never power servos through U2D2 or Pi USB:** Six FEETECH SCS0009 (~€10.90 EU, compact 25 mm crank arms) servos can draw up to `~8.8 A` combined stall current; inject `5.0 V` Rail A directly at the servo power distribution bus.
- **Never power MAX7219 LEDs from Pico 3.3 V or GPIO:** Supply both MAX7219 drivers and the 74AHCT125 `VCC` from a dedicated regulated `5 V` rail with local decoupling capacitors, and verify `RSET` current-setting resistors before power-on.
- **Keep mains external:** Mean Well `12 V` PSU, USB-C PSU, latching hardware motor-stop, and fused Pololu regulators stay in an external ventilated desk power box.

### A. Raspberry Pi 4 Port & GPIO Map
| Pi 4 Port / Pin | Connected To | Notes |
|---|---|---|
| **USB-C** | Rear Foot USB-C Bulkhead → Powered RPi USB 3 Hub | Data-capable cable (Pi logic power + Mac/PC service link) |
| **USB-A #1** | Waveshare Bus Servo Adapter (A) (~€5.75, unified bus for all 7 SCS0009 servos) | Half-duplex TTL data bus for 6× FEETECH SCS0009 (~€10.90 EU, compact 25 mm crank arms) (IDs `1–6`) |
| **USB-A #2** | Waveshare Bus Servo Adapter (A) | Dedicated FEETECH SC/SCS bus for SCS0009 body yaw |
| **USB-A #3** | Seeed ReSpeaker Lite (XMOS XU316, 35×86 mm, ~€24.76) | Flexible USB cable through `FixedTurnHub` `±60°` S-loop |
| **USB-A #4** | Raspberry Pi Pico 2 | Thin flexible USB cable through `NeckCarrier` `Ø22 mm` bore |
| **CSI Port** | Original Pi Camera rev 1.3 (OV5647) | 15-pin CSI FFC ribbon routed smoothly through `NeckCarrier` |
| **GPIO Pins 4 / 6 / 8** | Official Pi 4 Case Fan (Red / Black / Blue) | Pin 4 = `5 V`, Pin 6 = `GND`, Pin 8 = `GPIO14` (enable in `raspi-config`) |

### B. Moving Head Eye Wiring (`Pico 2 → 74AHCT125 → Dual MAX7219`)
| Signal | Pico 2 (3.3 V) | 74AHCT125 Translator | Left MAX7219 (Near) | Right MAX7219 (Far) |
|---|---|---|---|---|
| **SPI Clock (SCK)** | `GPIO18` (Pin 24) | `1A → 1Y` (5 V) | `CLK` | `CLK` (shared) |
| **SPI Data (MOSI)** | `GPIO19` (Pin 25) | `2A → 2Y` (5 V) | `DIN` | `DIN ←` Left `DOUT` (daisy-chained) |
| **Chip Select (CS)** | `GPIO17` (Pin 22) | `3A → 3Y` (5 V) | `CS / LOAD` | `CS / LOAD` (shared) |
| **Output Enable** | — | `1OE, 2OE, 3OE → GND` | — | — |
| **Power & Ground** | USB `5 V` + `GND` | `VCC = 5 V`, `GND`, `0.1 µF` | Dedicated `5 V` + `GND` + caps | Dedicated `5 V` + `GND` + caps |

---

## 5. 7-Stage Progressive Bench Testing Protocol

Complete every stage **before closing the outer shells**:

1. **Cold Continuity & Power-Rail Trim (Motors & Pi Unplugged):** Verify zero shorts across `12 V`, `5 V Rail A`, `5 V Rail B`, and `GND`; verify common star `GND`. Power Mean Well `12 V` and confirm both Pololu `D42V110F5` outputs read `5.00 V ± 0.1 V`. Verify the latching hardware motor-stop cuts both motor rails cleanly to `0 V`.
2. **Pi 4, Fan, USB-C Service & Camera:** Power Pi 4 via the powered USB 3 Hub. Confirm SSH/USB-C service access, enable `GPIO14` fan control in `raspi-config`, and verify `Pi Camera rev 1.3` image clarity (`rpicam-still -o test.jpg`).
3. **Audio Loopback (ReSpeaker Lite (XMOS XU316, 35×86 mm, ~€24.76) + Visaton FRS 5 X):** Check `arecord -l` / `aplay -l`, play a test tone (`speaker-test -t sine -f 440 -c 1`), and record a 5 s clip (`arecord -d 5 test.wav`) through the 4 foot acoustic slots.
4. **LED Eye Firmware Flash & Serial Test:** Flash official Pico 2 MicroPython UF2 and copy `firmware/eyes/main.py`, `eye_patterns.py`, `max7219.py`. Verify `5 V` on MAX7219/74AHCT125, `0 V` backfeed to Pico `3.3 V`, check `RSET` and current draw, then test JSON commands over USB serial:
   ```json
   {"version":1,"type":"eyes","expression":"curious","gaze":[-0.5,0],"brightness":2,"blink":true}
   ```
   Confirm `ready` / `accepted` replies, correct left/right pixel orientation, auto-blink (`3.5 s`), and `3 s` idle timeout.
5. **Head Servo Bus (U2D2 + 6× FEETECH SCS0009 (~€10.90 EU, compact 25 mm crank arms)):** Connect one motor at a time to assign IDs `1–6`, zero all 6 horns before fitting arms/rods, then daisy-chain all 6 with low torque limit enabled first while monitoring Rail A voltage.
6. **Yaw Servo & Drag Check (Waveshare Adapter A + FEETECH SCS0009):** Center SCS0009 at `0°` before bolting the trimmed POM horn to `FixedTurnHub`. Verify servo voltage stays `≥ 4.8 V` under load, confirm combined bearing + cable drag is `≤ 0.01916 N·m` (`~39 gf` at 50 mm lever for `2×` torque margin), and verify smooth `60°/s`, `90°/s²` sweeps within `±60°`.
7. **20-Minute Integrated Thermal & Safety Soak:** Run camera, audio, eyes, and gentle combined head/body motion simultaneously; check Pi CPU, Pololu regulator, and servo temperatures, cable slack at extreme poses, hardware motor-stop cut, and safe Pi shutdown.
