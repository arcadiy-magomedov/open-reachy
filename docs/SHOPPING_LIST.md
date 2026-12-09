# Open Reachy — 100% Czechia / EU Shopping List (Zero Customs / Zero Import Tax), Port Trace & Exact Rod Specs

> **100% EU-Sourced (No AliExpress / No Non-EU Customs Fees!):**
> Every component below ships from **Czechia (`LaskaKit.cz`, `RPishop.cz`, `Botland.cz`, `RCprofi.cz`) or inside the EU (`TME.eu`, `Reichelt`, `Mouser EU`, `GoTronic.fr`, `Kugellager-Express.de`)** — zero import tax, 2–4 day delivery.
>
> **Architecture (Port-Verified & Hardware-First):**
> - **1× single `12 V / 5 A` (`60 W`) external wall brick** → **2 budget internal DC-DC bucks** (`5.0 V / 5 A` Pi 4 logic + `6.0 V / 5 A` servo rail behind E-stop & `5 A` fuse) — **one cable on the desk**, zero Pi 4 brownouts, `+25%` servo torque at `6.0 V`.
> - **1× passive 8-port `5264-3P` splitter** (DIY €1 `2.54 mm` 8×3 pin-header stripboard) — fans out Waveshare Adapter Socket 2 to all 6 head servos.
> - **2× `1.2"` (`32 × 32 mm`) Blue 8×8 LED Matrix w/ HT16K33 I2C Backpack (`#1052`)** — symmetric big `Ø48 mm` eyes + **GY-521 Head IMU (`0x68`)** sharing just **4 thin I2C wires** straight to Pi 4 `I2C1` (zero Pico 2, zero DIP chip, zero MAX7219!).

---

## 1. Exact Stewart Link Rod & Ball-Joint Measurements (Measured from Pinned CAD)

| Parameter | Exact CAD Value | How to Build Locally in CZ (~€10 Total) |
|---|---:|---|
| **Quantity** | **6 rods** (12 M3 ball ends) | Identical across all 6 Stewart legs |
| **Center-to-center length (CRITICAL!)** | **`85.00 mm`** | Thread `2×` `RCprofi.cz` M3 ball ends onto a `~55 mm` piece of **M3 threaded rod** (Hornbach/Obi) and adjust to exact **`85.00 mm`** hole-to-hole! |
| **Overall tip-to-tip length** | `97.00 mm` | `85.0 mm` C-to-C + `2 × 6.0 mm` eyelet radius |
| **Ball through-hole bore** | **`Ø3.00 mm` (M3)** | Matches `6× M3 × 18 mm` retaining screws |
| **Ball axial standoff width** | **`8.25 mm`** (`3.25 mm` outboard + `5.00 mm` inboard) | Commercial M3 RC ball ends are `~6.0 mm` wide — add one **`2.0 mm` M3 washer/spacer** on the inboard side so the eyelet clears at extreme tilts! |

---

## 2. Verified 100% Czechia / EU Component Links (Zero Import Tax)

| Qty | Component | Exact Variant / Spec Needed | Czechia / EU Store Links (Zero Customs!) | Fit Status in CAD |
|---:|---|---|---|---|
| 1 | **Raspberry Pi 4 Model B** | Any RAM variant (2–8 GB) | *Already owned* | **Exact** (`58×49 mm` asymmetric holes) |
| 1 | **Original Pi Camera Module rev 1.3** | OV5647, 15-pin CSI (`25×24 mm`) + `30 cm` FFC ribbon | *Already owned* (`30 cm` FFC from `RPishop.cz`) | **Exact** (`9.46 mm` lens offset) |
| 1 | **Mean Well GST60A12-P1J** | Certified **`12 V DC, 5 A` (60 W)** external brick (`5.5×2.1 mm` barrel) — **single wall plug** | [TME.eu (~€20.57)](https://www.tme.eu/en/details/gst60a12-p1j/desktop-power-supplies/mean-well/) | External desk PSU |
| 1 | **RPishop TIB055 (`TI TPS40057`, 5 V / 5 A Buck)** | **Buck 1 (Pi 4 Logic Rail):** fixed `5.0 V / 5 A` (`25 W`), `45×30×15 mm` *(zero trimmer drift!)* | [RPishop.cz (129 Kč / ~€5.10)](https://rpishop.cz/napajeni/2877-step-down-menic-5v-5a-tps40057.html) | **Exact** (`LowerBoardTray` cradle) |
| 1 | **Hobbywing `UBEC-5A V2 Air` (`6.0 V / 5 A`, `15 A` peak)** | **Buck 2 (Servo Rail):** jumper-set **`6.0 V`** (`50×17×10 mm`, RF-shielded) *(ultra-budget CZ alt: [LaskaKit XL4015 5 A, €1.80](https://www.laskakit.cz/en/step-down-menic-s-xl4015/) trimmed to `6.00 V`)* | [RCprofi.cz (CZ)](https://www.rcprofi.cz/ubec-5a-v2-air) · [RC-Modell-Shop DE (€15.90)](https://www.rc-modell-shop.de/en/bec-receiver-power-modules/28594-dc-voltage-regulator-ubec-5a.html) | **Exact** (`ServoHubMount` lower cradle) |
| 7 | **FEETECH SCS0009 / Waveshare SC09 Serial Bus Servo** | **`SCS0009` / `SC09`** (`6 V / 2.3 kg·cm`, `23.2×12.1×25.25 mm`, `15 cm` `5264-3P` cable + POM cross horns) | [LaskaKit.cz (CZ)](https://www.laskakit.cz/waveshare-sc09-serial-bus-servo-2-3kg/) · [Botland.cz (CZ)](https://botland.cz/serva-360-nepretrzity-provoz/23561-sc09-23-kg-servo-bus-servo-uart-servo-waveshare-24440.html) · [GoTronic FR (€10.90)](https://www.gotronic.fr/art-servo-intelligent-49287.htm) | **Exact** (`28.50 mm` M2 ear pitch on all 7) |
| 1 | **Waveshare Bus Servo Adapter (A)** (`25514`) | **Model (A)** (`42×33 mm`, `37×28 mm` M2.5 holes, USB-C + 2× `5264-3P` sockets) | [LaskaKit.cz (CZ)](https://www.laskakit.cz/en/waveshare-serial-bus-servo-driver-board-radic-pro-seriove-serva-rady-st-sc/) · [Botland.cz (CZ)](https://botland.cz/servo-ovladace/24907-bus-servo-adapter-a-radic-pro-serva-seriove-sbernice-rady-st-sc-uart-waveshare-25514-5904422385736.html) · [TinyTronics NL (€5.75)](https://www.tinytronics.nl/nl/mechanica-en-actuatoren/motoraansturingen-en-drivers/servo-motoraansturingen/waveshare-seri%C3%ABle-bus-servo-adapter-%28a%29) | **Exact** (`37×28 mm` standoffs) |
| 1 | **Passive 8-Port `5264-3P` Servo Bus Splitter** | Solder `8×` 3-pin `2.54 mm` male headers in parallel onto a `44×21 mm` stripboard (`~€1`, zero chips!) + 1× `15 cm` 3-pin jumper to Waveshare Socket 2 | Any `2.54 mm` pin header + stripboard from `LaskaKit.cz` / `RPishop.cz` / `TME.eu` (~€1) | **Fits** `ServoHubMount` upper cradle (`44×21 mm`) |
| 2 | **`1.2"` (`32×32 mm`) Blue 8×8 LED Matrix w/ HT16K33 I2C Backpack** | **Adafruit `#1052`** (`1.2"` `32×32 mm` Blue LED + HT16K33 I2C backpack, set `0x70` left / `0x71` right via `A0` pad) — fits our symmetric big **`Ø48 mm`** eyes! | [Mouser EU (€10.28 ea)](https://eu.mouser.com/ProductDetail/Adafruit/1052?qs=GURawfaeGuCKHjOtAIrz9g%3D%3D) | **Exact** (symmetric `Ø48 mm` eyes at full scale) |
| 1 | **GY-521 MPU-6050 6-Axis Head IMU** | **I2C `0x68`** (`21.2×16.4×3.3 mm`, `2× M3` at `15.1–15.5 mm`, shares the exact same 4 head I2C wires — head-pat, tip-over & leveling!) | [LaskaKit.cz (€4.02, CZ)](https://www.laskakit.cz/en/arduino-gyroskop-a-akcelerometr-gy-521--mpu6050/) | **Slotted fit** (`15.0–15.5 mm` M3) |
| 1 | **Seeed Studio ReSpeaker Lite** | **SKU `107990273`** (XMOS XU316, **without XIAO**, USB-C UAC2, `35×86 mm`, 5 W speaker amp) | [Reichelt EU (€24.76)](https://www.reichelt.com/ie/en/shop/product/respeaker_lite_2-mic_integrated_ai_algorithms-387219) | **Exact** (`35×86 mm` edge-clamped in foot) |
| 1 | **Visaton FRS 5 X, 8 Ω** | **Article `2235`** (`Ø52.5 mm`, `60 mm` M4 lug pitch, `8 Ω`) + `JST-PH 2.0` 2-pin speaker pigtail | [Reichelt EU (€11.60)](https://www.reichelt.com/de/en/shop/product/visaton_full-range_speaker_5_cm_8_ohm-100238) | **Exact** (`60 mm` M4 lugs in `NativeSpeakerCradle`) |
| 1 | **Official Raspberry Pi 4 Case Fan** | Official kit (`25×25` fan + `18×18×10` heatsink, code `OFI079`) | [RPishop.cz (CZ)](https://rpishop.cz/aktivni/3244-raspberry-pi-4-case-fan.html) | `25×25` exact; verify bare fan depth (`10 mm` pocket) |
| 1 | **6817-2RS Thin-Section Bearing** | **`85 × 110 × 13 mm`** (`6817` / `61817`, generic — do **not** buy €200 SKF!) | [Kugellager-Express DE (€24.22, EU)](https://www.kugellager-express.de/deep-groove-ball-bearing-6817-61817-2rs-85x110x13-mm) | **Exact** (`84.9 / 110.3 mm` seats) |
| 6 sets | **M3 Ball-End Link Rods (`85.00 mm` C-to-C)** | **6× packs (12 pcs) `MAXI kloubek M3` (`Ø3.0 mm` bore)** + `1×` 1 m M3 threaded rod (cut 6× `~55 mm` lengths) | [RCprofi.cz (CZ)](https://www.rcprofi.cz/maxi-kloubek-m3-s-kulickou-6-0mm-a-vrtanim-3-0mm-2-ks) + M3 threaded rod (Hornbach / Obi) | **Exact `85.00 mm` C-to-C** (+ `2 mm` M3 spacer washer) |
| 1 set | **Rear Panel Connectors, E-Stop & Wiring** | Panel `5.5×2.1 mm` DC socket (`≥6 A`), main rocker switch, latching motor E-stop + `5 A` inline blade fuse, `5 mm` LED + `330 Ω`, `28 AWG` silicone wire (I2C), `18 AWG` power wire, 2× short USB-A→USB-C cables, USB-C power pigtail | [TME.eu DC 5.5/2.1 Socket](https://www.tme.eu/ie/en/details/pc-010c/dc-power-connectors/ninigi/) · [TME.eu 20 A Rocker Switch](https://www.tme.eu/en/details/r13112lp02br0l3/rocker-switches/sci/r13-112lp-02-bbrr-0d-l-1/) | **Provisional** — measure delivered panel cutouts before printing `ParametricFoot` |

---

## 3. Complete Port-by-Port Trace (Zero Missing Ports)

| Board | Ports Available | Used Connections | Spare Ports |
|---|---|---|---|
| **Raspberry Pi 4 Model B** | `4× USB-A`, `1× USB-C (pwr)`, `1× CSI`, `40-pin GPIO` | • `USB-A #1` → Waveshare Bus Servo Adapter (A) (`USB-C`)<br>• `USB-A #2` → Seeed ReSpeaker Lite (`USB-C`)<br>• `USB-C (pwr)` ← Buck 1 (`RPishop TIB055`, `5.0 V / 5 A`)<br>• `CSI` → Pi Camera rev 1.3 (`30 cm` FFC ribbon)<br>• `GPIO 1, 3, 5, 6` (`3.3V, SDA, SCL, GND`) → 2× 1.2" 32×32 Blue HT16K33 I2C Eyes (`0x70`, `0x71`) + **GY-521 Head IMU (`0x68`)**<br>• `GPIO 4, 8, 9` (`5V, GPIO14, GND`) → Official Pi 4 Case Fan | **2× USB-A**, 33 GPIO |
| **Waveshare Bus Servo Adapter (A)** | `1× USB-C`, `1× Screw Term`, `2× 5264-3P` | • `USB-C` ← Pi 4 `USB-A #1`<br>• `Screw Term` ← Buck 2 (`Hobbywing UBEC-5A`, `6.0 V / 5 A`, via E-stop + 5 A fuse)<br>• `5264-3P #1` → Body Yaw SCS0009/SC09 (ID `7`)<br>• `5264-3P #2` → 8-Port `5264-3P` Servo Splitter *(passive; Adapter controls all 7 servos digitally by ID!)* | 0 |
| **8-Port `5264-3P` Servo Splitter** | `8× 5264-3P` parallel | • `Port 1` ← Waveshare Adapter `5264-3P #2`<br>• `Ports 2–7` → 6× Head SCS0009/SC09 (IDs `1–6`, stock `15 cm` leads reach directly!) | **1 port** |
| **Seeed ReSpeaker Lite** | `1× USB-C`, `1× JST-PH 2.0`, `1× 3.5 mm` | • `USB-C` ← Pi 4 `USB-A #2` (audio + 5 V power)<br>• `JST-PH 2.0 (2-pin)` → Visaton FRS 5 X (`8 Ω` speaker) | `3.5 mm` jack |
| **2× 1.2" 32×32 Blue HT16K33 I2C Eyes** | `4-pin I2C` each (`VCC, GND, SDA, SCL`) | Daisy-chained to Pi 4 `I2C1` (`3.3 V` safe logic, `0x70` left, `0x71` right with `A0` soldered) | — |
| **GY-521 MPU-6050 Head IMU** | `4-pin I2C` (`VCC, GND, SDA, SCL`) | Shares the exact same Pi 4 `I2C1` 4-wire head harness at **`0x68`** (zero extra neck wires!) | — |
