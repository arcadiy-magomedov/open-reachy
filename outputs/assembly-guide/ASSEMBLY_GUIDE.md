# Open Reachy — Illustrated Assembly Guide (Single 12 V Dual-Buck Edition)

> **Design Status:** Fully parameterized CAD v2 (`outputs/cad/reachy-mini-parametric.FCStd`, uniform scale `k = 1.20`, `186 × 186 × 331 mm`, **`32` printable parts, `823.1 cm³`**, **`9/9` CAD validation checks + `11/11` hardware-mount checks passed**).
> **Before bulk printing:** Print fit test coupons on your Prusa CORE One+ (`0.4 mm` nozzle) to verify `FitClearance` (`0.25 mm` nominal) for the `85×110×13` bearing seat, M2/M2.5/M3 nut pockets, and shell seam lips. Measure delivered provisional parts (`ServoBusHub8P`, rear panel cutouts, bare Case Fan depth) before printing their brackets.

![Step 01 — Completed Open Reachy Overview](images/step01_overview.png)

**Color Legend in Step Illustrations:**
- **Blue** = Newly installed 3D-printed parts for this step
- **Amber / Orange** = Newly installed screws & nuts for this step
- **Green / Dark Charcoal** = Purchased electronics, motors & bearings
- **Translucent White / Dark** = Enclosing shells shown transparent for internal visibility

---

## 1. Tools, Print Settings & Pre-Build Checklist

### Recommended Prusa CORE One+ Print Settings (`0.4 mm` stock nozzle)
- **Structural / Load-Bearing / Heat-Adjacent Parts (PETG recommended):** `ParametricFoot`, `ParametricBodyLower`, `FixedTurnHub`, `BearingClip0/120/240`, `BearingCarrierRiser`, `YawMotorCassette`, `NativeMainplate`, `NativeTricap`, `NativeNeckCarrier`, `NativeSpeakerCradle`, `Pi4FanCarrier`, `NativeFanShroud`, `LowerBoardTray`, `ServoHubMount`, `HeadIMUMount`, `AudioEdgeClampL/R`, `Matrix*Cassette`, `Matrix*BackRetainer`, `CameraBackRetainer`
  - `0.20 mm` layer height, `3–4` perimeters, `20–25%` gyroid infill.
- **Cosmetic Shells & Bezels (PLA or PETG):** `ParametricBodyUpper`, `ParametricHeadRear`, `ParametricHeadFront`, `ParametricGlasses`, `EyeBezelLeft/Right`
  - `0.16–0.20 mm` layer height, `3` perimeters, `15%` gyroid infill, organic supports only where overhanging rims require them.
- **Eye Diffusers (Translucent / Natural PLA or PETG):** `EyeDiffuserLeft`, `EyeDiffuserRight`
  - `0.8 mm` total thickness (`0.16 mm` layers × `5` solid layers, `100%` concentric infill) for soft, even blue LED pixel glow.
- **Total Print Volume:** **`823.1 cm³`** across **`32` watertight STL files** in `outputs/cad/stl/`. Every part fits the `250 × 220 × 270 mm` CORE One+ build volume.

### Required Tools
- Hex drivers / Allen keys for **M2**, **M2.5**, **M3**, and **M4** socket/countersunk screws
- Tweezers / needle-nose pliers (for seating captive hex nuts into pockets)
- Flush cutters & small file (for trimming the included FEETECH SCS0009 POM cross horn)
- Multimeter (verify **`5.0 V`** Buck 1 and **`6.0 V`** Buck 2 outputs and polarity **before** plugging in Pi 4 or servos!)
- Soldering iron (for soldering the 2× 1.2" 32×32 HT16K33 matrices onto their I2C backpacks + bridging `A0` on the right eye, plus DC buck leads)

---

## 2. Bill of Materials

> For live clickable Czechia / EU / AliExpress purchase links and exact measured `85.00 mm` rod dimensions, see [`docs/SHOPPING_LIST.md`](../../docs/SHOPPING_LIST.md).

### A. Purchased Mechanical & Electronic Hardware (Port-Verified)
| Qty | Component | Role / Location | Notes |
|---:|---|---|---|
| 1 | **Raspberry Pi 4 Model B** | Main computer (rotating torso) | Vertical on `Pi4FanCarrier` (`58×49 mm` asymmetric M2.5 holes) |
| 1 | **Official Pi 4 Case Fan Kit** (`25×25` fan + `18×18×10` heatsink) | Pi 4 active cooling | Bare fan in `NativeFanShroud` (no Pi plastic lid) |
| 1 | **Mean Well GST60A12-P1J** (`12 V / 5 A`, 60 W) | **Single external desk wall brick** | One barrel cable (`5.5×2.1 mm`) into rear foot panel |
| 1 | **RPishop TIB055** (`TI TPS40057`, fixed `5.0 V / 5 A`, ~€5.10) | **Buck 1:** Pi 4 logic rail | Seated in `LowerBoardTray` lower cradle (`-120°`) |
| 1 | **Hobbywing 5A UBEC** (jumper-set `6.0 V / 5 A`, `15 A` peak, ~€11.59) | **Buck 2:** Servo power rail (behind E-stop + `5 A` fuse) | Seated in `ServoHubMount` lower cradle (`-35°`) *(alt: €1.80 LaskaKit XL4015)* |
| 7 | **FEETECH SCS0009** (`6 V / 2.3 kg·cm`) + stock POM cross horns | `6×` Stewart head (`25 mm` arms) + `1×` body yaw (`±60°`) | Unified SC/SCS bus; `28.50 mm` M2 ear pitch on all 7 |
| 1 | **Waveshare Bus Servo Adapter (A)** (`42×33 mm`) | Unified USB-to-TTL bus controller | Upper `37×28 mm` M2.5 standoffs on `LowerBoardTray` |
| 1 | **8-Port `5264-3P` Passive Servo Bus Hub** (`~44×21×14 mm`) | Fans out Waveshare Port 2 to all `6×` head SCS0009 | Seated in `ServoHubMount` (`-35°`); all 6 stock `15 cm` leads reach! |
| 2 | **1.2" 32×32 mm Blue 8×8 LED Matrix w/ HT16K33 I2C Backpack (`40.8×32.0 mm`)** | Direct Pi 4 `I2C1` animated blue eyes (`0x70` / `0x71`) | Symmetric big `Ø48 mm` eyes (`40.8×32.0 mm` PCB, AliExpress ~$6.95 ea, select Blue) — **zero Pico 2 / DIP / MAX7219!** |
| 1 | **Original Raspberry Pi Camera Module rev 1.3** (OV5647) + `30 cm` CSI FFC | Head chin camera (`9.46 mm` true lens offset) | Seated in `ParametricHeadFront` + `CameraBackRetainer` |
| 1 | **GY-521 MPU-6050 6-Axis Head IMU** (`I2C 0x68`, `21.2×16.4×3.3 mm`, ~€1.50–€4) | Head-pat, tip-over safety & gravity leveling | Bolted dead-level on `HeadIMUMount` (shares 4 head I2C wires!) |
| 1 | **Seeed Studio ReSpeaker Lite** (`SKU 107990273`, XMOS XU316, `35×86 mm`) | Far-field 2-mic AEC/NS/AGC + onboard `5 W` speaker amp | Edge-clamped in front half of `ParametricFoot` (`AudioEdgeClampL/R`) |
| 1 | **Visaton FRS 5 X, 8 Ω** (art. `2235`) + `JST-PH 2.0` 2-pin pigtail | Front-facing torso speaker | Bolted into `NativeSpeakerCradle` (`60 mm` M4 lugs) |
| 1 | **Thin-Section Ball Bearing `6817-2RS`** (`85 × 110 × 13 mm`) | Body rotation platform bearing | Seated between `ParametricFoot` & `ParametricBodyLower` |
| 6 | **`85.00 mm` M3 Ball-End Link Rods** (`Ø8.0 mm` ball, `Ø3.0 mm` bore) | 6-DOF Stewart linkage rods | Exact `85.00 mm` C-to-C (+ `2 mm` M3 spacer if ball width `< 8.25 mm`) |
| 1 set | **Rear Foot Panel & Safety Hardware** | `5.5×2.1 mm` DC jack (`≥6 A`), main rocker switch, latching E-stop + `5 A` fuse, `5 mm` LED + `330 Ω`, optional debug USB-C | Stationary rear flat of `ParametricFoot` |

### B. Fastener Summary
| Size | Qty | Where Used |
|---|---:|---|
| **M3 × 18 mm** + M3 hex nuts | 6 | Upper Stewart ball joints → `NativeNeckCarrier` |
| **M3 × 6 mm** | 2 | `GY-521 MPU-6050` IMU → `HeadIMUMount` (`15.0–15.5 mm` slotted standoffs) |
| **M4 × 12 mm** + M4 hex nuts | 2 | Visaton FRS 5 X speaker lugs → `NativeSpeakerCradle` |
| **M2.5 × 16 mm** + M2.5 hex nuts | 3 | `FixedTurnHub` → `ParametricFoot` bearing core |
| **M2.5 × 10 mm** + M2.5 hex nuts | 15 | `BearingClip` (3), `BearingCarrierRiser` bottom (3) & top (3), `YawMotorCassette` (2), `HeadRear` → `NeckCarrier` (4) |
| **M2.5 × 8 mm** + M2.5 hex nuts | 24 | `AudioEdgeClampL/R` (2), `Pi4FanCarrier` (4 + 2), `LowerBoardTray` (2 + 4), `ServoHubMount` (2), `NativeTricap` (6), `NativeSpeakerCradle` (2) |
| **M2.5 × 6 mm** (countersunk) | 2 | `ParametricHeadFront` → `ParametricHeadRear` underside seam |
| **M2 × 12 mm / M2 × 10 mm** | 8 | `ParametricGlasses` & `MatrixCassette` → `ParametricHeadFront` |
| **M2 × 8 mm** + M2 nuts | 19 | `6×` Head SCS0009 ears (12), Yaw SCS0009 ears (2), POM horn arm coupling + washer (1), `MatrixBackRetainer` (4) |
| **M2 × 6 mm** | 2 | `CameraBackRetainer` (2) |
| **M2 × 4 mm** | 7 | `7×` SCS0009 central output shaft screws (supplied with servos) |

### C. Complete 3D-Printed Parts BOM (`32` STLs — All Fit Prusa CORE One+)

| STL File | Assembly Step | Material | Printed Size (X × Y × Z mm) | Solid Volume |
|---|---|---|---|---:|
| `../cad/stl/ParametricFoot.stl` | Step 02 | PETG | 142.8 × 151.2 × 22.8 | 77.66 cm³ |
| `../cad/stl/AudioEdgeClampL.stl` | Step 02 | PETG | 8.0 × 10.5 × 2.2 | 0.17 cm³ |
| `../cad/stl/AudioEdgeClampR.stl` | Step 02 | PETG | 8.0 × 10.5 × 2.2 | 0.17 cm³ |
| `../cad/stl/ParametricBodyLower.stl` | Step 03 | PETG | 184.9 × 187.4 × 74.3 | 152.14 cm³ |
| `../cad/stl/FixedTurnHub.stl` | Step 03 | PETG | 89.8 × 89.8 × 9.6 | 28.17 cm³ |
| `../cad/stl/BearingClip0.stl` | Step 03 | PETG | 8.0 × 10.0 × 2.4 | 0.17 cm³ |
| `../cad/stl/BearingClip120.stl` | Step 03 | PETG | 12.7 × 11.9 × 2.4 | 0.17 cm³ |
| `../cad/stl/BearingClip240.stl` | Step 03 | PETG | 12.7 × 11.9 × 2.4 | 0.17 cm³ |
| `../cad/stl/BearingCarrierRiser.stl` | Step 04 | PETG | 141.9 × 135.7 × 42.2 | 34.14 cm³ |
| `../cad/stl/YawMotorCassette.stl` | Step 04 | PETG | 106.0 × 17.6 × 10.1 | 6.08 cm³ |
| `../cad/stl/Pi4FanCarrier.stl` | Step 05 | PETG | 61.1 × 47.5 × 69.9 | 12.75 cm³ |
| `../cad/stl/NativeFanShroud.stl` | Step 05 | PETG | 45.2 × 39.4 × 58.7 | 6.16 cm³ |
| `../cad/stl/LowerBoardTray.stl` | Step 05 | PETG | 54.3 × 43.5 × 72.0 | 16.96 cm³ |
| `../cad/stl/ServoHubMount.stl` | Step 05 | PETG | 48.8 × 57.2 × 39.5 | 11.94 cm³ |
| `../cad/stl/NativeMainplate.stl` | Step 06 | PETG | 139.6 × 144.0 × 32.1 | 37.53 cm³ |
| `../cad/stl/NativeTricap.stl` | Step 06 | PETG | 124.7 × 144.0 × 17.1 | 18.21 cm³ |
| `../cad/stl/NativeSpeakerCradle.stl` | Step 06 | PETG | 26.0 × 54.0 × 75.0 | 9.75 cm³ |
| `../cad/stl/ParametricBodyUpper.stl` | Step 07 | PLA/PETG | 230.6 × 230.5 × 152.3 | 154.76 cm³ |
| `../cad/stl/NativeNeckCarrier.stl` | Step 08 | PETG | 50.3 × 103.4 × 28.4 | 36.84 cm³ |
| `../cad/stl/ParametricHeadFront.stl` | Step 09 | PLA/PETG | 40.7 × 182.1 × 115.6 | 62.27 cm³ |
| `../cad/stl/ParametricGlasses.stl` | Step 09 | PLA/PETG | 5.2 × 131.0 × 59.0 | 9.04 cm³ |
| `../cad/stl/EyeBezelLeft.stl` | Step 09 | PLA | 3.0 × 47.5 × 47.5 | 4.07 cm³ |
| `../cad/stl/EyeDiffuserLeft.stl` | Step 09 | Translucent PLA/PETG | 0.8 × 46.5 × 46.5 | 1.36 cm³ |
| `../cad/stl/MatrixLeftCassette.stl` | Step 09 | PETG | 6.2 × 56.8 × 56.8 | 5.74 cm³ |
| `../cad/stl/MatrixLeftBackRetainer.stl` | Step 09 | PETG | 6.2 × 32.0 × 30.0 | 2.07 cm³ |
| `../cad/stl/EyeBezelRight.stl` | Step 09 | PLA | 3.0 × 35.5 × 35.5 | 1.72 cm³ |
| `../cad/stl/EyeDiffuserRight.stl` | Step 09 | Translucent PLA/PETG | 0.8 × 34.5 × 34.5 | 0.75 cm³ |
| `../cad/stl/MatrixRightCassette.stl` | Step 09 | PETG | 6.2 × 44.8 × 44.8 | 3.44 cm³ |
| `../cad/stl/MatrixRightBackRetainer.stl` | Step 09 | PETG | 6.2 × 32.0 × 30.0 | 2.07 cm³ |
| `../cad/stl/CameraBackRetainer.stl` | Step 09 | PETG | 2.2 × 31.0 × 18.0 | 0.97 cm³ |
| `../cad/stl/HeadIMUMount.stl` | Step 10 | PETG | 18.9 × 62.0 × 7.9 | 2.79 cm³ |
| `../cad/stl/ParametricHeadRear.stl` | Step 10 | PLA/PETG | 98.7 × 182.1 × 115.6 | 122.88 cm³ |

**Total solid volume:** **`823.1 cm³`** (`32` watertight manifold STLs; complete solid STEP at `outputs/cad/reachy-mini-printable.step`).

---

## 3. Step-by-Step Assembly Instructions

### Step 1 — Print Verification & Servo ID Pre-Config
![Step 01 — Overview](images/step01_overview.png)
1. Print all `32` STLs from `outputs/cad/stl/` and clean any support material from internal registration lips and captive hex nut slots.
2. Pre-seat all captive M2.5 and M3 hex nuts into their pockets (`ParametricFoot`, `ParametricBodyLower`, `BearingCarrierRiser`, `NativeNeckCarrier`, `Pi4FanCarrier`).
3. **Pre-configure ALL 7 FEETECH SCS0009 servo IDs on the bench** (connect one at a time to **Waveshare Bus Servo Adapter A** powered at `6.0 V`): assign IDs **`1–6`** to the 6 head servos and ID **`7`** to the body yaw servo, and center every servo to its neutral midpoint (`512`).
4. Solder both **1.2" 32×32 Blue HT16K33** I2C matrices onto their HT16K33 I2C backpacks; **bridge jumper `A0`** on the **right-eye** backpack so Left = `0x70` and Right = `0x71`.

---

### Step 2 — Stationary Foot, Rear Interface & Seeed ReSpeaker Lite
![Step 02 — Stationary Foot & Audio Deck](images/step02_foot_audio.png)

**Parts:** `ParametricFoot`, `AudioEdgeClampL/R`, `Seeed ReSpeaker Lite (107990273)`, Rear panel `5.5×2.1` DC jack / main rocker switch / `5 mm` status LED (+ `330 Ω`) / optional USB-C, `2× M2.5×8` screws + captive nuts.

1. Install the **DC `5.5×2.1 mm` panel socket**, **main rocker switch**, **status LED**, and optional debug USB-C into the flat rear panel of `ParametricFoot`. Wire `12 V` through the main rocker switch with `18 AWG` silicone leads routed up through the center bore.
2. Seat the **Seeed ReSpeaker Lite** (`35 × 86 mm`) into the front half of `ParametricFoot`, with its two digital MEMS microphones facing forward toward the `±30°` front acoustic slots.
3. Pre-plug a flexible **USB-C data cable** and a **2-pin `JST-PH 2.0` speaker pigtail** into ReSpeaker Lite, routing both toward the central hub bore.
4. Secure both ends of the PCB cleanly using `AudioEdgeClampL` and `AudioEdgeClampR` (`2× M2.5×8` screws).

---

### Step 3 — Bearing Platform, FixedTurnHub & Lower Rotating Body
![Step 03 — Bearing Base & Lower Body](images/step03_bearing_base.png)

**Parts:** `6817-2RS` (`85×110×13 mm`) bearing, `FixedTurnHub`, `ParametricBodyLower`, `BearingClip0/120/240`, `3× M2.5×16` + nuts, `3× M2.5×10` screws.

1. Press the **`85×110×13` thin-section bearing** squarely onto the `Ø84.9 mm` stationary inner-race collar of `ParametricFoot`.
2. Route the `12 V` power pair, ReSpeaker USB-C lead, and 2-pin speaker lead upward through the open twin channels of `FixedTurnHub`, then bolt `FixedTurnHub` onto `ParametricFoot` (`3× M2.5×16` screws + captive nuts).
3. Lower `ParametricBodyLower` (with its 360°-sealed underside floor) over the bearing outer race (`Ø110.3 mm`), aligning its hidden underside stop lug (`0°` front) squarely between the two `±62°` hard-stop sectors inside `ParametricFoot`.
4. Install `BearingClip0`, `BearingClip120`, and `BearingClip240` (`3× M2.5×10` screws) to capture the outer race axially, and hand-test smooth `±60°` rotation.

---

### Step 4 — BearingCarrierRiser & FEETECH SCS0009 Yaw Drive
![Step 04 — Riser & SCS0009 Yaw Drive](images/step04_yaw_drive.png)

**Parts:** `BearingCarrierRiser`, `YawMotorCassette`, `FEETECH SCS0009` (ID `7`), trimmed stock POM cross horn, `3× M2.5×10` + nuts, `2× M2.5×10` + nuts, `2× M2×8` + nuts, `1× M2×4` shaft screw, `1× M2×8` + washer + nut.

1. Bolt `BearingCarrierRiser` to the 3 lower bosses of `ParametricBodyLower` (`0°, 120°, 240°`) using `3× M2.5×10` screws.
2. Trim the stock POM cross horn (Pollen AmazingHand method) to a single arm and fit an `M2` hole at `R = 5.0 mm` (**never 3D-print the 20T spline**).
3. With **SCS0009 ID `7`** centered, bolt it shaft-down into `YawMotorCassette` (`2× M2×8` ear bolts), attach the POM horn (`M2×4`), couple the arm to `FixedTurnHub` at `(-5, 0)` (`M2×8` + washer + nut), and bolt `YawMotorCassette` down (`2× M2.5×10`).
4. Leave a loose **S-shaped `±60°` service loop** in the wires crossing through `FixedTurnHub`.

---

### Step 5 — Rotating Body Electronics (Pi 4, Fan, Dual Bucks, Servo Adapter & 8-Port Hub)
![Step 05 — Rotating Body Electronics](images/step05_body_electronics.png)

**Parts:** `Pi4FanCarrier`, `NativeFanShroud`, `LowerBoardTray`, `ServoHubMount`, `Raspberry Pi 4`, `18×18×10` heatsink, `Official 25×25 Case Fan`, `Waveshare Bus Servo Adapter (A)`, `RPishop TIB055 (5 V 5 A, ~€5.10)`, `Hobbywing 5A UBEC (6 V 5 A, ~€11.59)`, `8-Port 5264-3P Servo Hub`.

1. Apply the heatsink to Pi 4, bolt Pi 4 onto `Pi4FanCarrier`'s asymmetric `58 × 49 mm` M2.5 standoffs (`4× M2.5×8`, ports facing inward), slide the bare `25×25` Case Fan into `NativeFanShroud`, attach shroud to `Pi4FanCarrier`, and bolt the assembly onto `BearingCarrierRiser`'s `+120°` pad (`2× M2.5×8`).
2. On `LowerBoardTray` (`-120°`):
   - Bolt **Waveshare Bus Servo Adapter (A)** onto the top `37 × 28 mm` M2.5 standoffs.
   - Slide **Buck 1 (`RPishop TIB055` / `TPS40057`, `5.0 V / 5 A`)** into the lower cradle below Waveshare Adapter (A).
   - Bolt `LowerBoardTray` onto `BearingCarrierRiser`'s `-120°` pad (`2× M2.5×8`).
3. Slide **Buck 2 (`Hobbywing 5A UBEC`, jumper-set `6.0 V`)** into the lower cradle and the **8-Port `5264-3P` Passive Servo Hub** into the upper cradle of `ServoHubMount`, then bolt `ServoHubMount` onto `BearingCarrierRiser`'s `-35°` pad (`2× M2.5×8`).
4. Wire power & USB inside the torso:
   - `12 V` (from rear main switch) → **Buck 1 `VIN`** (`5.0 V` out → Pi 4 `USB-C` power pigtail) AND via **latching E-stop + `5 A` inline fuse** → **Buck 2 `VIN`** (`6.0 V` out → **8-Port Hub green screw terminal**, feeding all 6 head servos directly + back-feeding Waveshare Adapter & Yaw ID 7 cleanly over the Port 1↔Port 2 3-pin jumper; leave Waveshare DC barrel jack empty!).
   - Pi 4 `USB-A #1` → Waveshare Adapter `USB-C`; Pi 4 `USB-A #2` → ReSpeaker Lite `USB-C` (**2× USB-A ports stay free!**).
   - Waveshare Adapter `Port 1` → Yaw SCS0009 (ID `7`); Waveshare Adapter `Port 2` → **8-Port Hub `Port 1`**.
   - Pi 4 `GPIO 4 / 8 / 9` (`5 V / GPIO14 / GND`) → Case Fan.

---

### Step 6 — 6-Actuator Stewart Motor Cage & Visaton Speaker
![Step 06 — Stewart Motor Cage & Speaker](images/step06_stewart_cage_speaker.png)

**Parts:** `NativeMainplate`, `NativeTricap`, `NativeSpeakerCradle`, `6× FEETECH SCS0009` (IDs `1–6`) + compact `25 mm` crank arms, `Visaton FRS 5 X`, `3× M2.5×10`, `12× M2×8` ear bolts, `6× M2.5×8`, `2× M4×12` + nuts.

1. Bolt `NativeMainplate` onto the 3 top ears of `BearingCarrierRiser` (`0°, 150°, -150°`) using `3× M2.5×10` screws.
2. Insert all **6× FEETECH SCS0009** (IDs `1–6`) radially inward (`shaft facing center`), securing lower ears into `NativeMainplate` (`6× M2×8`), and plug all six stock `15 cm` `5264-3P` cables straight down into **Ports 2–7 of the 8-Port Servo Hub** (zero extensions required!).
3. Lower `NativeTricap` over the 6 motors, fasten the upper ears (`6× M2×8`) and Tricap clamping bolts (`6× M2.5×8`), then attach the 6 crank arms at calibrated neutral zero.
4. Bolt **Visaton FRS 5 X** into `NativeSpeakerCradle` (`2× M4×12` + nuts, cone facing `+X`), connect its `JST-PH 2.0` lead from ReSpeaker Lite, and mount `NativeSpeakerCradle` onto `NativeTricap` (`2× M2.5×8`).

---

### Step 7 — Upper Body Shell Closure & Head Harness Routing
![Step 07 — Upper Body Shell Closure](images/step07_body_upper.png)

**Parts:** `ParametricBodyUpper`, `4× M2.5×6` countersunk radial seam screws.

1. Route **just 2 lightweight harnesses** upward through the central Tricap opening before closing the shell:
   - **`30 cm` 15-pin CSI camera ribbon** (from Pi 4 CSI port)
   - **4-wire thin `28 AWG` silicone I2C harness** (`3.3 V, GND, SDA, SCL` from Pi 4 GPIO pins `1, 6, 3, 5` for both 1.2" 32×32 HT16K33 eyes + GY-521 IMU!)
2. Align `ParametricBodyUpper`'s front speaker grille (`+X`) and rear cooling vents (`+120°`), slide its unobstructed hollow lower rim straight down over `ParametricBodyLower`'s `+7 mm` step-lip (`0.35 mm` FDM slip clearance), and drive the **4 external radial `M2.5×6` countersunk screws** cleanly from the outside (`30°, 150°, 210°, 330°`).

---

### Step 8 — Stewart Linkages & NeckCarrier Assembly
![Step 08 — Stewart Linkages & NeckCarrier](images/step08_neck_linkages.png)

**Parts:** `NativeNeckCarrier`, `6× 85.00 mm` M3 ball-end link rods, `6× M3×18` screws + `6× M3` captive hex nuts (+ `2 mm` M3 washers if ball width `< 8.25 mm`).

1. Seat all `6× M3` captive hex nuts into `NativeNeckCarrier`.
2. Connect the lower rod ends to the 6 crank arms, feed the CSI ribbon and 4-wire I2C harness cleanly through `NativeNeckCarrier`'s `Ø22 mm` central bore with articulation slack, and fasten all 6 upper ball joints (`6× M3×18`).

---

### Step 9 — Head Front Optical Subassembly (Direct I2C Blue Eyes & Pi Camera)
![Step 09 — Head Optical Subassembly](images/step09_head_optics.png)

**Parts:** `ParametricHeadFront`, `ParametricGlasses`, `EyeBezelLeft/Right`, `EyeDiffuserLeft/Right`, `MatrixLeft/RightCassette`, `MatrixLeft/RightBackRetainer`, `2× 1.2" 32×32 Blue HT16K33 I2C Matrices` (`0x70` left / `0x71` right), `Pi Camera rev 1.3`, `CameraBackRetainer`, M2 screws.

1. Fasten `ParametricGlasses` into `ParametricHeadFront` (`4× M2×12`), then seat `EyeBezelLeft/Right` and `0.8 mm` `EyeDiffuserLeft/Right`.
2. Seat the two **1.2" 32×32 Blue HT16K33** I2C matrices (`40.8×32.0 mm` PCB) into `MatrixLeftCassette` and `MatrixRightCassette`, bolt cassettes to `ParametricHeadFront` (`4× M2×10`), and clamp behind with `MatrixLeftBackRetainer` & `MatrixRightBackRetainer` (`4× M2×8` — open rear windows expose the 4-pin I2C headers!).
3. Daisy-chain the 4 thin I2C wires (`3.3 V, GND, SDA, SCL`) between the left (`0x70`) and right (`0x71`) backpacks.
4. Seat **Pi Camera rev 1.3** into the chin guide pocket (`9.46 mm` lens offset matches aperture dead-center!), connect the CSI ribbon, and lock with `CameraBackRetainer` (`2× M2×6`).

---

### Step 10 — Head IMU Mount, Closure & First Bring-Up
![Step 10 — Head Final Closure](images/step10_head_final.png)

**Parts:** `HeadIMUMount`, `GY-521 MPU-6050` IMU (`0x68`), `ParametricHeadRear`, `2× M3×6` IMU bolts, `4× M2.5×10` neck bolts, `2× M2.5×6` countersunk seam screws.

1. Fasten the **GY-521 MPU-6050** dead-level onto `HeadIMUMount`'s `15.0–15.5 mm` slotted M3 standoffs (`2× M3×6`), tap its 4 pins (`VCC, GND, SDA, SCL`) in parallel onto the same 4-wire head I2C harness (`0x68`), and seat `HeadIMUMount` cleanly on top of the two rear `NativeNeckCarrier` posts `(-18, ±26)`.
2. Lower `ParametricHeadRear` **flush** onto `NativeNeckCarrier`'s 4 posts (zero exposed stilts!) and bolt with `4× M2.5×10` screws.
3. Plug the CSI ribbon and 4-wire I2C harness cleanly inside the head, slide `ParametricHeadFront` onto `ParametricHeadRear`'s interlocking lip, and fasten the **2 hidden underside `M2.5×6` countersunk screws**.

---

## 4. Electronic Assembly, Wiring & Pinouts

![Electrical & Signal Architecture](images/wiring-architecture.svg)

### Critical Electrical Safety Rules
- **Single external `12 V` brick only:** Keep mains AC completely outside the robot (`Mean Well GST60A12-P1J`).
- **Verify buck outputs before connecting loads:** Measure Buck 1 (`5.00 V ± 0.15 V`) and Buck 2 (`6.00 V ± 0.15 V`) with a multimeter before plugging in Pi 4 or the servo bus.
- **Never bridge `5.0 V` and `6.0 V` outputs:** Buck 1 and Buck 2 share **GND only** — isolating them prevents servo acceleration spikes from browning out the Raspberry Pi 4.
- **Never power servos from Pi USB:** All `7×` SCS0009 draw `6.0 V` exclusively from Buck 2 through the Waveshare Adapter (A) screw terminal & 8-Port Hub.
- **3.3 V safe I2C eyes:** Power both HT16K33 I2C eye modules from Pi 4 **`3.3 V` (Pin 1)** — zero level shifter required, 100% safe for Pi 4 GPIO, and soft kid-friendly brightness behind the `0.8 mm` diffusers.

### A. Raspberry Pi 4 Port & GPIO Map
| Pi 4 Port / Pin | Connected To | Notes |
|---|---|---|
| **USB-C (Power)** | **Buck 1 (`RPishop TIB055`, `5.0 V / 5 A`)** | Short USB-C power pigtail (dedicated isolated logic rail) |
| **USB-A #1** | **Waveshare Bus Servo Adapter (A)** (`USB-C`) | Unified 1 Mbps TTL bus for all `7×` FEETECH SCS0009 (IDs `1–7`) |
| **USB-A #2** | **Seeed ReSpeaker Lite** (`USB-C`) | Flexible USB cable through `FixedTurnHub` `±60°` S-loop (audio + 5 V power) |
| **USB-A #3 & #4** | **Free Spares** | Available for future expansion / debug |
| **CSI Port** | **Pi Camera rev 1.3** (`30 cm` 15-pin FFC) | Routed cleanly through `NativeNeckCarrier` `Ø22 mm` bore |
| **GPIO Pin 1 / 3 / 5 / 6** | **2× 1.2" 32×32 Blue HT16K33 Eyes + GY-521 IMU** | `3.3 V` (Pin 1), `SDA1` (Pin 3), `SCL1` (Pin 5), `GND` (Pin 6) — Eyes `0x70`/`0x71`, IMU `0x68` |
| **GPIO Pin 4 / 8 / 9** | **Official Pi 4 Case Fan** | `5 V` (Pin 4), `GPIO14` (Pin 8), `GND` (Pin 9) — enable in `raspi-config` |

### B. Moving Head I2C Eye Wiring (4 Thin Wires Total!)
| Wire | Pi 4 Header Pin | Left HT16K33 Eye (`0x70`) | Right HT16K33 Eye (`0x71`, bridge `A0`) |
|---|---|---|---|
| **3.3 V Power** | Pin 1 (`3V3`) | `+` / `VCC` | `+` / `VCC` |
| **Ground** | Pin 6 (`GND`) | `-` / `GND` | `-` / `GND` |
| **I2C Data** | Pin 3 (`GPIO2 / SDA1`) | `D` / `SDA` | `D` / `SDA` |
| **I2C Clock** | Pin 5 (`GPIO3 / SCL1`) | `C` / `SCL` | `C` / `SCL` |

---

## 5. 7-Stage Progressive Bench Testing Protocol

Complete every stage **before closing the outer shells**:

1. **Cold Continuity & Dual-Buck Trim (Pi 4 & Servos Unplugged):** Confirm zero shorts across `12 V`, `5 V`, `6 V`, and `GND`. Power `Mean Well GST60A12-P1J` (`12 V`) and verify **Buck 1 = `5.00 V ± 0.15 V`** and **Buck 2 = `6.00 V ± 0.15 V`**. Verify the **latching E-stop** drops Buck 2 cleanly to `0 V` while Buck 1 stays steady at `5.0 V`.
2. **Pi 4, Fan & Camera:** Connect Buck 1 to Pi 4. Enable **I2C** and **GPIO14 Fan** in `raspi-config`. Verify `Pi Camera rev 1.3` (`rpicam-still -o test.jpg`).
3. **Direct Pi 4 I2C Blue Eyes Test:** Run `i2cdetect -y 1` and confirm **`0x68`** (GY-521 IMU), **`0x70`** (left eye), and **`0x71`** (right eye) all appear immediately. Test expressions using `firmware/eyes/ht16k33.py` + `eye_patterns.py` (`idle`, `happy`, `curious`, `sleepy`, auto-blink).
4. **Audio Loopback (ReSpeaker Lite + Visaton FRS 5 X):** Check `arecord -l` / `aplay -l`, play a test tone (`speaker-test -t sine -f 440 -c 1`), and record a 5 s clip (`arecord -d 5 test.wav`).
5. **Head Servo Bus (`Waveshare Adapter A` + `8-Port Hub` + `6× SCS0009`):** Verify IDs `1–6` respond at `1 Mbps`, zero all 6 horns before fitting rods, then sweep gentle poses while monitoring Buck 2 `6.0 V` rail.
6. **Yaw Servo & Drag Check (`SCS0009` ID `7`):** Center ID `7` before bolting the trimmed POM horn to `FixedTurnHub`. Verify smooth `±60°` sweeps at `60°/s, 90°/s²` and verify bearing + cable drag stays low with zero cable pinch.
7. **20-Minute Integrated Thermal & Safety Soak:** Run camera, ReSpeaker audio, I2C blue eyes, and combined 6-DOF + yaw motion simultaneously; verify Pi 4 CPU temp, both buck converter temps, servo temps, hardware E-stop cut, and safe Pi shutdown.
