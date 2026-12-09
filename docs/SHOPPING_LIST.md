# Open Reachy — Verified Shopping List (CZ / EU / AliExpress), Port Trace & Exact Rod Specs

> **Architecture (Cleaned & Port-Verified):**
> - **1× single `12 V / 5 A` (`60 W`) external wall brick** → **2 internal DC-DC buck converters** (`5.0 V / 3.2 A` Pi 4 logic + `6.0 V / 5.5 A` servo rail behind E-stop & fuse) — **one cable on the desk**, zero Pi 4 brownouts, and **+25% more torque** from running FEETECH SCS0009 at their rated `6.0 V`.
> - **1× 8-Port `5264-3P` Passive Serial Bus Servo Hub** — solves the port shortage (`7×` SCS0009 single-cable servos vs. `2` sockets on Waveshare Bus Servo Adapter A), with zero extension cables needed.
> - **2× `1.2"` (`32 × 32 mm`) Blue 8×8 LED Matrix w/ HT16K33 I2C Backpack (`40.8 × 32.0 mm`)** — symmetric big `Ø48 mm` eyes connecting directly to Pi 4 `I2C1` (`3.3 V, GND, SDA, SCL` — 4 thin wires up the neck). **Eliminates 4 parts:** Raspberry Pi Pico 2, bare `SN74AHCT125N` DIP chip, and both `32×32 mm` MAX7219 boards.

---

## 1. Exact Stewart Link Rod & Ball-Joint Measurements (Measured from Pinned CAD)

| Parameter | Exact CAD Value | Notes for Purchasing / Adjusting |
|---|---:|---|
| **Quantity** | **6 rods** (12 ball ends) | Identical across all 6 Stewart legs |
| **Center-to-center length (CRITICAL!)** | **`85.00 mm`** | Measured from lower ball center to upper ball center (`-42.50` to `+42.50 mm`) |
| **Overall tip-to-tip length** | `97.00 mm` | `85.0 mm` center-to-center + `2 × 6.0 mm` eyelet radius |
| **Rod shaft outer diameter** | `4.6 – 5.0 mm` | Bare shaft span between eyelets: `73.0 mm` (M3 stainless turnbuckle / tie rod) |
| **Ball-end eyelet outer diameter** | `≤ 12.0 mm` OD × `5.0 mm` thick | Keeps full articulation clearance around `NativeNeckCarrier` |
| **Spherical ball diameter** | **`Ø8.00 mm`** | Standard M3 RC rod-end ball |
| **Ball through-hole bore** | **`Ø3.00 mm` (M3)** | Matches `6× M3 × 18 mm` retaining screws + captive M3 hex nuts in `NativeNeckCarrier` |
| **Ball axial width (standoff)** | **`8.25 mm`** (`3.25 mm` outboard + `5.00 mm` inboard seat) | **Pro tip:** Commercial M3 RC ball ends are usually `6.0–6.5 mm` wide — add one **`2.0 mm` M3 washer/spacer** between the ball and `NativeNeckCarrier`'s flat so the eyelet clears at extreme tilts! |

---

## 2. Verified Sample Component Links (CZ / EU / AliExpress)

| Qty | Component | Exact Variant / Spec Needed | Verified Sample Link (EU / CZ / AliExpress) | Fit Status in CAD |
|---:|---|---|---|---|
| 1 | **Raspberry Pi 4 Model B** | Any RAM variant (2–8 GB) | *Already owned* | **Exact** (`58×49 mm` asymmetric holes) |
| 1 | **Original Pi Camera Module rev 1.3** | OV5647, 15-pin CSI (`25×24 mm`) + `30 cm` FFC ribbon | *Already owned* | **Exact** (`9.46 mm` lens offset) |
| 1 | **Mean Well GST60A12-P1J** | Certified **`12 V DC, 5 A` (60 W)** external brick (`5.5×2.1 mm` barrel) — **single wall plug** | [TME.eu (~€20.57)](https://www.tme.eu/en/details/gst60a12-p1j/desktop-power-supplies/mean-well/) | External desk PSU |
| 1 | **RPishop TIB055 (`TI TPS40057`, 5 V / 5 A Buck)** | **Buck 1 (Pi 4 Logic Rail):** fixed `5.0 V / 5 A` (`25 W`), `45×30×15 mm` *(zero trimmer drift!)* | [RPishop.cz (129 Kč / ~€5.10)](https://rpishop.cz/napajeni/2877-step-down-menic-5v-5a-tps40057.html) | **Exact** (`LowerBoardTray` cradle) |
| 1 | **Hobbywing 5A UBEC (6.0 V / 5 A cont, 15 A peak)** | **Buck 2 (Servo Rail):** jumper-set **`6.0 V`** (`50×17×10 mm`, RF-shielded, no trimmer) *(budget alt: [LaskaKit XL4015 5 A, €1.80](https://www.laskakit.cz/en/step-down-menic-s-xl4015/) trimmed to `6.00 V`)* | [AliExpress (€11.59)](https://de.aliexpress.com/item/1005010637008825.html) · [RC-Modell-Shop DE (€15.90)](https://www.rc-modell-shop.de/en/bec-receiver-power-modules/28594-dc-voltage-regulator-ubec-5a.html) | **Exact** (`ServoHubMount` lower cradle) |
| 7 | **FEETECH SCS0009 Serial Bus Servo** | **`SCS0009`** (`6 V / 2.3 kg·cm`, `23.2×12.1×25.25 mm`, `15 cm` `5264-3P` cable + POM cross horns) | [GoTronic FR (€10.90)](https://www.gotronic.fr/art-servo-intelligent-49287.htm) · [AliExpress (~€10–11)](https://www.aliexpress.com/item/1005009980824534.html) | **Exact** (`28.50 mm` M2 ear pitch on all 7) |
| 1 | **Waveshare Bus Servo Adapter (A)** | **Model (A)** (`42×33 mm`, `37×28 mm` M2.5 holes, USB-C + 2× `5264-3P` sockets) | [AliExpress (~$6.75, ships to CZ)](https://www.aliexpress.com/item/1005013108658172.html) · [TinyTronics NL (€5.75)](https://www.tinytronics.nl/nl/mechanica-en-actuatoren/motoraansturingen-en-drivers/servo-motoraansturingen/waveshare-seri%C3%ABle-bus-servo-adapter-%28a%29) · [Waveshare Official](https://www.waveshare.com/bus-servo-adapter-a.htm) | **Exact** (`37×28 mm` standoffs) |
| 1 | **8-Port `5264-3P` Serial Bus Servo Hub** | Passive 8-way `5264-3P` (`2.54 mm` pitch) splitter (`~44×21×14 mm`) + 1× `15–20 cm` `5264-3P` jumper cable *(or solder 8× 3-pin `2.54 mm` headers onto a `44×21 mm` stripboard for ~€1!)* | [AliExpress 8-Port 5264 Hub (~€14)](https://www.aliexpress.com/item/1005013541593269.html) · [AliExpress Search: 5264 Bus Splitter](https://www.aliexpress.com/w/wholesale-5264-Terminal-Splitter-Board-for-Bus-Servo.html) | **Provisional** (`ServoHubMount` cradle; measure PCB before printing) |
| 2 | **`1.2"` `32×32 mm` Blue 8×8 LED Matrix w/ HT16K33 I2C Driver** | **`40.8 × 32.0 mm` PCB**, select **Blue** (`HT16K33 I2C`, set `0x70` left / `0x71` right via `A0` pad) — fits our symmetric big **`Ø48 mm`** eyes! | [AliExpress (~$2.58 ea, select Blue)](https://www.aliexpress.com/item/1005007345910560.html) · [Alt AliExpress](https://www.aliexpress.com/item/1005013126628629.html) | **Exact** (symmetric `Ø48 mm` eyes at full scale) |
| 1 | **GY-521 MPU-6050 6-Axis Head IMU** | **I2C `0x68`** (`21.2×16.4×3.3 mm`, `2× M3` at `15.1–15.5 mm`, shares the exact same 4 head I2C wires — enables head-pat detection, tip-over safety & gravity-leveling!) | [AliExpress (~€1.50)](https://www.aliexpress.com/item/1005006327489393.html) · [LaskaKit.cz (€4.02)](https://www.laskakit.cz/en/arduino-gyroskop-a-akcelerometr-gy-521--mpu6050/) | **Slotted fit** (`15.0–15.5 mm` M3 slots on `HeadIMUMount`) |
| 1 | **Seeed Studio ReSpeaker Lite** | **SKU `107990273`** (XMOS XU316, **without XIAO**, USB-C UAC2, `35×86 mm`, 5 W speaker amp) | [Reichelt EU (€24.76)](https://www.reichelt.com/ie/en/shop/product/respeaker_lite_2-mic_integrated_ai_algorithms-387219) | **Exact** (`35×86 mm` edge-clamped in foot) |
| 1 | **Visaton FRS 5 X, 8 Ω** | **Article `2235`** (`Ø52.5 mm`, `60 mm` M4 lug pitch, `8 Ω`) + **1× `JST-PH 2.0` 2-pin speaker pigtail** | [Reichelt EU (€11.60)](https://www.reichelt.com/de/en/shop/product/visaton_full-range_speaker_5_cm_8_ohm-100238) | **Exact** (`60 mm` M4 lugs in `NativeSpeakerCradle`) |
| 1 | **Official Raspberry Pi 4 Case Fan** | Official kit (`25×25` fan + `18×18×10` heatsink, code `OFI079`) | [RPishop.cz](https://rpishop.cz/aktivni/3244-raspberry-pi-4-case-fan.html) | `25×25` exact; verify bare fan depth (`10 mm` pocket) |
| 1 | **6817-2RS Thin-Section Bearing** | **`85 × 110 × 13 mm`** (`6817` / `61817`, generic — do **not** buy €200 SKF!) | [Kugellager-Express DE (€24.22)](https://www.kugellager-express.de/deep-groove-ball-bearing-6817-61817-2rs-85x110x13-mm) | **Exact** (`84.9 / 110.3 mm` seats) |
| 6 | **85 mm Adjustable M3 Ball-End Link Rods** | **M3** metal turnbuckle / tie rod, choose **`85 mm`** (hole-to-hole) or adjustable **`80–90 mm`** | [AliExpress M3 Adjustable Tie Rod](https://www.aliexpress.com/item/1005006494242707.html) · [AliExpress M3 85 mm Linkage](https://www.aliexpress.com/item/1005007319945880.html) | **Exact `85.0 mm` C-to-C** (+ `2 mm` M3 spacer if ball width < `8.25 mm`) |
| 1 set | **Rear Panel Connectors, E-Stop & Wiring** | Panel `5.5×2.1 mm` DC socket (`≥6 A`), main rocker switch, latching motor E-stop + `5 A` inline blade fuse, `5 mm` status LED + `330 Ω` resistor, `28 AWG` silicone wire (4-wire I2C neck run), `18 AWG` power wire, short USB-A→USB-C cables (2×), USB-C power pigtail | [TME.eu DC 5.5/2.1 Socket](https://www.tme.eu/ie/en/details/pc-010c/dc-power-connectors/ninigi/) · [TME.eu 20 A Rocker Switch](https://www.tme.eu/en/details/r13112lp02br0l3/rocker-switches/sci/r13-112lp-02-bbrr-0d-l-1/) | **Provisional** — measure delivered panel cutouts before printing `ParametricFoot` |

> **Total cost for BOTH internal bucks: ~€16.70** (`€5.10` RPishop TIB055 + `€11.59` Hobbywing 5 A UBEC — or **~€7 total** if you substitute a `€1.80` LaskaKit XL4015 trimmed to `6.00 V` on a multimeter and dab the pot with nail polish). **Entire robot BOM (Pi 4 & Camera owned): ~€245.**

---

## 3. Complete Port-by-Port Trace (Zero Missing Ports)

| Board | Ports Available | Used Connections | Spare Ports |
|---|---|---|---|
| **Raspberry Pi 4 Model B** | `4× USB-A`, `1× USB-C (pwr)`, `1× CSI`, `40-pin GPIO` | • `USB-A #1` → Waveshare Bus Servo Adapter (A) (`USB-C`)<br>• `USB-A #2` → Seeed ReSpeaker Lite (`USB-C`)<br>• `USB-C (pwr)` ← Buck 1 (`RPishop TIB055`, `5.0 V / 5 A`)<br>• `CSI` → Pi Camera rev 1.3 (`30 cm` FFC ribbon)<br>• `GPIO 1, 3, 5, 6` (`3.3V, SDA, SCL, GND`) → 2× 1.2" 32×32 Blue HT16K33 I2C Eyes (`0x70`, `0x71`) + **GY-521 Head IMU (`0x68`)**<br>• `GPIO 4, 8, 9` (`5V, GPIO14, GND`) → Official Pi 4 Case Fan | **2× USB-A**, 33 GPIO |
| **Waveshare Bus Servo Adapter (A)** | `1× USB-C`, `1× Screw Term`, `2× 5264-3P` | • `USB-C` ← Pi 4 `USB-A #1`<br>• `Screw Term` ← Buck 2 (`Hobbywing 5A UBEC`, `6.0 V / 5 A`, via E-stop + 5 A fuse)<br>• `5264-3P #1` → Body Yaw SCS0009 (ID `7`)<br>• `5264-3P #2` → 8-Port `5264-3P` Servo Hub *(passive 8-way splitter; Adapter controls all 7 servos digitally by ID!)* | 0 |
| **8-Port `5264-3P` Servo Hub** | `8× 5264-3P` parallel | • `Port 1` ← Waveshare Adapter `5264-3P #2`<br>• `Ports 2–7` → 6× Head SCS0009 (IDs `1–6`, stock `15 cm` leads reach directly!) | **1 port** |
| **Seeed ReSpeaker Lite** | `1× USB-C`, `1× JST-PH 2.0`, `1× 3.5 mm` | • `USB-C` ← Pi 4 `USB-A #2` (audio + 5 V power)<br>• `JST-PH 2.0 (2-pin)` → Visaton FRS 5 X (`8 Ω` speaker) | `3.5 mm` jack |
| **2× 1.2" 32×32 Blue HT16K33 I2C Eyes** | `4-pin I2C` each (`VCC, GND, SDA, SCL`) | Daisy-chained to Pi 4 `I2C1` (`3.3 V` safe logic, `0x70` left, `0x71` right with `A0` soldered) | — |
| **GY-521 MPU-6050 Head IMU** | `4-pin I2C` (`VCC, GND, SDA, SCL`) | Shares the exact same Pi 4 `I2C1` 4-wire head harness at **`0x68`** (zero extra neck wires!) | — |
