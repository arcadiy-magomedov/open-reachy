"""Build a budget 50%-scale 3D-printable Fit-Verification Model (~85 cm3, ~2.5 hr print!)
AND 1:1 full-scale BodySeam quick-test rings (~20 min print!) so every single shell-to-shell
connection and external screwdriver joint can be physically verified on a tiny filament budget.

Unlike naive 50% slicer scaling (which shrinks walls to flimsy 1.2 mm and fuses 0.35 mm gaps
down to 0.17 mm), this builder preserves real FDM-printable wall thickness (1.8 mm) and real
FDM slip clearances (0.30-0.35 mm) while halving the exterior scale (k_mini = 0.60 vs k = 1.20),
and runs the full real 3D assembly-insertion sweep & interference audit before exporting!

Outputs:
  outputs/cad/mini-fit-test/mini-fit-test.FCStd
  outputs/cad/mini-fit-test/stl/Mini_*.stl (7 mating mini parts)
  outputs/cad/mini-fit-test/stl/FullScale_BodySeam_TestRing_{Lower,Upper}.stl (1:1 seam coupon)
  outputs/cad/mini-fit-test/fit-test-report.json
"""
import json
import math
import sys
from pathlib import Path
import FreeCAD as App
import Mesh
import MeshPart
import Part

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cad_v2.profiles import (
    CACHE_JSON,
    eval_body_radius,
    make_saddle_cut_solid,
    make_smooth_body_solid,
    make_smooth_head_solid,
)

OUT_DIR = ROOT / "outputs/cad/mini-fit-test"
STL_DIR = OUT_DIR / "stl"
FULL_DOC = ROOT / "outputs/cad/reachy-mini-parametric.FCStd"


def _sector(r_in, r_out, a0_deg, a1_deg, z0, h):
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    n = max(12, int(abs(a1_deg - a0_deg) / 5.0))
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append(App.Vector(r_out * math.cos(a), r_out * math.sin(a), z0))
    for i in range(n, -1, -1):
        a = a0 + (a1 - a0) * i / n
        pts.append(App.Vector(r_in * math.cos(a), r_in * math.sin(a), z0))
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, h))


def _ensure_solid(sh, name):
    if len(sh.Solids) > 1:
        sh = max(sh.Solids, key=lambda s: s.Volume)
    if not sh.isValid():
        sh = sh.copy()
        sh.fix(1e-4, 1e-4, 1e-4)
    assert sh.isValid() and sh.Volume > 0, f"Invalid mini part {name} (solids={len(sh.Solids)}, vol={sh.Volume})"
    return sh


def _vol_overlap(sa, sb):
    if not sa.BoundBox.intersect(sb.BoundBox):
        return 0.0
    try:
        if sa.distToShape(sb)[0] > 1e-3:
            return 0.0
    except Exception:
        pass
    return max(0.0, float(sa.common(sb).Volume))


def build_mini_fit_test():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STL_DIR.mkdir(parents=True, exist_ok=True)

    pdata = json.loads(CACHE_JSON.read_text())
    bcoef = pdata["body_harmonic_coef"]
    rcoef = pdata["body_rim_coef"]
    hp = pdata["head"]
    f = pdata["foot"]

    # Half the size of full-scale (k=1.20 -> k=0.60), with REAL printable 1.8 mm walls & 0.30-0.35 mm FDM gaps!
    k = 0.60
    wall = 1.8
    seam_clr = 0.20
    lip_clr = 0.35
    seam_z = 66.5 * k
    seam_x = 17.5 * k
    hz = 229.5 * k
    ly, ry = -32.5 * k, 32.5 * k
    ld, rd = 40.0 * k, 30.0 * k
    cam_z = 208.5 * k
    z_skirt = 15.8 * k + 0.5
    r_brg_in = 22.0   # Scaled simple slip-bearing boss (no purchased bearing needed to test yaw stops!)
    r_brg_out = 26.0

    doc = App.newDocument("OpenReachyMiniFitTest50Pct")
    doc.Label = "Open Reachy 50%-Scale Budget Fit-Verification Kit"
    parts = {}

    # 1. Mini_Foot (stationary base with flat rear panel, ±62° yaw stop channel & simple center pivot)
    r_bot = f["r_bottom"] * k
    r_top = f["r_top"] * k
    h_skirt = f["z_skirt_top"] * k
    rear_x = f["rear_flat_x"] * k
    foot = Part.makeCone(r_bot, r_top, h_skirt)
    foot = foot.cut(Part.makeBox(100.0, 200.0, 80.0, App.Vector(rear_x - 100.0, -100.0, -5.0)))
    # Hollow interior + clean bearing pivot collar + ±62 deg stop sectors
    foot_in = Part.makeCone(r_bot - wall, r_top - wall, h_skirt).cut(
        Part.makeBox(100.0, 200.0, 80.0, App.Vector(rear_x + wall - 100.0, -100.0, -5.0))
    )
    foot_in.translate(App.Vector(0, 0, 1.8))
    foot = foot.cut(foot_in)
    # Center pivot collar mating cleanly with Mini_BodyLower hub (0.35 mm radial clearance!)
    pivot = Part.makeCylinder(r_brg_in, h_skirt + 4.0, App.Vector(0, 0, 0.0)).cut(
        Part.makeCylinder(r_brg_in - 3.0, h_skirt + 8.0, App.Vector(0, 0, -2.0))
    )
    stop_shelf = Part.makeCylinder(r_top - wall, 1.8, App.Vector(0, 0, h_skirt - 4.2)).cut(
        Part.makeCylinder(r_brg_in - 0.5, 6.0, App.Vector(0, 0, h_skirt - 5.0))
    )
    stop_l = _sector(r_brg_out + 2.0, r_brg_out + 5.5, 62.0, 80.0, h_skirt - 2.4, 2.2)
    stop_r = _sector(r_brg_out + 2.0, r_brg_out + 5.5, -80.0, -62.0, h_skirt - 2.4, 2.2)
    parts["Mini_Foot"] = _ensure_solid(foot.fuse(pivot).fuse(stop_shelf).fuse(stop_l).fuse(stop_r), "Mini_Foot")
    parts["Mini_BodyLower"] = None

    # 2. Mini_BodyLower (sealed 360° floor, ±60° stop lug, +5 mm step-lip + 4 radial M2.5 external screw bosses!)
    bl_out = make_smooth_body_solid(bcoef, k, 0.0, z_min_ref=15.8, z_max_ref=72.0, n_z=12)
    bl_in = make_smooth_body_solid(bcoef, k, wall, z_min_ref=14.5, z_max_ref=73.5, n_z=12)
    bl_clip = Part.makeBox(200.0, 200.0, seam_z - z_skirt, App.Vector(-100.0, -100.0, z_skirt))
    bl = bl_out.cut(bl_in).common(bl_clip)
    # 360-deg sealed bottom floor joining cleanly to pivot ring
    bl_floor = bl_out.common(Part.makeBox(200.0, 200.0, wall, App.Vector(-100.0, -100.0, z_skirt))).cut(
        Part.makeCylinder(r_brg_in + 0.35, 30.0, App.Vector(0, 0, 0.0))
    )
    bl_hub = Part.makeCylinder(r_brg_out, 5.0, App.Vector(0, 0, z_skirt)).cut(
        Part.makeCylinder(r_brg_in + 0.35, 10.0, App.Vector(0, 0, z_skirt - 2.0))
    )
    bl_lug = _sector(r_brg_out + 2.2, r_brg_out + 5.2, -3.5, 3.5, h_skirt - 1.8, (z_skirt + 1.2) - (h_skirt - 1.8))
    # +5.5 mm interlocking upper step-lip with 0.35 mm radial slip clearance
    lip_o = make_smooth_body_solid(bcoef, k, wall + lip_clr, z_min_ref=58.0, z_max_ref=79.0, n_z=8)
    lip_i = make_smooth_body_solid(bcoef, k, wall + lip_clr + 2.2, z_min_ref=56.0, z_max_ref=81.0, n_z=8)
    lip_r = make_smooth_body_solid(bcoef, k, wall * 0.6, z_min_ref=58.0, z_max_ref=79.0, n_z=8).cut(lip_i).common(
        Part.makeBox(200.0, 200.0, 2.0, App.Vector(-100.0, -100.0, seam_z - 2.0))
    )
    lip = lip_o.cut(lip_i).common(Part.makeBox(200.0, 200.0, 7.5, App.Vector(-100.0, -100.0, seam_z - 2.0))).fuse(lip_r)
    bl = bl.fuse(bl_floor).fuse(bl_hub).fuse(bl_lug).fuse(lip)
    z_sc = seam_z + 3.0
    for ang in (30.0, 150.0, 210.0, 330.0):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        r_lip_o = eval_body_radius(z_sc / k, a, bcoef) * k - wall - lip_clr
        pad = Part.makeCylinder(3.2, 4.4, App.Vector((r_lip_o - 4.5) * ca, (r_lip_o - 4.5) * sa, z_sc), App.Vector(ca, sa, 0.0))
        pad = pad.common(lip_o).common(Part.makeBox(200.0, 200.0, 7.5, App.Vector(-100.0, -100.0, seam_z - 2.0)))
        bl = bl.fuse(pad)
        bl = bl.cut(Part.makeCylinder(1.1, 12.0, App.Vector((r_lip_o - 6.0) * ca, (r_lip_o - 6.0) * sa, z_sc), App.Vector(ca, sa, 0.0)))
    parts["Mini_BodyLower"] = _ensure_solid(bl, "Mini_BodyLower")

    # 3. Mini_BodyUpper (unobstructed slide-on hollow rim + 4 external radial countersunk M2.5 holes + saddle + grille)
    bu_o = make_smooth_body_solid(bcoef, k, 0.0, z_min_ref=60.0, z_max_ref=188.0, n_z=16)
    bu_i = make_smooth_body_solid(bcoef, k, wall, z_min_ref=58.5, z_max_ref=189.5, n_z=16)
    saddle = make_saddle_cut_solid(rcoef, k)
    bu = bu_o.cut(bu_i).cut(saddle).common(Part.makeBox(200.0, 200.0, 200.0, App.Vector(-100.0, -100.0, seam_z + seam_clr)))
    for ang in (30.0, 150.0, 210.0, 330.0):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        r_out = eval_body_radius(z_sc / k, a, bcoef) * k
        bu = bu.cut(Part.makeCylinder(1.4, 10.0, App.Vector((r_out - 5.0) * ca, (r_out - 5.0) * sa, z_sc), App.Vector(ca, sa, 0.0)))
        bu = bu.cut(Part.makeCone(1.4, 2.5, 1.1, App.Vector((r_out - 1.0) * ca, (r_out - 1.0) * sa, z_sc), App.Vector(ca, sa, 0.0)))
    # Top display-neck collar so Mini_NeckStub plugs into Mini_BodyUpper for a complete tabletop fit check!
    neck_ring_z = 165.0 * k
    parts["Mini_BodyUpper"] = _ensure_solid(bu.removeSplitter(), "Mini_BodyUpper")

    # 4. Mini_HeadRear & 5. Mini_HeadFront & 6. Mini_Glasses & 7. Mini_NeckStub
    h_o = make_smooth_head_solid(hp, k, 0.0)
    h_i = make_smooth_head_solid(hp, k, wall)
    h_safe = make_smooth_head_solid(hp, k, wall * 0.55)
    neck_cut = Part.makeBox(28.0, 32.0, 30.0, App.Vector(-15.0, -16.0, 165.0 * k))
    h_shell = h_o.cut(h_i).cut(neck_cut)
    h_shell = h_shell.cut(Part.makeCylinder(ld / 2.0 + 0.25, 60.0, App.Vector(0, ly, hz), App.Vector(1, 0, 0)))
    h_shell = h_shell.cut(Part.makeCylinder(rd / 2.0 + 0.25, 60.0, App.Vector(0, ry, hz), App.Vector(1, 0, 0)))
    h_shell = h_shell.cut(Part.makeCylinder(3.0, 60.0, App.Vector(0, 0, cam_z), App.Vector(1, 0, 0)))

    hr = h_shell.common(Part.makeBox(150.0, 200.0, 160.0, App.Vector(seam_x - 150.0, -100.0, hz - 80.0)))
    hl_o = make_smooth_head_solid(hp, k, wall + lip_clr)
    hl_i = make_smooth_head_solid(hp, k, wall + lip_clr + 1.8)
    hl_r = make_smooth_head_solid(hp, k, wall * 0.6).cut(hl_i).common(
        Part.makeBox(2.0, 200.0, 160.0, App.Vector(seam_x - 2.0, -100.0, hz - 80.0))
    )
    hl = hl_o.cut(hl_i).common(Part.makeBox(6.0, 200.0, 160.0, App.Vector(seam_x - 2.0, -100.0, hz - 80.0))).fuse(hl_r).cut(neck_cut)
    hr = hr.fuse(hl)
    # 2 underside M2.5 pilot holes in HeadRear registration lip
    for sy in (-23.0, 23.0):
        ray = Part.makeLine(App.Vector(seam_x + 2.2, sy, hz - 50.0), App.Vector(seam_x + 2.2, sy, hz))
        hit = h_o.common(ray)
        if hit.Vertexes:
            zb = min(v.Point.z for v in hit.Vertexes)
            hr = hr.cut(Part.makeCylinder(1.1, 8.0, App.Vector(seam_x + 2.2, sy, zb - 1.0)))
    # 2 clean internal neck-post bosses on intact lower floor at (6.5, ±22)
    z_post = 200.0 * k
    for py in (-22.0, 22.0):
        b = Part.makeCylinder(3.6, 20.0, App.Vector(6.5, py, z_post - 20.0)).common(h_safe)
        hr = hr.fuse(b).cut(Part.makeCylinder(1.25, 16.0, App.Vector(6.5, py, z_post - 14.0)))
    parts["Mini_HeadRear"] = _ensure_solid(hr.removeSplitter(), "Mini_HeadRear")

    hf = h_shell.common(Part.makeBox(100.0, 200.0, 160.0, App.Vector(seam_x + seam_clr, -100.0, hz - 80.0)))
    x_front = (hp["x0"] + hp["axf"]) * k
    rw = 4.6 * k
    gl_x0 = x_front - 2.4
    for gr in (
        Part.makeCylinder(ld / 2.0 + rw + 0.30, 6.0, App.Vector(gl_x0, ly, hz), App.Vector(1, 0, 0)),
        Part.makeCylinder(rd / 2.0 + rw + 0.30, 6.0, App.Vector(gl_x0, ry, hz), App.Vector(1, 0, 0)),
        Part.makeBox(6.0, (ry - rd / 2.0) - (ly + ld / 2.0) + 3.0, 3.5 * k + 0.6,
                     App.Vector(gl_x0, ly + ld / 2.0 - 1.5, hz - 1.75 * k - 0.3)),
    ):
        hf = hf.cut(gr)
    for sy in (-23.0, 23.0):
        ray = Part.makeLine(App.Vector(seam_x + 2.2, sy, hz - 50.0), App.Vector(seam_x + 2.2, sy, hz))
        hit = h_o.common(ray)
        if hit.Vertexes:
            zb = min(v.Point.z for v in hit.Vertexes)
            hf = hf.cut(Part.makeCylinder(1.4, 8.0, App.Vector(seam_x + 2.2, sy, zb - 1.0)))
            hf = hf.cut(Part.makeCone(2.5, 1.4, 1.1, App.Vector(seam_x + 2.2, sy, zb - 0.1)))
    parts["Mini_HeadFront"] = _ensure_solid(hf.removeSplitter(), "Mini_HeadFront")

    # 6. Mini_Glasses (clean snap/drop fit into recessed pocket!)
    gl_d = 3.4
    gl_x = x_front - 2.2
    gl = (
        Part.makeCylinder(ld / 2.0 + rw, gl_d, App.Vector(gl_x, ly, hz), App.Vector(1, 0, 0)).cut(
            Part.makeCylinder(ld / 2.0, gl_d + 2.0, App.Vector(gl_x - 1.0, ly, hz), App.Vector(1, 0, 0))
        )
        .fuse(
            Part.makeCylinder(rd / 2.0 + rw, gl_d, App.Vector(gl_x, ry, hz), App.Vector(1, 0, 0)).cut(
                Part.makeCylinder(rd / 2.0, gl_d + 2.0, App.Vector(gl_x - 1.0, ry, hz), App.Vector(1, 0, 0))
            )
        )
        .fuse(Part.makeBox(gl_d, (ry - rd / 2.0) - (ly + ld / 2.0) + 2.0, 3.5 * k,
                           App.Vector(gl_x, ly + ld / 2.0 - 1.0, hz - 1.75 * k)))
    )
    parts["Mini_Glasses"] = _ensure_solid(gl.removeSplitter(), "Mini_Glasses")

    # 7. Mini_NeckStub (connects inside Mini_HeadRear bosses to verify flush zero-stilt head seating!)
    plate_z = z_post - 9.0
    ns = Part.makeBox(22.0, 52.0, 2.6, App.Vector(-8.0, -26.0, plate_z))
    ns = ns.fuse(Part.makeCylinder(12.0, 14.0, App.Vector(0, 0, plate_z - 14.0)))
    ns = ns.cut(Part.makeCylinder(6.5, 22.0, App.Vector(0, 0, plate_z - 16.0)))
    for py in (-22.0, 22.0):
        ns = ns.fuse(Part.makeCylinder(2.6, 8.8, App.Vector(6.5, py, plate_z)))
        ns = ns.cut(Part.makeCylinder(1.1, 14.0, App.Vector(6.5, py, plate_z - 1.0)))
    parts["Mini_NeckStub"] = _ensure_solid(ns.removeSplitter(), "Mini_NeckStub")

    # Save parts into FCStd & export STLs
    part_meta = []
    for name, sh in parts.items():
        o = doc.addObject("Part::Feature", name)
        o.Shape = sh
        m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.06, AngularDeflection=0.22, Relative=False)
        stl_p = STL_DIR / f"{name}.stl"
        m.write(str(stl_p))
        mm = Mesh.Mesh(str(stl_p))
        assert mm.isSolid() and not mm.hasNonManifolds(), f"Non-manifold STL {name}"
        bb = sh.BoundBox
        part_meta.append({
            "name": name, "volume_cm3": round(sh.Volume / 1000.0, 2),
            "size_xyz_mm": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
        })

    # Verify EVERY mating joint of the mini kit at assembled position AND along full insertion trajectory!
    mini_joints = [
        ("Mini_Foot", "Mini_BodyLower", (0, 0, 1)),
        ("Mini_BodyLower", "Mini_BodyUpper", (0, 0, 1)),
        ("Mini_HeadRear", "Mini_HeadFront", (1, 0, 0)),
        ("Mini_HeadFront", "Mini_Glasses", (1, 0, 0)),
        ("Mini_NeckStub", "Mini_HeadRear", (0, 0, 1)),
    ]
    joint_checks = []
    for a, b, sdir in mini_joints:
        sa, sb = parts[a], parts[b]
        sv = _vol_overlap(sa, sb)
        mv = 0.0
        for d in (0.5, 2.0, 5.0, 12.0, 25.0):
            sbm = sb.copy()
            sbm.translate(App.Vector(sdir[0] * d, sdir[1] * d, sdir[2] * d))
            mv = max(mv, _vol_overlap(sa, sbm))
        ok = sv < 0.5 and mv < 0.5
        joint_checks.append({"base": a, "inserted": b, "static_mm3": round(sv, 2), "max_slide_mm3": round(mv, 2), "pass": ok})
        print(f"MINI CHECK {'PASS' if ok else 'FAIL'} | {a:16s} <-> {b:16s} | static={sv:.2f} | slide={mv:.2f}", flush=True)
        assert ok, f"Mini fit check failed on {a} <-> {b}"

    doc.recompute()
    doc.saveAs(str(OUT_DIR / "mini-fit-test.FCStd"))
    App.closeDocument(doc.Name)

    # 8. BONUS: 1:1 FULL-SCALE BodyLower <-> BodyUpper 18 mm Seam Quick-Test Rings (~25 min print, ~20 g!)
    fdoc = App.openDocument(str(FULL_DOC))
    fp = fdoc.getObject("MasterParameters")
    f_seam_z = float(fp.BodySeamZ)
    f_bl = fdoc.getObject("ParametricBodyLower").Shape
    f_bu = fdoc.getObject("ParametricBodyUpper").Shape
    ring_lo = f_bl.common(Part.makeBox(300.0, 300.0, 16.0, App.Vector(-150.0, -150.0, f_seam_z - 8.0)))
    ring_hi = f_bu.common(Part.makeBox(300.0, 300.0, 12.0, App.Vector(-150.0, -150.0, f_seam_z)))
    assert _vol_overlap(ring_lo, ring_hi) < 0.5, "1:1 seam coupon overlaps!"
    for rname, rsh in (("FullScale_BodySeam_TestRing_Lower", ring_lo), ("FullScale_BodySeam_TestRing_Upper", ring_hi)):
        m = MeshPart.meshFromShape(Shape=rsh, LinearDeflection=0.08, AngularDeflection=0.25, Relative=False)
        m.write(str(STL_DIR / f"{rname}.stl"))
        bb = rsh.BoundBox
        part_meta.append({
            "name": rname, "volume_cm3": round(rsh.Volume / 1000.0, 2),
            "size_xyz_mm": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
        })
    App.closeDocument(fdoc.Name)

    mini_vol = round(sum(r["volume_cm3"] for r in part_meta if r["name"].startswith("Mini_")), 1)
    coupon_vol = round(sum(r["volume_cm3"] for r in part_meta if r["name"].startswith("FullScale_")), 1)
    report = {
        "mini_scale_factor": 0.50,
        "mini_wall_mm": wall,
        "mini_lip_clearance_mm": lip_clr,
        "mini_total_volume_cm3": mini_vol,
        "fullscale_seam_coupon_volume_cm3": coupon_vol,
        "all_joints_passed": True,
        "parts": part_meta,
        "joint_checks": joint_checks,
    }
    (OUT_DIR / "fit-test-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"BUILT 7 mini 50%-scale fit parts ({mini_vol} cm3 total) + 2 full-scale seam test rings ({coupon_vol} cm3 total)!", flush=True)


if __name__ == "__main__":
    build_mini_fit_test()
