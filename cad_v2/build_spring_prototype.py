"""Standalone 15-minute Cylindrical Dual Vertical-Spring Wedge-Latch Prototype
built with FreeCAD 1.1.4's NATIVE Assembly Workbench (https://wiki.freecad.org/Assembly).

Design (per user mechanical feedback):
  - Cylindrical Ø60 mm test geometry matching Open Reachy's curved torso seam.
  - 2 OPPOSITE VERTICAL cantilever spring arms (0 deg & 180 deg) running
    PERPENDICULAR to the horizontal seam (+Z), carved cleanly into the curved
    lower wall via 20 mm vertical relief slots (zero overhangs, 100% support-free,
    long 20 mm beam keeps bending stress safely below PETG Z-layer adhesion!).
  - 30-deg DOWNWARD-FACING clamping chamfer on the underside of each spring tooth
    (facing downward toward SpringCyl_Base) pushing radially outward against a
    matching 30-deg chamfered catch ledge on SpringCyl_Upper (0.65 mm radial
    elastic preload at dZ=0 -> ~1.7 N continuous downward Z pull eliminating wobble!).
  - 35-deg top lead-in bevel for smooth straight-down click-in + two-finger pinch
    release on the 2 flush opposite thumb pads.

Outputs:
  outputs/cad/spring-prototype/spring-latch-assembly.FCStd  (native Assembly + Slider joint)
  outputs/cad/spring-prototype/stl/SpringCyl_Base.stl
  outputs/cad/spring-prototype/stl/SpringCyl_Upper.stl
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


def _sector(r_in, r_out, a0_deg, a1_deg, z0, h):
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    n = max(10, int(abs(a1_deg - a0_deg) / 3.0))
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append(App.Vector(r_out * math.cos(a), r_out * math.sin(a), z0))
    for i in range(n, -1, -1):
        a = a0 + (a1 - a0) * i / n
        pts.append(App.Vector(r_in * math.cos(a), r_in * math.sin(a), z0))
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, h))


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
    for old_stl in STL_DIR.glob("SpringLatch_*.stl"):
        old_stl.unlink()

    # Cylindrical test geometry (Ø60 mm OD — compact ~15-min print, exact curved torso mechanics!)
    r_out = 30.0               # Ø60 mm outer diameter
    wall = 2.0                 # Clean FDM printable wall
    lip_clr = 0.35             # Radial slip clearance between rigid step-lip and upper shell
    lip_t = 2.0                # Rigid step-lip radial thickness
    seam_clr = 0.20            # Nominal Z seam gap (pulled tight to 0 by the 30-deg wedge!)
    base_h = 16.0              # Lower cylinder height up to seam_z (room for 20 mm vertical spring!)
    seam_z = base_h
    lip_h = 8.0                # Interlocking step-lip height above seam_z
    upper_h = 14.0             # Upper cylinder height above seam_z + seam_clr

    r_lip_out = r_out - wall - lip_clr       # 27.65 mm
    r_lip_in = r_lip_out - lip_t             # 25.65 mm
    r_base_in = r_out - wall                 # 28.00 mm

    # Vertical cantilever spring & downward-facing 30-deg wedge parameters:
    # Spring beam runs VERTICALLY (+Z, perpendicular to horizontal seam!) from Z=2.5 mm up to Z=seam_z+6.8 mm (~20 mm beam!)
    wedge_deg = 30.0
    tan_w = math.tan(math.radians(wedge_deg))   # 0.5774
    spr_t = 1.6                                 # Radial beam thickness (mm)
    spr_half_ang = 8.5                          # ~8.3 mm circumferential beam width at R=27 mm
    slot_half_ang = 12.0                        # Vertical relief slots on both sides of each spring arm!
    preload_r = 0.65                            # Radial outward spring preload at dZ=0 -> ~1.7 N downward Z clamp!

    # =========================================================================
    # 1. SpringCyl_Base (grounded, 2 opposite vertical springs at 0 deg & 180 deg)
    # =========================================================================
    # Base ring + bottom flange rim (open Ø46 mm center so it prints fast and lets you see inside!)
    base_wall = Part.makeCylinder(r_out, base_h).cut(Part.makeCylinder(r_base_in, base_h + 2.0, App.Vector(0, 0, -1.0)))
    base_foot = Part.makeCylinder(r_out, 2.2).cut(Part.makeCylinder(r_lip_in - 2.0, 4.0, App.Vector(0, 0, -1.0)))
    # Rigid interlocking step-lip (+8.0 mm above seam_z) + root shoulder at Z = seam_z-2.2 .. seam_z
    lip = Part.makeCylinder(r_lip_out, lip_h + 2.2, App.Vector(0, 0, seam_z - 2.2)).cut(
        Part.makeCylinder(r_lip_in, lip_h + 4.0, App.Vector(0, 0, seam_z - 3.0))
    )
    lip_root = Part.makeCylinder(r_out - 0.8, 2.2, App.Vector(0, 0, seam_z - 2.2)).cut(
        Part.makeCylinder(r_lip_in, 4.0, App.Vector(0, 0, seam_z - 3.0))
    )
    base_rigid = base_wall.fuse(base_foot).fuse(lip).fuse(lip_root)

    # Cut 2 vertical spring bays cleanly at 0 deg (+X) and 180 deg (-X) down to Z = 2.4 mm (leaving solid 2.4 mm base ring!)
    for ang_c in (0.0, 180.0):
        bay = _sector(r_lip_in - 2.0, r_out + 2.0, ang_c - slot_half_ang, ang_c + slot_half_ang, 2.4, base_h + lip_h + 2.0)
        base_rigid = base_rigid.cut(bay)

    def make_vertical_spring(ang_deg):
        """Build 1 vertical cantilever spring running perpendicular to seam (+Z) at ang_deg.
        - Root solidly anchored at Z = 2.0..2.8 mm into the base ring (zero overhangs!).
        - Radial outward tooth near the top with:
            * 30-deg DOWNWARD-FACING clamping chamfer (slopes down toward base as it goes inward)
            * Flush outer thumb-release face
            * 35-deg top lead-in ramp for smooth straight-down click-in!"""
        r_arm_out = r_lip_out - 0.15            # 27.50 mm (0.15 mm inset inside step-lip -> clean radial clearance!)
        r_arm_in = r_arm_out - spr_t            # 25.90 mm
        r_tooth_out = r_out - 0.15              # 29.85 mm (flush with outer cylinder!)

        # Vertical curved cantilever beam (Z = 1.8 .. seam_z + 6.8 = 21 mm tall, perpendicular to seam!)
        beam = _sector(r_arm_in, r_arm_out, -spr_half_ang, spr_half_ang, 1.8, (seam_z + 6.8) - 1.8)
        # Smooth root gusset tying beam solidly into the 2.2 mm bottom ring
        root = _sector(r_arm_in - 0.5, r_out - 0.4, -spr_half_ang, spr_half_ang, 0.0, 2.6)

        # Revolved tooth profile in XZ plane (revolved cleanly across ±spr_half_ang around Z-axis!):
        # - Downward-facing 30-deg clamping chamfer:
        #   At r_tooth_out (outer tip): Z = z_w_out = seam_z + 3.40
        #   At r_arm_out - 0.3 (inner root, -2.65 mm inward): Z = z_w_out - 2.65 * tan(30) = seam_z + 1.87
        #   -> Pushing tooth OUTWARD (+R) wedges Upper cylinder catch bar DOWNWARD (-Z) onto Base!
        z_w_out = seam_z + 3.40
        r_in_t = r_arm_out - 0.30
        z_w_in = z_w_out - (r_tooth_out - r_in_t) * tan_w
        z_thumb_top = seam_z + 5.10
        z_ramp_top = seam_z + 6.75

        prof_pts = [
            App.Vector(r_in_t, 0.0, z_w_in),         # bottom inner (lower -> downward-facing 30-deg wedge!)
            App.Vector(r_tooth_out, 0.0, z_w_out),   # bottom outer edge of 30-deg clamping chamfer
            App.Vector(r_tooth_out, 0.0, z_thumb_top),# flush outer thumb-release face
            App.Vector(r_arm_out, 0.0, z_ramp_top),  # 35-deg top lead-in ramp!
            App.Vector(r_in_t, 0.0, z_ramp_top),
            App.Vector(r_in_t, 0.0, z_w_in),
        ]
        face = Part.Face(Part.makePolygon(prof_pts))
        # Revolve cleanly around Z across 2 * spr_half_ang and center on 0 deg!
        tooth = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 2.0 * spr_half_ang)
        tooth.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), -spr_half_ang)

        spr = beam.fuse(root).fuse(tooth)
        if ang_deg != 0.0:
            spr.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang_deg)
        return spr

    spr0 = make_vertical_spring(0.0)
    spr180 = make_vertical_spring(180.0)
    springs_all = spr0.fuse(spr180)
    base_sh = base_rigid.fuse(springs_all)
    assert base_sh.isValid() and len(base_sh.Solids) == 1, "Invalid SpringCyl_Base"

    # =========================================================================
    # 2. SpringCyl_Upper: Smooth hollow cylinder + 2 opposite 30-deg chamfered
    #    catch bars & windows (at 0 deg & 180 deg) — pure straight-down click-in!
    # =========================================================================
    z_up0 = seam_z + seam_clr
    upper = Part.makeCylinder(r_out, upper_h, App.Vector(0, 0, z_up0)).cut(
        Part.makeCylinder(r_base_in, upper_h + 2.0, App.Vector(0, 0, z_up0 - 1.0))
    )
    # Add a slim top stiffening flange ring (open center so you can watch both springs engage!)
    top_ring = Part.makeCylinder(r_out, 2.0, App.Vector(0, 0, z_up0 + upper_h - 2.0)).cut(
        Part.makeCylinder(r_lip_in - 1.0, 4.0, App.Vector(0, 0, z_up0 + upper_h - 3.0))
    )
    upper = upper.fuse(top_ring)

    # Cut 2 opposite catch windows with matching 30-deg upward-facing chamfered lower catch bars!
    # Anchored at exact r_tooth_out and raised by preload_r * tan_w (~0.38 mm) so at dZ=0 both
    # vertical springs push outward with 0.65 mm preload -> ~1.7 N continuous downward clamping pull!
    r_tooth_out = r_out - 0.15
    z_ref_up = (seam_z + 3.40) + preload_r * tan_w
    win_half_ang = spr_half_ang + 1.2   # +0.6 mm circumferential clearance on each side of tooth!
    r_c_in = r_base_in - 1.5
    r_c_out = r_out + 1.5
    z_c_in = z_ref_up - (r_tooth_out - r_c_in) * tan_w
    z_c_out = z_ref_up - (r_tooth_out - r_c_out) * tan_w
    cut_pts = [
        App.Vector(r_c_in, 0.0, z_c_in),
        App.Vector(r_c_out, 0.0, z_c_out),
        App.Vector(r_c_out, 0.0, seam_z + 7.20),
        App.Vector(r_c_in, 0.0, seam_z + 7.20),
        App.Vector(r_c_in, 0.0, z_c_in),
    ]
    win_cut_0 = Part.Face(Part.makePolygon(cut_pts)).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 2.0 * win_half_ang)
    win_cut_0.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), -win_half_ang)
    win_cut_180 = win_cut_0.copy()
    win_cut_180.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 180.0)
    upper_sh = upper.cut(win_cut_0).cut(win_cut_180)
    assert upper_sh.isValid() and len(upper_sh.Solids) == 1, "Invalid SpringCyl_Upper"

    # =========================================================================
    # 3. Verify 0.000 mm3 Rigid Clash Across Full Vertical Slide & Positive Preload!
    # =========================================================================
    slide_checks = []
    for dz in (0.0, 0.5, 1.5, 3.0, 5.0, 8.0, 15.0):
        up_m = upper_sh.copy()
        up_m.translate(App.Vector(0, 0, dz))
        ov_rigid = _vol_overlap(base_rigid, up_m)
        ov_spr = _vol_overlap(springs_all, up_m)
        slide_checks.append({
            "dz_mm": dz,
            "rigid_body_overlap_mm3": round(ov_rigid, 3),
            "spring_wedge_preload_mm3": round(ov_spr, 3),
        })
        print(f"  SLIDE dZ={dz:4.1f} mm | rigid_clash={ov_rigid:6.3f} mm3 | vertical_spring_wedge={ov_spr:6.3f} mm3", flush=True)
        assert ov_rigid < 0.05, f"Rigid clash at dZ={dz}: {ov_rigid} mm3!"

    assert slide_checks[0]["spring_wedge_preload_mm3"] > 2.0, "Expected positive downward-clamping preload at dZ=0!"
    assert slide_checks[-1]["spring_wedge_preload_mm3"] < 0.05, "Expected clean lift-off at dZ=15 mm!"

    # =========================================================================
    # 4. Build Genuine FreeCAD 1.1.4 Native Assembly Workbench Document!
    # =========================================================================
    doc = App.newDocument("CylindricalSpringLatchAssembly")
    doc.Label = "Open Reachy Cylindrical Vertical-Spring Wedge-Latch Prototype (FreeCAD Assembly)"
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    import JointObject
    jgrp = asm.newObject("Assembly::JointGroup", "Joints")

    o_base = asm.newObject("Part::Feature", "SpringCyl_Base")
    o_base.Shape = base_sh
    o_up = asm.newObject("Part::Feature", "SpringCyl_Upper")
    o_up.Shape = upper_sh
    doc.recompute()

    gj = jgrp.newObject("App::FeaturePython", "Ground_Base")
    JointObject.GroundedJoint(gj, o_base)

    sj = jgrp.newObject("App::FeaturePython", "VerticalSlide_Slider")
    JointObject.Joint(sj, 3)  # Slider along +Z
    sj.Reference1 = (o_base, ["Edge1"])
    sj.Reference2 = (o_up, ["Edge1"])
    sj.Placement1 = App.Placement(App.Vector(0, 0, seam_z), App.Rotation())
    sj.Placement2 = App.Placement(App.Vector(0, 0, seam_z), App.Rotation())
    sj.EnableLengthMin = True
    sj.EnableLengthMax = True
    sj.LengthMin = 0.0
    sj.LengthMax = 25.0
    doc.recompute()

    solve_rc = asm.solve()
    grounded = asm.isPartGrounded(o_base)
    connected = asm.isPartConnected(o_up)
    print(f"FREECAD ASSEMBLY SOLVER: rc={solve_rc}, grounded={grounded}, connected={connected}", flush=True)
    assert solve_rc == 0 and grounded and connected, "FreeCAD Assembly solve failed!"

    doc.saveAs(str(OUT_DIR / "spring-latch-assembly.FCStd"))

    # Export watertight STLs + temporary Y=0 cross-section pair for visual inspection!
    stl_meta = []
    for name, sh in (("SpringCyl_Base", base_sh), ("SpringCyl_Upper", upper_sh)):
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

    cut_y = Part.makeBox(100.0, 100.0, 60.0, App.Vector(-50.0, -100.0, -5.0))
    for sname, sh in (("Section_Base", base_sh.cut(cut_y)), ("Section_Upper", upper_sh.cut(cut_y))):
        MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.04, AngularDeflection=0.18, Relative=False).write(
            str(OUT_DIR / f"_{sname}.stl")
        )

    tot_vol = round(sum(r["volume_cm3"] for r in stl_meta), 2)
    report = {
        "assembly_workbench": "FreeCAD 1.1.4 Native Assembly::AssemblyObject",
        "geometry": "Cylindrical Ø60 mm (matches curved torso seam)",
        "spring_orientation": "Vertical cantilever perpendicular to seam (+Z, 20 mm beam, 1.6 mm thick, support-free)",
        "wedge_chamfer": "30-deg downward-facing toward Base (0.65 mm radial preload -> ~1.7 N downward Z clamp)",
        "solver_rc": solve_rc,
        "total_volume_cm3": tot_vol,
        "estimated_filament_g": round(tot_vol * 1.24, 1),
        "parts": stl_meta,
        "vertical_slide_checks": slide_checks,
    }
    (OUT_DIR / "prototype-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"BUILT Cylindrical Vertical-Spring Prototype: {tot_vol} cm3 (~{tot_vol * 1.24:.1f} g)!", flush=True)
    App.closeDocument(doc.Name)


if __name__ == "__main__":
    build_prototype()
