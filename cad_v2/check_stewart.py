"""Check the saved bench rig and replay the measured MuJoCo extrema in OCCT."""

from itertools import combinations
import json
import math
from pathlib import Path
import sys

import FreeCAD as App
import Mesh
import Part

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cad_v2 import build_stewart as st
from cad_v2.check_full_head import _clear, _hub, _nut_sweep, _require, _workspace_poses
from cad_v2.params import DEFAULT_PARAMS

V, X, Z = st.V, st.X, st.Z


def _pairs(shapes, context):
    for (a, first), (b, second) in combinations(shapes.items(), 2):
        if first.BoundBox.intersect(second.BoundBox):
            _clear(first, second, f"{context} {a} vs {b}")


def _integrity(doc):
    doc.recompute()
    _require(doc.Assembly.solve() == 0 and doc.Assembly.isPartGrounded(doc.BenchFrame),
             "Unsolved or ungrounded bench")
    doc.recompute()
    _require(len(doc.Joints.Group) == 25, "Missing bench joints")
    for obj in doc.Objects:
        _require(not {"Invalid", "Error"}.intersection(obj.State), f"{obj.Name}: {obj.getStatusString()}")
        if obj.TypeId == "Sketcher::SketchObject":
            _require(obj.FullyConstrained and obj.solve() == 0, f"Underconstrained {obj.Name}")
        if obj.TypeId == "PartDesign::Body":
            _require(not obj.Shape.isNull() and obj.Shape.isValid() and len(obj.Shape.Solids) == 1,
                     f"Bad solid {obj.Name}")
        if obj.TypeId == "App::Part":
            _require(doc.Assembly.isPartConnected(obj), f"Disconnected {obj.Name}")
            _pairs({o.Name: o.Shape for o in obj.Group if hasattr(o, "Shape")}, obj.Name)
    _require(doc.Head_Front.Tip.Name == "Pocket_Mouth" and doc.Head_Rear.Tip.Name == "Pocket_Vent"
             and doc.Params.FitState == 1, "Expected current seated grille head")
    _clear(doc.Head_Front.Shape, doc.Head_Rear.Shape, "Head seam")


def _driver(start, axis, obstacles, label):
    corridor = Part.makeCylinder(2.5, 80, start, axis)
    for obj in obstacles:
        if corridor.BoundBox.intersect(obj.BoundBox):
            _clear(corridor, obj, label)


def _installation(doc):
    b, p = doc.Bench, doc.Params
    base = doc.BenchFrame.Shape
    motors = [doc.getObject(f"Motor{i}").Shape for i in range(1, 7)]
    arms = [doc.getObject(f"Arm{i}").Shape for i in range(1, 7)]
    links = [doc.getObject(f"Link{i}").Shape for i in range(1, 7)]
    for a, r in st.ANCHORS:
        pt = st.Rot(Z, a).multVec(X)*r
        _clear(Part.makeCylinder(st.MOUNT["diameter_mm"]/2, 8, pt-Z), base, "Anchor bore")
        _driver(pt + Z*float(b.BaseThickness), Z, [base], "Anchor tool")
    _require(st.M1["length_mm"] >= float(b.CrankThickness) + st.HORN["tab_thickness_mm"]
             + st.M1["nut_depth_mm"] + st.M1["pitch_mm"], "M1 nut not fully engaged")
    _require(st.M3["bench_neck_length_mm"] - st.COLLAR["cut_length_mm"] == st.M3["neck_length_mm"],
             "Upper bolt effective length changed")
    for i, leg in enumerate(st.LEGS, 1):
        n, _, _ = st.leg_frame(leg)
        motor = doc.getObject(f"Motor{i}")
        crank = doc.getObject(f"Crank{i}").Shape
        horn = doc.getObject(f"WhiteHorn{i}").Shape
        # First feed the case from the open centre, before fitting any horns.
        case = doc.getObject(f"SCS0009_{i}").Shape.copy()
        case.Placement = motor.Placement
        neighbors = motors[:i-1] + motors[i:]
        for depth in (0, 1, 5, 10, 15, 19):
            inserted = case.translated(-n*depth)
            _clear(inserted, base, f"Servo {i} insertion {depth}")
            for other in neighbors:
                if inserted.BoundBox.intersect(other.BoundBox):
                    _clear(inserted, other, f"Servo {i} vs adjacent motor")
        for lift in (5, 15, 25, 40, 55):
            _clear(case.translated(-19*n+lift*Z), base, "Vertical case approach")
        ear = st.SERVO["dimensions_mm"][0] - st.SHAFT["ear_front_to_back_mm"]
        for level in (float(b.UpperHole), float(b.UpperHole-b.EarPitch)):
            point = motor.Placement.Base + level*Z + n*ear
            _clear(Part.makeCylinder(st.M2["diameter_mm"]/2, st.M2["ear_length_mm"], point, n),
                   base, "M2 ear alignment")
            _driver(point - n*st.M2["head_height_mm"], -n, [base, *motors], f"Ear {i}")
        # Preassemble both through-bolts and the ball joint off the motor.
        for depth in (0, .25, .5, 1, 1.4, 2, 5):
            _clear(horn.translated(Z*depth), crank, "White horn insertion")
        for station in (b.HornHoleA, b.HornHoleB):
            pt = X*float(station)
            pin = Part.makeCylinder(st.M1["diameter_mm"]/2, 10, pt-Z)
            _clear(pin, horn, "Factory arm pilot")
            _clear(pin, crank, "Printed through hole")
            _driver(pt + Z*(float(b.CrankThickness)+st.HORN["tab_thickness_mm"]), Z,
                    [crank, horn], "M1 tool")
        pin = X*float(b.CrankLength)
        _clear(Part.makeCylinder(st.LINK["bore_mm"]/2, 20, pin-10*Z), crank, "M3 lower link")
        _driver(pin-Z*(st.LINK["face_to_center_mm"]+st.LINK["center_to_cap_mm"]+
                       st.M3["head_height_mm"]), -Z, [horn, crank], "Lower pin")
        # Seat the assembled crank on the spline with the centre screw removed.
        lever = doc.getObject(f"Arm{i}")
        sub = Part.makeCompound([o.Shape for o in lever.Group if hasattr(o, "Shape")
                                 and not o.Name.startswith("ShaftBolt")])
        sub.Placement = lever.Placement
        for depth in (0, .5, 1, 2, 3.5, 5):
            inserted = sub.translated(-n*depth)
            for fixed in [base, *motors, *arms[:i-1]]:
                if inserted.BoundBox.intersect(fixed.BoundBox):
                    _clear(inserted, fixed, f"Crank {i} insertion")
        seat = float(b.CrankThickness) + st.HORN["shaft_screw_recess_depth_mm"]
        _driver(lever.Placement.multVec(Z*(seat-st.M2["head_height_mm"])), -n,
                [base, *motors, *arms], "Shaft screw access")
        # The upper nut enters from below. Fit collars and pins from outside.
        top, axis = st.joint_frame_elevated(leg, 0)
        local = _hub(p) + V(top.x, top.y, 0)
        start = local + axis*float(p.RodBallStation-p.NeckFlatDist+p.NutLand)
        _clear(_nut_sweep(start, axis, st.NUT, 16), doc.Head_Rear.Shape, "Upper nut path")
        pt = doc.MovingHead.Placement.multVec(local)
        head_offset = float(p.BallOutboard) + st.COLLAR["cut_length_mm"] + st.M3["head_height_mm"]
        _driver(pt-axis*head_offset, -axis, [doc.MovingHead.Shape, *links], "Neck tool")
        for depth in (0, 1, 3, 6, 12, 20):
            bolt = doc.getObject(f"UpperBolt{i}").Shape.translated(-axis*depth)
            _clear(bolt, doc.Head_Rear.Shape, "Upper screw insertion")
    return {"anchors": 3, "servo_ears": 12, "horn_through_bolts": 12,
            "shaft_screws": 6, "lower_pins": 6, "upper_pins": 6}


def _movement(doc, label, pose):
    frames = st.placements(doc, pose)
    world = {"BenchFrame": doc.BenchFrame.Shape}
    for name, frame in frames.items():
        shape = doc.getObject(name).Shape.copy()
        shape.Placement = frame
        world[name] = shape
    # Motor-to-frame and head internals were checked once at assembly.
    for (a, first), (b, second) in combinations(world.items(), 2):
        if not (a.startswith(("Arm", "Link")) or b.startswith(("Arm", "Link"))):
            if label != "neutral" and "MovingHead" not in (a, b):
                continue
        if not first.BoundBox.intersect(second.BoundBox):
            continue
        if "MovingHead" in (a, b):
            # Restrict the expensive NURBS test to the swept region, including
            # all neck hardware. Do not use distance alone for nested solids.
            if first.distToShape(second)[0] > .001:
                continue
        _clear(first, second, f"{label}: {a} vs {b}")
    pin_errors, tilts, gaps = [], [], []
    for i, leg in enumerate(st.LEGS, 1):
        n, _, _ = st.leg_frame(leg)
        arm, link, head = frames[f"Arm{i}"], frames[f"Link{i}"], frames["MovingHead"]
        lower = arm.multVec(X*float(doc.Bench.CrankLength) - Z*float(doc.Bench.BallShoulder))
        upper, _ = st.joint_frame_elevated(leg, 0)
        center = head.multVec(_hub(doc.Params) + V(upper.x, upper.y, 0))
        pin_errors.extend([(lower-link.Base).Length, (link.multVec(X*float(doc.Bench.RodLength))-center).Length])
        rod = world[f"Link{i}"]
        for axis in (n, head.Rotation.multVec(n)):
            angle = math.acos(min(1., abs(axis.dot(link.Rotation.multVec(Z)))))
            tilts.append(math.degrees(angle))
        collar = doc.getObject(f"Collar{i}").Shape.copy()
        collar.Placement = head.multiply(collar.Placement)
        gaps.append(rod.distToShape(collar)[0])
    _require(max(pin_errors) < .05, f"{label}: rod axis mismatch {max(pin_errors)}")
    return {"pin_error_mm": round(max(pin_errors), 6), "joint_tilt_deg": round(max(tilts), 3),
            "collar_gap_mm": round(min(gaps), 4)}


def check(doc):
    _integrity(doc)
    fit = float(doc.Bench.Fit)
    volume = doc.BenchFrame.Shape.Volume
    try:
        doc.Bench.Fit = fit + .05
        doc.recompute()
        _require(doc.BenchFrame.Shape.isValid() and doc.BenchFrame.Shape.Volume < volume,
                 "Servo window fit not linked to Bench.Fit")
    finally:
        doc.Bench.Fit = fit
        doc.recompute()
    _require(abs(doc.BenchFrame.Shape.Volume-volume) < .001, "Frame failed to restore")
    paths = _installation(doc)
    cases = {name: _movement(doc, name, pose) for name, pose in _workspace_poses()}
    sim = json.loads((ROOT / "outputs/simulation/bench-gestures.json").read_text())
    _require(sim["geometry_mm"] == {"crank": float(doc.Bench.CrankLength),
                                   "rod": float(doc.Bench.RodLength)}, "Wrong simulation linkage")
    _require(sim["shell"] == json.loads((st.head.OUT_DIR / "head-audit.json").read_text())
             ["grilles"]["uniform_shell_after"], "Stale simulation head")
    motion = []
    for run in sim["runs"]:
        label = f"{run['profile']} {run['gesture']} {run['mass_g']}g"
        for pose in run["cad_extrema_mm_deg"]:
            motion.append(_movement(doc, label, pose))
    _require(len(cases) == 19 and len(motion) == 64, "Incomplete motion sweep")
    return {"mechanism": sim["geometry_mm"], "installation": paths, "workspace": cases,
            "simulated_extrema": len(motion),
            "min_gesture_collar_gap_mm": min(m["collar_gap_mm"] for m in motion),
            "max_gesture_joint_tilt_deg": max(m["joint_tilt_deg"] for m in motion),
            "max_gesture_pin_error_mm": max(m["pin_error_mm"] for m in motion),
            "provisional": {n: st.SPECS[n]["provisional_fields"] for n in
                            ("HW_BenchSingleHorn", "HW_BenchLink", "HW_UpperRodBall")},
            "physical_validation": False}


def exported_parts(doc, directory):
    step = Part.read(str(directory / "stewart-bench.step"))
    parts = [doc.BenchFrame, *(o for o in doc.Assembly.Group if o.TypeId == "App::Part")]
    original = sorted(s.Volume for obj in parts for s in obj.Shape.Solids)
    restored = sorted(s.Volume for s in step.Solids)
    _require(len(original) == len(restored) and all(math.isclose(a, b, rel_tol=.001, abs_tol=.001)
             for a, b in zip(original, restored)), "STEP component count or volumes changed")
    result = {"step_solids": len(restored)}
    for name in ("BenchFrame", "Crank40", "HornFit"):
        mesh = Mesh.Mesh(str(directory / "stl" / (name + ".stl")))
        box = mesh.BoundBox
        dims = [box.XLength, box.YLength, box.ZLength]
        _require(mesh.isSolid() and not mesh.hasNonManifolds() and not mesh.hasSelfIntersections()
                 and abs(box.ZMin) < .001 and all(d <= DEFAULT_PARAMS["PrinterMax"+axis]
                 for d, axis in zip(dims, "XYZ")), f"{name}: nonprintable STL")
        result[name] = {"facets": mesh.CountFacets, "size_mm": [round(x, 3) for x in dims],
                        "volume_cm3": round(mesh.Volume/1000, 3)}
    return result


if __name__ == "__main__":
    doc = App.openDocument(str(st.OUT / "stewart-bench.FCStd"))
    try:
        print(json.dumps({**check(doc), "exports": exported_parts(doc, st.OUT)}, indent=2))
    finally:
        App.closeDocument(doc.Name)
