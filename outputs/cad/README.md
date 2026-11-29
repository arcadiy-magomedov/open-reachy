# Open Reachy — Fully Parameterized 3D-Printable CAD (Budget Edition)

**Status:** Engineering design candidate awaiting physical fit-coupon & bench validation (`31` watertight STLs, `~820.5 cm³`, `9/9` CAD checks & `8/8` mechanical mount checks passed).

## Open and Edit in FreeCAD 1.1.4

- **Native Parametric Assembly:** `outputs/cad/reachy-mini-parametric.FCStd` *(open via `cad_v2/open_in_freecad.FCMacro` for live `MasterParameters` recompute)*
- **Complete Solid STEP (all 31 printable parts):** `outputs/cad/reachy-mini-printable.step`
- **Individual Watertight Print STLs (31 files):** `outputs/cad/stl/*.stl`
- **Validation Reports & BOM:** `outputs/cad/validation-report.json`, `outputs/cad/hardware-mount-audit.json`, `outputs/cad/bom.json`
- **Review Renders:** `outputs/cad/renders/` (`front.png`, `side.png`, `rear.png`, `three-quarter.png`, `head-top.png`, `rear-interface.png`, `neck-joint.png`, `internal-cutaway.png`, `platform-detail.png`, plus `sheet1_exterior.png` & `sheet2_internals.png`)

### Live Parametric Control
Open `reachy-mini-parametric.FCStd` and select **`MasterParameters`** in the model tree. Editing `ExteriorScale`, `ShellWall`, `FootWall`, `FitClearance`, `SeamClearance`, or `YawLimitDeg` automatically triggers recomputation across all 33 printable solids while keeping real-size purchased hardware (`k = 1.0`) and flush head-to-neck seating intact.

## Key Improvements Over Earlier Draft (`outputs/cad/`)

1. **Zero Floating Stilts — Flush Original Proportions:** Uniform scale `k = 1.20` (`186 mm` body width, `331 mm` neutral height without antennas) elevates the entire real-size 6-actuator Stewart mechanism by `MechanismDZ = +37.2 mm` via `BearingCarrierRiser`, seating `NativeNeckCarrier` flush inside the head bottom just like the original Reachy Mini.
2. **Smooth, Horn-Free Antenna-Free Head:** Replaced raw STL-slice lofting with a mirror-symmetric analytic superellipsoid (`0.44 mm` median fit to the original antenna-free hull) — zero antenna bores, zero horns, zero polar pinches, continuous `~2.98 mm` wall across former antenna locations.
3. **Zero Outer-Shell Protrusions:** All internal electronics (Pi 4 + Case Fan, U2D2, Waveshare Bus Servo Adapter A, Pico 2, 74AHCT125) mount on dedicated internal structural carriers (`Pi4FanCarrier`, `LowerBoardTray`, `HeadElectronicsTray`) bolted to the internal frame, and shell-integrated features are strictly clipped inside `0.55 * ShellWall` — mathematically preventing external boss pokes and allowing `BodyUpper` / `HeadRear` to lift off for service.
4. **Complete Physical Connections & Original Features:**
   - All 6 elevated Stewart rods & upper ball joints align coaxially to `< 0.0004 mm` with `NativeNeckCarrier` and its 6× `M3×18` retainers + bottom-access captive M3 nuts.
   - Original compact rear interface panel in `ParametricFoot` (USB-C, DC power input, on/off switch, status LED) + 4 radial acoustic pickup slots aligned to the ReSpeaker XVF3800's 4 MEMS microphones.
   - Interlocking registration lips + internal fasteners on both `BodyLower ↔ BodyUpper` and `HeadRear ↔ HeadFront`.
   - Sleek dark asymmetric eye bezels + `0.8 mm` translucent diffusers + `MatrixCassette` + integrated `MAX7219` driver rails for dual `LuckyLight KWM-20882CBA` blue 8×8 LED matrices.
   - Front perforated acoustic grille for the Visaton FRS 5 X speaker + rear-side cooling vent slots for the Official Pi 4 Case Fan.
   - Selected lower-cost **FEETECH SCS0009** yaw motor + sourced AmazingHand trimmed POM stock horn + `85×110×13` (`61817/6817`) bearing + verified `±60°` physical hard stops.

## Remaining Physical / Procurement Gates Before Bulk Printing
- Print small fit test coupons on Prusa CORE One+ (0.4 mm nozzle, PLA/PETG) to tune `FitClearance` (`0.25 mm` nominal) for the `85×110×13` bearing seat, M2/M2.5/M3 nut traps, and interlocking shell lips.
- Confirm exact delivered revisions of the FEETECH SCS0009 supplied POM horn, AliExpress/EU MAX7219 driver PCB footprint, 74AHCT125 breakout, and panel-mount rear USB-C / high-current DC / switch hardware (separate hardware motor-stop & safe Pi shutdown required).
- Bench-test power rails (≥4.8 V at SCS0009 under load, combined bearing + cable drag ≤0.01916 N·m for 2× rated torque margin at 60°/s & 90°/s²), thermal behavior, speaker/mic acoustics, and CSI/USB cable service-loop durability.

## Regenerate From Source
```sh
python3 scripts/run_freecad.py cad_v2/build.py
python3 scripts/run_freecad.py cad_v2/validate.py
open -n -a FreeCAD --args "$PWD/cad_v2/render_gui.FCMacro"
```
