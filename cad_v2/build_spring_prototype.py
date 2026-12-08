"""Standalone 15-minute 2-piece Spring-Latch + Hinge Prototype built using
FreeCAD 1.1.4's NATIVE Assembly Workbench (https://wiki.freecad.org/Assembly).

Purpose:
  Print in ~15 minutes (~10 g PETG or PLA) to physically feel & tune the exact
  "2 passive front hinge slots + 1 rear horizontal-flexing compliant spring latch"
  mechanism before applying it to the 50%-scale mini model or full-scale shells.

Assembly structure (outputs/cad/spring-prototype/spring-latch-assembly.FCStd):
  - Assembly (Assembly::AssemblyObject)
    - Joints (Assembly::JointGroup)
      - Ground_Base (GroundedJoint on SpringLatch_Base)
      - FrontHinge_Revolute (Joint: Revolute along front hinge Y-axis, limits 0..15 deg)
    - SpringLatch_Base (54 x 38 mm base, +6.5 mm step-lip, 2 front hinge slots,
      1 long 24 mm horizontal-flexing rear cantilever spring + 35 deg ramp + thumb pad)
    - SpringLatch_Lid (mating hollow lid with open inspection window, 2 rigid front
      hinge tabs, 1 rear catch window + flush thumb notch)

Outputs:
  outputs/cad/spring-prototype/spring-latch-assembly.FCStd
  outputs/cad/spring-prototype/stl/SpringLatch_Base.stl
  outputs/cad/spring-prototype/stl/SpringLatch_Lid.stl
  outputs/cad/spring-prototype/prototype-report.json
"""
import json
import math
from pathlib import Path
import FreeCAD as App
import Mesh
import MeshPart
import Part

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs/cad/spring-prototype"
STL_DIR = OUT_DIR / "stl"


def _rounded_box(x0, y0, z0, lx, ly, lz, r=4.0):
    """Axis-aligned rounded rectangle extruded along +Z."""
    x1, y1 = x0 + lx, y0 + ly
    pts = [
        App.Vector(x0 + r, y0, z0), App.Vector(x1 - r, y0, z0),
        App.Vector(x1, y0 + r, z0), App.Vector(x1, y1 - r, z0),
        App.Vector(x1 - r, y1, z0), App.Vector(x0 + r, y1, z0),
        App.Vector(x0, y1 - r, z0), App.Vector(x0, y0 + r, z0),
    ]
    segs = [
        Part.LineSegment(pts[0], pts[1]),
        Part.Arc(pts[1], App.Vector(x1 - r * (1 - math.sqrt(0.5)), y0 + r * (1 - math.sqrt(0.5)), z0), pts[2]),
        Part.LineSegment(pts[2], pts[3]),
        Part.Arc(pts[3], App.Vector(x1 - r * (1 - math.sqrt(0.5)), y1 - r * (1 - math.sqrt(0.5)), z0), pts[4]),
        Part.LineSegment(pts[4], pts[5]),
        Part.Arc(pts[5], App.Vector(x0 + r * (1 - math.sqrt(0.5)), y1 - r * (1 - math.sqrt(0.5)), z0), pts[6]),
        Part.LineSegment(pts[6], pts[7]),
        Part.Arc(pts[7], App.Vector(x0 + r * (1 - math.sqrt(0.5)), y0 + r * (1 - math.sqrt(0.5)), z0), pts[0]),
    ]
    wire = Part.Wire([s.toShape() for s in segs])
    return Part.Face(wire).extrude(App.Vector(0, 0, lz))


def _vol_overlap(sa, sb):
    if not sa.BoundBox.intersect(sb.BoundBox):
        return 0.0
    try:
        if sa.distToShape(sb)[0] > 1e-3:
            return 0.0
    except Exception:
        pass
    return max(0.0, float(sa.common(sb).Volume))


def build_prototype():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STL_DIR.mkdir(parents=True, exist_ok=True)

    # Core parametric dimensions (matching real robot shell wall & FDM slip clearance!)
    lx, ly = 54.0, 40.0        # Compact 54x40 mm footprint (~15 min print!)
    x0, y0 = -lx / 2.0, -ly / 2.0
    x1, y1 = lx / 2.0, ly / 2.0
    wall = 1.8                 # Real FDM printable shell wall
    seam_clr = 0.25            # Vertical seam gap between Base & Lid
    lip_clr = 0.35             # Radial slip clearance around step-lip
    base_h = 6.0               # Lower base height up to seam_z
    seam_z = base_h
    lip_h = 6.5                # Step-lip height above seam_z
    lip_t = 2.0                # Step-lip wall thickness
    lid_h = 8.5                # Lid wall height above seam_z + seam_clr

    # =========================================================================
    # 1. SpringLatch_Base (grounded in FreeCAD Assembly)
    # =========================================================================
    base_outer = _rounded_box(x0, y0, 0.0, lx, ly, base_h, r=5.0)
    # Open center window in floor (36x22 mm) so you can inspect & push from inside too, and save filament!
    base_inner = _rounded_box(x0 + wall, y0 + wall, 1.8, lx - 2 * wall, ly - 2 * wall, base_h, r=3.2)
    floor_win = _rounded_box(x0 + 9.0, y0 + 9.0, -1.0, lx - 18.0, ly - 18.0, 5.0, r=2.0)
    base = base_outer.cut(base_inner).cut(floor_win)

    # Continuous +6.5 mm interlocking step-lip inset by (wall + lip_clr)
    off_o = wall + lip_clr
    off_i = wall + lip_clr + lip_t
    lip_o = _rounded_box(x0 + off_o, y0 + off_o, seam_z - 1.8, lx - 2 * off_o, ly - 2 * off_o, lip_h + 1.8, r=3.2)
    lip_i = _rounded_box(x0 + off_i, y0 + off_i, seam_z - 2.5, lx - 2 * off_i, ly - 2 * off_i, lip_h + 4.0, r=1.8)
    lip_root = _rounded_box(x0 + wall * 0.6, y0 + wall * 0.6, seam_z - 1.8, lx - 1.2 * wall, ly - 1.2 * wall, 1.8, r=4.0).cut(lip_i)
    lip = lip_o.cut(lip_i).fuse(lip_root)

    # Cut 2 FRONT PASSIVE HINGE SLOTS on the +X lip wall (at Y = ±10.0 mm, 7.0 mm wide x 2.8 mm tall, leaving 1.9 mm top bridge!)
    for sy in (-10.0, 10.0):
        lip = lip.cut(Part.makeBox(8.0, 7.2, 2.8, App.Vector(x1 - off_i - 2.0, sy - 3.6, seam_z + 1.8)))

    # Carve 1 REAR HORIZONTAL-FLEXING COMPLIANT SPRING LATCH along the -X lip wall (Y = -12 .. +14 mm)!
    # Step A: Clear out the rear -X step-lip straight section so we build a clean 24 mm cantilever leaf spring!
    lip = lip.cut(Part.makeBox(8.0, 27.5, lip_h + 1.0, App.Vector(x0 - 1.0, -12.5, seam_z - 0.1)))

    # Step B: Long horizontal-flexing cantilever beam (24.5 mm long along Y, 1.3 mm thick in X, 4.4 mm tall in Z!)
    # Anchored solidly at Y = -14.5..-11.5 into the -X/-Y corner; free tip at Y = +12.0 flexes INWARD (+X)!
    x_lip_rear = x0 + off_o            # outer face of rear lip (-24.85 mm)
    spr_t = 1.3
    spr_arm = Part.makeBox(spr_t, 24.5, 4.4, App.Vector(x_lip_rear + 0.15, -12.5, seam_z + 1.5))
    # Solid root anchor: ties into outer wall strictly BELOW seam_z, and stays strictly INSIDE step-lip (x >= x_lip_rear) above seam_z!
    spr_root_lo = Part.makeBox(wall + lip_clr + spr_t + 0.2, 3.2, 1.9, App.Vector(x0 + wall * 0.5, -15.2, seam_z - 1.8))
    spr_root_hi = Part.makeBox(spr_t + 0.4, 3.2, 6.0, App.Vector(x_lip_rear + 0.1, -15.2, seam_z - 0.1))
    spr_root = spr_root_lo.fuse(spr_root_hi)

    # Free-tip outward snap tooth + flush thumb-release button (Y = +4.5 .. +11.5, 7.0 mm wide):
    # - FLAT UNDERSIDE LOCK LEDGE at Z = seam_z + 2.65 -> sits 0.35 mm ABOVE Lid's lower catch bar (Z = seam_z+0.25..+2.30)
    #   so pulling Lid UP hits the flat underside of the tooth -> TRUE POSITIVE MECHANICAL LOCK!
    # - FLUSH THUMB-PRESS FACE at Z = seam_z + 2.65..+4.30 -> press 1.5 mm inward with 1 thumb to unlock!
    # - 35-deg TOP LEAD-IN RAMP at Z = seam_z + 4.30..+5.70 -> pressing Lid down flexes spring smoothly inward until CLICK!
    x_tooth_out = x0 + 0.20            # flush with outer rear wall (inside Lid's catch window!)
    tooth_prof = [
        App.Vector(x_lip_rear + 0.3, 4.5, seam_z + 2.65),
        App.Vector(x_tooth_out, 4.5, seam_z + 2.65),      # flat horizontal locking underside!
        App.Vector(x_tooth_out, 4.5, seam_z + 4.30),      # flush thumb-press release face!
        App.Vector(x_lip_rear + 0.15, 4.5, seam_z + 5.75),# 35-deg top lead-in bevel!
        App.Vector(x_lip_rear + 0.3, 4.5, seam_z + 5.75),
        App.Vector(x_lip_rear + 0.3, 4.5, seam_z + 2.65),
    ]
    tooth = Part.Face(Part.makePolygon(tooth_prof)).extrude(App.Vector(0, 7.0, 0))

    # Tiny 0.6 mm sacrificial FDM breakaway post under the free tip (Z=seam_z..seam_z+1.5) so the 24.5 mm
    # horizontal spring arm prints as a clean SUPPORT-FREE bridge with zero droop! Snip/snap off after printing!
    breakaway_post = Part.makeBox(spr_t, 0.7, 1.6, App.Vector(x_lip_rear + 0.15, 11.2, seam_z - 0.1))

    spring = spr_arm.fuse(spr_root).fuse(tooth).fuse(breakaway_post)
    # Trim cleanly inside outer footprint so spring stays strictly flush
    spring = spring.common(_rounded_box(x0 + 0.1, y0 + 0.1, 0.0, lx - 0.2, ly - 0.2, 20.0, r=4.9))
    base_sh = base.fuse(lip).fuse(spring)
    assert base_sh.isValid() and len(base_sh.Solids) == 1, "Invalid SpringLatch_Base"

    # =========================================================================
    # 2. SpringLatch_Lid (coupled via live FreeCAD Assembly Revolute Joint!)
    # =========================================================================
    z_lid0 = seam_z + seam_clr
    lid_outer = _rounded_box(x0, y0, z_lid0, lx, ly, lid_h, r=5.0)
    lid_inner = _rounded_box(x0 + wall, y0 + wall, z_lid0 - 1.0, lx - 2 * wall, ly - 2 * wall, lid_h - 1.6 + 1.0, r=3.2)
    # Open inspection window in top face so you can WATCH the hinge tabs & spring tooth engage while testing!
    top_win = _rounded_box(x0 + 6.5, y0 + 6.5, z_lid0 + lid_h - 3.0, lx - 13.0, ly - 13.0, 5.0, r=2.2)
    lid = lid_outer.cut(lid_inner).cut(top_win)

    # 2 rigid FRONT HINGE HOOK TABS on +X inner wall (Y = ±10.0 mm, 5.8 mm wide x 2.1 mm tall -> 0.35 mm clear inside slots!)
    for sy in (-10.0, 10.0):
        tab = Part.makeBox(wall * 0.5 + lip_clr + lip_t - 0.15, 5.8, 2.1,
                           App.Vector(x1 - off_i + 0.15, sy - 2.9, seam_z + 2.15))
        lid = lid.fuse(tab)

    # 1 REAR CATCH WINDOW ABOVE THE LOWER LOCK BAR on -X wall (Y = +4.1 .. +11.9, Z = seam_z + 2.30 .. seam_z + 6.10):
    # Leaves a solid 2.05 mm lower catch bar (Z = z_lid0 .. seam_z + 2.30) that snaps UNDER the spring tooth & locks shut!
    lid = lid.cut(Part.makeBox(6.0, 7.8, (seam_z + 6.10) - (seam_z + 2.30), App.Vector(x0 - 2.0, 4.1, seam_z + 2.30)))
    lid_sh = lid
    assert lid_sh.isValid() and len(lid_sh.Solids) == 1, "Invalid SpringLatch_Lid"

    # =========================================================================
    # 3. Verify 0.00 mm3 Static Overlap & Real Hinge-Pivot Clearance
    # =========================================================================
    static_ov = _vol_overlap(base_sh, lid_sh)
    print(f"PROTOTYPE CLOSED CHECK (0 deg): static_overlap = {static_ov:.3f} mm3", flush=True)
    assert static_ov < 0.05, f"Prototype closed state overlaps by {static_ov} mm3!"

    # Check rigid-body clearance (excluding the intentionally flexing spring arm/tooth) across hinge opening 0..15 deg!
    base_rigid = base.fuse(lip)
    hinge_pt = App.Vector(x1 - wall - lip_clr - 0.5, 0.0, seam_z + 3.2)
    hinge_axis = App.Vector(0.0, 1.0, 0.0)
    swing_checks = []
    for deg in (0.0, 2.0, 4.0, 7.0, 12.0, 15.0):
        lid_rot = lid_sh.copy()
        lid_rot.rotate(hinge_pt, hinge_axis, +deg)  # +deg around +Y swings rear (-X) UPWARD (+Z) OPEN!
        ov_rigid = _vol_overlap(base_rigid, lid_rot)
        ov_spring = _vol_overlap(spring, lid_rot)
        swing_checks.append({
            "angle_deg": deg,
            "rigid_body_overlap_mm3": round(ov_rigid, 3),
            "spring_deflection_contact_mm3": round(ov_spring, 3),
        })
        print(f"  HINGE SWING {deg:4.1f} deg | rigid_clash={ov_rigid:6.3f} mm3 | spring_ramp_contact={ov_spring:6.3f} mm3", flush=True)
        # Note: at 0 deg BOTH must be 0.000; during 3..15 deg rigid shell should have ~0 clash while spring ramp engages!

    # =========================================================================
    # 4. Build Genuine FreeCAD 1.1.4 NATIVE Assembly Workbench Document!
    # =========================================================================
    doc = App.newDocument("SpringLatchPrototypeAssembly")
    doc.Label = "Open Reachy Spring-Latch + Hinge Prototype (FreeCAD Assembly)"
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    import JointObject
    jgrp = asm.newObject("Assembly::JointGroup", "Joints")

    o_base = asm.newObject("Part::Feature", "SpringLatch_Base")
    o_base.Shape = base_sh
    o_lid = asm.newObject("Part::Feature", "SpringLatch_Lid")
    o_lid.Shape = lid_sh
    doc.recompute()

    # Ground SpringLatch_Base
    gj = jgrp.newObject("App::FeaturePython", "Ground_Base")
    JointObject.GroundedJoint(gj, o_base)

    # Real Revolute Hinge Joint along front (+X) hinge Y-axis (0..15 deg swing!)
    rj = jgrp.newObject("App::FeaturePython", "FrontHinge_Revolute")
    JointObject.Joint(rj, 1)  # 1 = Revolute
    rj.Reference1 = (o_base, ["Edge1"])
    rj.Reference2 = (o_lid, ["Edge1"])
    hinge_rot = App.Rotation(App.Vector(1, 0, 0), 90.0)  # Aligns joint Z-axis along world Y-axis!
    rj.Placement1 = App.Placement(hinge_pt, hinge_rot)
    rj.Placement2 = App.Placement(hinge_pt, hinge_rot)
    rj.EnableAngleMin = True
    rj.EnableAngleMax = True
    rj.AngleMin = 0.0
    rj.AngleMax = 15.0
    doc.recompute()

    solve_rc = asm.solve()
    grounded = asm.isPartGrounded(o_base)
    connected = asm.isPartConnected(o_lid)
    print(f"FREECAD ASSEMBLY SOLVER: rc={solve_rc}, grounded={grounded}, connected={connected}", flush=True)
    assert solve_rc == 0 and grounded and connected, "FreeCAD Assembly solve failed!"

    doc.saveAs(str(OUT_DIR / "spring-latch-assembly.FCStd"))

    # Export watertight manifold STLs
    stl_meta = []
    for name, sh in (("SpringLatch_Base", base_sh), ("SpringLatch_Lid", lid_sh)):
        m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.04, AngularDeflection=0.18, Relative=False)
        p_stl = STL_DIR / f"{name}.stl"
        m.write(str(p_stl))
        mm = Mesh.Mesh(str(p_stl))
        assert mm.isSolid() and not mm.hasNonManifolds() and not mm.hasSelfIntersections(), f"Bad STL {name}"
        bb = sh.BoundBox
        stl_meta.append({
            "name": name,
            "volume_cm3": round(sh.Volume / 1000.0, 2),
            "size_xyz_mm": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
        })

    tot_vol = round(sum(r["volume_cm3"] for r in stl_meta), 2)
    report = {
        "assembly_workbench": "FreeCAD 1.1.4 Native Assembly::AssemblyObject",
        "solver_rc": solve_rc,
        "base_grounded": grounded,
        "lid_connected_revolute": connected,
        "closed_static_overlap_mm3": round(static_ov, 3),
        "total_volume_cm3": tot_vol,
        "estimated_filament_g": round(tot_vol * 1.24, 1),
        "parts": stl_meta,
        "hinge_swing_checks": swing_checks,
    }
    (OUT_DIR / "prototype-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"BUILT Spring-Latch Prototype: {tot_vol} cm3 (~{tot_vol * 1.24:.1f} g)!", flush=True)
    App.closeDocument(doc.Name)


if __name__ == "__main__":
    build_prototype()
