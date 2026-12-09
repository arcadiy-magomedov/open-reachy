# Open Reachy — 100% Czechia / EU Shopping List (Live Recalculated BOM, Zero Customs)

> **100% Czechia & EU Stores — Zero AliExpress / Zero Non-EU Import Tax!**
> Live prices fetched directly from **`Botland.cz`**, **`LaskaKit.cz`**, **`RPishop.cz`**, **`RCprofi.cz`**, **`Reichelt EU`**, **`TME.eu`**, **`Mouser EU`**, and **`Kugellager-Express.de`** (`25.0 CZK ≈ €1.00`, incl. VAT, excl. shipping).
>
> **Extendable 2-Stage Build:**
> - **Stage 1 (~`1 418 Kč` / `~€57`):** Start speech, `huggingface/speech-to-speech`, Socratic tutor, animated blue eyes & IMU immediately on your desk using a normal Pi 4 USB-C charger.
> - **Stage 2 (~`4 688 Kč` / `~€188`):** Plug in the single `12 V` brick, dual internal bucks, 7× SC09 servos, bearing & 85 mm rods — zero rewiring!

---

## Stage 1 — Talking Desk Companion (Audio + Big Blue Eyes + IMU)

| Qty | Component | Store (CZ / EU) | Unit Price | Subtotal (CZK / EUR) |
|---:|---|---|---:|---:|
| 1 | **Raspberry Pi 4 Model B** + **Pi Camera rev 1.3** *(upper chest mount, stock `15 cm` CSI ribbon — zero neck ribbon wear!)* | *Already owned* | `0 Kč` | `0 Kč` (`€0`) |
| 1 | **[Seeed ReSpeaker Lite (SKU `107990273`, XMOS XU316)](https://www.reichelt.com/ie/en/shop/product/respeaker_lite_2-mic_integrated_ai_algorithms-387219)** | Reichelt EU | `€24.76` | `619 Kč` (`€24.76`) |
| 1 | **[Visaton FRS 5 X, 8 Ω (art. `2235`)](https://www.reichelt.com/de/en/shop/product/visaton_full-range_speaker_5_cm_8_ohm-100238)** | Reichelt EU | `€11.60` | `290 Kč` (`€11.60`) |
| 2 | **[Blue `32×32×13 mm` 8×8 MAX7219 Matrix (`variantId=6290`)](https://www.laskakit.cz/en/8x8-led-matice-s-max7219-3mm-cervena/?variantId=6290)** *(SPI daisy-chain)*<br>*Alt I2C (4-wire shared w/ IMU): [2× Adafruit `#1052` `1.2"` Blue HT16K33 (Mouser EU, €10.28 ea)](https://eu.mouser.com/ProductDetail/Adafruit/1052?qs=GURawfaeGuCKHjOtAIrz9g%3D%3D)* | LaskaKit.cz *(CZ)* | `58 Kč` | **`116 Kč` (`€4.64`)**<br>*(I2C alt: `514 Kč` / `€20.56`)* |
| 1 | **[GY-521 MPU-6050 6-Axis Head IMU (`I2C 0x68`)](https://www.laskakit.cz/en/arduino-gyroskop-a-akcelerometr-gy-521--mpu6050/)** | LaskaKit.cz *(CZ)* | `98 Kč` | `98 Kč` (`€3.92`) |
| 1 | **[Official Pi 4 Case Fan + Heatsink (`OFI079`)](https://rpishop.cz/aktivni/3244-raspberry-pi-4-case-fan.html)** | RPishop.cz *(CZ)* | `135 Kč` | `135 Kč` (`€5.40`) |
| 1 set | `JST-PH 2.0` speaker pigtail, `28 AWG` flexible silicone neck wire + optional €1 `3.3V↔5V` shifter *(no `30 cm` CSI needed!)* | RPishop / LaskaKit *(CZ)* | `~100 Kč` | `100 Kč` (`€4.00`) |
| | **Stage 1 Subtotal (Start Software & Voice Today!)** | | | **`1 358 Kč` (`~€54`)** *(I2C alt: `1 756 Kč` / `~€70`)* |

---

## Stage 2 — Full 6-DOF Motion, Single 12 V Power & Chassis

| Qty | Component | Store (CZ / EU) | Unit Price | Subtotal (CZK / EUR) |
|---:|---|---|---:|---:|
| 7 | **[Waveshare SC09 (`FEETECH SCS0009` OEM, `6 V / 2.3 kg·cm`)](https://botland.cz/serva-360-nepretrzity-provoz/23561-sc09-23-kg-servo-bus-servo-uart-servo-waveshare-24440.html)**<br>*Alt: [LaskaKit.cz (278 Kč)](https://www.laskakit.cz/waveshare-sc09-serial-bus-servo-2-3kg/) · [GoTronic FR (€10.90)](https://www.gotronic.fr/art-servo-intelligent-49287.htm)* | Botland.cz *(CZ)* | `249 Kč` | `1 743 Kč` (`€69.72`) |
| 1 | **[Waveshare Bus Servo Adapter (A) (`25514`)](https://botland.cz/servo-ovladace/24907-bus-servo-adapter-a-radic-pro-serva-seriove-sbernice-rady-st-sc-uart-waveshare-25514-5904422385736.html)**<br>*Alt: [LaskaKit.cz (148 Kč)](https://www.laskakit.cz/en/waveshare-serial-bus-servo-driver-board-radic-pro-seriove-serva-rady-st-sc/)* | Botland.cz *(CZ)* | `107 Kč` | `107 Kč` (`€4.28`) |
| 1 | **[Mean Well `GST60A12-P1J` (`12 V / 5 A`, `60 W`)](https://www.tme.eu/cz/details/gst60a12-p1j/stolni-napajeci-zdroje/mean-well/)** — **single wall plug** | TME.eu *(EU)* | `€20.57` | `514 Kč` (`€20.57`) |
| 1 | **[RPishop `TIB055` (`TI TPS40057`, Fixed `5.0 V / 5 A` Buck 1)](https://rpishop.cz/napajeni/2877-step-down-menic-5v-5a-tps40057.html)** | RPishop.cz *(CZ)* | `129 Kč` | `129 Kč` (`€5.16`) |
| 1 | **[Hobbywing `UBEC-5A V2 Air` (Jumper `6.0 V / 5 A`, `15 A` peak — Buck 2)](https://www.rcprofi.cz/ubec-5a-v2-air)**<br>*Ultra-budget CZ alt: [LaskaKit XL4015 5 A (44 Kč)](https://www.laskakit.cz/step-down-menic-s-xl4015/) trimmed to `6.00 V`* | RCprofi.cz *(CZ)* | `399 Kč` | **`399 Kč` (`€15.96`)**<br>*(XL4015 alt: `44 Kč` / `€1.76`)* |
| 6 sets | **[6× pairs (`12 pcs`) `MAXI kloubek M3` (`Ø3.0 mm` bore)](https://www.rcprofi.cz/maxi-kloubek-m3-s-kulickou-6-0mm-a-vrtanim-3-0mm-2-ks)** + 1 m M3 rod (Hornbach/Obi) → exact **`85.00 mm` C-to-C** | RCprofi.cz *(CZ)* | `59 Kč` / pair (+`36 Kč` rod) | `390 Kč` (`€15.60`) |
| 1 | **[`6817-2RS` Thin-Section Bearing (`85 × 110 × 13 mm`)](https://www.kugellager-express.de/deep-groove-ball-bearing-6817-61817-2rs-85x110x13-mm)** | Kugellager-Express *(DE)* | `€24.22` | `606 Kč` (`€24.22`) |
| 1 set | DIY 8-port `2.54 mm` servo header stripboard + **[TME DC `5.5/2.1` Socket](https://www.tme.eu/cz/details/pc-010c/konektory-dc/ninigi/)** + **[TME `20 A` Rocker Switch](https://www.tme.eu/cz/details/r13112lp02br0l3/kolebkove-prepinace/sci/r13-112lp-02-bbrr-0d-l-1/)** + E-stop + `5 A` fuse + LED | TME.eu / LaskaKit | `~250 Kč` | `250 Kč` (`€10.00`) |
| 1 set | `~450 g` PETG/PLA filament + M2/M2.5/M3/M4 screws & hex nuts | Local CZ | `~550 Kč` | `550 Kč` (`€22.00`) |
| | **Stage 2 Subtotal** | | | **`4 688 Kč` (`~€188`)** *(XL4015 alt: `4 333 Kč` / `~€173`)* |

---

## Grand Total Summary (100% CZ / EU — Zero Import Tax, Excl. Shipping)

| Build Variant | Total (CZK) | Total (EUR) |
|---|---:|---:|
| **Recommended CZ/EU (LaskaKit Blue `MAX7219` + Hobbywing `UBEC-5A`)** | **`6 046 Kč`** | **`~€242`** |
| **Ultra-Budget CZ/EU (LaskaKit Blue `MAX7219` + LaskaKit `44 Kč` `XL4015`)** | **`5 691 Kč`** | **`~€228`** |
| **Cleanest 4-Wire I2C Eyes (Mouser Adafruit `#1052` + Hobbywing `UBEC-5A`)** | **`6 444 Kč`** | **`~€258`** |

*(Still under half the ~€550 EU price of Reachy Mini Wireless — with zero non-EU customs surprises!)*

---

## Exact Stewart Link Rod Measurements (Measured from Pinned CAD)
- **Quantity:** `6` identical rods (`12` M3 ball ends).
- **Center-to-center length (CRITICAL):** **`85.00 mm`** (cut `~55 mm` M3 threaded rod segments between two `MAXI kloubek M3` ends and tune to exact `85.00 mm` hole-to-hole).
- **Ball bore:** **`Ø3.00 mm` (M3)**; add one **`2.0 mm` M3 spacer washer** inboard if ball axial width `< 8.25 mm`.

---

## Complete Port-by-Port Trace (Zero Missing Ports)

| Board | Used Connections | Spare |
|---|---|---|
| **Raspberry Pi 4** | • `USB-C` ← Buck 1 (`RPishop TIB055`, `5.0 V 5 A`)<br>• `USB-A #1` → Waveshare Bus Servo Adapter (A)<br>• `USB-A #2` → Seeed ReSpeaker Lite (`USB-C`)<br>• `CSI` → Pi Camera rev 1.3 (**upper chest mount**, stock `15 cm` ribbon — zero neck ribbon wear!)<br>• `SPI0` (`5V, GND, MOSI, SCLK, CE0`) → 2× Blue `32×32` MAX7219 Eyes (daisy-chained) *(or shared `I2C1` if using Adafruit `#1052`)*<br>• `I2C1` (`3.3V, GND, SDA, SCL`) → GY-521 MPU-6050 Head IMU (`0x68`)<br>• `GPIO 4/8/9` → Official Pi 4 Case Fan | **2× USB-A**, 28+ GPIO |
| **Waveshare Adapter (A)** | • `USB-C` ← Pi 4 `USB-A #1`<br>• `5264-3P #1` → Body Yaw SC09 (ID `7`)<br>• `5264-3P #2` → DIY 8-Port `5264-3P` Splitter (powered by `6.0 V` Buck 2 via E-stop + `5 A` fuse) → 6× Head SC09 (IDs `1–6`) | 1 splitter port |
| **Seeed ReSpeaker Lite** | • `USB-C` ← Pi 4 `USB-A #2` · `JST-PH 2.0` → Visaton FRS 5 X (`8 Ω`) | `3.5 mm` jack |
