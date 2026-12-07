"""Parametric internal structural & mechanical parts for Reachy Mini Pi-4 CAD v2.

Every part reads live dimensions from the document's MasterParameters object so
changing ExteriorScale, ShellWall, or FitClearance propagates cleanly on recompute.
All hardware (6x XL330, SCS0009, 85x110x13 bearing, 85mm rods, Pi 4, Fan, Speaker,
U2D2, Waveshare Bus Servo Adapter A, Pico 2, 74AHCT125) stays at REAL size (k=1.0).
The entire Stewart mechanism elevates cleanly by MechanismDZ = (k-1)*186 mm so
NeckCarrier seats FLUSH inside the head (ZERO stilts!).
"""
import json
import math
import FreeCAD as App
import Part


def hex_prism(point, axis, across_flats, height):
    r = across_flats / math.sqrt(3.0)
    pts = [App.Vector(r * math.cos(i * math.pi / 3.0), r * math.sin(i * math.pi / 3.0), 0.0) for i in range(6)]
    sh = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(0, 0, height))
    sh.Placement = App.Placement(point, App.Rotation(App.Vector(0, 0, 1), axis))
    return sh


def sector(r0, r1, start_deg, end_deg, z, height):
    a, b = math.radians(start_deg), math.radians(end_deg)
    c = App.Vector(0, 0, z)
    outer = Part.ArcOfCircle(Part.Circle(c, App.Vector(0, 0, 1), r1), a, b).toShape()
    inner = Part.ArcOfCircle(Part.Circle(c, App.Vector(0, 0, 1), r0), a, b).toShape()
    inner.reverse()
    edges = [
        outer,
        Part.makeLine(App.Vector(r1 * math.cos(b), r1 * math.sin(b), z), App.Vector(r0 * math.cos(b), r0 * math.sin(b), z)),
        inner,
        Part.makeLine(App.Vector(r0 * math.cos(a), r0 * math.sin(a), z), App.Vector(r1 * math.cos(a), r1 * math.sin(a), z)),
    ]
    return Part.Face(Part.Wire(edges)).extrude(App.Vector(0, 0, height))


def rounded_plate(x, y, width, depth, radius, z, thickness):
    sh = Part.makeBox(width - 2 * radius, depth, thickness, App.Vector(x + radius, y, z))
    sh = sh.fuse(Part.makeBox(width, depth - 2 * radius, thickness, App.Vector(x, y + radius, z)))
    for cx in (x + radius, x + width - radius):
        for cy in (y + radius, y + depth - radius):
            sh = sh.fuse(Part.makeCylinder(radius, thickness, App.Vector(cx, cy, z)))
    return sh.removeSplitter()


def _params(obj):
    p = obj.Document.getObject("MasterParameters")
    assert p is not None, "MasterParameters missing from document"
    return p


def _ensure_solid(shape, name):
    if shape.Volume < 0:
        shape.reverse()
    if not shape.isValid():
        shape.fix(1e-3, 1e-3, 1e-3)
    assert shape.isValid() and len(shape.Solids) == 1, f"{name}: invalid or multi-solid ({len(shape.Solids)})"
    return shape


def joint_frame_elevated(leg, dz):
    """Exact 120-deg symmetric upper ball-joint seat frame elevated by dz."""
    sa = App.Vector(*leg["top_axis"])
    ang = round(math.degrees(math.atan2(sa.y, sa.x)) / 120.0) * 120.0
    if ang == 0.0:
        axis = App.Vector(1, 0, 0)
    else:
        axis = App.Vector(-0.5, math.copysign(math.sqrt(3.0) / 2.0, ang), 0)
    tangent = App.Vector(-axis.y, axis.x, 0)
    src = App.Vector(*leg["top"])
    center = -axis * 29.172 + tangent * math.copysign(7.0, src.dot(tangent)) + App.Vector(0, 0, 177.0 + dz)
    return center, axis


class FixedTurnHub:
    """Stationary bearing inner-race clamping hub + SCS0009 horn coupling anchor.
    Bolts to 3 bosses in ParametricFoot; provides central Ø26mm cable bore."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        b_id = float(p.BearingID)
        clr = float(p.FitClearance)
        z_bot = 22.8
        z_top = 30.8
        # Inner bearing seat sleeve + upper clamping flange + central coupling bridge
        ring = Part.makeCylinder(b_id / 2.0 - 0.1, 7.0, App.Vector(0, 0, z_bot))
        flange = Part.makeCylinder(b_id / 2.0 + 2.4, 2.6, App.Vector(0, 0, 29.8))
        hub = ring.fuse(flange).cut(Part.makeCylinder(32.0, 20.0, App.Vector(0, 0, z_bot - 2.0)))
        # Bridge across center to hold the SCS0009 POM trimmed horn at (-5, 0, 29.5) while keeping wide twin cable slots!
        bridge = Part.makeBox(68.0, 12.0, 4.2, App.Vector(-34.0, -6.0, 25.4))
        boss_horn = Part.makeCylinder(8.0, 4.2, App.Vector(0, 0, 25.4))
        hub = hub.fuse(bridge).fuse(boss_horn)
        # Central clearance hole for shaft screw + M2 coupling bore at (-5, 0)
        hub = hub.cut(Part.makeCylinder(2.5, 10.0, App.Vector(0, 0, 24.0)))
        hub = hub.cut(Part.makeCylinder(1.15, 10.0, App.Vector(-5.0, 0.0, 24.0)))
        # 3 mounting bosses at R=37 matching ParametricFoot captive nuts
        for ang in (0, 120, 240):
            a = math.radians(ang)
            pt = App.Vector(37.0 * math.cos(a), 37.0 * math.sin(a), z_bot)
            hub = hub.fuse(Part.makeCylinder(4.8, z_top - z_bot, pt))
            hub = hub.cut(Part.makeCylinder(1.4, 15.0, pt - App.Vector(0, 0, 2.0)))
        obj.Shape = _ensure_solid(hub.removeSplitter(), "FixedTurnHub")

    def dumps(self): return None
    def loads(self, s): pass


class BearingClip:
    """Three removable outer-race axial retention clips bolted into ParametricBodyLower."""

    def __init__(self, obj, angle_deg):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.addProperty("App::PropertyFloat", "AngleDeg", "Placement").AngleDeg = angle_deg
        obj.Proxy = self

    def execute(self, obj):
        a = float(obj.AngleDeg)
        tab = rounded_plate(52.5, -5.0, 8.0, 10.0, 2.0, 14.3, 2.4)
        tab = tab.cut(Part.makeCylinder(1.4, 6.0, App.Vector(57.5, 0.0, 13.0)))
        mat = App.Matrix()
        mat.rotateZ(math.radians(a))
        tab = tab.transformGeometry(mat)
        obj.Shape = _ensure_solid(tab, f"BearingClip{int(a)}")

    def dumps(self): return None
    def loads(self, s): pass


class BearingCarrierRiser:
    """Rigid rotating open truss connecting BodyLower bearing housing (Z=35) up to
    the elevated Stewart Mainplate (Z = 35 + MechanismDZ), carrying YawMotorCassette
    and providing clean mounting bosses for Pi4FanCarrier and LowerBoardTray."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        dz = float(p.MechanismDZ)
        z_bot = 35.0
        z_top = 35.0 + dz
        # Compact inner rings (R=45..54) stay 100% clear of outer Pi4/Fan/U2D2/Adapter bays!
        lower = Part.makeCylinder(54.0, 3.5, App.Vector(0, 0, z_bot)).cut(
            Part.makeCylinder(45.0, 6.0, App.Vector(0, 0, z_bot - 1.0))
        )
        upper = Part.makeCylinder(54.0, 3.5, App.Vector(0, 0, z_top - 3.5)).cut(
            Part.makeCylinder(45.0, 6.0, App.Vector(0, 0, z_top - 4.5))
        )
        shape = lower.fuse(upper)
        # 3 stiff vertical pillars at 30, +150, -150 deg (100% clear of YawCassette at 0/180, Pi4 at 120, and LowerBoardTray at -120!)
        for ang in (30.0, 150.0, -150.0):
            pil = Part.makeBox(9.0, 12.0, z_top - z_bot, App.Vector(45.0, -6.0, z_bot))
            mat = App.Matrix(); mat.rotateZ(math.radians(ang))
            shape = shape.fuse(pil.transformGeometry(mat))
        # 3 bolt ears on bottom at (0, 120, 240) matching BodyLower; 3 bolt ears on TOP at (0, 150, -150) right on top of pillars (100% clear of 120° Fan & -120° Adapter!)
        for ang in (0.0, 120.0, 240.0):
            a = math.radians(ang)
            ca, sa = math.cos(a), math.sin(a)
            mat = App.Matrix(); mat.rotateZ(a)
            tab_b = Part.makeBox(12.0, 11.0, 3.5, App.Vector(50.0, -5.5, z_bot)).transformGeometry(mat)
            ear_b = Part.makeCylinder(5.5, 3.5, App.Vector(61.0 * ca, 61.0 * sa, z_bot))
            shape = shape.fuse(tab_b).fuse(ear_b)
            shape = shape.cut(Part.makeCylinder(1.4, 8.0, App.Vector(61.0 * ca, 61.0 * sa, z_bot - 2.0)))
        for ang in (0.0, 150.0, -150.0):
            a = math.radians(ang)
            ca, sa = math.cos(a), math.sin(a)
            mat = App.Matrix(); mat.rotateZ(a)
            tab_t = Part.makeBox(12.0, 11.0, 3.5, App.Vector(50.0, -5.5, z_top - 3.5)).transformGeometry(mat)
            ear_t = Part.makeCylinder(5.5, 3.5, App.Vector(61.0 * ca, 61.0 * sa, z_top - 3.5))
            shape = shape.fuse(tab_t).fuse(ear_t)
            shape = shape.cut(Part.makeCylinder(1.4, 8.0, App.Vector(61.0 * ca, 61.0 * sa, z_top - 5.0)))
            shape = shape.cut(hex_prism(App.Vector(61.0 * ca, 61.0 * sa, z_top - 3.6), App.Vector(0, 0, 1), 5.2, 2.2))
        # Clean radial fan + Pi4 USB-A port clearance notch in upper ring at 120 deg
        notch_r = Part.makeBox(25.0, 62.0, 10.0, App.Vector(46.2, -16.0, z_top - 5.0))
        mat_nr = App.Matrix(); mat_nr.rotateZ(math.radians(120.0))
        shape = shape.cut(notch_r.transformGeometry(mat_nr))
        # Crossbar bosses at X=±48, Y=0, Z=z_bot for replaceable YawMotorCassette (seats on top Z=38.5!)
        for sx in (-1, 1):
            pt = App.Vector(sx * 48.0, 0.0, z_bot)
            shape = shape.fuse(Part.makeCylinder(5.0, 3.5, pt))
            shape = shape.cut(Part.makeCylinder(1.4, 6.0, pt - App.Vector(0, 0, 1.0)))
            shape = shape.cut(hex_prism(pt - App.Vector(0, 0, 0.1), App.Vector(0, 0, 1), 5.2, 2.2))
        # Clean lower ring mounting pads at +120 deg (Pi4FanCarrier), -120 deg (LowerBoardTray), and -35 deg (ServoHubMount) at Z=z_bot..z_bot+3.5
        for ang in (120.0, -120.0, -35.0):
            a = math.radians(ang)
            mat = App.Matrix(); mat.rotateZ(a)
            n = App.Vector(math.cos(a), math.sin(a), 0)
            t = App.Vector(-math.sin(a), math.cos(a), 0)
            pad = Part.makeBox(16.0, 32.0, 3.5, App.Vector(51.0, -16.0, z_bot)).transformGeometry(mat)
            shape = shape.fuse(pad)
            for ty in (-11.0, 11.0):
                hp = n * 61.0 + t * ty + App.Vector(0, 0, z_bot - 1.0)
                shape = shape.cut(Part.makeCylinder(1.4, 6.0, hp, App.Vector(0, 0, 1)))
        obj.Shape = _ensure_solid(shape.removeSplitter(), "BearingCarrierRiser")

    def dumps(self): return None
    def loads(self, s): pass


class YawMotorCassette:
    """Replaceable motor mount for user-selected FEETECH SCS0009 (A/0 published dims).
    Bolts cleanly ON TOP of BearingCarrierRiser at X=±48, Z=38.6 (zero overlap!)."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        clr = float(p.FitClearance)
        z_seat = 44.65
        bridge = Part.makeBox(104.0, 16.0, 3.0, App.Vector(-52.0, -8.0, z_seat - 3.0))
        # Step down cleanly to Z=38.6 (0.1mm above BearingCarrierRiser top Z=38.5 -> zero overlap!)
        for sx in (-1, 1):
            leg = Part.makeBox(10.0, 16.0, (z_seat - 3.0) - 38.6 + 0.5, App.Vector(sx * 48.0 - 5.0, -8.0, 38.6))
            bridge = bridge.fuse(leg)
            bridge = bridge.cut(Part.makeCylinder(1.4, 15.0, App.Vector(sx * 48.0, 0.0, 37.0)))
        slot = Part.makeBox(23.3 + 2 * clr, 12.1 + 2 * clr, 12.0, App.Vector(-5.95 - clr, -6.05 - clr, z_seat - 5.0))
        shape = bridge.cut(slot)
        for sy in (-1, 1):
            rail = Part.makeBox(44.0, 2.5, 7.0, App.Vector(-16.0, sy * (6.05 + clr) - (0 if sy > 0 else 2.5), z_seat - 3.0))
            shape = shape.fuse(rail)
        for ex in (-8.55, 19.95):
            shape = shape.cut(Part.makeCylinder(1.15, 10.0, App.Vector(ex, 0.0, z_seat - 6.0)))
        obj.Shape = _ensure_solid(shape.removeSplitter(), "YawMotorCassette")

    def dumps(self): return None
    def loads(self, s): pass


class MotorStructure:
    """Two-piece captured-slot + ear-bolted frame (Mainplate + Tricap) for all 6
    FEETECH SCS0009 head actuators in their TRUE physical orientation (per datasheet
    SCS0009 A/0 page 6):
      - Output shaft along radial -X (protruding inward from X = 45.0 to 41.8 mm)
      - 25.25 mm body height along radial +X (X = 45.0 .. 70.25 mm)
      - 23.2 mm body length & 32.5 mm ear span along vertical Z (shaft at Z = 69.1 + dz)
      - 12.1 mm body thickness along tangent Y (two servos per bay at Y = ±8.5 mm)
      - 12x real M2 ear mounting holes at exact 28.50 mm vertical pitch!"""

    def __init__(self, obj, kind):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.addProperty("App::PropertyString", "StructureKind", "Architecture").StructureKind = kind
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        dz = float(p.MechanismDZ)
        clr = float(p.FitClearance)
        w = 2.6
        # Exact SCS0009 datasheet A/0 orientation with shaft pointing inward (-X) at z_shaft = 69.1 + dz
        z_shaft = 69.1 + dz
        x_face = 45.0                                # front (top) face of servo; shaft extends inward to 41.8
        x_ear_front = x_face + 6.85                  # 51.85 mm: mounting ear front face (datasheet 6.85 mm from top)
        x_ear_back = x_ear_front + 1.6               # 53.45 mm: mounting ear rear face (1.6 mm thick)
        x_back = x_face + float(p.SCS0009Height)     # 70.25 mm: rear of servo case
        z_case_bot = z_shaft - 17.25 - clr           # 51.60 + dz
        z_case_top = z_shaft + 5.95 + clr            # 75.30 + dz
        z_ear_bot = z_shaft - 21.95 - clr            # 46.90 + dz (32.5 mm ear span)
        z_ear_top = z_shaft + 10.55 + clr            # 79.90 + dz
        z_hole_bot = z_shaft - 19.95                 # exact 28.50 mm ear screw pitch!
        z_hole_top = z_shaft + 8.55
        y_centers = (-8.5, 8.5)                      # two 12.1 mm servos side-by-side with 4.9 mm center web
        half_w = 8.5 + float(p.SCS0009Width) / 2.0 + clr  # 14.80 mm -> total inner width 29.6 mm
        split_z = z_shaft - 4.0                      # clean split plane between lower Mainplate & upper Tricap
        upper = obj.StructureKind == "Tricap"

        if upper:
            z = split_z + clr
            shape = Part.makeCylinder(41.5, 3.2, App.Vector(0, 0, z)).cut(
                Part.makeCylinder(36.0, 6.0, App.Vector(0, 0, z - 1.0))
            )
        else:
            z = 35.0 + dz
            shape = Part.makeCylinder(56.0, 3.2, App.Vector(0, 0, z)).cut(
                Part.makeCylinder(40.0, 6.0, App.Vector(0, 0, z - 1.0))
            )

        for angle in (180.0, 60.0, -60.0):
            # Mounting faceplate at X = x_ear_back .. x_ear_back + 3.0 (ears seat cleanly on front X=53.45!)
            x_plate = x_ear_back + 0.1               # 53.55 mm
            x_outer = x_back + clr + w               # 73.10 mm
            y0, y1 = -(half_w + w), (half_w + w)     # ±17.4 mm
            if upper:
                z_top_wall = z_ear_top + w
                # Upper ear-mounting bulkhead + side walls + top cap + rear wall (open front for shafts & ears!)
                front_wall = Part.makeBox(3.0, y1 - y0, z_top_wall - z, App.Vector(x_plate, y0, z))
                top_cap = Part.makeBox(x_outer - x_plate, y1 - y0, w, App.Vector(x_plate, y0, z_top_wall - w))
                back_wall = Part.makeBox(w, y1 - y0, z_top_wall - z, App.Vector(x_outer - w, y0, z))
                side_l = Part.makeBox(x_outer - x_plate, w, z_top_wall - z, App.Vector(x_plate, y0, z))
                side_r = Part.makeBox(x_outer - x_plate, w, z_top_wall - z, App.Vector(x_plate, y1 - w, z))
                # Narrow 4.4 mm center tie web passes cleanly inside the 4.9 mm gap between the two SCS0009 servos!
                tie = Part.makeBox(x_plate - 37.5, 4.4, 3.2, App.Vector(37.5, -2.2, z))
                pair = front_wall.multiFuse([top_cap, back_wall, side_l, side_r, tie])
            else:
                z_bot_wall = z_ear_bot - w
                front_wall = Part.makeBox(3.0, y1 - y0, split_z - z_bot_wall, App.Vector(x_plate, y0, z_bot_wall))
                bot_cap = Part.makeBox(x_outer - x_plate, y1 - y0, w, App.Vector(x_plate, y0, z_bot_wall))
                back_wall = Part.makeBox(w, y1 - y0, split_z - z_bot_wall, App.Vector(x_outer - w, y0, z_bot_wall))
                side_l = Part.makeBox(x_outer - x_plate, w, split_z - z_bot_wall, App.Vector(x_plate, y0, z_bot_wall))
                side_r = Part.makeBox(x_outer - x_plate, w, split_z - z_bot_wall, App.Vector(x_plate, y1 - w, z_bot_wall))
                # Stiff risers down to Mainplate base ring at Z = z
                leg_l = Part.makeBox(10.0, 7.0, z_bot_wall - z + 2.0, App.Vector(46.0, -14.0, z))
                leg_r = Part.makeBox(10.0, 7.0, z_bot_wall - z + 2.0, App.Vector(46.0, 7.0, z))
                pair = front_wall.multiFuse([bot_cap, back_wall, side_l, side_r, leg_l, leg_r])

            # Cut exact servo case slots through front bulkhead & rear pocket + M2 ear mounting holes (28.50 mm pitch!)
            for yc in y_centers:
                # Servo body cutout through the ear-mounting bulkhead (so 23.2x12.1 case slides cleanly through, ears stop on X=53.55!)
                pair = pair.cut(Part.makeBox(
                    x_back - x_face + 4.0,
                    float(p.SCS0009Width) + 2.0 * clr,
                    float(p.SCS0009Length) + 2.0 * clr,
                    App.Vector(x_plate - 2.0, yc - float(p.SCS0009Width) / 2.0 - clr, z_case_bot),
                ))
                # Real M2 mounting holes for upper & lower servo ears (exact 28.50 mm pitch!)
                for zh in (z_hole_bot, z_hole_top):
                    pair = pair.cut(Part.makeCylinder(1.05, 10.0, App.Vector(x_plate - 2.0, yc, zh), App.Vector(1, 0, 0)))
                # Rear 3-pin SC cable exit slot
                pair = pair.cut(Part.makeBox(w + 3.0, 7.0, 8.0, App.Vector(x_outer - w - 1.5, yc - 3.5, z_case_bot + 2.0)))

            # Two M2.5 clamping bosses joining Mainplate <-> Tricap at Y = ±20.5 mm
            for sy in (-20.5, 20.5):
                seat = z if upper else z_ear_bot - w
                h = 3.2 if upper else split_z - seat
                boss = Part.makeCylinder(3.8, h, App.Vector(x_plate + 4.0, sy, seat))
                bore = 1.4 if upper else 1.15
                boss = boss.cut(Part.makeCylinder(bore, 14.0, App.Vector(x_plate + 4.0, sy, split_z - 8.0)))
                pair = pair.fuse(boss)

            pair.rotate(App.Vector(), App.Vector(0, 0, 1), angle)
            shape = shape.fuse(pair)

        if not upper:
            for ang in (0.0, 150.0, -150.0):
                a = math.radians(ang)
                pt = App.Vector(61.0 * math.cos(a), 61.0 * math.sin(a), z)
                shape = shape.fuse(Part.makeCylinder(5.5, 3.2, pt))
                shape = shape.cut(Part.makeCylinder(1.4, 6.0, pt - App.Vector(0, 0, 1.0)))
            notch = Part.makeBox(25.0, 62.0, 10.0, App.Vector(46.2, -16.0, z - 2.0))
            mat_n = App.Matrix(); mat_n.rotateZ(math.radians(120.0))
            shape = shape.cut(notch.transformGeometry(mat_n))
        else:
            for sy in (-9.0, 9.0):
                pt = App.Vector(39.0, sy, z)
                shape = shape.fuse(Part.makeCylinder(4.2, 3.2, pt))
                shape = shape.cut(Part.makeCylinder(1.4, 6.0, pt - App.Vector(0, 0, 1.0)))
                shape = shape.cut(hex_prism(pt - App.Vector(0, 0, 0.1), App.Vector(0, 0, 1), 5.2, 2.2))

        obj.Shape = _ensure_solid(shape.removeSplitter(), f"Native{obj.StructureKind}")

    def dumps(self): return None
    def loads(self, s): pass


class NeckCarrier:
    """Native captured-joint head carrier with 6 source-axis M3x18 bores & bottom-access
    captive M3 hex nut slots, elevated by MechanismDZ so it seats FLUSH inside HeadRear
    (ZERO exposed stilts!)."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        dz = float(p.MechanismDZ)
        kdata = json.loads(p.KinematicsDataJSON)
        legs = kdata["legs"]

        bottom = 173.5 + dz
        plate_z = 187.4 + dz
        plate_t = 3.6
        post_top = 201.9 + dz

        cup = Part.makeCylinder(27.0, (plate_z + 0.5) - bottom, App.Vector(0, 0, bottom))
        cup = cup.cut(Part.makeBox(50.0, 100.0, 40.0, App.Vector(23.44, -50.0, bottom - 1.0)))
        axes_seen = set()
        for leg in legs:
            center, axis = joint_frame_elevated(leg, dz)
            key = (round(axis.x, 3), round(axis.y, 3))
            if key in axes_seen:
                continue
            axes_seen.add(key)
            pt = center + axis * 5.0
            tr = App.Vector(-axis.y, axis.x, 0)
            clip = Part.makeBox(100.0, 200.0, 40.0, App.Vector(-100.0, -100.0, bottom - 1.0 - pt.z))
            clip.Placement = App.Placement(pt, App.Rotation(axis, tr, App.Vector(0, 0, 1), "ZXY"))
            cup = cup.cut(clip)
        # Generous central cable bore (Ø22 mm) for CSI ribbon + Pico USB + 5V eye leads
        cup = cup.cut(Part.makeCylinder(11.0, 35.0, App.Vector(0, 0, bottom - 1.0)))

        plate = rounded_plate(-26.9, -51.68, 43.4, 103.36, 5.0, plate_z, plate_t)
        opening = rounded_plate(-15.0, -18.0, 28.0, 36.0, 4.0, plate_z - 1.0, 10.0)
        shape = cup.fuse(plate.cut(opening))

        # 4 head-mounting & HeadElectronicsTray posts (original locations, elevated cleanly!)
        for px, py in ((-18.0, -26.0), (-18.0, 26.0), (13.0, -44.0), (13.0, 44.0)):
            post = Part.makeCylinder(3.4, post_top - plate_z, App.Vector(px, py, plate_z))
            shape = shape.fuse(post)
            shape = shape.cut(Part.makeCylinder(1.25, post_top - plate_z + 2.0, App.Vector(px, py, plate_z + 0.5)))

        # 6 upper ball-joint M3x18 bores + bottom-insertable M3 captive hex nut slots
        for leg in legs:
            center, axis = joint_frame_elevated(leg, dz)
            shape = shape.cut(Part.makeCylinder(1.65, 22.0, center - axis * 4.0, axis))
            nut_pt = center + axis * 11.0
            shape = shape.cut(hex_prism(nut_pt, axis, 5.7, 2.6))
            tr = App.Vector(-axis.y, axis.x, 0)
            rot = App.Rotation(axis, tr, App.Vector(0, 0, 1), "ZXY")
            w_slot = 5.7 * 2.0 / math.sqrt(3.0) + 0.15
            slot = Part.makeBox(2.6, w_slot, center.z - bottom + 0.5, App.Vector(0.0, -w_slot / 2.0, bottom - 0.2 - center.z))
            slot.Placement = App.Placement(nut_pt, rot)
            shape = shape.cut(slot)

        obj.Shape = _ensure_solid(shape.removeSplitter(), "NativeNeckCarrier")

    def dumps(self): return None
    def loads(self, s): pass


class SpeakerCradle:
    """Rigid baffled cradle holding the Visaton FRS 5 X (60mm lug pitch, Ø52.5 frame)
    centered inside the Tricap ring, facing forward (+X), clear of ALL 6 moving arms/rods."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        dz = float(p.MechanismDZ)
        z_ring = 65.1 + dz + float(p.FitClearance) + 3.2
        z_spk = z_ring + 38.0  # centered nicely above Tricap ring, clear of all 6 swept arms & rods!
        x_face = 18.0  # speaker front flange plane (magnet extends back to X = -15.5)

        # Base flange bolted to NativeTricap front ears at X=39, Y=±9
        foot = rounded_plate(18.0, -14.0, 26.0, 28.0, 3.0, z_ring, 3.2)
        for sy in (-9.0, 9.0):
            foot = foot.cut(Part.makeCylinder(1.4, 6.0, App.Vector(39.0, sy, z_ring - 1.0)))
        # Vertical acoustic front baffle ring at X = x_face..x_face+3.2 with Ø46mm sound opening
        baffle = Part.makeBox(3.2, 54.0, 74.0, App.Vector(x_face, -27.0, z_spk - 37.0))
        baffle = baffle.cut(Part.makeCylinder(23.5, 8.0, App.Vector(x_face - 2.0, 0.0, z_spk), App.Vector(1, 0, 0)))
        # Stiff riser webs linking foot to baffle (overlapping into both foot and baffle cleanly)
        for sy in (-13.0, 9.8):
            web = Part.makeBox(18.0, 3.2, (z_spk - 28.0) - z_ring, App.Vector(x_face, sy, z_ring))
            foot = foot.fuse(web)
        shape = foot.fuse(baffle)
        # M4 mounting holes + captive nut pockets at Z = z_spk ± 30 mm (Visaton 60 mm lug pitch)
        for sz in (-30.0, 30.0):
            pt = App.Vector(x_face - 1.0, 0.0, z_spk + sz)
            shape = shape.cut(Part.makeCylinder(2.15, 8.0, pt, App.Vector(1, 0, 0)))
            shape = shape.cut(hex_prism(App.Vector(x_face + 1.4, 0.0, z_spk + sz), App.Vector(1, 0, 0), 7.2, 2.4))
        obj.Shape = _ensure_solid(shape.removeSplitter(), "NativeSpeakerCradle")

    def dumps(self): return None
    def loads(self, s): pass


class Pi4FanCarrier:
    """Internal structural vertical carrier for Raspberry Pi 4 + Official Case Fan
    mounted cleanly ON TOP of BearingCarrierRiser lower pad at +120 deg (Z=38.6).
    Positioned at R_pcb=77.5, Z_c=92.0 so Pi4 + Heatsink + Fan have generous clearance
    to BearingCarrierRiser, NativeMainplate, and the outer body shell!"""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        # Local frame before +120 deg Z transformGeometry:
        # Pi 4 PCB at R_pcb = 73.6, Y=-40.0..+45.0 -> exact official asymmetric holes (3.5mm from -40.0 edge) at dy = -36.5 & +21.5 mm!
        r_pcb = 73.6
        z_c = 76.0
        plate = Part.makeBox(3.0, 66.0, 58.0, App.Vector(r_pcb + 2.0, -40.0, z_c - 29.0))
        plate = plate.cut(Part.makeBox(6.0, 26.0, 26.0, App.Vector(r_pcb + 0.5, -13.0, z_c - 13.0)))
        foot = Part.makeBox(21.1, 30.0, 3.5, App.Vector(55.5, -15.0, 38.6))
        for sy in (-11.0, 11.0):
            col = Part.makeBox(3.0, 7.0, (z_c - 29.0) - 38.6 + 4.0, App.Vector(r_pcb + 2.0, sy - 3.5, 38.6))
            plate = plate.fuse(col)
            foot = foot.cut(Part.makeCylinder(1.4, 8.0, App.Vector(61.0, sy, 37.0)))
        plate = plate.fuse(foot)
        for dy in (-36.5, 21.5):
            for dz_h in (-24.5, 24.5):
                pt = App.Vector(r_pcb + 0.1, dy, z_c + dz_h)
                plate = plate.fuse(Part.makeCylinder(3.0, 2.2, pt, App.Vector(1, 0, 0)))
                plate = plate.cut(Part.makeCylinder(1.4, 8.0, pt - App.Vector(1.0, 0, 0), App.Vector(1, 0, 0)))
                plate = plate.cut(hex_prism(pt + App.Vector(2.8, 0, 0), App.Vector(1, 0, 0), 5.2, 2.4))
        # FanShroud mounting tabs strictly at Z = z_c + 29.0 (ABOVE Pi4 PCB top edge Z = z_c + 28 -> ZERO PCB overlap!)
        for sy in (-15.0, 15.0):
            tab = Part.makeBox(16.0, 8.0, 3.5, App.Vector(r_pcb - 12.0, sy - 4.0, z_c + 29.0))
            plate = plate.fuse(tab)
            plate = plate.cut(Part.makeCylinder(1.15, 8.0, App.Vector(r_pcb - 8.0, sy, z_c + 27.0), App.Vector(0, 0, 1)))
        mat = App.Matrix(); mat.rotateZ(math.radians(120.0))
        obj.Shape = _ensure_solid(plate.transformGeometry(mat).removeSplitter(), "Pi4FanCarrier")

    def dumps(self): return None
    def loads(self, s): pass


class FanShroud:
    """Captive parametric shroud holding the Official 25x25x10 Pi 4 Case Fan at R=52.5..62.5,
    Z=63.5..88.5 (clear of notched NativeMainplate, BearingCarrierRiser, and ALL 6 moving arms/rods!)."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        clr = float(p.FitClearance)
        fs = float(p.FanSize) + 2.0 * clr
        fd = float(p.FanDepth) + 2.0 * clr
        r_pcb = 73.6
        z_c = 76.0
        r_fan_in = r_pcb - 14.0 - fd
        shroud = Part.makeBox(fd + 3.0, fs + 4.4, fs + 4.4, App.Vector(r_fan_in - 1.5, -(fs + 4.4) / 2.0, z_c - (fs + 4.4) / 2.0))
        pocket = Part.makeBox(fd, fs, fs, App.Vector(r_fan_in, -fs / 2.0, z_c - fs / 2.0))
        bore = Part.makeCylinder(11.5, fd + 8.0, App.Vector(r_fan_in - 3.0, 0.0, z_c), App.Vector(1, 0, 0))
        shroud = shroud.cut(pocket).cut(bore)
        z_top_sh = z_c + (fs + 4.4) / 2.0
        for sy in (-15.0, 15.0):
            riser = Part.makeBox(4.0, 8.0, (z_c + 35.7) - (z_top_sh - 1.0), App.Vector(r_fan_in, sy - 4.0, z_top_sh - 1.0))
            wing = Part.makeBox((r_pcb - 3.0) - r_fan_in, 8.0, 3.0, App.Vector(r_fan_in, sy - 4.0, z_c + 32.7))
            shroud = shroud.fuse(riser).fuse(wing)
            shroud = shroud.cut(Part.makeCylinder(1.15, 8.0, App.Vector(r_pcb - 8.0, sy, z_c + 30.0), App.Vector(0, 0, 1)))
        mat = App.Matrix(); mat.rotateZ(math.radians(120.0))
        obj.Shape = _ensure_solid(shroud.transformGeometry(mat).removeSplitter(), "NativeFanShroud")

    def dumps(self): return None
    def loads(self, s): pass


class LowerBoardTray:
    """Compact internal power & servo-driver bracket at -120 deg bolted cleanly ON TOP of
    BearingCarrierRiser lower pad (Z=38.6). Holds:
      1) Waveshare Bus Servo Adapter (A) (42x33 mm, exact 37x28 mm M2.5 standoffs)
      2) Buck 1: RPishop TIB055 (TI TPS40057 fixed 5V 5A Pi 4 logic buck, 45x30x15 mm, ~EUR 5.10)"""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        clr = float(p.FitClearance)
        tray = Part.makeBox(3.0, 54.0, 72.0, App.Vector(78.5, -27.0, 38.6))
        foot = Part.makeBox(26.0, 30.0, 3.5, App.Vector(55.5, -15.0, 38.6))
        for sy in (-11.0, 11.0):
            foot = foot.cut(Part.makeCylinder(1.4, 8.0, App.Vector(61.0, sy, 37.0)))
        tray = tray.fuse(foot)
        # 4 M2.5 standoffs for Waveshare Bus Servo Adapter (A) at EXACT official 37.0 x 28.0 mm hole spacing!
        for dy in (-18.5, 18.5):
            for dz_h in (79.0, 107.0):
                pt = App.Vector(75.8, dy, dz_h)
                tray = tray.fuse(Part.makeCylinder(3.0, 3.2, pt, App.Vector(1, 0, 0)))
                tray = tray.cut(Part.makeCylinder(1.25, 8.0, pt - App.Vector(1.0, 0, 0), App.Vector(1, 0, 0)))

        # Buck 1 cradle: RPishop TIB055 (TI TPS40057 fixed 5V 5A, 45x30x15 mm) at Y=-22.5..+22.5, Z=43.0..73.0
        w, h, d = float(p.Buck5VWidth), float(p.Buck5VHeight), float(p.Buck5VDepth)
        wall = 2.0
        gap = clr + 0.05
        y0, z0 = -w / 2.0, 43.0
        outer = Part.makeBox(d + gap + 1.0, w + 2 * (wall + gap), h + 2 * (wall + gap),
                             App.Vector(78.5 - d - gap - 0.5, y0 - wall - gap, z0 - wall - gap))
        inner = Part.makeBox(d + gap + 4.0, w + 2 * gap, h + 2 * gap,
                             App.Vector(78.5 - d - gap - 3.0, y0 - gap, z0 - gap))
        wire_slot = Part.makeBox(d + gap + 4.0, w - 8.0, h + 2 * (wall + gap) + 4.0,
                                 App.Vector(78.5 - d - gap - 3.0, y0 + 4.0, z0 - wall - gap - 2.0))
        tray = tray.fuse(outer.cut(inner).cut(wire_slot))

        mat = App.Matrix(); mat.rotateZ(math.radians(-120.0))
        obj.Shape = _ensure_solid(tray.transformGeometry(mat).removeSplitter(), "LowerBoardTray")

    def dumps(self): return None
    def loads(self, s): pass


class ServoHubMount:
    """Internal torso bracket at -35 deg bolted cleanly ON TOP of BearingCarrierRiser
    lower pad (Z=38.6). Holds:
      1) 8-Port 5264-3P Passive Serial Bus Servo Hub (44x21x14 mm) directly under 6 head servos
      2) Buck 2: Hobbywing 5A UBEC (6.0V 5A/15A peak, 50x17x10 mm, ~EUR 11.59) right below hub!"""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        clr = float(p.FitClearance)
        hl, hw, hd = float(p.ServoHubLen), float(p.ServoHubWid), float(p.ServoHubDepth)
        bw, bh, bd = float(p.Buck6VWidth), float(p.Buck6VHeight), float(p.Buck6VDepth)
        gap = clr + 0.05
        wall = 2.0
        plate_w = max(hl, bw) + 6.0
        # Bottom: Buck 2 (Hobbywing 5A UBEC 6.0V, 50 wide x 10 tall x 17 deep) at Z=42.2..52.2
        tray = Part.makeBox(3.0, plate_w, 37.4, App.Vector(76.5, -plate_w / 2.0, 38.6))
        foot = Part.makeBox(24.0, 30.0, 3.5, App.Vector(55.5, -15.0, 38.6))
        for sy in (-11.0, 11.0):
            foot = foot.cut(Part.makeCylinder(1.4, 8.0, App.Vector(61.0, sy, 37.0)))
        tray = tray.fuse(foot)

        def add_open_cradle(base_sh, z0, w, h, d):
            outer = Part.makeBox(d + gap + 1.0, w + 2 * (wall + gap), h + 2 * (wall + gap),
                                 App.Vector(76.5 - d - gap - 0.5, -w / 2.0 - wall - gap, z0 - wall - gap))
            inner = Part.makeBox(d + gap + 4.0, w + 2 * gap, h + 2 * gap,
                                 App.Vector(76.5 - d - gap - 3.0, -w / 2.0 - gap, z0 - gap))
            slot = Part.makeBox(d + gap + 4.0, w - 8.0, h + 2 * (wall + gap) + 4.0,
                                App.Vector(76.5 - d - gap - 3.0, -(w - 8.0) / 2.0, z0 - wall - gap - 2.0))
            return base_sh.fuse(outer.cut(inner).cut(slot))

        tray = add_open_cradle(tray, 42.2, bw, bd, bh)
        # Top: 8-Port 5264-3P Servo Bus Hub (44 wide x 21 tall x 14 deep) at Z=54.8..75.8 (strictly below Mainplate!)
        tray = add_open_cradle(tray, 54.8, hl, hw, hd)

        mat = App.Matrix(); mat.rotateZ(math.radians(-35.0))
        obj.Shape = _ensure_solid(tray.transformGeometry(mat).removeSplitter(), "ServoHubMount")

    def dumps(self): return None
    def loads(self, s): pass


class HeadIMUMount:
    """Compact, ultra-lightweight horizontal IMU bridge bolted cleanly ON TOP of the 2 rear
    NativeNeckCarrier posts (-18, ±26) at Z = 201.9 + MechanismDZ + 0.1.
    Seats GY-521 (MPU-6050, I2C 0x68) DEAD-LEVEL HORIZONTALLY (Z-normal = +Z) on 2x M3
    standoffs (15.5 mm spacing, micro-slotted 15.0..15.5 mm for batch tolerance) + subtle
    U-shaped edge guide rails, strictly clear of the front Ø22 mm neck cable bore (X < -11)."""

    def __init__(self, obj):
        obj.addProperty("App::PropertyLink", "Params", "Master")
        obj.Proxy = self

    def execute(self, obj):
        p = obj.Params or _params(obj)
        dz = float(p.MechanismDZ)
        clr = float(p.FitClearance)
        imu_l = float(p.IMULength)
        imu_w = float(p.IMUWidth)
        imu_pitch = float(p.IMUHolePitch)

        z_post = 201.9 + dz
        z_base = z_post + 0.1
        t_base = 2.9
        z_seat = z_base + t_base + 3.2  # z_post + 6.2 (6.1 mm total depth for M3x6 screws)

        # Keep entire mount strictly behind X = -11.0 mm (front Ø22 mm cable bore X=-11..+11, Y=-11..+11)
        x_pcb_front = -12.3
        x_pcb_back = x_pcb_front - imu_w
        x_hole = x_pcb_back + 3.0
        y_hole = imu_pitch / 2.0

        gap = clr + 0.15
        rail_t = 1.8
        y_in = imu_l / 2.0 + gap
        y_out = y_in + rail_t
        x_in_back = x_pcb_back - gap
        x_out_back = x_in_back - rail_t

        # 1. Horizontal bridge spanning rear NeckCarrier posts (-18, ±26), X = -23.4..-12.6
        bridge = rounded_plate(-23.4, -31.0, 10.8, 62.0, 4.5, z_base, t_base)
        # 2. Central horizontal IMU deck (X = x_out_back .. -12.0, Y = -y_out .. +y_out, flat bottom z_base)
        deck = Part.makeBox(-12.0 - x_out_back, 2.0 * y_out, t_base, App.Vector(x_out_back, -y_out, z_base))
        shape = bridge.fuse(deck)

        # Central weight-relief & under-board ventilation window
        win_x0 = x_hole + 3.4
        win_x1 = -14.2
        if win_x1 - win_x0 > 2.5:
            shape = shape.cut(Part.makeBox(win_x1 - win_x0, 10.0, t_base + 2.0,
                                           App.Vector(win_x0, -5.0, z_base - 1.0)))

        # 3. Subtle U-shaped edge guide rails (left, right, rear; open +X front for I2C wires)
        h_rail = (z_seat + 1.8) - z_base
        rail_x_len = (x_pcb_front - 2.5) - x_out_back
        rail_l = Part.makeBox(rail_x_len, rail_t, h_rail, App.Vector(x_out_back, -y_out, z_base))
        rail_r = Part.makeBox(rail_x_len, rail_t, h_rail, App.Vector(x_out_back, y_in, z_base))
        rail_b = Part.makeBox(rail_t, 2.0 * y_out, h_rail, App.Vector(x_out_back, -y_out, z_base))
        shape = shape.fuse(rail_l).fuse(rail_r).fuse(rail_b)

        # 4. Two dead-level M3 standoffs (15.5 mm spacing, micro-slotted 15.0..15.5 mm for batch tolerance)
        for sgn in (-1.0, 1.0):
            yh = sgn * y_hole
            yh_in = sgn * (y_hole - 0.25)
            boss = Part.makeCylinder(2.8, z_seat - z_base, App.Vector(x_hole, yh, z_base))
            boss_in = Part.makeCylinder(2.8, z_seat - z_base, App.Vector(x_hole, yh_in, z_base))
            shape = shape.fuse(boss).fuse(boss_in)

        # 5. Rear NeckCarrier M2.5 mounting holes at (-18, ±26)
        for py in (-26.0, 26.0):
            shape = shape.cut(Part.makeCylinder(1.4, t_base + 4.0, App.Vector(-18.0, py, z_base - 1.0)))

        # 6. Coaxial M3 pilot/clearance bores through standoffs & base (15.0..15.5 mm micro-slot)
        for sgn in (-1.0, 1.0):
            yh = sgn * y_hole
            yh_in = sgn * (y_hole - 0.25)
            y_lo = min(yh, yh_in)
            bore_a = Part.makeCylinder(1.42, (z_seat - z_base) + 4.0, App.Vector(x_hole, yh, z_base - 1.0))
            bore_b = Part.makeCylinder(1.42, (z_seat - z_base) + 4.0, App.Vector(x_hole, yh_in, z_base - 1.0))
            slot_box = Part.makeBox(2.84, abs(yh - yh_in), (z_seat - z_base) + 4.0,
                                    App.Vector(x_hole - 1.42, y_lo, z_base - 1.0))
            shape = shape.cut(bore_a.fuse(bore_b).fuse(slot_box))

        obj.Shape = _ensure_solid(shape.removeSplitter(), "HeadIMUMount")

    def dumps(self): return None
    def loads(self, s): pass
