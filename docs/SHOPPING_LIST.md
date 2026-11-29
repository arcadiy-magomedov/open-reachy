# Open Reachy — Verified Sample Shopping List (Czechia / EU / AliExpress) & Exact Rod Specs

> **Important:** All links below are **sample reference listings verified to match Open Reachy CAD v2** (no US-only retailers). Always double-check live stock, exact connector/variant dropdowns, and caliper dimensions on delivered provisional parts before bulk printing their retainers.

---

## 1. Exact Stewart Link Rod & Ball-Joint Measurements (Measured from Pinned CAD)

| Parameter | Exact CAD Value | Notes for Purchasing / Adjusting |
|---|---:|---|
| **Quantity** | **6 rods** (12 ball ends) | Identical across all 6 Stewart legs |
| **Center-to-center length (CRITICAL!)** | **`85.00 mm`** | Measured from lower ball center to upper ball center (`-42.50` to `+42.50 mm`) |
| **Overall tip-to-tip length** | `97.00 mm` | `85.0 mm` center-to-center + `2 × 6.0 mm` eyelet radius |
| **Rod shaft outer diameter** | `4.6 – 5.0 mm` | Bare shaft span between eyelets: `73.0 mm` (M3 stainless threaded rod + aluminum sleeve or M3 turnbuckle works great) |
| **Ball-end eyelet outer diameter** | `≤ 12.0 mm` OD × `5.0 mm` thick | Keeps full articulation clearance around `NativeNeckCarrier` |
| **Spherical ball diameter** | **`Ø8.00 mm`** | Standard M3 RC rod-end ball |
| **Ball through-hole bore** | **`Ø3.00 mm` (M3)** | Matches our `6× M3 × 18 mm` retaining screws + captive M3 hex nuts in `NativeNeckCarrier` |
| **Ball axial width (standoff)** | **`8.25 mm`** (`3.25 mm` outboard + `5.00 mm` inboard seat) | **Pro tip:** Standard commercial M3 RC ball ends are typically `6.0–6.5 mm` wide—place one **`2.0 mm` M3 spacer/washer** between the ball and `NativeNeckCarrier`'s flat so the eyelet clears the carrier at extreme tilts! |

---

## 2. Verified Sample Component Links (CZ / EU / AliExpress)

| Qty | Component | Exact Variant / Spec Needed | Verified Sample Link (EU / CZ / AliExpress) | Fit Status in CAD |
|---:|---|---|---|---|
| 1 | **Raspberry Pi 4 Model B** | Any RAM variant (2–8 GB) | *Already owned* | **Exact** (`58×49` asymmetric holes) |
| 1 | **Original Pi Camera Module rev 1.3** | OV5647, 15-pin CSI (`25×24 mm`) | *Already owned* | **Exact** (`9.46 mm` lens offset) |
| 7 | **FEETECH SCS0009 Serial Bus Servo** | **`SCS0009`** (`6 V / 2.3 kg·cm`, `23.2×12.1×25.25 mm`, **includes POM cross horns**) | [GoTronic FR (€10.90)](https://www.gotronic.fr/art-servo-intelligent-49287.htm) · [AliExpress (~€10–11)](https://www.aliexpress.com/item/1005009980824534.html) | **Exact** (28.50 mm M2 ear holes on all 7) |
| 1 | **Waveshare Bus Servo Adapter (A)** | **Model (A)** (`42×33 mm`, `37×28 mm` M2.5 holes, SC/ST UART/USB) | [TinyTronics NL (€5.75)](https://www.tinytronics.nl/nl/mechanica-en-actuatoren/motoraansturingen-en-drivers/servo-motoraansturingen/waveshare-seri%C3%ABle-bus-servo-adapter-%28a%29) · [Waveshare Official Page](https://www.waveshare.com/bus-servo-adapter-a.htm) | **Exact** (`37×28 mm` standoffs) |
| 1 | **Seeed Studio ReSpeaker Lite** | **SKU `107990273`** (XMOS XU316, **without XIAO**, USB UAC2, `35×86 mm`) | [Reichelt EU (€24.76)](https://www.reichelt.com/ie/en/shop/product/respeaker_lite_2-mic_integrated_ai_algorithms-387219) | **Exact** (`35×86 mm` edge-clamped) |
| 1 | **Visaton FRS 5 X, 8 Ω** | **Article `2235`** (`Ø52.5 mm`, `60 mm` M4 lug pitch, `8 Ω`) | [Reichelt EU (€11.60)](https://www.reichelt.com/de/en/shop/product/visaton_full-range_speaker_5_cm_8_ohm-100238) | **Exact** (`60 mm` M4 lugs) |
| 1 | **Official Raspberry Pi 4 Case Fan** | Official kit (`25×25` fan + `18×18×10` heatsink, code `OFI079`) | [RPishop.cz](https://rpishop.cz/aktivni/3244-raspberry-pi-4-case-fan.html) | `25×25` exact; verify bare fan depth (`10 mm` pocket) |
| 1 | **Mean Well GST60A05-P1J** | Certified **`5 V DC, 6 A` (30 W)** external desktop brick | [Reichelt EU (€19.26)](https://www.reichelt.at/at/de/shop/produkt/tischnetzteil_30_w_5_v_6_a-171051) | External desk PSU |
| 1 | **5 V 3 A (15 W) USB-C Pi 4 PSU** | Dedicated Pi 4 logic supply (`5 V / 3 A` USB-C, EU plug) | [RPishop.cz](https://rpishop.cz/zdroje-a-baterie/5676-usb-c-5v3a-napajeci-zdroj-eu-cerna.html) | External desk PSU |
| 1 | **6817-2RS Thin-Section Bearing** | **`85 × 110 × 13 mm`** (`6817` / `61817`, generic—do **not** buy €200 SKF!) | [Kugellager-Express DE (€24.22)](https://www.kugellager-express.de/deep-groove-ball-bearing-6817-61817-2rs-85x110x13-mm) | **Exact** (`84.9 / 110.3 mm` seats) |
| 6 | **85 mm Adjustable M3 Ball-End Link Rods** | **M3** metal turnbuckle / tie rod, choose **`85 mm`** (hole-to-hole) or adjustable **`80–90 mm`** | [AliExpress M3 Adjustable Tie Rod](https://www.aliexpress.com/item/1005006494242707.html) · [AliExpress M3 85 mm Linkage](https://www.aliexpress.com/item/1005007319945880.html) | **Exact `85.0 mm` C-to-C** (+ 2 mm M3 spacer if ball width < 8.25 mm) |
| 1 | **Raspberry Pi Pico 2** | Standard non-wireless **RP2350** (`51×21 mm`, `47×11.4` M2 holes) | [RPishop.cz](https://rpishop.cz/535824/raspberry-pi-pico-2/) | **Exact** (official STEP) |
| 2 | **Blue 8×8 Common-Cathode LED Matrix (`20×20 mm`)** | **LuckyLight `KWM-20882CBA` / Adafruit `956`** (`20×20×5.9 mm`, blue, common-cathode) | [The Pi Hut UK](https://thepihut.com/products/miniature-8x8-blue-led-matrix) | **Exact** (clears `Ø36 mm` right eye) |
| 2 | **MAX7219 Driver Module (`32×32 mm`)** | **`32×32 mm` FC-16 MAX7219** SPI module (socketed matrix—remove red LED matrix & wire 16 leads to blue `20×20`, **or** select blue variant on LaskaKit) | [RPishop.cz LED006 (69 Kč)](https://rpishop.cz/maticove-displeje/1426-maticovy-led-displej-8x8.html) · [LaskaKit.cz (blue/red/green)](https://www.laskakit.cz/en/8x8-led-matice-s-max7219-3mm-cervena/) | **Provisional** (`32×32 mm` rails match FC-16 PCB; verify height/pins) |
| 1 | **SN74AHCT125N Logic Level Shifter** | **Must be `74AHCT125`** (TTL `3.3 V → 5 V` threshold, **NOT** `74HC125`!) + small perfboard & `0.1 µF` cap | [TME.eu (SN74AHCT125N DIP-14)](https://www.tme.eu/en/details/sn74ahct125n/buffers-transceivers-drivers/texas-instruments/) | **Provisional** (`20×15×6 mm` cradle; trim perfboard to fit) |
| 1 set | **Rear Panel Connectors & E-Stop** | Panel DC `5.5×2.1 mm` jack (`≥6 A` rated), panel USB-C pigtail, mini rocker switch (`13×8.4 mm` or adjust `ParametricFoot`), `5 mm` LED, external DC latching E-stop + inline blade fuses (`5 A` head, `2 A` yaw) | [TME.eu DC 5.5/2.1 Panel Socket](https://www.tme.eu/ie/en/details/pc-010c/dc-power-connectors/ninigi/) · [TME.eu 20 A DC Rocker Switch](https://www.tme.eu/en/details/r13112lp02br0l3/rocker-switches/sci/r13-112lp-02-bbrr-0d-l-1/) | **Provisional** — measure exact delivered panel cutouts before printing `ParametricFoot` |
