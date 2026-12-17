"""Standalone, fixed-base Stewart mechanism. Dimensions are in millimetres.

Build in FreeCAD with build(), then publish(doc, Gui). The reference frame is
translated to put the underside of the removable carrier on the print bed.
"""

import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import FreeCAD as App
import MeshPart
import Part
if App.GuiUp:
    import FreeCADGui as Gui

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cad_v2 import build_full_head as head
from cad_v2.mechanism import hex_prism, joint_frame_elevated
from cad_v2.optimize_layout import PROFILES, solve_stewart_legs

OUT = ROOT / "outputs/cad/stewart"
V, Rot, Pl = App.Vector, App.Rotation, App.Placement
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
DATUM = 35.0
BAYS = (180, 60, -60)
# Independent of the old riser. Drill the bench plate between the three towers.
ANCHORS = ((0, 49.5), (120, 49.5), (-120, 49.5))
LEGS = sorted(PROFILES["legs"], key=lambda leg: leg["joint"])
SPECS = json.loads(head.SPECS_PATH.read_text())["components"]
SERVO = SPECS["HW_HeadSCS0009"]
SHAFT = SERVO["shaft"]
HORN = SPECS["HW_BenchSingleHorn"]
M1 = SPECS["HW_BenchHornFasteners"]
LINK = SPECS["HW_BenchLink"]
M2 = SPECS["HW_BenchM2"]
M3 = SPECS["HW_HeadM3Screws"]
NUT = SPECS["HW_HeadM3Nut"]
MOUNT = SPECS["HW_BenchAnchor"]
COLLAR = SPECS["HW_BenchUpperCollar"]


def leg_frame(leg):
    axis = V(*leg["arm_axis"])
    angle = min(BAYS, key=lambda a: (Rot(Z, a).multVec(X) + axis).Length)
    normal = Rot(Z, angle).multVec(X)
    tangent = Z.cross(normal)
    ref = V(*leg["arm_pivot"])
    sign = 1 if ref.dot(tangent) > 0 else -1
    return normal, tangent, sign


def parameters(doc):
    b = doc.addObject("App::VarSet", "Bench")
    n, t, _ = leg_frame(LEGS[0])
    pivot = V(*LEGS[0]["arm_pivot"])
    bottom = V(*LEGS[0]["bottom"])
    upper = SHAFT["upper_hole_above_shaft_mm"]
    depth, width, _ = SERVO["dimensions_mm"]
    case_length = SHAFT["drawn_case_length_mm"]
    tab_stack = SHAFT["projection_mm"] - HORN["spline_socket_depth_mm"] + HORN["boss_depth_mm"]
    root, tangent = HORN["tab_root_mm"], HORN["tab_tangent_mm"]
    slope = (root[1] - tangent[1]) / (tangent[0] - root[0])
    dims = {
        "ShaftHeight": pivot.z - DATUM, "BayPitch": round(2 * abs(pivot.dot(t)), 3),
        "BallRadiusStation": round(bottom.dot(n), 4),
        "CrankLength": LINK["crank_mm"], "RodLength": LINK["rod_centers_mm"],
        "CrankThickness": 4.8, "CrankHalfWidth": 5.5,
        "BallShoulder": LINK["face_to_center_mm"], "HornStack": tab_stack,
        "EarSeat": depth - SHAFT["ear_to_back_mm"], "EarPitch": SHAFT["ear_hole_pitch_mm"],
        "UpperHole": upper, "CaseTop": upper - SHAFT["hole_row_to_near_case_edge_mm"],
        "CaseHeight": case_length, "CaseWidth": width,
        "ScrewAccess": HORN["shaft_screw_recess_diameter_mm"] + .2,
        "HornFit": .18, "RailHeight": HORN["tab_thickness_mm"] - .35,
        "RailStart": HORN["boss_od_mm"]/2 + .4, "RailEnd": tangent[0],
        "HornHalfWidth": root[1] + root[0] * slope,
        "HornHoleA": HORN["pilot_centers_mm"][1], "HornHoleB": HORN["pilot_centers_mm"][4],
        "DriveClearance": M1["diameter_mm"] + .35, "PinBore": LINK["bore_mm"] + .4,
        "BaseThickness": 4., "WebThickness": 4., "Fit": .30,
        "EarBore": SHAFT["ear_hole_dia_mm"] + .3, "BaseBore": MOUNT["diameter_mm"] + .3,
        "FaceRadius": "BallRadiusStation + BallShoulder + CrankThickness + HornStack",
        "WebRadius": "FaceRadius + EarSeat",
    }
    for name, value in dims.items():
        editable = name in ("Fit", "EarBore", "BaseBore", "PinBore", "HornFit", "DriveClearance")
        b.addProperty("App::PropertyLength", name, "PrintFit" if editable else "Reference")
        if isinstance(value, str):
            b.setExpression(name, value)
        else:
            setattr(b, name, value)
        if not editable:
            b.setEditorMode(name, 1)
    b.addProperty("App::PropertyFloat", "HornTaper", "Reference")
    b.HornTaper = slope
    b.setEditorMode("HornTaper", 1)
    doc.recompute()
    return b


def _plane(body, name, angle, offset):
    sk = body.newObject("Sketcher::SketchObject", "Sk_" + name)
    n = Rot(Z, angle).multVec(X)
    sk.Placement = Pl(V(), Rot(Z.cross(n), Z, n, "ZXY"))
    sk.setExpression("Placement.Base.x", f"({offset}) * cos({angle} deg)")
    sk.setExpression("Placement.Base.y", f"({offset}) * sin({angle} deg)")
    return sk


def _footprints(body, name, corners):
    sk = head._sketch(body, name, "XY")
    for a in BAYS:
        head._polygon(sk, [
            (f"({r}) * cos({a} deg) - ({t}) * sin({a} deg)",
             f"({r}) * sin({a} deg) + ({t}) * cos({a} deg)") for r, t in corners])
    return sk


def frame(doc):
    body = doc.addObject("PartDesign::Body", "BenchFrame")
    sk = head._sketch(body, "OpenRing", "XY")
    for r in ("56 mm", "40 mm"):
        head._circle(sk, "0 mm", "0 mm", r)
    head._feature(body, sk, "OpenRing", "Bench.BaseThickness")
    sk = _footprints(body, "Lands", [("46 mm", "-21 mm"), ("Bench.WebRadius + 9 mm", "-21 mm"),
                                     ("Bench.WebRadius + 9 mm", "21 mm"), ("46 mm", "21 mm")])
    head._feature(body, sk, "Lands", "Bench.BaseThickness")
    sk = head._sketch(body, "TieDowns", "XY")
    for angle, r in ANCHORS:
        head._circle(sk, f"{r} mm * cos({angle} deg)",
                     f"{r} mm * sin({angle} deg)" if angle else "0 mm", "Bench.BaseBore / 2")
    head._feature(body, sk, "TieDowns", "Bench.BaseThickness + 1 mm", cut=True, reverse=True)
    # The returns stiffen the window jambs. Both backs stay open for cables
    # and for holding the ear nuts while tightening from the centre.
    sk = _footprints(body, "Towers", [
        ("Bench.WebRadius", "-21 mm"), ("Bench.WebRadius + 9 mm", "-21 mm"),
        ("Bench.WebRadius + 9 mm", "-17 mm"), ("Bench.WebRadius + Bench.WebThickness", "-17 mm"),
        ("Bench.WebRadius + Bench.WebThickness", "17 mm"), ("Bench.WebRadius + 9 mm", "17 mm"),
        ("Bench.WebRadius + 9 mm", "21 mm"), ("Bench.WebRadius", "21 mm")])
    head._feature(body, sk, "Towers", "Bench.ShaftHeight + Bench.UpperHole + 4 mm")
    for i, angle in enumerate(BAYS):
        name = f"ServoPair{i+1}"
        sk = _plane(body, name, angle, "Bench.WebRadius - 1 mm")
        for sign in ("-", ""):
            y = sign + "Bench.BayPitch / 2"
            top = "Bench.ShaftHeight + Bench.CaseTop"
            head._rect(sk, y + " - Bench.CaseWidth / 2 - Bench.Fit",
                       y + " + Bench.CaseWidth / 2 + Bench.Fit",
                       top + " - Bench.CaseHeight - Bench.Fit", top + " + Bench.Fit")
            for lower in ("", " - Bench.EarPitch"):
                head._circle(sk, y, "Bench.ShaftHeight + Bench.UpperHole" + lower, "Bench.EarBore / 2")
        head._feature(body, sk, name, "Bench.WebThickness + 2 mm", cut=True, reverse=True)
    return body


def crank(doc, number):
    body = doc.addObject("PartDesign::Body", f"Crank{number}")
    sk = head._sketch(body, f"Lever{number}", "XY")
    w, l = "Bench.CrankHalfWidth", "Bench.CrankLength"
    head._polygon(sk, [("-" + w, "-2.5 mm"), ("-2.5 mm", "-"+w), (l+" + 2.5 mm", "-"+w),
                       (l+" + "+w, "-2.5 mm"), (l+" + "+w, "2.5 mm"),
                       (l+" + 2.5 mm", w), ("-2.5 mm", w), ("-"+w, "2.5 mm")])
    head._circle(sk, "0 mm", "0 mm", "Bench.ScrewAccess / 2")
    for hole in ("Bench.HornHoleA", "Bench.HornHoleB"):
        head._circle(sk, hole, "0 mm", "Bench.DriveClearance / 2")
    head._circle(sk, l, "0 mm", "Bench.PinBore / 2")
    head._feature(body, sk, f"Lever{number}", "Bench.CrankThickness")
    sk = head._sketch(body, f"HornSeat{number}", "XY", "Bench.CrankThickness")
    for sign in ("", "-"):
        start, end = "Bench.RailStart", "Bench.RailEnd"
        y = sign + "(Bench.HornHalfWidth + Bench.HornFit - Bench.HornTaper * {})"
        head._polygon(sk, [(start, y.format(start)), (end, y.format(end)),
                           (end, sign+w), (start, sign+w)])
    head._feature(body, sk, f"HornSeat{number}", "Bench.RailHeight")
    return body


def _hardware(group, name, shape, color):
    """Purchased hardware only. All exported print parts are native PartDesign."""
    o = group.newObject("Part::Feature", name)
    o.Shape = shape
    if App.GuiUp:
        o.ViewObject.ShapeColor = color
        o.ViewObject.DisplayMode = "Shaded"
    return o


STEEL = (.68, .73, .80)
GRAPHITE = (.17, .21, .26)
GOLD = (.94, .61, .20)


def _bolt(base, direction, spec, length):
    diameter = spec["head_diameter_mm"]
    shank = spec.get("nominal_diameter_mm", spec.get("diameter_mm"))
    return Part.makeCylinder(shank/2, length, base, direction).fuse(
        Part.makeCylinder(diameter/2, spec["head_height_mm"], base, -direction))


def _nut(base, direction, af, depth, diameter):
    return hex_prism(base, direction, af, depth).cut(
        Part.makeCylinder(diameter/2, depth+2, base-direction, direction))


def servo(doc, number):
    """Servo-local +X points outwards; the shaft is at local Y=Z=0."""
    group = doc.addObject("App::Part", f"Motor{number}")
    b = doc.Bench
    depth, width, _ = SERVO["dimensions_mm"]
    length = float(b.CaseHeight)
    case = Part.makeBox(depth, width, length, V(0, -width/2, float(b.CaseTop)-length))
    ear_start = depth - SHAFT["ear_front_to_back_mm"]
    ear_width = SHAFT["ear_width_mm"]
    span = SHAFT["ear_span_mm"]
    low = float(b.UpperHole) - (span + float(b.EarPitch))/2
    ears = Part.makeBox(float(b.EarSeat) - ear_start, ear_width, span, V(ear_start, -ear_width/2, low))
    servo_shape = case.fuse(ears)
    # The manufacturer's centre screw threads into the output shaft, not the print.
    servo_shape = servo_shape.cut(Part.makeCylinder(M2["diameter_mm"]/2, 2, -X, X))
    # Flats face the long edges of the opening; a nut corner must not bite the servo case.
    for suffix, height in (("Top", float(b.UpperHole)), ("Bottom", float(b.UpperHole-b.EarPitch))):
        center = V(ear_start, 0, height)
        servo_shape = servo_shape.cut(Part.makeCylinder(SHAFT["ear_hole_dia_mm"]/2, 4, center-X, X))
        bolt = _bolt(center, X, M2, M2["ear_length_mm"])
        seat = V(float(b.EarSeat+b.WebThickness), 0, height)
        nut = _nut(seat, X, M2["nut_af_mm"], M2["nut_depth_mm"], M2["diameter_mm"])
        nut.rotate(seat, X, 30)
        _hardware(group, f"Ear{number}{suffix}", Part.makeCompound([bolt, nut]), STEEL)
    _hardware(group, f"SCS0009_{number}", servo_shape, GRAPHITE)
    shaft = Part.makeCylinder(SHAFT["spline_od_mm"]/2, SHAFT["projection_mm"], V(), -X)
    shaft = shaft.cut(Part.makeCylinder(M2["diameter_mm"]/2, SHAFT["projection_mm"]+2, X, -X))
    _hardware(group, f"Spline{number}", shaft, GOLD)
    return group


def _single_horn():
    """Simplified bought part. Its internal teeth are not a printable interface."""
    r = HORN["boss_od_mm"]/2
    hub = Part.makeCylinder(r, HORN["boss_depth_mm"])
    x0, y0 = HORN["tab_root_mm"]
    x1, y1 = HORN["tab_tangent_mm"]
    # Extend the tangent edges inside the hub to avoid a chord gap at the root.
    intercept = y0 + x0*(y0-y1)/(x1-x0)
    wire = Part.Wire([Part.makeLine(V(0, -intercept), V(x1, -y1)),
                      Part.Arc(V(x1, -y1), V(HORN["tip_center_mm"]+HORN["tip_radius_mm"], 0),
                               V(x1, y1)).toShape(),
                      Part.makeLine(V(x1, y1), V(0, intercept)),
                      Part.makeLine(V(0, intercept), V(0, -intercept))])
    horn = hub.fuse(Part.Face(wire).extrude(Z*HORN["tab_thickness_mm"])).removeSplitter()
    for x in HORN["pilot_centers_mm"]:
        horn = horn.cut(Part.makeCylinder(HORN["pilot_diameter_mm"]/2, 4, X*x-Z))
    horn = horn.cut(Part.makeCylinder(HORN["center_bore_mm"]/2, 8, -Z))
    horn = horn.cut(Part.makeCylinder(HORN["shaft_screw_recess_diameter_mm"]/2,
                                     HORN["shaft_screw_recess_depth_mm"]+1, -Z))
    return horn.cut(Part.makeCylinder(SHAFT["spline_od_mm"]/2, HORN["spline_socket_depth_mm"]+1,
                                      Z*(HORN["boss_depth_mm"]+1), -Z))


def arm(doc, number):
    group = doc.addObject("App::Part", f"Arm{number}")
    group.addObject(crank(doc, number))
    b = doc.Bench
    thickness = float(b.CrankThickness)
    horn = _single_horn()
    horn.translate(Z*thickness)
    _hardware(group, f"WhiteHorn{number}", horn, (.98, .98, .96))
    screw_seat = Z*(thickness + HORN["shaft_screw_recess_depth_mm"])
    _hardware(group, f"ShaftBolt{number}", _bolt(screw_seat, Z, M2, M2["shaft_length_mm"]), STEEL)
    for suffix, station in (("A", b.HornHoleA), ("B", b.HornHoleB)):
        drive = X*float(station)
        bolt = _bolt(drive+Z*(thickness+HORN["tab_thickness_mm"]), -Z, M1, M1["length_mm"])
        nut = _nut(drive, -Z, M1["nut_af_mm"], M1["nut_depth_mm"], M1["diameter_mm"])
        _hardware(group, f"HornFix{number}{suffix}", Part.makeCompound([bolt, nut]), STEEL)
    pin = X*float(b.CrankLength)
    ball_center = pin - Z*LINK["face_to_center_mm"]
    bolt = _bolt(ball_center-Z*LINK["center_to_cap_mm"], Z, M3, M3["lower_link_length_mm"])
    nut = _nut(pin + Z*thickness, Z, NUT["across_flats_mm"], NUT["thickness_mm"], LINK["bore_mm"])
    _hardware(group, f"LinkPin{number}", Part.makeCompound([bolt, nut]), STEEL)
    _hardware(group, f"LowerBall{number}", _ball(ball_center, Z), GOLD)
    return group


def _ball(center, inward):
    r = LINK["ball_diameter_mm"]/2
    end = center - inward*LINK["center_to_cap_mm"]
    shoulder = LINK["face_to_center_mm"] + LINK["center_to_cap_mm"]
    ball = Part.makeSphere(r, center).common(Part.makeCylinder(r+1, shoulder, end, inward))
    ball = ball.fuse(Part.makeCylinder(LINK["shoulder_od_mm"]/2, shoulder, end, inward))
    return ball.cut(Part.makeCylinder(LINK["bore_mm"]/2, shoulder+2, end-inward, inward))


def platform(doc, source):
    group = doc.addObject("App::Part", "MovingHead")
    originals = source.findObjects("PartDesign::Body")
    params, *copies = doc.copyObject([source.Params, *originals], True)
    for body in copies:
        group.addObject(body)
    hub = V(float(params.NeckCenterX), 0, float(params.NeckBoltZ))
    for number, leg in enumerate(LEGS, 1):
        top, axis = joint_frame_elevated(leg, 0)
        point = hub + V(top.x, top.y, 0)
        _hardware(group, f"UpperBall{number}", _ball(point, axis), GOLD)
        end = point - axis*float(params.BallOutboard)
        r, length = COLLAR["od_mm"]/2, COLLAR["cut_length_mm"]
        sleeve = Part.makeCylinder(r, length, end, -axis).cut(
            Part.makeCylinder(r-COLLAR["wall_mm"], length+2, end+axis, -axis))
        _hardware(group, f"Collar{number}", sleeve, GOLD)
        _hardware(group, f"UpperBolt{number}",
                  _bolt(end - axis*length, axis, M3, M3["bench_neck_length_mm"]), STEEL)
        seat = point + axis*float(params.RodBallStation-params.NeckFlatDist+params.NutLand)
        # One corner up in each of the six vertical nut channels.
        nut = _nut(V(), Z, NUT["across_flats_mm"], NUT["thickness_mm"], LINK["bore_mm"])
        nut.Placement = Pl(seat, Rot(Z, axis.cross(Z), axis, "ZXY"))
        _hardware(group, f"UpperNut{number}", nut, STEEL)
    return group


def rod(doc, number):
    group = doc.addObject("App::Part", f"Link{number}")
    length = LINK["rod_centers_mm"]
    radius = LINK["eye_outer_diameter_mm"]/2
    width = LINK["eye_width_mm"]
    shaft = Part.makeCylinder(LINK["rod_diameter_envelope_mm"]/2, length, V(), X)
    for x in (0, length):
        center = X*x
        shaft = shaft.fuse(Part.makeCylinder(radius, width, center - Z*(width/2), Z))
        shaft = shaft.cut(Part.makeCylinder(LINK["ball_diameter_mm"]/2 + .1, 2*radius,
                                           center-Z*radius, Z))
    _hardware(group, f"Rod{number}", shaft, STEEL)
    return group


def _mount(leg, b):
    n, t, sign = leg_frame(leg)
    return Pl(n*float(b.FaceRadius) + t*(sign*float(b.BayPitch)/2) + Z*float(b.ShaftHeight),
              Rot(n,t,Z,"ZXY"))


def placements(doc, pose):
    """Exact solved linkage frames, translated to the three-bolt bench datum."""
    segments, _ = solve_stewart_legs(-DATUM, [("bench", pose)])
    if len(segments) != 6:
        raise ValueError(f"Unreachable pose: {pose}")
    by_name = dict(zip((leg["joint"] for leg in PROFILES["legs"]), segments, strict=True))
    b, p = doc.Bench, doc.Params
    x, y, z, roll, pitch, yaw = pose
    rotation = Rot(yaw, pitch, roll)
    hub = V(float(p.NeckCenterX), 0, float(p.NeckBoltZ))
    top_plane = V(x, y, z + LINK["neutral_plane_mm"] - DATUM)
    result = {"MovingHead": Pl(top_plane-rotation.multVec(hub), rotation)}
    for i, leg in enumerate(LEGS, 1):
        n, _, _ = leg_frame(leg)
        lower, upper = (V(*pt) for pt in by_name[leg["joint"]])
        motor = _mount(leg, b)
        pivot = motor.Base - n * float(b.HornStack+b.CrankThickness)
        crank_x = (lower + n*float(b.BallShoulder) - pivot).normalize()
        result[f"Motor{i}"] = motor
        result[f"Arm{i}"] = Pl(pivot, Rot(crank_x, n.cross(crank_x), n, "ZXY"))
        direction = (upper-lower).normalize()
        # Share the free rod roll between the two eye axes.
        mean = n + rotation.multVec(n)
        result[f"Link{i}"] = Pl(lower, Rot(direction, mean.cross(direction), mean, "XZY"))
    return result


def _join(group, kind, name, a, b, origin, normal):
    import JointObject

    joint = group.newObject("App::FeaturePython", name)
    JointObject.Joint(joint, JointObject.JointTypes.index(kind))
    world = Pl(origin, Rot(Z, normal))
    for j, part in enumerate((a, b), 1):
        path = f"{part.Origin.Name}.{head._origin(part, 'X_Axis').Name}."
        setattr(joint, f"Reference{j}", (part, [path, path]))
        setattr(joint, f"Detach{j}", True)
        setattr(joint, f"Placement{j}", part.Placement.inverse().multiply(world))
    if App.GuiUp:
        JointObject.ViewProviderJoint(joint.ViewObject)
    joint.Visibility = False
    return joint


def build():
    source = next((d for d in App.listDocuments().values() if d.FileName == str(head.FCSTD_PATH)), None)
    opened = source is None
    if opened:
        source = App.openDocument(str(head.FCSTD_PATH))
    if source.Params.FitState != 1 or (App.GuiUp and Gui.getDocument(source.Name).Modified):
        raise ValueError("Save the head in seated configuration before building the bench rig")
    doc = App.newDocument("StewartBench")
    doc.Label = "Open Reachy - removable Stewart bench (40 / 85)"
    try:
        moving = platform(doc, source)
    finally:
        if opened:
            App.closeDocument(source.Name)
    b = parameters(doc)
    base = frame(doc)
    doc.recompute()
    for i in range(1, 7):
        servo(doc, i)
        arm(doc, i)
        rod(doc, i)
    doc.recompute()
    parts = placements(doc, (0,)*6)
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    import JointObject

    asm.addObject(base)
    for name, place in parts.items():
        part = doc.getObject(name)
        part.Placement = place
        asm.addObject(part)
    doc.recompute()
    group = asm.newObject("Assembly::JointGroup", "Joints")
    ground = group.newObject("App::FeaturePython", "Ground_Frame")
    JointObject.GroundedJoint(ground, base)
    if App.GuiUp:
        JointObject.ViewProviderGroundedJoint(ground.ViewObject)
    ground.Visibility = False
    for i, leg in enumerate(LEGS, 1):
        motor, lever, link = (doc.getObject(f"{prefix}{i}") for prefix in ("Motor","Arm","Link"))
        n, _, _ = leg_frame(leg)
        _join(group, "Fixed", f"Mount{i}", base, motor, motor.Placement.Base, n)
        _join(group, "Revolute", f"Shaft{i}", motor, lever, lever.Placement.Base, n)
        _join(group, "Ball", f"Lower{i}", lever, link, link.Placement.Base, n)
        _join(group, "Ball", f"Upper{i}", link, moving, link.Placement.multVec(X*float(b.RodLength)), n)
    group.Visibility = False
    doc.recompute()
    if asm.solve() != 0 or not asm.isPartGrounded(base) or not all(
            asm.isPartConnected(doc.getObject(name)) for name in parts):
        raise RuntimeError("Stewart closed chain not connected or unsolved")
    doc.recompute()
    if App.GuiUp:
        style(doc)
    return doc


def style(doc):
    for obj in doc.Assembly.Group:
        if obj.TypeId == "App::Part":
            obj.Origin.Visibility = False
    for body in doc.findObjects("PartDesign::Body"):
        body.Origin.Visibility = False
        for item in body.Group:
            item.Visibility = item == body.Tip
        if body == doc.BenchFrame or body.Name.startswith("Crank"):
            for view in (body.ViewObject, body.Tip.ViewObject):
                view.ShapeColor = (.21, .56, .67) if body == doc.BenchFrame else (.99, .57, .18)
                view.DisplayMode = "Flat Lines"
        body.Visibility = True


def render(doc, gui, directory):
    from pivy import coin

    style(doc)
    view = gui.getDocument(doc.Name).activeView()
    view.setAnimationEnabled(False)
    camera = view.getCameraNode()
    parts = [doc.BenchFrame] + [o for o in doc.Assembly.Group if o.TypeId == "App::Part"]

    def snap(filename, direction, prefixes, focus=None, height=None):
        for part in parts:
            part.Visibility = part.Name.startswith(prefixes)
        normal = V(*direction).normalize()
        right = Z.cross(normal).normalize()
        camera.orientation.setValue(coin.SbRotation(*Rot(right, normal.cross(right), normal, "ZXY").Q))
        view.fitAll()
        if focus is not None:
            camera.position.setValue(*(V(*focus) + normal*camera.focalDistance.getValue()))
            camera.height.setValue(height)
        gui.updateGui()
        view.saveImage(str(directory / filename), 1400, 1200, "White")

    snap("01-frame.png", (1, -.6, .8), ("BenchFrame",))
    snap("02-motors.png", (1, .35, .85), ("BenchFrame", "Motor"))
    snap("03-linkage.png", (1, -.4, .55), ("BenchFrame", "Motor", "Arm", "Link"))
    snap("drive-detail.png", (1, .22, .55), ("BenchFrame", "Motor", "Arm", "Link"), (-42, 0, 40), 68)
    arm = doc.Arm3.Placement
    snap("horn-seat.png", arm.Rotation.multVec(V(-.2, -.55, 1)), ("Arm3",),
         arm.multVec(V(10, 0, 4)), 34)
    snap("neck-detail.png", (1, -.34, -.4), ("MovingHead", "Link"), (0, 0, 139), 90)
    snap("04-bench.png", (1, -.52, .24), ("",))


def publish(doc, gui):
    from cad_v2.check_stewart import check, exported_parts

    report = check(doc)
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        directory = Path(tmp)
        (directory / "stl").mkdir()
        for name, part in (("BenchFrame", doc.BenchFrame), ("Crank40", doc.Crank1)):
            mesh = MeshPart.meshFromShape(Shape=part.Shape, LinearDeflection=.035,
                                          AngularDeflection=.16, Relative=False)
            mesh.write(str(directory / "stl" / (name + ".stl")))
        sample = doc.Crank1.Shape.common(Part.makeBox(29, 20, 10, V(-8, -10, -1)))
        head._print_mesh(sample, directory, "HornFit", 0)
        # STEP is the complete neutral assembly, not an STL-like printable compound.
        Part.makeCompound([doc.BenchFrame.Shape] + [
            o.Shape for o in doc.Assembly.Group if o.TypeId == "App::Part"
        ]).exportStep(str(directory / "stewart-bench.step"))
        report["exports"] = exported_parts(doc, directory)
        render(doc, gui, directory)
        doc.saveCopy(str(directory / "stewart-bench.FCStd"))
        (directory / "bench-audit.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        (OUT / "stl").mkdir(exist_ok=True)
        for file in directory.rglob("*"):
            if file.is_file():
                file.replace(OUT / file.relative_to(directory))
    return report
