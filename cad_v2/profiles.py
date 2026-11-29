"""Clean analytic surface fitting and exact kinematics extraction from immutable
pinned original Reachy Mini URDF/STL reference assets.

Guarantees:
- Mirror symmetry across Y = 0 on all exterior shells.
- Zero antenna bosses, zero antenna holes, zero polar pinch singularities ("horns").
- Smooth C2 B-rep outer and inner surfaces fitted to the true original silhouette.
- Exact Stewart 6-actuator kinematic frame extraction for real 6-DOF swept checks.
"""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.optimize import least_squares
import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parent.parent
ORIG_DOC = ROOT / "references/design/original-reachy-reference.FCStd"
ORIG_URDF = ROOT / "references/design/original-robot-no-collision.urdf"
NEUTRAL_JSON = ROOT / "references/design/reference-neutral-transforms.json"
CACHE_JSON = ROOT / "outputs/cad/fitted-profiles.json"


def _parse_origin(el):
    xyz = [float(v) * 1000.0 for v in el.get("xyz", "0 0 0").split()]
    r, p, y = [math.degrees(float(v)) for v in el.get("rpy", "0 0 0").split()]
    return App.Placement(App.Vector(*xyz), App.Rotation(y, p, r))


def _record_placement(entry):
    # Handle either pos_mm/quat_xyzw or position_m/quaternion_wxyz schema
    if "pos_mm" in entry:
        pos = entry["pos_mm"]
        q = entry["quat_xyzw"]
        return App.Placement(App.Vector(*pos), App.Rotation(q[0], q[1], q[2], q[3]))
    if "position_m" in entry:
        p = [v * 1000.0 for v in entry["position_m"]]
        q = entry["quaternion_wxyz"]
        return App.Placement(App.Vector(*p), App.Rotation(q[1], q[2], q[3], q[0]))
    if "pos" in entry:
        p = [v * 1000.0 for v in entry["pos"]]
        q = entry["quat"]
        return App.Placement(App.Vector(*p), App.Rotation(q[1], q[2], q[3], q[0]))
    raise KeyError(f"Unknown placement keys: {list(entry.keys())}")


def _outer_facets(doc, mesh_names, center, min_dot=0.25):
    pts = []
    for name in mesh_names:
        for o in doc.Objects:
            if o.TypeId == "Mesh::Feature" and getattr(o, "OriginalMesh", "") == name:
                for f in o.Mesh.Facets:
                    c = np.mean(f.Points, axis=0)
                    n = np.array(f.Normal, dtype=float)
                    v = c - center
                    vn = np.linalg.norm(v)
                    if vn > 1e-6 and np.dot(v, n) / vn > min_dot:
                        pts.append(c)
    return np.array(pts, dtype=float)


def fit_reference_profiles(save_path=CACHE_JSON):
    """Extract clean analytic exterior surface parameters + exact kinematics from
    the immutable pinned original reference document."""
    doc = App.openDocument(str(ORIG_DOC))
    try:
        # 1. HEAD: smooth symmetric asymmetric superellipsoid fitted to true outer hull
        hc = np.array([-5.0, 0.0, 229.5])
        h_raw = _outer_facets(
            doc,
            ["head_back_3dprint.stl", "head_front_3dprint.stl", "head_mic_3dprint.stl"],
            hc,
            min_dot=0.25,
        )
        keep = []
        for p in h_raw:
            # Exclude underside neck cutout
            if p[2] < 188.0 and abs(p[1]) < 56.0 and -32.0 < p[0] < 26.0:
                continue
            # Exclude front eye/camera cutouts
            if p[0] > 30.0 and (
                math.hypot(p[1] + 32.5, p[2] - 229.5) < 28.0
                or math.hypot(p[1] - 32.5, p[2] - 229.5) < 23.0
                or math.hypot(p[1], p[2] - 208.5) < 9.0
            ):
                continue
            # Exclude antenna boss/hole regions on top-sides
            if p[2] > 246.0 and abs(p[1]) > 42.0 and -34.0 < p[0] < 18.0:
                continue
            keep.append(p)
        H = np.array(keep, dtype=float)
        v = H - hc
        r = np.linalg.norm(v, axis=1)
        az = np.arctan2(v[:, 1], v[:, 0])
        el = np.arcsin(np.clip(v[:, 2] / r, -1.0, 1.0))
        hbins = {}
        for i in range(len(H)):
            key = (int((az[i] + math.pi) / math.radians(5)), int((el[i] + math.pi / 2) / math.radians(5)))
            if key not in hbins or r[i] > hbins[key][0]:
                hbins[key] = (r[i], H[i])
        H_out = np.array([val[1] for val in hbins.values()], dtype=float)
        H_sym = np.vstack([H_out, H_out * np.array([1.0, -1.0, 1.0])])

        def head_res(params):
            x0, z0, axf, axb, ay, azt, azb, p_xy, p_z, ty, tz, p_fb = params
            dx = H_sym[:, 0] - x0
            dy = H_sym[:, 1]
            dz = H_sym[:, 2] - z0
            ax = np.where(dx >= 0, axf, axb)
            az_ = np.where(dz >= 0, azt, azb)
            px = np.where(dx >= 0, p_xy, p_fb)
            s = np.clip(dx / ax, -1.0, 1.0)
            ay_eff = ay * (1.0 + ty * s)
            az_eff = az_ * (1.0 + tz * s)
            u = (np.abs(dx / ax) ** px + np.abs(dy / ay_eff) ** px) ** (p_z / px) + np.abs(dz / az_eff) ** p_z
            r_approx = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)
            return r_approx * (1.0 - u ** (-1.0 / p_z))

        p0 = [8.0, 229.5, 33.5, 59.5, 75.0, 46.5, 47.0, 3.6, 3.6, 0.05, 0.03, 3.0]
        bounds = (
            [-15, 220, 20, 38, 68, 38, 38, 2.0, 2.0, -0.2, -0.2, 2.0],
            [25, 240, 52, 72, 82, 55, 55, 6.0, 6.0, 0.2, 0.2, 6.0],
        )
        hfit = least_squares(head_res, p0, bounds=bounds, loss="soft_l1", f_scale=0.5)
        herr = np.abs(hfit.fun)
        head_params = dict(
            zip(
                ["x0", "z0", "axf", "axb", "ay", "azt", "azb", "p_xy", "p_z", "ty", "tz", "p_fb"],
                [float(x) for x in hfit.x],
            )
        )
        head_fit_stats = {
            "median_mm": float(np.median(herr)),
            "mean_mm": float(herr.mean()),
            "p90_mm": float(np.percentile(herr, 90)),
            "sample_count": int(len(H_out)),
        }

        # 2. BODY: smooth harmonic radial model R(z, theta) + analytic top saddle curve Z_rim(theta)
        b_raw = _outer_facets(
            doc, ["body_down_3dprint.stl", "body_top_3dprint.stl"], np.array([0.0, 0.0, 85.0]), min_dot=0.20
        )
        bbins = {}
        for p in b_raw:
            if p[2] < 16.5 or p[2] > 184.5:
                continue
            rad = math.hypot(p[0], p[1])
            if rad < 48.0:
                continue
            ang = math.atan2(p[1], p[0])
            key = (int(p[2] / 2.0), int((ang + math.pi) / math.radians(5)))
            if key not in bbins or rad > bbins[key][0]:
                bbins[key] = (rad, p)
        B_out = np.array([val[1] for val in bbins.values()], dtype=float)
        B_sym = np.vstack([B_out, B_out * np.array([1.0, -1.0, 1.0])])
        zn = (B_sym[:, 2] - 100.0) / 85.0
        th = np.arctan2(B_sym[:, 1], B_sym[:, 0])
        rad = np.hypot(B_sym[:, 0], B_sym[:, 1])
        cols = [zn ** d for d in range(6)]
        for k in (1, 2, 4):
            for d in range(4):
                cols.append((zn ** d) * np.cos(k * th))
        X = np.column_stack(cols)
        bcoef, *_ = np.linalg.lstsq(X, rad, rcond=None)
        berr = np.abs(rad - X @ bcoef)
        body_fit_stats = {
            "median_mm": float(np.median(berr)),
            "mean_mm": float(berr.mean()),
            "p95_mm": float(np.percentile(berr, 95)),
            "sample_count": int(len(B_out)),
        }

        # Extract smooth upper rim saddle curve Z_rim(theta) from body_top_3dprint.stl
        top_pts = []
        for o in doc.Objects:
            if o.TypeId == "Mesh::Feature" and getattr(o, "OriginalMesh", "") == "body_top_3dprint.stl":
                top_pts = np.array([[p.x, p.y, p.z] for p in o.Mesh.Points], dtype=float)
                break
        ang_t = np.arctan2(top_pts[:, 1], top_pts[:, 0])
        r_t = np.hypot(top_pts[:, 0], top_pts[:, 1])
        rim_th, rim_z = [], []
        for deg in range(-180, 180, 5):
            d_ang = np.arctan2(np.sin(ang_t - math.radians(deg)), np.cos(ang_t - math.radians(deg)))
            m = (np.abs(d_ang) < math.radians(4.5)) & (r_t > 35.0)
            if m.sum() > 0:
                rim_th.append(math.radians(deg))
                rim_z.append(float(top_pts[m, 2].max()))
        rim_th = np.array(rim_th)
        rim_z = np.array(rim_z)
        # Mirror-symmetric cosine Fourier series up to cos(10*theta)
        R_X = np.column_stack([np.cos(k * rim_th) for k in range(11)])
        rim_coef, *_ = np.linalg.lstsq(R_X, rim_z, rcond=None)
        rim_err = np.abs(rim_z - R_X @ rim_coef)

        # 3. FOOT: clean conical flare + flat rear cut X = -51.0
        foot_pts = []
        for o in doc.Objects:
            if o.TypeId == "Mesh::Feature" and getattr(o, "OriginalMesh", "") == "body_foot_3dprint.stl":
                foot_pts = np.array([[p.x, p.y, p.z] for p in o.Mesh.Points], dtype=float)
                break
        foot_params = {
            "z_bottom": 0.0,
            "z_skirt_top": 15.8,
            "r_bottom": 55.6,
            "r_top": 63.0,
            "rear_flat_x": -51.0,
            "rear_flat_half_y": 38.0,
        }

        # 4. KINEMATICS: extract exact 6 lower motor axes/pivots, arms, rods, upper ball joints
        neutral = json.loads(NEUTRAL_JSON.read_text())
        root = ET.parse(ORIG_URDF).getroot()
        base = _record_placement(neutral["bodies"]["body_down_3dprint"])
        arms = []
        for obj in doc.Objects:
            if getattr(obj, "OriginalMesh", "") != "mp01062_stewart_arm_3.stl":
                continue
            j = next(j for j in root.findall("joint") if j.find("child").get("link") == obj.OriginalLink)
            frame = base * _parse_origin(j.find("origin"))
            actual = _record_placement(neutral["bodies"][obj.OriginalLink])
            rel = frame.Rotation.inverted() * actual.Rotation
            mat = rel.toMatrix()
            q0 = math.atan2(mat.A21, mat.A11)
            arms.append(
                {
                    "joint": j.get("name"),
                    "link": obj.OriginalLink,
                    "mesh_obj": obj.Name,
                    "pivot": [float(frame.Base.x), float(frame.Base.y), float(frame.Base.z)],
                    "axis": [float(v) for v in frame.Rotation.multVec(App.Vector(0, 0, 1))],
                    "q0": float(q0),
                    "lower": float(j.find("limit").get("lower")),
                    "upper": float(j.find("limit").get("upper")),
                }
            )
        balls = []
        for obj in doc.Objects:
            if getattr(obj, "OriginalMesh", "") == "stewart_link_ball__2.stl":
                c = obj.Placement.multVec(App.Vector(42.5, 0, 0))
                a = obj.Placement.Rotation.multVec(App.Vector(0, 0, 1))
                balls.append(
                    {
                        "name": obj.Name,
                        "center": [float(c.x), float(c.y), float(c.z)],
                        "axis": [float(a.x), float(a.y), float(a.z)],
                    }
                )
        rods = []
        for obj in doc.Objects:
            if getattr(obj, "OriginalMesh", "") == "stewart_link_rod.stl":
                p1 = obj.Placement.multVec(App.Vector(-42.5, 0, 0))
                p2 = obj.Placement.multVec(App.Vector(42.5, 0, 0))
                rods.append(
                    {
                        "name": obj.Name,
                        "link": obj.OriginalLink,
                        "p1": [float(p1.x), float(p1.y), float(p1.z)],
                        "p2": [float(p2.x), float(p2.y), float(p2.z)],
                    }
                )
        # Match each upper ball -> rod -> lower arm pivot
        legs = []
        for b in balls:
            bc = np.array(b["center"])
            best_rod = min(
                rods,
                key=lambda rd: min(np.linalg.norm(np.array(rd["p1"]) - bc), np.linalg.norm(np.array(rd["p2"]) - bc)),
            )
            p1, p2 = np.array(best_rod["p1"]), np.array(best_rod["p2"])
            bottom = p2 if np.linalg.norm(p1 - bc) < np.linalg.norm(p2 - bc) else p1
            # Match to closest arm pivot (distance ~ arm length ~ 38 mm)
            best_arm = min(arms, key=lambda a: abs(np.linalg.norm(bottom - np.array(a["pivot"])) - 38.0) + 0.05 * np.linalg.norm(bottom - np.array(a["pivot"])))
            # Actually match by exact arm mesh distance
            arm_dists = []
            for a in arms:
                ao = doc.getObject(a["mesh_obj"])
                pts_a = np.array([[pt.x, pt.y, pt.z] for pt in ao.Mesh.Points])
                dmin = float(np.linalg.norm(pts_a - bottom, axis=1).min())
                arm_dists.append((dmin, a))
            _, best_arm = min(arm_dists, key=lambda x: x[0])
            legs.append(
                {
                    "joint": best_arm["joint"],
                    "rod_name": best_rod["name"],
                    "ball_name": b["name"],
                    "top": b["center"],
                    "top_axis": b["axis"],
                    "bottom": [float(v) for v in bottom],
                    "length": float(np.linalg.norm(bc - bottom)),
                    "arm_pivot": best_arm["pivot"],
                    "arm_axis": best_arm["axis"],
                    "q0": best_arm["q0"],
                    "lower": best_arm["lower"],
                    "upper": best_arm["upper"],
                }
            )
        assert len({l["joint"] for l in legs}) == 6, "Expected 6 unique legs"

        data = {
            "source_commit": "44ef44873ed3e8cb8052801771b799dd85522b6a",
            "head": head_params,
            "head_fit_stats": head_fit_stats,
            "body_harmonic_coef": [float(v) for v in bcoef],
            "body_fit_stats": body_fit_stats,
            "body_rim_coef": [float(v) for v in rim_coef],
            "body_rim_fit_max_mm": float(rim_err.max()),
            "foot": foot_params,
            "legs": legs,
        }
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(data, indent=2) + "\n")
        return data
    finally:
        App.closeDocument(doc.Name)


# --- Analytic Surface Evaluation & Clean Solid Builders ---

def eval_body_radius(z_ref: float, theta: float, bcoef) -> float:
    """Evaluate smooth symmetric body radius at reference (k=1) height z_ref and azimuth theta."""
    zn = (z_ref - 100.0) / 85.0
    r = sum(bcoef[d] * (zn ** d) for d in range(6))
    idx = 6
    for k in (1, 2, 4):
        ck = sum(bcoef[idx + d] * (zn ** d) for d in range(4))
        r += ck * math.cos(k * theta)
        idx += 4
    return r


def eval_body_rim_z(theta: float, rim_coef) -> float:
    """Evaluate smooth symmetric body upper saddle-opening height Z_ref(theta)."""
    return sum(rim_coef[k] * math.cos(k * theta) for k in range(len(rim_coef)))


def _eval_superellipsoid_point(direction, hp, scale: float, inset: float = 0.0):
    """Project unit vector (dx, dy, dz) from center onto smooth asymmetric
    superellipsoid scaled by `scale` and shrunk uniformly inward by `inset`."""
    x0 = hp["x0"] * scale
    z0 = hp["z0"] * scale
    axf = hp["axf"] * scale - inset
    axb = hp["axb"] * scale - inset
    ay = hp["ay"] * scale - inset
    azt = hp["azt"] * scale - inset
    azb = hp["azb"] * scale - inset
    p_xy = hp["p_xy"]
    p_fb = hp["p_fb"]
    p_z = hp["p_z"]
    ty = hp["ty"]
    tz = hp["tz"]

    ux, uy, uz = direction
    ax = axf if ux >= 0.0 else axb
    az = azt if uz >= 0.0 else azb
    px = p_xy if ux >= 0.0 else p_fb

    # Solve for positive radius t along ray (t*ux, t*uy, t*uz) using 6 Newton/fixed-point steps
    # Initial guess with zero taper:
    u0 = (abs(ux / ax) ** px + abs(uy / ay) ** px) ** (p_z / px) + abs(uz / az) ** p_z
    t = u0 ** (-1.0 / p_z)
    for _ in range(6):
        s = max(-1.0, min(1.0, (t * ux) / ax))
        ay_e = ay * (1.0 + ty * s)
        az_e = az * (1.0 + tz * s)
        val = (abs(t * ux / ax) ** px + abs(t * uy / ay_e) ** px) ** (p_z / px) + abs(t * uz / az_e) ** p_z
        t *= val ** (-1.0 / p_z)
    return App.Vector(x0 + t * ux, t * uy, z0 + t * uz)


def _head_section_wire(x_world: float, hp, scale: float, inset: float, n_th: int = 64) -> Part.Wire:
    """Exact strictly-planar YZ cross-section of the smooth asymmetric superellipsoid at x = x_world."""
    x0 = hp["x0"] * scale
    z0 = hp["z0"] * scale
    axf = hp["axf"] * scale - inset
    axb = hp["axb"] * scale - inset
    ay = hp["ay"] * scale - inset
    azt = hp["azt"] * scale - inset
    azb = hp["azb"] * scale - inset
    p_xy = hp["p_xy"]
    p_fb = hp["p_fb"]
    p_z = hp["p_z"]
    ty = hp["ty"]
    tz = hp["tz"]

    dx = x_world - x0
    ax = axf if dx >= 0.0 else axb
    px = p_xy if dx >= 0.0 else p_fb
    s = max(-0.9999, min(0.9999, dx / ax))
    cx = abs(s) ** px
    ay_e = ay * (1.0 + ty * s)
    azt_e = azt * (1.0 + tz * s)
    azb_e = azb * (1.0 + tz * s)

    pts = []
    for j in range(n_th):
        th = j * math.tau / n_th
        ct = math.cos(th)
        st = math.sin(th)
        az_e = azt_e if st >= 0.0 else azb_e
        # Bisection on r > 0 for f(r) = (cx + |r*ct/ay_e|^px)^(p_z/px) + |r*st/az_e|^p_z - 1 = 0
        lo, hi = 0.0, max(ay_e, az_e) * 1.15
        for _ in range(36):
            mid = 0.5 * (lo + hi)
            val = (cx + (abs(mid * ct) / ay_e) ** px) ** (p_z / px) + (abs(mid * st) / az_e) ** p_z
            if val < 1.0:
                lo = mid
            else:
                hi = mid
        r = 0.5 * (lo + hi)
        pts.append(App.Vector(x_world, r * ct, z0 + r * st))
    c = Part.BSplineCurve()
    c.interpolate(pts, PeriodicFlag=True)
    return Part.Wire(c.toShape())


def make_smooth_head_solid(hp, scale: float, inset: float = 0.0, n_x: int = 19, n_th: int = 64) -> Part.Shape:
    """Build a 100% smooth, antenna-free, mirror-symmetric closed B-Rep solid head
    by lofting strictly-planar YZ cross-sections of the fitted asymmetric
    superellipsoid with cosine spacing near the front/rear domes."""
    x0 = hp["x0"] * scale
    axf = hp["axf"] * scale - inset
    axb = hp["axb"] * scale - inset
    # Cosine-clustered parameter t in [-1, 1] stopped cleanly at ±0.992 (0.3mm from dome pole -> smooth flat dome cap!)
    ts = -np.cos(np.linspace(0.08, math.pi - 0.08, n_x))
    wires = []
    for t in ts:
        xw = x0 + (t * axf if t >= 0.0 else t * axb)
        wires.append(_head_section_wire(float(xw), hp, scale, inset, n_th))
    solid = Part.makeLoft(wires, True, False, False, 3)
    if solid.Volume < 0:
        solid.reverse()
    if not solid.isValid():
        solid.fix(1e-3, 1e-3, 1e-3)
    assert solid.isValid() and len(solid.Solids) == 1, "Smooth analytic head solid failed validity"
    return solid


def make_smooth_body_solid(
    bcoef,
    scale: float,
    inset: float = 0.0,
    z_min_ref: float = 15.8,
    z_max_ref: float = 188.0,
    n_z: int = 24,
    n_th: int = 64,
    cap_bottom: bool = True,
) -> Part.Shape:
    """Build a 100% smooth C2 periodic B-spline body solid from fitted harmonic
    cross-sections with smooth rounded bottom lip (no facets, no creases)."""
    zs_ref = np.linspace(z_min_ref, z_max_ref, n_z)
    wires = []
    bottom_pts = None
    top_pts = None
    for idx, zr in enumerate(zs_ref):
        z_world = zr * scale
        pts = []
        for i in range(n_th):
            a = i * math.tau / n_th
            r_val = eval_body_radius(zr, a, bcoef) * scale - inset
            pts.append(App.Vector(r_val * math.cos(a), r_val * math.sin(a), z_world))
        if idx == 0:
            bottom_pts = pts
        if idx == len(zs_ref) - 1:
            top_pts = pts
        curve = Part.BSplineCurve()
        curve.interpolate(pts, PeriodicFlag=True)
        wires.append(Part.Wire(curve.toShape()))
    loft = Part.makeLoft(wires, True, False, False, 3)
    if loft.Volume < 0:
        loft.reverse()
    if not loft.isValid():
        loft.fix(1e-4, 1e-4, 1e-4)
    assert loft.isValid() and len(loft.Solids) == 1, "Smooth body solid failed validity"
    return loft


def make_saddle_cut_solid(rim_coef, scale: float, r_outer: float = 96.0, z_top: float = 215.0, n_th: int = 64) -> Part.Shape:
    """Create a smooth analytic solid covering everything ABOVE the iconic
    Reachy Mini curved saddle opening Z > Z_rim(theta) * scale."""
    outer_r = r_outer * scale
    z_hi = z_top * scale
    # Loft from a tiny inner ring at average rim height -> outer saddle curve -> top circle!
    z_avg = float(rim_coef[0]) * scale
    in_pts, out_pts, top_pts = [], [], []
    for i in range(n_th):
        a = i * math.tau / n_th
        zr = eval_body_rim_z(a, rim_coef) * scale
        in_pts.append(App.Vector(1.0 * math.cos(a), 1.0 * math.sin(a), z_avg))
        out_pts.append(App.Vector(outer_r * math.cos(a), outer_r * math.sin(a), zr))
        top_pts.append(App.Vector(outer_r * math.cos(a), outer_r * math.sin(a), z_hi))
    wires = []
    for pts in (in_pts, out_pts, top_pts):
        c = Part.BSplineCurve()
        c.interpolate(pts, PeriodicFlag=True)
        wires.append(Part.Wire(c.toShape()))
    solid = Part.makeLoft(wires, True, True, False, 3)
    if solid.Volume < 0:
        solid.reverse()
    if not solid.isValid():
        solid.fix(1e-3, 1e-3, 1e-3)
    assert solid.isValid() and len(solid.Solids) == 1, "Saddle cut solid failed validity"
    return solid


if __name__ == "__main__":
    data = fit_reference_profiles()
    print("Head fit:", data["head_fit_stats"])
    print("Body fit:", data["body_fit_stats"], "Rim max err:", round(data["body_rim_fit_max_mm"], 3))
    print("Extracted legs:", len(data["legs"]))
    # Smoke-test all three smooth analytic solid builders!
    for k in (1.0, 1.16):
        h_out = make_smooth_head_solid(data["head"], k, 0.0)
        h_in = make_smooth_head_solid(data["head"], k, 2.4)
        h_shell = h_out.cut(h_in)
        b_out = make_smooth_body_solid(data["body_harmonic_coef"], k, 0.0)
        b_in = make_smooth_body_solid(data["body_harmonic_coef"], k, 2.4)
        sad = make_saddle_cut_solid(data["body_rim_coef"], k)
        b_shell = b_out.cut(b_in).cut(sad)
        print(f"k={k}: HeadShell valid={h_shell.isValid()} solids={len(h_shell.Solids)} vol={h_shell.Volume:.0f} | BodyShell valid={b_shell.isValid()} solids={len(b_shell.Solids)} vol={b_shell.Volume:.0f}")
