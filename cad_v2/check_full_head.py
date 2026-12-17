"""Check the actual full-size snap-fit head, not the legacy split-carrier head."""

import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

import FreeCAD as App
import Mesh
import numpy as np
import Part

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cad_v2.mechanism import joint_frame_elevated
from cad_v2.optimize_layout import PROFILES, solve_stewart_legs
from cad_v2.params import DEFAULT_PARAMS

OUT = ROOT / "outputs/cad/head-parametric"
V = App.Vector
Z = V(0, 0, 1)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _clear(a, b, label):
    volume = abs(a.common(b).Volume)
    _require(volume < 0.001, f"{label}: {volume:.5f} mm3 interference")
    return volume


def _torso():
    # Read the saved B-rep without executing proxies, changing the active GUI
    # document or regenerating the assembly being used as the reference.
    with zipfile.ZipFile(ROOT / "outputs/cad/reachy-mini-parametric.FCStd") as archive:
        objects = ET.fromstring(archive.read("Document.xml")).find("ObjectData")
        props = objects.find("Object[@name='ParametricBodyUpper']/Properties")
        body = Part.Shape()
        filename = props.find("Property[@name='Shape']/Part").attrib["file"]
        body.importBrepFromString(archive.read(filename).decode("ascii"))
        master = objects.find("Object[@name='MasterParameters']/Properties")
        dz = float(master.find("Property[@name='MechanismDZ']/Float").attrib["value"])
    _require(body.isValid() and len(body.Solids) == 1, "Invalid reference torso")
    return body, dz


def _integrity(doc):
    doc.recompute()
    _require(doc.Assembly.solve() == 0, "Head assembly solver failed")
    doc.recompute()
    for obj in doc.Objects:
        _require(not {"Invalid", "Error"}.intersection(obj.State), f"{obj.Name}: {obj.getStatusString()}")
    sketches = doc.findObjects("Sketcher::SketchObject")
    for sk in sketches:
        _require(sk.FullyConstrained and sk.solve() == 0, f"{sk.Name}: not fully constrained")
    for body in doc.findObjects("PartDesign::Body"):
        grounded = body == doc.Head_Rear
        linked = doc.Assembly.isPartGrounded(body) if grounded else doc.Assembly.isPartConnected(body)
        _require(linked, f"{body.Name}: disconnected")
        s = body.Shape
        _require(not s.isNull() and s.isValid() and len(s.Solids) == 1 and s.Volume > 0
                 and s.getTolerance(1) < .01, f"Invalid solid or excessive tolerance: {body.Name}")
    return len(sketches)


def _wall(shell, center_x):
    """Minimum distance between the two loft skins, omitting the seam face."""
    inner, outer = [], []
    for face in shell.Faces:
        if face.Surface.TypeId == "Part::GeomPlane" and abs(face.CenterOfMass.x) < .01:
            continue
        a, b, c, d = face.ParameterRange
        u, v = (a + b) / 2, (c + d) / 2
        direction = face.valueAt(u, v) - V(center_x, 0, 0)
        (outer if direction.dot(face.normalAt(u, v)) > 0 else inner).append(face)
    _require(len(outer) == len(inner) == 9, "Missing shell skin or cap")
    return Part.makeCompound(inner).distToShape(Part.makeCompound(outer))[0]


def _skins(doc):
    p = doc.Params
    walls = {"rear": _wall(doc.Loft_RearCavity.Shape, -29),
             "front": _wall(doc.Loft_FrontCavity.Shape, 8)}
    _require(min(walls.values()) >= float(p.Wall) - .001, f"Loft below requested wall: {walls}")
    # The lip and hub are exposed by design. Check the anchors before the
    # hub is added, and isolate the electronics shelf from the underlying hub.
    behind = Part.makeBox(100, 220, 170, V(-100, -110, -90))
    rear_skin = doc.Loft_RearOuter.Shape
    anchors = doc.Mirror_CheekSpring.Shape.cut(rear_skin)
    _clear(anchors, behind, "Rear cheek anchors outside skin")
    shelf = doc.Head_Rear.Shape.cut(doc.Pocket_RodNutSlots_Right.Shape)
    _require(abs(shelf.cut(rear_skin).Volume) < .001, "IMU protrudes through shell")
    # Only the round rims and bridge may extend beyond the front loft.
    front = doc.Head_Front.Shape.cut(doc.Loft_FrontOuter.Shape)
    _require(abs(front.cut(doc.Pad_IntegratedNoseBridge.Shape).Volume) < .001,
             "Socket or clip protrudes through front")
    return {side: round(t, 4) for side, t in walls.items()}


def _hub(p):
    return V(float(p.NeckCenterX), 0, float(p.NeckBoltZ))


def _grilles(doc):
    """Measure the two shells as seated, excluding shims, electronics and fasteners."""
    p = doc.Params
    old = (doc.Mirror_CheekCatch.Shape, doc.Pocket_IMUHoles.Shape)
    new = (doc.Head_Front.Shape, doc.Head_Rear.Shape)
    grille = {}
    for name, sk, before, after in zip(("Mouth", "Vent"), (doc.Sk_Mouth, doc.Sk_Vent), old, new):
        holes = [e.Curve for e in sk.Shape.Edges]
        diameter = float(getattr(p, name + "Diameter"))
        web = min((a.Center - b.Center).Length for i, a in enumerate(holes) for b in holes[:i]) - diameter
        _require(web >= 1.2, f"{name} webs too thin: {web:.3f} mm")
        # Every through bore adds one handle to the connected shell. A blind
        # pocket, breakthrough into a neighbour or missing hole fails this test.
        def euler(s):
            return len(s.Vertexes) - len(s.Edges) + 2 * len(s.Faces) - len(s.Wires)

        _require(euler(before) - euler(after) == 2 * len(holes), f"{name}: incomplete perforations")
        grille[name] = {"holes": len(holes), "diameter_mm": diameter, "web_mm": round(web, 3),
                        "removed_cm3": round((before.Volume - after.Volume) / 1000, 4)}

    def properties(shapes):
        parts = [s.Solids[0] for s in shapes]
        volume = sum(s.Volume for s in parts)
        com = sum(np.array(tuple(s.CenterOfMass)) * s.Volume for s in parts) / volume
        tensor = np.zeros((3, 3))
        for solid in parts:
            offset = np.array(tuple(solid.CenterOfMass)) - com
            tensor += np.array(solid.MatrixOfInertia.A).reshape(4, 4)[:3, :3]
            tensor += solid.Volume * (np.eye(3) * (offset @ offset) - np.outer(offset, offset))
        return {"volume_cm3": round(volume / 1000, 4),
                "com_from_joint_plane_mm": (com - np.array(tuple(_hub(p)))).round(4).tolist(),
                "inertia_per_kg_about_com_m2": (tensor / volume / 1e6).round(10).tolist()}

    grille["uniform_shell_before"] = properties(old)
    grille["uniform_shell_after"] = properties(new)
    return grille


def _spacers(doc):
    return [b for b in doc.findObjects("PartDesign::Body") if b.Name.startswith("RodSpacer_")]


def _nut_sweep(point, axis, nut, travel):
    # Vertical flats, one corner up. Extruding this section checks every
    # insertion position between the open underside and the final hex seat.
    half = nut["across_flats_mm"] / 2
    r = 2 * half / math.sqrt(3)
    tangent = V(-axis.y, axis.x, 0)
    section = [(-half, -r/2-travel), (0, -r-travel), (half, -r/2-travel),
               (half, r/2), (0, r), (-half, r/2)]
    pts = [point + tangent * x + Z * z for x, z in section]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(axis * nut["thickness_mm"])


def _neck(doc, specs, torso, dz):
    p, rear = doc.Params, doc.Head_Rear.Shape
    nut, screw = specs["HW_HeadM3Nut"], specs["HW_HeadM3Screws"]
    spacers = _spacers(doc)
    bores = [edge.Curve for sk in doc.findObjects("Sketcher::SketchObject")
             if sk.Name.startswith("Sk_IntegralRodBores_") for edge in sk.Shape.Edges]
    _require(len(spacers) == len(bores) == len(PROFILES["legs"]) == 6, "Incomplete rod pattern")
    hub = _hub(p)
    cable = Part.makeCylinder(float(p.NeckCableBoreR) - .01, 40, hub - 6 * Z, Z)
    _clear(cable, rear, "Cable bore")
    offsets = []
    for leg in PROFILES["legs"]:
        label = leg["joint"]
        top, axis = joint_frame_elevated(leg, 0)
        ball = hub + V(top.x, top.y, 0)
        face = ball + axis * (float(p.BallInboard) + float(p.SpacerThickness))
        bore = min(bores, key=lambda c: (c.Center - face).Length)
        bores.remove(bore)
        error = (bore.Center - ball).cross(axis).Length
        _require(error < .05 and abs(bore.Axis.dot(axis)) > .999999, f"{label} off axis: {error}")
        offsets.append(error)

        mid = face - axis * (float(p.SpacerThickness) / 2)
        shim = min(spacers, key=lambda b: (b.Shape.CenterOfMass - mid).Length)
        spacers.remove(shim)
        _require((shim.Shape.CenterOfMass - mid).Length < .01 and
                 shim.Shape.distToShape(rear)[0] < .01, f"{label} spacer not seated")
        _clear(shim.Shape, rear, label + " spacer")
        _clear(Part.makeCylinder(float(p.SpacerOD)/2, 20, face - axis*20, axis),
               rear, label + " spacer insertion")
        for travel in (0, 16):
            slot = _nut_sweep(face + axis * float(p.NutLand), axis, nut, travel)
            _clear(slot, rear, label + " nut insertion")
            _clear(slot, cable, label + " nut to cable")

        start = ball - axis * float(p.BallOutboard)
        shank = Part.makeCylinder(screw["nominal_diameter_mm"]/2, screw["neck_length_mm"], start, axis)
        _clear(shank, rear, label + " M3 through nut")
        _clear(shank, shim.Shape, label + " M3 through spacer")
        _clear(shank, cable, label + " screw to cable")
        cap = start - axis * screw["head_height_mm"]
        _clear(Part.makeCylinder(screw["head_diameter_mm"]/2, screw["head_height_mm"], cap, axis),
               rear, label + " screw head")
        driver = Part.makeCylinder(2.5, 80, cap, -axis)
        _clear(driver, rear, label + " external driver")
        driver.translate(V(0, 0, top.z + dz) - hub)
        _clear(driver, torso, label + " driver vs upper torso")
        penetration = screw["neck_length_mm"] - (start - face).Length
        _require(float(p.NutLand) + nut["thickness_mm"] + screw["pitch_mm"] <= penetration
                 <= float(p.BoltDepth) - .5, f"{label} screw too short or bottoms out")
    return {"nut_paths": len(offsets), "driver_paths": len(offsets),
            "max_axis_error_mm": round(max(offsets), 6),
            "spacer_mm": round(float(p.SpacerThickness), 4),
            "thread_beyond_nut_mm": round(penetration - float(p.NutLand) - nut["thickness_mm"], 3)}


def _imu(doc, specs):
    p, rear = doc.Params, doc.Head_Rear.Shape
    imu, screw = specs["HW_IMU_GY521"], specs["HW_HeadM3Screws"]
    x, y, z = (float(v) for v in (p.IMUCenterX, p.IMUCenterY, p.IMUTopZ))
    length, width, _ = imu["cad_envelope_mm"]
    pitch = float(p.IMUHolePitch)
    # Bound every edge offset consistent with the board outline and holes;
    # the breakout's mounting row is not its centreline.
    half_y = length - pitch / 2 - imu["hole_pattern_mm"]["hole_dia_mm"] / 2
    for travel in (0, 60):
        envelope = Part.makeBox(2 * width + travel, 2 * half_y, imu["header_wire_clearance_z_mm"],
                                V(x - width, y - half_y, z))
        _clear(envelope, rear, "IMU swept envelope")
        if not travel:
            _clear(envelope, doc.Head_Front.Shape, "IMU vs front")
    reach = screw["imu_length_mm"] - imu["pcb_thickness_mm"]
    for side in (-1, 1):
        base = V(x, y + side * pitch / 2, z)
        # A pilot is tapped before assembly; check the core, not the thread crests.
        pilot = Part.makeCylinder(float(p.IMUHoleR) - .01, reach + .5, base, -Z)
        _clear(pilot, rear, "IMU pilot too shallow")
        head = base + Z * imu["pcb_thickness_mm"]
        _clear(Part.makeCylinder(screw["head_diameter_mm"]/2, screw["head_height_mm"], head, Z),
               rear, "IMU screw head")
        # Insert a short driver sideways through the open seam, then lower it.
        tool = head + Z * screw["head_height_mm"]
        _clear(Part.makeCylinder(2.5, 82, tool, Z), rear, "IMU driver axis")
        _clear(Part.makeBox(55, 5, 80, tool + V(-2.5, -2.5, 2)), rear, "IMU driver entry")
    return {"pilot_mm": round(float(p.IMUPilotDepth), 3), "screw_reach_mm": round(reach, 3),
            "driver_paths": 2, "edge_hole_pitch_mm": pitch}


def _workspace_poses():
    """Reproduce the clearance cases in validate.py on the standalone head."""
    yield "neutral", (0, 0, 0, 0, 0, 0)
    for s in (-1, 1):
        for i, (name, limit) in enumerate(zip(("x", "y", "z", "roll", "pitch", "yaw"),
                                              (10, 10, 10, 20, 20, 25))):
            pose = [0] * 6
            pose[i] = s * limit
            yield f"{name}_{s*limit}", tuple(pose)
        yield f"comboA_{s}", (s * 6, s * 6, -5, s * 12, s * 12, s * 15)
        yield f"comboB_{s}", (-s * 6, s * 6, 5, -s * 12, s * 12, -s * 15)
        yield f"comboC_{s}", (s * 8, -s * 5, 0, s * 15, -s * 10, s * 18)


def _motion(doc, specs, torso, dz):
    """Register at the ball pattern, not at the shell origin or the eye line."""
    hub = _hub(doc.Params)
    upper_z = joint_frame_elevated(PROFILES["legs"][0], dz)[0].z
    shells = (doc.Head_Rear.Shape, doc.Head_Front.Shape)
    head = Part.makeCompound([*shells, *(s.Shape for s in _spacers(doc))])
    ball = specs["HW_UpperRodBall"]
    dia, thickness = ball["eye_envelope_mm"]
    pose_data = {}
    for name, pose in _workspace_poses():
        x, y, z, roll, pitch, yaw = pose
        rot = App.Rotation(yaw, pitch, roll)
        place = App.Placement(V(x, y, z + upper_z) - rot.multVec(hub), rot)
        moved = head.copy()
        moved.Placement = place
        gap = moved.distToShape(torso)[0]
        _require(gap > 1, f"{name}: only {gap:.3f} mm head to torso")
        rods, _ = solve_stewart_legs(dz, [(name, pose)])
        _require(len(rods) == 6, f"{name}: incomplete inverse kinematics")
        links = []
        for leg, (bottom, top) in zip(PROFILES["legs"], rods, strict=True):
            pivot, axis = joint_frame_elevated(leg, 0)
            a, b = (place.inverse().multVec(V(*point)) for point in (bottom, top))
            _require((b - hub - V(pivot.x, pivot.y, 0)).Length < .05, f"{name} rod centre error")
            direction = (a - b).normalize()
            normal = (axis - direction * axis.dot(direction)).normalize()
            links.append(Part.makeCylinder(dia / 2, thickness, b - normal * (thickness/2), normal))
            links.append(Part.makeCylinder(ball["rod_envelope_diameter_mm"]/2,
                                           (a - b).Length, b, direction))
        link_gap = Part.makeCompound(links).distToShape(head)[0]
        _require(link_gap > .25, f"{name}: rod envelope within {link_gap:.3f} mm of head")
        pose_data[name] = {"torso_mm": round(gap, 3), "rod_mm": round(link_gap, 3)}
    return pose_data


def _fit(doc, specs):
    p = doc.Params
    w, depth = float(p.MatrixSize), float(p.MatrixStackDepth)
    seat = float(p.MatrixFrontSeatX)
    hdr_x, hdr_y, hdr_z = specs["HW_MAX7219_32x32"]["header_clearance_envelope_mm"]
    eye = float(p.EyeOffsetY) * p.ScaleFactor
    _require(float(p.EyeOpeningR) + float(p.MatrixClearance) < w/2, "Round mask exposes PCB edge")
    _require(0 < float(p.MatrixClipPreload) < float(p.MatrixClipTravel),
             "Matrix wedge cannot engage behind the PCB")
    _require(0 < float(p.OutwardPreload) < float(p.ButtonY) - float(p.BeamY), "Invalid latch travel")
    slides = (0, .25, .5, 1, 2, 3, 4, 5, 6, 8, 10, 11, 13, 35)
    for state in (0, 2, 1):
        p.FitState = state
        _integrity(doc)
        rear, front = doc.Head_Rear.Shape, doc.Head_Front.Shape
        if state == 0:
            catches = rear.common(front).Solids
            _require(len(catches) == 2 and all(abs(s.CenterOfMass.y) > float(p.BeamY)
                     and s.Volume > 0 for s in catches), "Missing or misplaced cheek engagement")
        elif state == 2:
            for distance in slides:
                moving = front.copy()
                moving.translate(V(distance, 0, 0))
                _clear(moving, rear, f"Pressed cheek insertion at {distance} mm")
        else:
            _clear(front, rear, "Seated head shells")
            _require(front.distToShape(rear)[0] < .001, "No physical seam stop")
            for body in (doc.Head_Rear, doc.Head_Front):
                body.Shape.check(True)
        for y in (-eye, eye):
            travel = 60 if state == 2 else 0
            module = Part.makeBox(depth + travel, w, w, V(seat - depth - travel, y - w/2, -w/2))
            if state == 0:
                contacts = module.common(front).Solids
                _require(len(contacts) == 2 and all(s.Volume > 0 for s in contacts)
                         and contacts[0].CenterOfMass.z * contacts[1].CenterOfMass.z < 0,
                         "Both matrix wedges must engage")
                continue
            _clear(module, front, "Matrix insertion / contact")
            headers = Part.makeBox(hdr_x + travel, hdr_y, hdr_z,
                                   V(seat - depth - travel, y - hdr_y/2, -hdr_z/2))
            _clear(headers, front, "Matrix IN/OUT headers")
            if state == 1:
                _clear(module, rear, "Matrix vs rear")
                _clear(headers, rear, "Headers vs rear")
    return {"seam_sweep_mm": list(slides), "cheek_preload_mm": float(p.OutwardPreload),
            "clip_travel_mm": float(p.MatrixClipTravel), "clip_preload_mm": float(p.MatrixClipPreload)}


def _recompute(doc):
    p = doc.Params
    changes = {"Wall": 2.8, "MatrixSize": 32.4, "ScaleFactor": 1.02,
               "MatrixStackDepth": 13.3, "BallInboard": 3.9}
    original = {name: float(getattr(p, name)) for name in changes}
    old_vol = doc.Head_Rear.Shape.Volume
    try:
        for name, value in changes.items():
            setattr(p, name, value)
        _integrity(doc)
        _require(abs(doc.Head_Rear.Shape.Volume - old_vol) > 1, "Shell parameters disconnected")
        _require(abs(doc.Sk_MatrixSquareSockets.Shape.BoundBox.ZLength - 32.4
                     - 2 * float(p.MatrixClearance)) < .001, "Socket no longer follows matrix size")
        _require(abs(float(p.SpacerThickness) + float(p.BallInboard) +
                     float(p.NeckFlatDist) - float(p.RodBallStation)) < .001, "Spacer datum drift")
    finally:
        for name, value in original.items():
            setattr(p, name, value)
        _integrity(doc)
    _require(abs(doc.Head_Rear.Shape.Volume - old_vol) < .1, "Restoring head dimensions failed")


def verify_geometry(doc):
    specs = json.loads((ROOT / "cad_v2/hardware_specs.json").read_text())["components"]
    torso, dz = _torso()
    fit = _fit(doc, specs)
    _recompute(doc)
    return {
        "sketches_total": _integrity(doc),
        "assembly": fit,
        "minimum_loft_wall_mm": _skins(doc),
        "grilles": _grilles(doc),
        "neck": _neck(doc, specs, torso, dz),
        "imu": _imu(doc, specs),
        "motion_clearances": _motion(doc, specs, torso, dz),
        "provisional": {key: specs[key]["provisional_fields"] for key in
                        ("HW_MAX7219_32x32", "HW_IMU_GY521", "HW_UpperRodBall")},
    }


def verify_exports(doc, folder):
    p = doc.Params
    bodies = doc.findObjects("PartDesign::Body")
    step = Part.read(str(folder / "head-assembly.step"))
    volumes = sorted(b.Shape.Volume for b in bodies)
    restored = sorted(s.Volume for s in step.Solids)
    _require(len(volumes) == len(restored) == 8 and all(
        math.isclose(a, b, rel_tol=.001) for a, b in zip(volumes, restored)),
        "STEP did not preserve both shells and all six spacers")
    p.FitState = 0
    try:
        _integrity(doc)
        stats = {}
        for name in ("Head_Front", "Head_Rear", "RodSpacer", "EyeSocketFit"):
            mesh = Mesh.Mesh(str(folder / "stl" / f"{name}.stl"))
            bb = mesh.BoundBox
            dims = [bb.XLength, bb.YLength, bb.ZLength]
            _require(mesh.CountFacets > 0 and mesh.isSolid() and not mesh.hasNonManifolds()
                     and not mesh.hasSelfIntersections(), f"Invalid mesh: {name}")
            _require(abs(bb.ZMin) < .001 and all(d < DEFAULT_PARAMS["PrinterMax" + axis]
                     for axis, d in zip("XYZ", dims)), f"{name}: print orientation or build volume")
            if name != "EyeSocketFit":
                source = doc.getObject(name if name != "RodSpacer" else "RodSpacer_RearA")
                _require(math.isclose(mesh.Volume, source.Shape.Volume, rel_tol=.005),
                         f"{name} does not match the free-state solid")
            if name in ("Head_Front", "Head_Rear", "EyeSocketFit"):
                _check_feet(mesh, p, name)
            stats[name] = {"facets": mesh.CountFacets, "size_mm": [round(x, 3) for x in dims],
                           "volume_cm3": round(mesh.Volume / 1000, 4)}
        return stats
    finally:
        p.FitState = 1
        _integrity(doc)


def _check_feet(mesh, p, name):
    """Require actual triangles on the bed under every leaf, not just ZMin=0."""
    vertices, indices = mesh.Topology
    bed = []
    for tri in indices:
        a, b, c = (vertices[i] for i in tri)
        if max(a.z, b.z, c.z) < .001:
            bed.append(((a + b + c) / 3, (b - a).cross(c - a).Length / 2))
    if name == "Head_Rear":
        for sign in (-1, 1):
            area = sum(area for v, area in bed if abs(v.x) < 8.1 and sign * v.y > 80)
            _require(area > 50, "Cheek tip starts off the bed")
    else:
        y = float(p.EyeOffsetY) * p.ScaleFactor
        for eye in ((0,) if name == "EyeSocketFit" else (-y, y)):
            for sign in (-1, 1):
                area = sum(area for v, area in bed if 16 < sign*v.x < 24 and abs(v.y-eye) < 6.1)
                _require(area > 35, "Eye spring foot starts off the bed")


if __name__ == "__main__":
    doc = App.openDocument(str(OUT / "head-assembly.FCStd"))
    try:
        report = verify_geometry(doc)
        report["stls"] = verify_exports(doc, OUT)
        print("Full head: assembly, hardware, motion and exported solids passed")
    finally:
        App.closeDocument(doc.Name)
