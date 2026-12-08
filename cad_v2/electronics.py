"""Real-sized purchased electronics references, elevated original Stewart hardware,
and named mechanical fasteners for Reachy Mini Pi-4 CAD v2.

Purchased hardware is NEVER scaled with ExteriorScale; only positions that track
the exterior shell (eyes, camera, rear interface) or MechanismDZ update parametrically.
"""
import json
import math
from pathlib import Path
import FreeCAD as App
import Mesh
import Part
from cad_v2.mechanism import hex_prism, joint_frame_elevated

ROOT = Path(__file__).resolve().parent.parent
ORIG_DOC = ROOT / "references/design/original-reachy-reference.FCStd"
MANUF = ROOT / "references/hardware/manufacturer"
PICO_STEP = ROOT / "references/hardware/electronics/pico-2-official/rpi_pico2.step"


def _mesh_to_solid(mesh):
    sh = Part.Shape()
    sh.makeShapeFromMesh(mesh.Topology, 0.0001)
    if mesh.isSolid() and len(sh.Shells) == 1:
        sol = Part.makeSolid(sh.Shells[0])
        if sol.Volume < 0:
            sol.reverse()
        return sol
    return sh


def populate_electronics_and_hardware(doc, p):
    """Add all real-sized electronics references, elevated 6-leg Stewart hardware,
    and named fasteners. Returns structured BOM/placement metadata."""
    k = float(p.ExteriorScale)
    wall = float(p.ShellWall)
    dz = float(p.MechanismDZ)
    hz = float(p.HeadCenterZ)
    pdata = json.loads(p.ProfileDataJSON)
    kdata = json.loads(p.KinematicsDataJSON)
    hp = pdata["head"]
    f = pdata["foot"]

    g_rot = doc.addObject("App::DocumentObjectGroup", "RotatingBodyElectronics")
    g_stat = doc.addObject("App::DocumentObjectGroup", "StationaryFootElectronics")
    g_head = doc.addObject("App::DocumentObjectGroup", "MovingHeadElectronics")
    g_stew = doc.addObject("App::DocumentObjectGroup", "StewartReferenceHardware")
    g_fast = doc.addObject("App::DocumentObjectGroup", "MechanicalFasteners")

    bom_items = []
    fasteners = []

    def add_hw(name, shape, group, frame, basis, exterior=False, platform=False):
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
        obj.addProperty("App::PropertyString", "MechanicalBasis", "Reference").MechanicalBasis = basis
        obj.addProperty("App::PropertyString", "MotionFrame", "Reference").MotionFrame = frame
        obj.addProperty("App::PropertyBool", "ReviewExterior", "Review").ReviewExterior = exterior
        obj.addProperty("App::PropertyBool", "ReviewPlatform", "Review").ReviewPlatform = platform
        group.addObject(obj)
        bb = shape.BoundBox
        bom_items.append({
            "name": name, "frame": frame, "basis": basis,
            "bbox_mm": [round(bb.XMin, 2), round(bb.YMin, 2), round(bb.ZMin, 2),
                        round(bb.XMax, 2), round(bb.YMax, 2), round(bb.ZMax, 2)],
        })
        return obj

    def add_screw(name, seat, axis, dia, length, purpose, exterior=False, platform=False):
        ax = App.Vector(axis).normalize()
        shank = Part.makeCylinder(dia / 2.0, length, seat, ax)
        head = Part.makeCylinder(dia * 0.9, dia * 0.65, seat - ax * (dia * 0.65), ax)
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shank.fuse(head)
        obj.addProperty("App::PropertyBool", "ReviewExterior", "Review").ReviewExterior = exterior
        obj.addProperty("App::PropertyBool", "ReviewPlatform", "Review").ReviewPlatform = platform
        g_fast.addObject(obj)
        fasteners.append({
            "name": name, "size": f"M{dia:g}x{length:g}", "purpose": purpose,
            "seat_mm": [round(seat.x, 2), round(seat.y, 2), round(seat.z, 2)],
        })
        return obj

    def add_nut(name, point, axis, af, h, exterior=False, platform=False):
        ax = App.Vector(axis).normalize()
        sh = hex_prism(point, ax, af, h).cut(Part.makeCylinder(af * 0.25, h + 2.0, point - ax, ax))
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = sh
        obj.addProperty("App::PropertyBool", "ReviewExterior", "Review").ReviewExterior = exterior
        obj.addProperty("App::PropertyBool", "ReviewPlatform", "Review").ReviewPlatform = platform
        g_fast.addObject(obj)
        return obj

    # =========================================================================
    # 1. ROTATING BODY ELECTRONICS (all real-size k=1.0)
    # =========================================================================
    # Raspberry Pi 4 Model B (vertical at 120 deg, PCB R=72.0..73.6, Y=-40.0..+45.0, Z=48..104)
    # Official Pi 4 asymmetric M2.5 mounting holes: dy = -36.5 & +21.5 mm (3.5 mm from SD/USB-C edge), dz = ±24.5 mm!
    r_pcb = 73.6
    z_pi = 76.0
    pi_y0 = -40.0
    pcb = Part.makeBox(1.6, 85.0, 56.0, App.Vector(r_pcb - 1.6, pi_y0, z_pi - 28.0))
    for dy in (-36.5, 21.5):
        for dz_h in (-24.5, 24.5):
            pcb = pcb.cut(Part.makeCylinder(1.375, 4.0, App.Vector(r_pcb - 2.5, dy, z_pi + dz_h), App.Vector(1, 0, 0)))
    # Major Pi 4 ports extending inward from R=73.2 (shifted consistently with pi_y0)
    eth = Part.makeBox(13.5, 21.2, 16.0, App.Vector(r_pcb - 1.6 - 13.5, pi_y0 + 85.0 - 19.0, z_pi + 10.0))
    usb3 = Part.makeBox(15.0, 17.5, 13.5, App.Vector(r_pcb - 1.6 - 15.0, pi_y0 + 85.0 - 16.0, z_pi - 6.0))
    usb2 = Part.makeBox(15.0, 17.5, 13.5, App.Vector(r_pcb - 1.6 - 15.0, pi_y0 + 85.0 - 16.0, z_pi - 22.0))
    usbc = Part.makeBox(3.5, 9.0, 7.5, App.Vector(r_pcb - 1.6 - 3.5, pi_y0 + 7.0, z_pi - 28.0))
    # Real Pi 4 40-pin GPIO header sits strictly between the two upper M2.5 holes (7..58 mm from SD/USB-C edge!)
    gpio = Part.makeBox(8.5, 51.0, 5.0, App.Vector(r_pcb - 1.6 - 8.5, pi_y0 + 7.0, z_pi + 21.5))
    pi_full = pcb.fuse(eth).fuse(usb3).fuse(usb2).fuse(usbc).fuse(gpio)
    pi_full.rotate(App.Vector(), App.Vector(0, 0, 1), 120.0)
    add_hw("HW_RaspberryPi4", pi_full, g_rot, "RotatingBody",
           "Official Pi 4 Model B drawing dimensions (85x56, 58x49 M2.5 holes, real port keepouts)")

    # Official Pi 4 Case Fan 18x18x10 Heatsink + 25x25x10 Fan
    hs = Part.makeBox(10.0, 18.0, 18.0, App.Vector(r_pcb - 1.6 - 10.0, -9.0, z_pi - 9.0))
    hs.rotate(App.Vector(), App.Vector(0, 0, 1), 120.0)
    add_hw("HW_Pi4Heatsink", hs, g_rot, "RotatingBody",
           "Official Raspberry Pi 4 Case Fan kit 18x18x10 heatsink envelope")

    fd = float(p.FanDepth)
    fs = float(p.FanSize)
    fan = Part.makeBox(fd, fs, fs, App.Vector(r_pcb - 14.0 - fd, -fs / 2.0, z_pi - fs / 2.0))
    fan.rotate(App.Vector(), App.Vector(0, 0, 1), 120.0)
    add_hw("HW_OfficialCaseFan", fan, g_rot, "RotatingBody",
           "Official Pi 4 Case Fan bare 25x25x10 envelope (depth parameterized via FanDepth)")

    # Visaton FRS 5 X 8 Ohm Speaker (Ø52.5, 68 lug span, 60 pitch, 33.5 depth, facing +X aligned with SpeakerCradle)
    z_spk = 65.1 + dz + float(p.FitClearance) + 3.2 + 38.0
    x_face = 18.0
    s_frame = Part.makeCylinder(26.25, 1.5, App.Vector(x_face - 1.5, 0, z_spk), App.Vector(1, 0, 0))
    s_lugs = Part.makeBox(1.5, 12.0, 68.0, App.Vector(x_face - 1.5, -6.0, z_spk - 34.0))
    s_cone = Part.makeCone(22.5, 25.0, 32.0, App.Vector(x_face - 33.5, 0, z_spk), App.Vector(1, 0, 0))
    spk = s_frame.fuse(s_lugs).fuse(s_cone)
    for sz in (-30.0, 30.0):
        spk = spk.cut(Part.makeCylinder(2.1, 4.0, App.Vector(x_face - 2.5, 0, z_spk + sz), App.Vector(1, 0, 0)))
    add_hw("HW_VisatonFRS5X", spk, g_rot, "RotatingBody",
           "Visaton FRS 5 X 8 Ohm (art. 2235) official drawing: Ø52.5, 68 lugs, 60 pitch, 33.5 depth (driven by ReSpeaker Lite 5W amp)")

    # Waveshare Bus Servo Adapter (A) (42x33x11.5, EXACT official 37.0x28.0 mm Ø2.5 mounting holes!)
    wsa = Part.makeBox(11.5, 42.0, 33.0, App.Vector(64.0, -21.0, 76.5))
    for dy in (-18.5, 18.5):
        for dz_h in (79.0, 107.0):
            wsa = wsa.cut(Part.makeCylinder(1.25, 14.0, App.Vector(63.0, dy, dz_h), App.Vector(1, 0, 0)))
    wsa.rotate(App.Vector(), App.Vector(0, 0, 1), -120.0)
    add_hw("HW_WaveshareServoAdapterA", wsa, g_rot, "RotatingBody",
           "Waveshare Bus Servo Adapter (A) official 42x33mm PCB, 37.0x28.0 mm Ø2.5 holes (unified SC/SCS bus for all 7 SCS0009 servos)")

    # Internal DC-DC Buck 1: RPishop TIB055 (TI TPS40057 fixed 5V 5A Pi 4 logic buck, 45x30x15 mm, ~EUR 5.10) on LowerBoardTray (-120 deg)
    b5 = Part.makeBox(float(p.Buck5VDepth), float(p.Buck5VWidth), float(p.Buck5VHeight),
                      App.Vector(78.5 - float(p.Buck5VDepth) - 0.15, -float(p.Buck5VWidth) / 2.0, 43.0))
    b5.rotate(App.Vector(), App.Vector(0, 0, 1), -120.0)
    add_hw("HW_Buck5V_TPS40057", b5, g_rot, "RotatingBody",
           "RPishop TIB055 (TI TPS40057) fixed 5V 5A step-down buck (~EUR 5.10; 12V -> 5V Pi 4 logic rail; 45x30x15 mm)")

    # Internal DC-DC Buck 2: Hobbywing 5A UBEC (jumper-set 6.0V 5A/15A peak, flat 50 wide x 10 tall x 17 deep, ~EUR 11.59) on ServoHubMount (-35 deg)
    b6 = Part.makeBox(float(p.Buck6VHeight), float(p.Buck6VWidth), float(p.Buck6VDepth),
                      App.Vector(76.5 - float(p.Buck6VHeight) - 0.15, -float(p.Buck6VWidth) / 2.0, 42.2))
    b6.rotate(App.Vector(), App.Vector(0, 0, 1), -35.0)
    add_hw("HW_Buck6V_UBEC5A", b6, g_rot, "RotatingBody",
           "Hobbywing 5A UBEC jumper-set 6.0V (5A cont / 15A peak, ~EUR 11.59; 12V -> 6V SCS0009 servo rail; 50x17x10 mm)")

    # 8-Port 5264-3P Passive Serial Bus Servo Hub (44x21x14 mm) on ServoHubMount (-35 deg, right above Buck 2!)
    hub = Part.makeBox(float(p.ServoHubDepth), float(p.ServoHubLen), float(p.ServoHubWid),
                       App.Vector(76.5 - float(p.ServoHubDepth) - 0.15, -float(p.ServoHubLen) / 2.0, 54.8))
    hub.rotate(App.Vector(), App.Vector(0, 0, 1), -35.0)
    add_hw("HW_ServoBusHub8P", hub, g_rot, "RotatingBody",
           "8-port 5264-3P passive serial bus servo hub (TTL-5264 8P Hub A, 44x21x14 mm; fans out 6x Head SCS0009)")

    # 6x FEETECH SCS0009 Head Actuators in TRUE physical datasheet A/0 orientation (shaft pointing -X inward,
    # 25.25 mm body height along +X, 23.2 mm length & 32.5 mm ears along Z, 28.50 mm M2 ear holes!)
    scs_h_idx = 0
    z_shaft = 69.1 + dz
    for bay_ang in (180.0, 60.0, -60.0):
        for yc in (-8.5, 8.5):
            scs_h_idx += 1
            m_case = Part.makeBox(25.25, 12.1, 23.2, App.Vector(45.0, yc - 6.05, z_shaft - 17.25))
            m_ears = Part.makeBox(1.6, 11.0, 32.5, App.Vector(45.0 + 6.85, yc - 5.5, z_shaft - 21.95))
            for zh in (z_shaft - 19.95, z_shaft + 8.55):
                m_ears = m_ears.cut(Part.makeCylinder(1.0, 4.0, App.Vector(45.0 + 5.8, yc, zh), App.Vector(1, 0, 0)))
            m_shaft = Part.makeCylinder(1.975, 3.2, App.Vector(45.0 - 3.2, yc, z_shaft), App.Vector(1, 0, 0))
            m_sh = m_case.fuse(m_ears).fuse(m_shaft)
            mat_m = App.Matrix(); mat_m.rotateZ(math.radians(bay_ang))
            add_hw(f"HW_HeadSCS0009_{scs_h_idx}", m_sh.transformGeometry(mat_m), g_rot, "RotatingBody",
                   "FEETECH SCS0009 A/0 true orientation: 25.25 radial x 12.1 thick x 23.2 tall, 32.5 mm ears (28.50 mm M2 pitch), shaft inward (-X)", platform=True)

    # FEETECH SCS0009 Yaw Motor (user-selected) + AmazingHand trimmed POM stock horn
    scs_case = Part.makeBox(23.2, 12.1, 25.25, App.Vector(-5.95, -6.05, 37.8))
    scs_ears = Part.makeBox(32.5, 11.0, 1.6, App.Vector(-10.55, -5.5, 44.65))
    for ex in (-8.55, 19.95):
        scs_ears = scs_ears.cut(Part.makeCylinder(1.0, 4.0, App.Vector(ex, 0, 43.65)))
    scs_shaft = Part.makeCylinder(1.975, 3.2, App.Vector(0, 0, 34.6))
    add_hw("HW_FEETECH_SCS0009", scs_case.fuse(scs_ears).fuse(scs_shaft), g_rot, "RotatingBody",
           "User-selected FEETECH SCS0009 A/0 datasheet (23.2x12.1x25.25, 0.65kg.cm rated @4.8V)", platform=True)

    horn_m = Mesh.Mesh(str(MANUF / "pollen-scs0009-trimmed-stock-horn.stl"))
    mat = App.Matrix(); mat.scale(1000.0, 1000.0, 1000.0); horn_m.transform(mat)
    horn_sh = _mesh_to_solid(horn_m)
    horn_sh.Placement = App.Placement(App.Vector(0, 0, 35.0), App.Rotation(App.Vector(1, 0, 0), 180))
    add_hw("HW_SCS0009_StockHorn_POM", horn_sh, g_rot, "RotatingBody",
           "Pollen AmazingHand modified stock POM cross horn (purchased, NOT printed spline)", platform=True)

    # 85x110x13 Thin-Section Ball Bearing (SKF 61817 / 6817 envelope)
    brg = Part.makeCylinder(float(p.BearingOD) / 2.0, float(p.BearingWidth), App.Vector(0, 0, float(p.RefBearingZ))).cut(
        Part.makeCylinder(float(p.BearingID) / 2.0, float(p.BearingWidth) + 2.0, App.Vector(0, 0, float(p.RefBearingZ) - 1.0))
    )
    add_hw("HW_Bearing_85x110x13", brg, g_rot, "RotaryInterface",
           "Standard 61817 / 6817 thin-section bearing envelope (85 ID x 110 OD x 13 mm; simplified races)", platform=True)

    # =========================================================================
    # 2. STATIONARY FOOT ELECTRONICS & REAR INTERFACE (Seeed ReSpeaker Lite!)
    # =========================================================================
    # Seeed ReSpeaker Lite (107990273): 35x86 mm PCB (X=6.5..41.5, Y=-43..+43, Z=6.9..8.5) + bottom/top components (Z=3.5..10.5)
    rl_pcb = Part.makeBox(35.0, 86.0, 1.6, App.Vector(6.5, -43.0, 6.9))
    rl_mics = Part.makeBox(4.0, 4.0, 2.0, App.Vector(34.0, -28.0, 8.5)).fuse(
        Part.makeBox(4.0, 4.0, 2.0, App.Vector(34.0, 24.0, 8.5))
    )
    rl_dsp = Part.makeBox(12.0, 12.0, 2.0, App.Vector(18.0, -6.0, 8.5))
    add_hw("HW_ReSpeaker_Lite_XU316", rl_pcb.fuse(rl_mics).fuse(rl_dsp), g_stat, "StationaryFoot",
           "Seeed ReSpeaker Lite (SKU 107990273, ~EUR 24.76 Reichelt): 35x86 mm, XMOS XU316 hardware AEC/NS/AGC, 2 digital MEMS mics, 5W speaker amp")

    rear_x = f["rear_flat_x"] * k
    z_mid = 0.5 * (float(p.FootFloor) + f["z_skirt_top"] * k - 1.5)
    # Compact rear interface hardware references (USB-C bulkhead, DC jack, rocker switch, LED)
    add_hw("HW_RearPanel_USBC", Part.makeBox(12.0, 9.2, 3.6, App.Vector(rear_x - 0.5, -22.0 - 4.6, z_mid - 1.8)),
           g_stat, "StationaryFoot", "Provisional panel-mount USB-C service port envelope (rear interface)", exterior=True, platform=True)
    add_hw("HW_RearPanel_PowerJack", Part.makeCylinder(5.4, 13.0, App.Vector(rear_x - 1.0, -6.0, z_mid), App.Vector(1, 0, 0)),
           g_stat, "StationaryFoot", "Provisional high-current DC panel power jack envelope (verify current rating)", exterior=True, platform=True)
    add_hw("HW_RearPanel_PowerSwitch", Part.makeBox(13.0, 12.6, 8.0, App.Vector(rear_x - 1.5, 10.0 - 6.3, z_mid - 4.0)),
           g_stat, "StationaryFoot", "Provisional on/off rocker switch envelope (separate from motor-stop)", exterior=True, platform=True)
    add_hw("HW_RearPanel_StatusLED", Part.makeCylinder(2.5, 9.0, App.Vector(rear_x - 1.5, 24.0, z_mid), App.Vector(1, 0, 0)),
           g_stat, "StationaryFoot", "Standard 5mm status LED & bezel envelope", exterior=True, platform=True)

    # =========================================================================
    # 3. MOVING HEAD ELECTRONICS (Direct Pi 4 I2C Eyes + Pi Camera — ZERO Pico 2 / DIP / MAX7219!)
    # =========================================================================
    x_front = (hp["x0"] + hp["axf"]) * k
    dt = float(p.DiffuserThick)
    md = float(p.MatrixDepth)
    ms = float(p.MatrixSize)
    bp_w = float(p.BackpackWidth)
    bp_h = float(p.BackpackHeight)
    bp_d = float(p.BackpackDepth)
    x_mat_front = x_front - 3.6 - dt
    x_mat_back = x_mat_front - md
    for side, y_ref in (("Left", float(p.RefLeftEyeY)), ("Right", float(p.RefRightEyeY))):
        y_e = y_ref * k
        mat_sh = Part.makeBox(md, ms, ms, App.Vector(x_mat_back, y_e - ms / 2.0, hz - ms / 2.0))
        add_hw(f"HW_BlueMatrix_{side}", mat_sh, g_head, "MovingHead",
               "Adafruit Mini 8x8 Blue LED Matrix (ADA959 front emitter: 20x20x5.9 mm, 2.5mm pitch)", exterior=True)
        # 64 emitter dots on matrix face (visible softly behind diffuser in render!)
        dots = []
        for r_i in range(8):
            for c_i in range(8):
                dots.append(Part.makeCylinder(
                    0.95, 0.25,
                    App.Vector(x_mat_front, y_e + (c_i - 3.5) * 2.5, hz + (r_i - 3.5) * 2.5),
                    App.Vector(1, 0, 0),
                ))
        add_hw(f"HW_BlueMatrixPixels_{side}", Part.makeCompound(dots), g_head, "MovingHead",
               "64 LED emitter layout at 2.5mm pitch (1.9mm emitter diameter)", exterior=True)
        # Adafruit 959 HT16K33 I2C Backpack (20x28x4.0 mm, 12x22 M2 holes, native 3.3V Pi 4 I2C1 @ 0x70/0x71)
        bp_sh = Part.makeBox(bp_d, bp_w, bp_h, App.Vector(x_mat_back - bp_d - 0.15, y_e - bp_w / 2.0, hz - bp_h / 2.0))
        for dy_h in (-6.0, 6.0):
            for dz_h in (-11.0, 11.0):
                bp_sh = bp_sh.cut(Part.makeCylinder(1.05, bp_d + 2.0,
                                                    App.Vector(x_mat_back - bp_d - 1.0, y_e + dy_h, hz + dz_h),
                                                    App.Vector(1, 0, 0)))
        add_hw(f"HW_EyeI2CBackpack_{side}", bp_sh, g_head, "MovingHead",
               "Adafruit 959 HT16K33 I2C Backpack (20x28x4.0 mm, 12x22 M2 holes, direct Pi 4 I2C1)")

    cam_z = float(p.RefCameraZ) * k
    x_in = x_front - wall - 5.6
    # Official Pi Camera rev 1.3: lens is 9.46 mm from bottom of 24 mm PCB -> PCB center at cam_z + 2.54 mm!
    cam_pcb = Part.makeBox(1.8, 25.0, 24.0, App.Vector(x_in - 0.1, -12.5, cam_z - 9.46))
    cam_lens = Part.makeCylinder(4.3, 7.2, App.Vector(x_in + 1.7, 0.0, cam_z), App.Vector(1, 0, 0))
    add_hw("HW_PiCamera_Rev13", cam_pcb.fuse(cam_lens), g_head, "MovingHead",
           "Original Raspberry Pi Camera Module rev 1.3 (OV5647) 25x24 PCB + lens barrel", exterior=True)

    # GY-521 (MPU-6050) 6-Axis Head IMU Breakout (I2C 0x68, shares head 3.3V I2C1 bus)
    # Seated DEAD-LEVEL HORIZONTALLY (Z-normal = +Z) on HeadIMUMount M3 standoffs
    imu_l = float(p.IMULength)
    imu_w = float(p.IMUWidth)
    imu_h = float(p.IMUHeight)
    imu_pitch = float(p.IMUHolePitch)
    z_imu_pcb = 201.9 + dz + 6.3  # 0.1 mm above HeadIMUMount standoffs (z_post + 6.2)
    x_imu_front = -12.3
    x_imu_back = x_imu_front - imu_w
    x_imu_hole = x_imu_back + 3.0
    imu_pcb = Part.makeBox(imu_w, imu_l, 1.6, App.Vector(x_imu_back, -imu_l / 2.0, z_imu_pcb))
    imu_ic = Part.makeBox(4.0, 4.0, 0.9, App.Vector(0.5 * (x_imu_back + x_imu_front) - 2.0, -2.0, z_imu_pcb + 1.6))
    imu_hdr = Part.makeBox(2.5, 17.8, imu_h - 1.6, App.Vector(x_imu_front - 3.0, -8.9, z_imu_pcb + 1.6))
    imu_sh = imu_pcb.fuse(imu_ic).fuse(imu_hdr)
    for sgn in (-1.0, 1.0):
        imu_sh = imu_sh.cut(Part.makeCylinder(1.5, imu_h + 2.0,
                                              App.Vector(x_imu_hole, sgn * (imu_pitch / 2.0), z_imu_pcb - 1.0),
                                              App.Vector(0, 0, 1)))
    add_hw("HW_IMU_GY521", imu_sh, g_head, "MovingHead",
           "GY-521 MPU-6050 6-Axis IMU Breakout (21.2x16.4 mm, 15.5 mm M3 pitch, horizontal Z-normal, I2C 0x68)")

    # =========================================================================
    # 4. ELEVATED ORIGINAL STEWART 6-ACTUATOR REFERENCE HARDWARE (shifted +MechanismDZ)
    # =========================================================================
    orig = App.openDocument(str(ORIG_DOC))
    try:
        keep_meshes = {
            "mp01062_stewart_arm_3.stl",
            "stewart_link_rod.stl", "stewart_link_ball.stl", "stewart_link_ball__2.stl",
        }
        idx = 0
        shift_pl = App.Placement(App.Vector(0.0, 0.0, dz), App.Rotation())
        for o in orig.Objects:
            if o.TypeId != "Mesh::Feature":
                continue
            om = getattr(o, "OriginalMesh", "")
            if om not in keep_meshes:
                continue
            # Skip old custom yaw motor/horn at Z ~ 41.3, R ~ 0
            if abs(o.Placement.Base.z - 41.3) < 1.0 and math.hypot(o.Placement.Base.x, o.Placement.Base.y) < 1.0:
                continue
            if o.Name == "Original_dc15_a01_horn_dummy_2":
                continue
            idx += 1
            m_obj = doc.addObject("Mesh::Feature", f"StewartRef_{idx}_{om.replace('.stl','')}")
            m_obj.Mesh = o.Mesh.copy()
            # CRITICAL: preserve exact original world Placement and shift cleanly upward by +MechanismDZ!
            m_obj.Placement = shift_pl * o.Placement
            m_obj.addProperty("App::PropertyString", "OriginalMesh", "Reference").OriginalMesh = om
            m_obj.addProperty("App::PropertyString", "OriginalLink", "Reference").OriginalLink = getattr(o, "OriginalLink", "")
            is_ext = om in ("stewart_link_rod.stl", "stewart_link_ball__2.stl", "stewart_link_ball.stl", "mp01062_stewart_arm_3.stl")
            m_obj.addProperty("App::PropertyBool", "ReviewExterior", "Review").ReviewExterior = is_ext
            m_obj.addProperty("App::PropertyBool", "ReviewPlatform", "Review").ReviewPlatform = not is_ext
            g_stew.addObject(m_obj)
    finally:
        App.closeDocument(orig.Name)

    # =========================================================================
    # 5. NAMED MECHANICAL FASTENERS (EVERY MOUNT JOINT ACCOUNTED FOR!)
    # =========================================================================
    # 6x Upper Stewart ball-joint M3x18 screws + captive M3 hex nuts (visible in exterior!)
    for i, leg in enumerate(kdata["legs"], 1):
        center, axis = joint_frame_elevated(leg, dz)
        seat = center - axis * 3.25
        add_screw(f"Fast_UpperRodM3x18_{i}", seat, axis, 3.0, 18.0, "Upper Stewart ball-to-NeckCarrier retainer (Beta step 24)", exterior=True)
        add_nut(f"Fast_UpperRodM3Nut_{i}", center + axis * 11.05, axis, 5.5, 2.4, exterior=True)

    # 3x FixedTurnHub -> Foot M2.5x16 + nuts; 3x BearingClip M2.5x10; 3x Riser->BodyLower M2.5x10; 3x Mainplate->Riser M2.5x10
    for ang in (0, 120, 240):
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        add_screw(f"Fast_FixedHubM25x16_{ang}", App.Vector(37 * ca, 37 * sa, 30.8), (0, 0, -1), 2.5, 16.0, "FixedTurnHub to ParametricFoot", platform=True)
        add_nut(f"Fast_FixedHubNut_{ang}", App.Vector(37 * ca, 37 * sa, 14.7), (0, 0, 1), 5.0, 2.0, platform=True)
        add_screw(f"Fast_BearingClipM25x10_{ang}", App.Vector(57.5 * ca, 57.5 * sa, 14.3), (0, 0, 1), 2.5, 10.0, "Outer-race axial clip", platform=True)
        add_screw(f"Fast_RiserBotM25x10_{ang}", App.Vector(61 * ca, 61 * sa, 38.5), (0, 0, -1), 2.5, 10.0, "BearingCarrierRiser to BodyLower", platform=True)
        add_nut(f"Fast_RiserBotNut_{ang}", App.Vector(61 * ca, 61 * sa, 29.1), (0, 0, 1), 5.0, 2.0, platform=True)
    for ang in (0, 150, -150):
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        tag = str(ang).replace("-", "N")
        add_screw(f"Fast_MainplateM25x10_{tag}", App.Vector(61 * ca, 61 * sa, 38.2 + dz), (0, 0, -1), 2.5, 10.0, "NativeMainplate to BearingCarrierRiser", platform=True)
        add_nut(f"Fast_MainplateNut_{tag}", App.Vector(61 * ca, 61 * sa, 31.4 + dz), (0, 0, 1), 5.0, 2.0, platform=True)

    # YawCassette + SCS0009 + Stock Horn coupling fasteners
    for sx, tag in ((-1, "L"), (1, "R")):
        add_screw(f"Fast_YawCassetteM25x10_{tag}", App.Vector(sx * 48, 0, 44.65), (0, 0, -1), 2.5, 10.0, "YawMotorCassette to BearingCarrierRiser", platform=True)
    for i, ex in enumerate((-8.55, 19.95), 1):
        add_screw(f"Fast_SCS0009EarM2x8_{i}", App.Vector(ex, 0, 42.15), (0, 0, 1), 2.0, 8.0, "SCS0009 ears to YawMotorCassette", platform=True)
    add_screw("Fast_SCSHornShaftM2x4", App.Vector(0, 0, 33.7), (0, 0, 1), 2.0, 4.0, "SCS0009 shaft screw", platform=True)
    add_screw("Fast_SCSHornLinkM2x8", App.Vector(-5.0, 0, 25.4), (0, 0, 1), 2.0, 8.0, "POM horn arm to FixedTurnHub", platform=True)

    # 6x Tricap-to-Mainplate M2.5x8 clamping screws (at Y = ±20.5, X = 57.55) + 12x Head SCS0009 M2x8 ear screws!
    for ang in (180, 60, -60):
        a = math.radians(ang); n = App.Vector(math.cos(a), math.sin(a), 0); t = App.Vector(-n.y, n.x, 0)
        for sgn, tag in ((-1, "A"), (1, "B")):
            pt = n * 57.55 + t * (20.5 * sgn) + App.Vector(0, 0, 65.1 + dz + float(p.FitClearance) + 3.2)
            add_screw(f"Fast_TricapM25x8_{ang}_{tag}".replace("-", "N"), pt, (0, 0, -1), 2.5, 8.0, "Tricap to Mainplate SCS0009 clamp", platform=True)
        for yc_i, yc in enumerate((-8.5, 8.5), 1):
            for z_tag, zh in (("Lo", 69.1 + dz - 19.95), ("Hi", 69.1 + dz + 8.55)):
                pt = n * 51.85 + t * yc + App.Vector(0, 0, zh)
                add_screw(f"Fast_HeadSCSM2x8_{ang}_{yc_i}_{z_tag}".replace("-", "N"), pt, n, 2.0, 8.0, "SCS0009 head ear bolt (28.50 mm pitch)", platform=True)

    # 2x AudioEdgeClamp M2.5x8 + nuts (ReSpeaker Lite at X=24, Y=±47.5)
    for sgn, tag in ((-1, "L"), (1, "R")):
        add_screw(f"Fast_AudioClampM25x8_{tag}", App.Vector(24.0, sgn * 47.5, 10.95), (0, 0, -1), 2.5, 8.0, "ReSpeaker Lite edge clamp")

    # 4x Pi 4 M2.5x8 screws at EXACT official asymmetric holes (dy=-36.5 & +21.5, dz=±24.5, rotated +120 deg)
    for i, (dy, dz_h) in enumerate(((-36.5, -24.5), (-36.5, 24.5), (21.5, -24.5), (21.5, 24.5)), 1):
        pt = App.Vector(r_pcb - 1.6, dy, z_pi + dz_h)
        ax = App.Vector(1, 0, 0)
        rot = App.Rotation(App.Vector(0, 0, 1), 120.0)
        add_screw(f"Fast_Pi4M25x8_{i}", rot.multVec(pt), rot.multVec(ax), 2.5, 8.0, "Pi 4 to Pi4FanCarrier (official 58x49 asymmetric)")

    # 2x Speaker M4x12 + 2x SpeakerCradle M2.5x8
    for sz, tag in ((-30, "Lo"), (30, "Hi")):
        add_screw(f"Fast_SpeakerM4x12_{tag}", App.Vector(x_face - 1.5, 0, z_spk + sz), (1, 0, 0), 4.0, 12.0, "Visaton FRS 5 X lug bolt")
    for sy, tag in ((-9, "L"), (9, "R")):
        add_screw(f"Fast_SpeakerCradleM25x8_{tag}", App.Vector(39.0, sy, 65.1 + dz + float(p.FitClearance) + 6.4), (0, 0, -1), 2.5, 8.0, "SpeakerCradle to Tricap")

    # 4x NeckCarrier -> HeadRear M2.5x10
    for i, (px, py) in enumerate(((-18, -26), (-18, 26), (13, -44), (13, 44)), 1):
        add_screw(f"Fast_HeadNeckM25x10_{i}", App.Vector(px, py, 201.9 + dz + 3.0), (0, 0, -1), 2.5, 10.0, "HeadRear to NeckCarrier post")

    # 2x GY-521 IMU -> HeadIMUMount M3x6 screws
    for i, sgn in enumerate((-1.0, 1.0), 1):
        add_screw(f"Fast_IMUM3x6_{i}",
                  App.Vector(x_imu_hole, sgn * (imu_pitch / 2.0), z_imu_pcb + 1.6),
                  (0, 0, -1), 3.0, 6.0, "GY-521 IMU to HeadIMUMount M3 standoff")

    # 2x ServoHubMount -> BearingCarrierRiser M2.5x8 at -35 deg
    rot_m35 = App.Rotation(App.Vector(0, 0, 1), -35.0)
    for tag, sy in (("L", -11.0), ("R", 11.0)):
        add_screw(f"Fast_ServoHubM25x8_{tag}", rot_m35.multVec(App.Vector(61.0, sy, 42.1)), (0, 0, -1), 2.5, 8.0, "ServoHubMount to BearingCarrierRiser")

    # 2x HeadSeam underside M2.5x6 + 4x BodySeam external radial M2.5x6 (with explicit DriverAccessAxis metadata!)
    from cad_v2.profiles import eval_body_radius, make_smooth_head_solid
    seam_x = float(p.HeadSeamX)
    head_outer = make_smooth_head_solid(hp, k, 0.0)
    for i, sy in enumerate((-46.0, 46.0), 1):
        ray = Part.makeLine(App.Vector(seam_x + 3.0, sy, hz - 80.0), App.Vector(seam_x + 3.0, sy, hz))
        hit = head_outer.common(ray)
        zb = min(v.Point.z for v in hit.Vertexes) if hit.Vertexes else 188.0 * k
        sc = add_screw(f"Fast_HeadSeamM25x6_{i}", App.Vector(seam_x + 3.0, sy, zb), (0, 0, 1), 2.5, 6.0, "HeadFront to HeadRear registration lip (underside external access)", exterior=True)
        sc.addProperty("App::PropertyVector", "DriverAccessAxis", "Tooling").DriverAccessAxis = App.Vector(0, 0, -1)
        sc.addProperty("App::PropertyVector", "ScrewHeadPoint", "Tooling").ScrewHeadPoint = App.Vector(seam_x + 3.0, sy, zb)

    seam_z = float(p.BodySeamZ)
    z_screw = seam_z + 3.8
    bcoef = pdata["body_harmonic_coef"]
    for i, ang in enumerate((30.0, 150.0, 210.0, 330.0), 1):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        r_out = eval_body_radius(z_screw / k, a, bcoef) * k
        head_pt = App.Vector(r_out * ca, r_out * sa, z_screw)
        sc = add_screw(f"Fast_BodySeamM25x6_{i}", head_pt, (-ca, -sa, 0.0), 2.5, 6.0, "BodyUpper to BodyLower registration lip (external radial access)", exterior=True)
        sc.addProperty("App::PropertyVector", "DriverAccessAxis", "Tooling").DriverAccessAxis = App.Vector(ca, sa, 0.0)
        sc.addProperty("App::PropertyVector", "ScrewHeadPoint", "Tooling").ScrewHeadPoint = head_pt

    return {"electronics_count": len(bom_items), "fastener_count": len(fasteners),
            "electronics": bom_items, "fasteners": fasteners}
