"""Native two-shell 1:1 head, with six replaceable Stewart spacers.

In the FreeCAD GUI call build() and publish(doc, Gui). The printed parts are
in their unloaded state. The seam is X=0, nose +X, upper joint plane parallel
to XY. Purchased parts do not scale with the shell.
"""

import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import FreeCAD as App
import MeshPart
import Part
import Sketcher

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cad_v2.mechanism import joint_frame_elevated
from cad_v2.optimize_layout import PROFILES

OUT_DIR = ROOT / "outputs/cad/head-parametric"
FCSTD_PATH = OUT_DIR / "head-assembly.FCStd"
SPECS_PATH = ROOT / "cad_v2/hardware_specs.json"
V = App.Vector
C = Sketcher.Constraint

# Printed prototype's full-size YZ stations: X, half-width, Z centre,
# half-height, corner radius. Both halves terminate on the same hard stop.
REAR = (
    (-81.368, 25.094,  2.034, 11.962,  7.086),
    (-79.650, 44.954,  1.298, 23.684, 14.030),
    (-74.400, 62.030,  0.602, 34.752, 20.588),
    (-63.420, 75.868, -0.018, 44.618, 26.432),
    (-47.192, 84.164, -0.442, 51.362, 30.428),
    (-23.842, 88.982, -0.736, 56.024, 33.190),
    (  0.000, 90.566, -0.868, 58.138, 34.442),
)
FRONT = (
    REAR[-1],
    ( 7.000, 88.998, -0.810, 57.216, 33.896),
    (14.400, 84.700, -0.624, 54.248, 32.138),
    (21.200, 75.576, -0.210, 47.680, 28.246),
    (25.800, 61.008,  0.446, 37.232, 22.056),
    (28.324, 33.634,  1.616, 18.608, 11.024),
)
# Offset in X as well as radially where the dome turns towards the end cap.
# An all-radial subtraction thins the shell in proportion to its slope.
REAR_INSETS = ((1.08, .65), (1.06, .70), (.93, .80), (.66, .94),
               (.39, 1.02), (.18, 1.04), (0, 1.01))
FRONT_INSETS = ((0, 1.01), (-.30, 1.04), (-.65, 1.02), (-.95, .94), (-1.12, 1.0))
FLATS = (("Rear", 180), ("Left", 60), ("Right", -60))
MOUTH_ROWS = (5, 8, 9, 8, 5)
VENT_ROWS = (7, 10, 13, 14, 15, 16, 15, 14, 13, 10, 7)


def _build_params(doc):
    specs = json.loads(SPECS_PATH.read_text())["components"]
    ball = specs["HW_UpperRodBall"]
    screw = specs["HW_HeadM3Screws"]
    nut = specs["HW_HeadM3Nut"]
    imu = specs["HW_IMU_GY521"]
    stack, width, height = specs["HW_MAX7219_32x32"]["dimensions_mm"]
    if width != height:
        raise ValueError("This socket requires a square matrix")
    center, axis = joint_frame_elevated(PROFILES["legs"][0], 0)
    p = doc.addObject("App::VarSet", "Params")

    def prop(group, name, value, kind="Length", tip=""):
        p.addProperty("App::Property" + kind, name, group, tip)
        if isinstance(value, str):
            p.setExpression(name, value)
        else:
            setattr(p, name, value)

    p.addProperty("App::PropertyIntegerConstraint", "FitState", "Assembly",
                  "Geometric flex preview: 0 = free for print, 1 = seated, 2 = pressed for insertion")
    p.FitState = (0, 0, 2, 1)
    prop("Shell", "ScaleFactor", 1.0, "Float", "1.0 = full size; not a slicer scale")
    prop("Shell", "Wall", 2.4)
    prop("Shell", "LipClearance", .40)
    prop("Shell", "LipThickness", 2.4)
    prop("Shell", "LipDepth", 11.0)
    prop("Grilles", "MouthCenterZ", -32.0, "Distance")
    prop("Grilles", "MouthPitch", 4.2)
    prop("Grilles", "MouthDiameter", 2.7)
    prop("Grilles", "VentPitch", 8.1)
    prop("Grilles", "VentDiameter", 5.6)
    prop("CheekLatches", "SpringThickness", 2.0)
    prop("CheekLatches", "SpringHeight", 16.0)
    prop("CheekLatches", "SlotHeight", 22.0)
    prop("CheekLatches", "SpringLengthRear", 28.0)
    prop("CheekLatches", "ToothBackX", 5.2)
    prop("CheekLatches", "OutwardPreload", .60)
    prop("CheekLatches", "WedgeAngle", 30.0, "Angle")
    prop("CheekLatches", "BeamY", "86 mm * ScaleFactor - Wall - LipClearance")
    prop("CheekLatches", "ButtonY", "87.65 mm * ScaleFactor - 0.2 mm")
    prop("CheekLatches", "SpringTipX", "LipDepth * ScaleFactor")
    prop("Assembly", "CheekDeflection",
         "FitState == 0 ? 0 mm : (FitState == 1 ? OutwardPreload : ButtonY - BeamY - 0.25 mm)")

    prop("Eyes", "EyeOffsetY", 37.0)
    prop("Eyes", "EyeRimOuterR", 24.5)
    prop("Eyes", "EyeRimInnerR", 19.5)
    prop("Eyes", "EyeOpeningR", 15.0)
    prop("Eyes", "EyeBridgeHalfH", 3.5)
    prop("Eyes", "EyeRimFrontX", "32.8 mm * ScaleFactor")
    prop("Eyes", "EyeFloorX", "EyeRimFrontX - 2 mm")
    prop("Eyes", "MatrixFrontSeatX", "EyeFloorX - 1.4 mm")
    prop("Eyes", "MatrixSize", width)
    prop("Eyes", "MatrixClearance", .25, tip="Print allowance on each edge")
    prop("Eyes", "MatrixStackDepth", stack, tip="Measure front face to bare PCB edge at clips")
    prop("Eyes", "MatrixSocketDepth", 7.4)
    prop("Eyes", "MatrixSocketWall", 2.6)
    prop("Eyes", "MatrixClipThick", 1.7)
    prop("Eyes", "MatrixClipWidth", 12.0)
    prop("Eyes", "MatrixClipTravel", .80, tip="Outward deflection per leaf during insertion")
    prop("Eyes", "MatrixClipPreload", .30)
    prop("Eyes", "MatrixClipWedgeAngle", 30.0, "Angle")
    prop("Assembly", "ClipDeflection",
         "FitState == 0 ? 0 mm : (FitState == 1 ? MatrixClipPreload : MatrixClipTravel + 0.15 mm)")

    prop("Neck", "NeckCenterX", -22.5, "Distance")
    prop("Neck", "NeckLift", 8.0, tip="Raise the shell, not the linkage or its pivot")
    prop("Neck", "NeckBoltZ", "-59.006 mm * ScaleFactor - 9.394 mm - NeckLift", "Distance")
    prop("Neck", "NeckBottomZ", "NeckBoltZ - 4.8 mm", "Distance")
    prop("Neck", "NeckFlatDist", 23.0)
    prop("Neck", "NeckCableBoreR", 11.0)
    prop("Neck", "RodPairHalfPitch", abs(center.dot(V(-axis.y, axis.x, 0))))
    prop("Neck", "RodBallStation", -center.dot(axis))
    prop("Neck", "RodBoltHoleR", screw["nominal_diameter_mm"] / 2 + .20)
    prop("Neck", "NutLand", 4.8, tip="Distance from flat to first wall of nut slot")
    prop("Neck", "NutAF", nut["across_flats_mm"])
    prop("Neck", "NutSlotDepth", nut["thickness_mm"] + .40)
    prop("Neck", "NutClearance", .15)
    prop("Neck", "BoltDepth", 10.5, tip="Blind screw relief beyond nut, isolated from wires")
    prop("RodEnds", "BallInboard", ball["center_to_inboard_face_mm"],
         tip="Measure from ball centre to face against spacer, not half the width")
    prop("RodEnds", "BallOutboard", ball["center_to_outboard_face_mm"],
         tip="Measure from ball centre to screw seat")
    prop("RodEnds", "SpacerThickness", "RodBallStation - NeckFlatDist - BallInboard")
    prop("RodEnds", "SpacerOD", 5.5)

    prop("IMU", "IMUCenterX", "-22 mm * ScaleFactor", "Distance")
    prop("IMU", "IMUCenterY", "41 mm * ScaleFactor", "Distance")
    prop("IMU", "IMUDeckZ", "-49.5 mm * ScaleFactor", "Distance")
    prop("IMU", "IMUStandOff", 2.4)
    prop("IMU", "IMUTopZ", "IMUDeckZ + IMUStandOff", "Distance")
    prop("IMU", "IMUHolePitch", imu["hole_pattern_mm"]["pitch_mm"],
         tip="Measure between the two edge holes; IMUCenter is their midpoint")
    prop("IMU", "IMUHoleR", (screw["nominal_diameter_mm"] - screw["pitch_mm"]) / 2)
    prop("IMU", "IMUPilotDepth", screw["imu_length_mm"] - imu["pcb_thickness_mm"] + .8)
    doc.recompute()
    return p


def _origin(body, name):
    return next(o for o in body.Origin.OriginFeatures if name in o.Name)


def _sketch(body, name, plane="YZ", offset="0 mm"):
    sk = body.newObject("Sketcher::SketchObject", "Sk_" + name)
    sk.AttachmentSupport = [(_origin(body, plane + "_Plane"), "")]
    sk.MapMode = "FlatFace"
    sk.setExpression(".AttachmentOffset.Base.z", offset)
    return sk


def _dim(sk, kind, i, point, expr):
    if expr == "0 mm":
        sk.addConstraint(C("PointOnObject", i, point, -2 if kind == "DistanceX" else -1))
        return
    value = float(sk.evalExpression(expr))
    idx = sk.addConstraint(C(kind, -1, 1, i, point, value))
    sk.setExpression(f"Constraints[{idx}]", expr)


def _polygon(sk, points):
    """Coincident closed wire, with one geometric constraint per shared ordinate."""
    seed = [V(float(sk.evalExpression(x)), float(sk.evalExpression(y)), 0) for x, y in points]
    lines = [sk.addGeometry(Part.LineSegment(a, b)) for a, b in zip(seed, seed[1:] + seed[:1])]
    for i, (x, y) in enumerate(points):
        prev, cur = lines[i - 1], lines[i]
        sk.addConstraint(C("Coincident", prev, 2, cur, 1))
        if x == points[i - 1][0]:
            sk.addConstraint(C("Vertical", prev))
        else:
            _dim(sk, "DistanceX", cur, 1, x)
        if y == points[i - 1][1]:
            sk.addConstraint(C("Horizontal", prev))
        else:
            _dim(sk, "DistanceY", cur, 1, y)


def _rect(sk, x0, x1, y0, y1):
    _polygon(sk, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def _circle(sk, x, y, radius):
    cx, cy, r = (float(sk.evalExpression(e)) for e in (x, y, radius))
    i = sk.addGeometry(Part.Circle(V(cx, cy, 0), V(0, 0, 1), r))
    _dim(sk, "DistanceX", i, 3, x)
    _dim(sk, "DistanceY", i, 3, y)
    idx = sk.addConstraint(C("Radius", i, r))
    sk.setExpression(f"Constraints[{idx}]", radius)


def _feature(body, sk, name, length, *, cut=False, reverse=False, symmetric=False):
    kind = "Pocket" if cut else "Pad"
    feat = body.newObject("PartDesign::" + kind, kind + "_" + name)
    feat.Profile = sk
    if symmetric:
        feat.SideType = "Symmetric"
    if reverse:
        feat.Reversed = True
    feat.setExpression("Length", length)
    return feat


def _mirror(body, feature, name):
    mirror = body.newObject("PartDesign::Mirrored", "Mirror_" + name)
    mirror.Originals = [feature]
    mirror.MirrorPlane = (_origin(body, "XZ_Plane"), [""])
    body.Tip = mirror


def _station(body, name, dims, x, inset):
    sk = _sketch(body, name, offset=x)
    _, ry, zm, rz, cr = dims
    half = f"({rz} mm * Params.ScaleFactor - ({inset}))"
    width = f"{ry} mm * Params.ScaleFactor - ({inset})"
    top = f"{zm} mm * Params.ScaleFactor + {half}"
    bottom = f"{zm} mm * Params.ScaleFactor - {half}"
    radius = f"{cr} mm * Params.ScaleFactor - ({inset})"
    w, t, b, r = (float(sk.evalExpression(e)) for e in (width, top, bottom, radius))
    sk.addGeometry([
        Part.LineSegment(V(-w + r, t), V(w - r, t)),
        Part.LineSegment(V(w, t - r), V(w, b + r)),
        Part.LineSegment(V(w - r, b), V(-w + r, b)),
        Part.LineSegment(V(-w, b + r), V(-w, t - r)),
    ])
    for u, v, quarter in ((w-r, t-r, 0), (w-r, b+r, -1), (-w+r, b+r, 2), (-w+r, t-r, 1)):
        circle = Part.Circle(V(u, v, 0), V(0, 0, 1), r)
        sk.addGeometry(Part.ArcOfCircle(circle, quarter * math.pi / 2, (quarter+1) * math.pi / 2))
    for i in range(4):
        sk.addConstraint(C("Horizontal" if i % 2 == 0 else "Vertical", i))
        sk.addConstraint(C("Tangent", i, 2, 4+i, 2))
        sk.addConstraint(C("Tangent", 4+i, 1, (i+1) % 4, 1))
        if i:
            sk.addConstraint(C("Equal", 4, 4+i))
    idx = sk.addConstraint(C("Radius", 4, r))
    sk.setExpression(f"Constraints[{idx}]", radius)
    _dim(sk, "DistanceX", 1, 1, width)
    _dim(sk, "DistanceX", 3, 1, f"-({width})")
    _dim(sk, "DistanceY", 0, 1, top)
    _dim(sk, "DistanceY", 2, 1, bottom)
    return sk


def _loft(body, name, profiles, *, cut=False, ruled=False):
    kind = "PartDesign::SubtractiveLoft" if cut else "PartDesign::AdditiveLoft"
    loft = body.newObject(kind, "Loft_" + name)
    loft.Profile = profiles[0]
    loft.Sections = profiles[1:]
    loft.Ruled = ruled


def _shell(doc, side, sections, insets):
    body = doc.addObject("PartDesign::Body", "Head_" + side)
    outer = [_station(body, f"{side}Outer_{i}", dims, f"{dims[0]} mm * Params.ScaleFactor", "0 mm")
             for i, dims in enumerate(sections)]
    _loft(body, side + "Outer", outer)
    inner_sections = sections
    if side == "Front":
        inner_sections = sections[:4] + ((27.638, 46.884, 1.064, 27.408, 16.238),)
    inner = []
    for i, (dims, (axial, radial)) in enumerate(zip(inner_sections, insets, strict=True)):
        x = f"{dims[0]} mm * Params.ScaleFactor + ({axial}) * Params.Wall"
        if dims[0] == 0:
            x = "0.5 mm" if side == "Rear" else "-0.5 mm"
        inner.append(_station(body, f"{side}Inner_{i}", dims, x, f"{radial} * Params.Wall"))
    _loft(body, side + "Cavity", inner, cut=True)
    return body


def _lip_and_cheeks(body):
    gap = "Params.Wall + Params.LipClearance + 0.2 mm"
    tip = (11, 86.35, -.73, 55.38, 32.9)
    for outer in (True, False):
        name = "LipOuter" if outer else "LipInner"
        inset = gap if outer else gap + " + Params.LipThickness + 0.35 mm"
        root = "-4.4 mm" if outer else "-5.2 mm"
        end = "Params.SpringTipX" if outer else "Params.SpringTipX + 0.5 mm"
        _loft(body, "StepLipOuter" if outer else "StepLipBore", [
            _station(body, name + "_0", REAR[-1], root, "0.68 * Params.Wall" if outer else inset),
            _station(body, name + "_1", REAR[-1], "0 mm", inset),
            _station(body, name + "_2", tip, end, inset),
        ], cut=not outer, ruled=True)
    sk = _sketch(body, "CheekSlots", "XZ")
    # Overrun the lip root, but stop in the radial clearance before the outer
    # wall. A through-all cut tangent to the seam corrupts OCCT edge tolerances.
    _rect(sk, "-0.3 mm", "Params.SpringTipX + 1 mm", "-Params.SlotHeight / 2", "Params.SlotHeight / 2")
    _feature(body, sk, "CheekSlots", "2 * (90.566 mm * Params.ScaleFactor - Params.Wall - 0.2 mm)",
             cut=True, symmetric=True)

    sk = _sketch(body, "CheekSpring", "XY")
    root = "-Params.SpringLengthRear * Params.ScaleFactor"
    heel = f"{root} + 8 mm"
    inner = "Params.BeamY - Params.SpringThickness"
    beam = "Params.BeamY - Params.CheekDeflection"
    button = "Params.ButtonY - Params.CheekDeflection"
    wedge = "Params.ToothBackX * Params.ScaleFactor"
    crest = f"{wedge} + (Params.ButtonY - Params.BeamY) * tan(Params.WedgeAngle)"
    _polygon(sk, [
        (root, inner), (root, "87.8 mm * Params.ScaleFactor - Params.Wall * 0.55"),
        (heel, "88.9 mm * Params.ScaleFactor - Params.Wall * 0.55"),
        (heel, "Params.BeamY + 1 mm"), (f"{heel} + 1 mm", "Params.BeamY"),
        (wedge, beam), (crest, button), ("Params.SpringTipX", button),
        ("Params.SpringTipX", beam + " - Params.SpringThickness"),
        (f"{heel} + 1 mm", inner),
    ])
    arm = _feature(body, sk, "CheekSpring", "Params.SpringHeight", symmetric=True)
    _mirror(body, arm, "CheekSpring")


def _flat_sketch(body, name, angle, radius):
    """Local X is along the two bores, local Y is up, local Z points out."""
    sk = body.newObject("Sketcher::SketchObject", "Sk_" + name)
    ca, sa = (round(f(math.radians(angle)), 12) for f in (math.cos, math.sin))
    sk.Placement = App.Placement(V(), App.Rotation(V(-sa, ca, 0), V(0, 0, 1), V(ca, sa, 0), "ZXY"))
    sk.setExpression(".Placement.Base.x", f"Params.NeckCenterX + ({ca}) * ({radius})")
    sk.setExpression(".Placement.Base.y", f"({sa}) * ({radius})")
    return sk


def _neck(body):
    sk = _sketch(body, "IntegralNeckHub", "XY", "Params.NeckBottomZ")
    # Three equal flats; their positions and the M3 bores share the same datum.
    vertices = []
    for _, deg in (FLATS[0], FLATS[2], FLATS[1]):
        c, s = (round(f(math.radians(deg)), 12) for f in (math.cos, math.sin))
        for sign in (-1, 1):
            x = f"Params.NeckCenterX + ({c}) * Params.NeckFlatDist - ({s*sign}) * 12.4 mm"
            y = f"({s}) * Params.NeckFlatDist + ({c*sign}) * 12.4 mm"
            vertices.append((x, y))
    _polygon(sk, vertices)
    _feature(body, sk, "IntegralNeckHub", "-50 mm * Params.ScaleFactor - Params.NeckBottomZ")
    sk = _sketch(body, "IntegralCableBore", "XY", "Params.NeckBottomZ - 1 mm")
    _circle(sk, "Params.NeckCenterX", "0 mm", "Params.NeckCableBoreR")
    _feature(body, sk, "IntegralCableBore", "-45 mm * Params.ScaleFactor - Params.NeckBottomZ",
             cut=True, reverse=True)

    for face, angle in FLATS:
        name = "IntegralRodBores_" + face
        sk = _flat_sketch(body, name, angle, "Params.NeckFlatDist + 1 mm")
        for sign in ("-", ""):
            _circle(sk, sign + "Params.RodPairHalfPitch", "Params.NeckBoltZ", "Params.RodBoltHoleR")
        _feature(body, sk, name, "Params.BoltDepth + 1 mm", cut=True)

        # Vertical flats prevent rotation. The pitched roof locates the top
        # corner of the nut; the opposite end is open to the underside.
        name = "RodNutSlots_" + face
        sk = _flat_sketch(body, name, angle, "Params.NeckFlatDist - Params.NutLand")
        half = "(Params.NutAF / 2 + Params.NutClearance)"
        apex = "Params.NeckBoltZ + Params.NutAF / sqrt(3) + 0.05 mm"
        corner = f"{apex} - {half} / sqrt(3)"
        for sign in ("-", ""):
            mid = sign + "Params.RodPairHalfPitch"
            left, right = f"{mid} - {half}", f"{mid} + {half}"
            _polygon(sk, [(left, "Params.NeckBottomZ - 1 mm"), (right, "Params.NeckBottomZ - 1 mm"),
                          (right, corner), (mid, apex), (left, corner)])
        _feature(body, sk, name, "Params.NutSlotDepth", cut=True)


def _imu(body):
    # Follow the sloping floor rather than driving a flat block through it.
    sk = _sketch(body, "IMUShelf", "XZ", "-Params.IMUCenterY")
    a = "Params.IMUCenterX - 6 mm * Params.ScaleFactor"
    b = "Params.IMUCenterX + 6 mm * Params.ScaleFactor"
    _polygon(sk, [(a, "-56.08 mm * Params.ScaleFactor + 0.62 * Params.Wall"),
                  (b, "-57.68 mm * Params.ScaleFactor + 0.62 * Params.Wall"),
                  (b, "Params.IMUDeckZ"), (a, "Params.IMUDeckZ")])
    _feature(body, sk, "IMUShelf", "Params.IMUHolePitch + 8 mm", symmetric=True)
    for holes in (False, True):
        name = "IMUHoles" if holes else "IMUStandoffs"
        z = "Params.IMUTopZ + 0.5 mm" if holes else "Params.IMUDeckZ - 0.5 mm"
        sk = _sketch(body, name, "XY", z)
        for sign in ("-", "+"):
            _circle(sk, "Params.IMUCenterX", f"Params.IMUCenterY {sign} Params.IMUHolePitch / 2",
                    "Params.IMUHoleR" if holes else "3.1 mm")
        length = "Params.IMUPilotDepth + 0.5 mm" if holes else "Params.IMUStandOff + 0.5 mm"
        _feature(body, sk, name, length, cut=holes)


def _grille(body, name, rows, rear=False):
    # Cut only the crown of the loft. Limit the depth before the neck, IMU,
    # socket springs and seam. Axes are vertical in the exported print poses.
    start, depth = ("-86 mm", "32 mm") if rear else ("36 mm", "20 mm")
    sk = _sketch(body, name, offset=start + " * Params.ScaleFactor")
    pitch = f"Params.{name}Pitch * Params.ScaleFactor"
    for i, count in enumerate(rows):
        z = f"({i - len(rows)//2}) * {pitch} * sqrt(3) / 2"
        if not rear:
            z = f"Params.MouthCenterZ * Params.ScaleFactor + {z}"
        for j in range(count):
            column = j - (count - 1) / 2
            y = f"({column}) * {pitch}" if column else "0 mm"
            _circle(sk, y, z if not rear or i != len(rows)//2 else "0 mm",
                    f"Params.{name}Diameter / 2")
    _feature(body, sk, name, depth + " * Params.ScaleFactor", cut=True, reverse=rear)


def _build_head_rear(doc):
    body = _shell(doc, "Rear", REAR, REAR_INSETS)
    # Finish the curved shell before the coplanar lip and the two mirror features.
    doc.recompute()
    _lip_and_cheeks(body)
    doc.recompute()
    _neck(body)
    doc.recompute()
    _imu(body)
    _grille(body, "Vent", VENT_ROWS, rear=True)
    return body


def _eyes(body):
    centers = ("-Params.EyeOffsetY * Params.ScaleFactor", "Params.EyeOffsetY * Params.ScaleFactor")
    back = "Params.MatrixFrontSeatX - Params.MatrixSocketDepth"
    sk = _sketch(body, "IntegratedEyeRims", offset=back)
    for y in centers:
        _circle(sk, y, "0 mm", "Params.EyeRimOuterR")
    _feature(body, sk, "IntegratedEyeRims", f"Params.EyeRimFrontX - ({back})")

    sk = _sketch(body, "IntegratedNoseBridge", offset="25.5 mm * Params.ScaleFactor")
    _rect(sk, centers[0] + " + Params.EyeRimInnerR", centers[1] + " - Params.EyeRimInnerR",
          "-Params.EyeBridgeHalfH", "Params.EyeBridgeHalfH")
    _feature(body, sk, "IntegratedNoseBridge", "Params.EyeRimFrontX - 25.5 mm * Params.ScaleFactor")

    for cut in (False, True):
        name = "MatrixSquareSockets" if cut else "MatrixSocketHousing"
        sk = _sketch(body, name, offset=back + " - 0.5 mm" if cut else back)
        half = "(Params.MatrixSize / 2 + Params.MatrixClearance"
        half += ")" if cut else " + Params.MatrixSocketWall)"
        for y in centers:
            _rect(sk, f"{y} - {half}", f"{y} + {half}", "-" + half, half)
        length = "Params.MatrixSocketDepth + 0.5 mm" if cut else "2 mm"
        _feature(body, sk, name, length, cut=cut, reverse=cut)

    for name, radius, stop in (("EyeRimRecess", "EyeRimInnerR", "Params.EyeFloorX"),
                               ("RoundEyeOpenings", "EyeOpeningR", "Params.MatrixFrontSeatX - 1 mm")):
        sk = _sketch(body, name, offset="Params.EyeRimFrontX + 0.5 mm")
        for y in centers:
            _circle(sk, y, "0 mm", "Params." + radius)
        _feature(body, sk, name, f"Params.EyeRimFrontX + 0.5 mm - ({stop})", cut=True)


def _matrix_clips(body):
    # A return rib reaches the seam plane. Printed seam down, each leaf now
    # grows from a foot on the bed instead of starting in mid-air on its barb.
    sk = _sketch(body, "MatrixWedgeSpring", "XZ", "-Params.EyeOffsetY * Params.ScaleFactor")
    inner = "(Params.MatrixSize / 2 + 0.5 mm)"
    outer = f"({inner} + Params.MatrixClipThick)"
    crest = "(Params.MatrixFrontSeatX - Params.MatrixStackDepth - " \
            "(Params.MatrixClipTravel - Params.MatrixClipPreload) / tan(Params.MatrixClipWedgeAngle))"
    front = "Params.MatrixFrontSeatX - Params.MatrixStackDepth + " \
            "(0.5 mm + Params.MatrixClipPreload) / tan(Params.MatrixClipWedgeAngle)"
    root = "Params.MatrixFrontSeatX - Params.MatrixSocketDepth + 1 mm"
    _polygon(sk, [
        ("0 mm", f"{inner} + 0.6 mm"), ("0 mm", f"{outer} + 4.6 mm"),
        (root, f"{outer} + 4.6 mm"), (root, f"{outer} + 2.2 mm"),
        ("3.1 mm", f"{outer} + 2.2 mm"), ("2.4 mm", f"{outer} + 1.5 mm"),
        ("2.4 mm", f"{outer} + 0.7 mm"), ("3.1 mm", outer),
        (front, outer + " + Params.ClipDeflection"), (front, inner + " + Params.ClipDeflection"),
        (crest, "Params.MatrixSize / 2 - Params.MatrixClipTravel + Params.ClipDeflection"),
        (f"{crest} - Params.MatrixClipTravel - 0.5 mm", inner + " + Params.ClipDeflection"),
        ("3.1 mm", inner), ("0.6 mm", inner),
    ])
    arm = _feature(body, sk, "MatrixWedgeSpring", "Params.MatrixClipWidth", symmetric=True)
    pattern = body.newObject("PartDesign::MultiTransform", "MultiTransform_MatrixSprings")
    pattern.Originals = [arm]
    mirrors = []
    for name, plane in (("TopBot", "XY_Plane"), ("LeftRight", "XZ_Plane")):
        mirror = body.Document.addObject("PartDesign::Mirrored", "Mirror_MatrixSpring" + name)
        mirror.MirrorPlane = (_origin(body, plane), [""])
        mirrors.append(mirror)
    pattern.Transformations = mirrors
    body.Tip = pattern


def _build_head_front(doc):
    body = _shell(doc, "Front", FRONT, FRONT_INSETS)
    doc.recompute()
    _eyes(body)
    _matrix_clips(body)
    sk = _sketch(body, "CheekCatchWindow", "XY")
    inside = "Params.BeamY - 1 mm"
    outside = "91.5 mm * Params.ScaleFactor"
    tip = "Params.SpringTipX + 1 mm"

    def bevel(y):
        return (f"Params.ToothBackX * Params.ScaleFactor + "
                f"(({y}) - Params.BeamY + Params.OutwardPreload) * tan(Params.WedgeAngle)")

    _polygon(sk, [(bevel(inside), inside), (tip, inside), (tip, outside), (bevel(outside), outside)])
    catch = _feature(body, sk, "CheekCatch", "Params.SpringHeight + 1.6 mm", cut=True, symmetric=True)
    _mirror(body, catch, "CheekCatch")
    _grille(body, "Mouth", MOUTH_ROWS)
    return body


def _spacers(doc):
    for face, angle in FLATS:
        for side, sign in (("A", "-"), ("B", "")):
            name = "RodSpacer_" + face + side
            body = doc.addObject("PartDesign::Body", name)
            sk = _flat_sketch(body, name, angle, "Params.NeckFlatDist")
            for radius in ("Params.SpacerOD / 2", "Params.RodBoltHoleR"):
                _circle(sk, sign + "Params.RodPairHalfPitch", "Params.NeckBoltZ", radius)
            _feature(body, sk, name, "Params.SpacerThickness")
            yield body


def _build_assembly(doc, rear, front, spacers):
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    import JointObject

    for body in (rear, front, *spacers):
        asm.addObject(body)
    group = asm.newObject("Assembly::JointGroup", "Joints")
    ground = group.newObject("App::FeaturePython", "Grounded_HeadRear")
    JointObject.GroundedJoint(ground, rear)

    def reference(body):
        path = f"{body.Origin.Name}.{_origin(body, 'X_Axis').Name}."
        return body, [path, path]

    for moving in (front, *spacers):
        slider = moving == front
        name = "Slider_FrontOnRear" if slider else "Fixed_" + moving.Name
        joint = group.newObject("App::FeaturePython", name)
        JointObject.Joint(joint, 3 if slider else 0)
        joint.Reference1 = reference(rear)
        joint.Reference2 = reference(moving)
        joint.Placement1 = joint.Placement2 = App.Placement(V(), App.Rotation(V(0, 1, 0), 90))
        if slider:
            joint.EnableLengthMin = joint.EnableLengthMax = True
            joint.LengthMin = 0
            joint.LengthMax = 80
    doc.recompute()
    if asm.solve() != 0 or not asm.isPartGrounded(rear) or not all(
            asm.isPartConnected(b) for b in (front, *spacers)):
        raise RuntimeError("The head assembly did not solve")
    doc.recompute()
    return asm


def build():
    doc = App.newDocument("OpenReachyFullHead")
    doc.Label = "Open Reachy - Full-size head"
    _build_params(doc)
    rear = _build_head_rear(doc)
    front = _build_head_front(doc)
    spacers = list(_spacers(doc))
    doc.recompute()
    failures = [(o.Name, o.getStatusString()) for o in doc.Objects if "Invalid" in o.State]
    if failures:
        raise RuntimeError(f"Cannot assemble invalid features: {failures}")
    _build_assembly(doc, rear, front, spacers)
    return doc


def _print_mesh(shape, folder, name, angle, bed_offset=0):
    if not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError(f"{name} must be a single valid solid")
    solid = shape.copy()
    solid.rotate(V(), V(0, 1, 0), angle)
    solid.translate(V(0, 0, bed_offset))
    mesh = MeshPart.meshFromShape(Shape=solid, LinearDeflection=.04, AngularDeflection=.18,
                                  Relative=False)
    mesh.write(str(folder / "stl" / f"{name}.stl"))


def _export(doc, folder):
    from cad_v2.check_full_head import _integrity, verify_exports

    (folder / "stl").mkdir()
    p = doc.Params
    p.FitState = 1
    _integrity(doc)
    solids = [b.Shape for b in doc.findObjects("PartDesign::Body")]
    Part.makeCompound(solids).exportStep(str(folder / "head-assembly.step"))
    p.FitState = 0
    try:
        _integrity(doc)
        _print_mesh(doc.Head_Rear.Shape, folder, "Head_Rear", 90, float(p.SpringTipX))
        _print_mesh(doc.Head_Front.Shape, folder, "Head_Front", -90)
        # Crop the production part, not a simplified test block.
        eye = float(p.EyeOffsetY) * p.ScaleFactor
        radius = float(p.EyeRimOuterR) + 3
        coupon = doc.Head_Front.Shape.common(
            Part.makeCylinder(radius, float(p.EyeRimFrontX) + 2, V(-1, eye, 0), V(1, 0, 0)))
        coupon.translate(V(0, -eye, 0))
        _print_mesh(coupon, folder, "EyeSocketFit", -90)
        shim = doc.RodSpacer_RearA.Shape.copy()
        shim.translate(-shim.CenterOfMass)
        _print_mesh(shim, folder, "RodSpacer", 90, float(p.SpacerThickness) / 2)
    finally:
        p.FitState = 1
        _integrity(doc)
    return verify_exports(doc, folder)


def _style(doc):
    import JointObject

    for joint in doc.Joints.Group:
        vo = joint.ViewObject
        if vo.Proxy is None:
            if joint == doc.Grounded_HeadRear:
                JointObject.ViewProviderGroundedJoint(vo)
            else:
                JointObject.ViewProviderJoint(vo)
        vo.Visibility = False
    doc.Joints.Visibility = False
    for body in doc.findObjects("PartDesign::Body"):
        body.Origin.Visibility = False
        for item in body.Group:
            item.Visibility = item == body.Tip
        color = (0.94, 0.93, 0.89) if body == doc.Head_Front else (0.65, 0.70, 0.75)
        if body.Name.startswith("RodSpacer"):
            color = (0.95, 0.54, 0.18)
        for vo in (body.ViewObject, body.Tip.ViewObject):
            vo.ShapeColor = color
            vo.DisplayMode = "Flat Lines"
        body.Visibility = True
    doc.Assembly.Visibility = True
    doc.recompute()


def _render(doc, gui, folder):
    from pivy import coin

    _style(doc)
    view = gui.getDocument(doc.Name).activeView()
    view.setAnimationEnabled(False)
    cam = view.getCameraNode()

    def snap(name, direction, only=None, focus=None, height=None):
        for body in doc.findObjects("PartDesign::Body"):
            body.Visibility = only is None or body == only
        normal = V(*direction).normalize()
        right = V(0, 0, 1).cross(normal).normalize()
        rotation = App.Rotation(right, normal.cross(right), normal, "ZXY")
        cam.orientation.setValue(coin.SbRotation(*rotation.Q))
        view.fitAll()
        if focus is not None:
            target = V(*focus) + normal * cam.focalDistance.getValue()
            cam.position.setValue(*target)
            cam.height.setValue(height)
        gui.updateGui()
        view.saveImage(str(folder / (name + ".png")), 1400, 1050, "White")

    snap("head-front-sockets-rear", (-1, .48, .35), doc.Head_Front)
    snap("head-rear-internals", (1, .42, .54), doc.Head_Rear)
    snap("head-eye-clip", (-.8, -.9, .4), doc.Head_Front, (15, 37, 0), 74)
    snap("head-bottom-neck", (-1, -.7, -1.05), focus=(-22.5, 0, -69), height=84)
    snap("head-rear-vents", (-1, .22, .12))
    snap("head-face", (1, 0, 0), focus=(0, 0, -4), height=152)
    snap("head-front-iso", (1.2, -.75, .45))


def publish(doc, gui=None):
    """Stage verification, print meshes and presentation before replacing outputs."""
    from cad_v2.check_full_head import verify_geometry

    report = verify_geometry(doc)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT_DIR) as tmp:
        folder = Path(tmp)
        report["stls"] = _export(doc, folder)
        if gui is not None:
            _render(doc, gui, folder)
        doc.saveCopy(str(folder / FCSTD_PATH.name))
        report["all_passed"] = True
        (folder / "head-audit.json").write_text(json.dumps(report, indent=2) + "\n")
        (OUT_DIR / "stl").mkdir(exist_ok=True)
        for file in folder.rglob("*"):
            if file.is_file():
                file.replace(OUT_DIR / file.relative_to(folder))
    return report


if __name__ == "__main__":
    print(json.dumps(publish(build()), indent=2))
