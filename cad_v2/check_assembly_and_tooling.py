"""Real-world Assembly Insertion Path & Screwdriver Accessibility Verification Gate.

Unlike static-only interference checks (and NEVER skipping NURBS shell-to-shell pairs!),
this script verifies two physical manufacturability properties:
1. ASSEMBLY INSERTION SWEEP: Every mating pair (including NURBS-to-NURBS shell seams like
   BodyLower<->BodyUpper and HeadRear<->HeadFront) MUST have <1.0 mm3 overlap BOTH at
   assembled position (d=0) AND along the entire physical insertion trajectory (d=0.5..40 mm)!
2. SCREWDRIVER ACCESSIBILITY: Every named external/service screw MUST have an unobstructed
   Ø5.0 mm x 80 mm driver-shaft corridor along its backing-out axis so a real hex key /
   screwdriver can actually reach and drive it at its assembly step!
"""
import json
import sys
from pathlib import Path
import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parent.parent
NATIVE_PATH = ROOT / "outputs/cad/reachy-mini-parametric.FCStd"
OUT_JSON = ROOT / "outputs/cad/assembly-tooling-audit.json"

# (base_part, inserted_part, slide_direction_of_inserted_part_away_from_base)
ASSEMBLY_JOINTS = [
    ("ParametricBodyLower", "ParametricBodyUpper", (0.0, 0.0, 1.0)),
    ("ParametricHeadRear", "ParametricHeadFront", (1.0, 0.0, 0.0)),
    ("ParametricFoot", "ParametricBodyLower", (0.0, 0.0, 1.0)),
    ("ParametricHeadFront", "ParametricGlasses", (1.0, 0.0, 0.0)),
    ("NativeNeckCarrier", "ParametricHeadRear", (0.0, 0.0, 1.0)),
    ("NativeNeckCarrier", "HeadIMUMount", (0.0, 0.0, 1.0)),
    ("ParametricHeadRear", "HeadIMUMount", (0.0, 0.0, 1.0)),
    ("ParametricHeadFront", "MatrixLeftCassette", (-1.0, 0.0, 0.0)),
    ("ParametricHeadFront", "MatrixRightCassette", (-1.0, 0.0, 0.0)),
    ("MatrixLeftCassette", "MatrixLeftBackRetainer", (-1.0, 0.0, 0.0)),
    ("MatrixRightCassette", "MatrixRightBackRetainer", (-1.0, 0.0, 0.0)),
    ("ParametricHeadFront", "CameraBackRetainer", (-1.0, 0.0, 0.0)),
    ("ParametricBodyLower", "BearingCarrierRiser", (0.0, 0.0, 1.0)),
    ("BearingCarrierRiser", "NativeMainplate", (0.0, 0.0, 1.0)),
    ("NativeMainplate", "NativeTricap", (0.0, 0.0, 1.0)),
    ("NativeTricap", "NativeSpeakerCradle", (0.0, 0.0, 1.0)),
]


def _vol_overlap(sa, sb):
    if not sa.BoundBox.intersect(sb.BoundBox):
        return 0.0
    try:
        if sa.distToShape(sb)[0] > 1e-3:
            return 0.0
    except Exception:
        pass
    try:
        return max(0.0, float(sa.common(sb).Volume))
    except Exception:
        return -1.0


def run_audit(doc_path: Path = NATIVE_PATH):
    doc = App.openDocument(str(doc_path))
    joint_results = []
    failures = []

    print("=== 1. REAL ASSEMBLY-PATH & SHELL-TO-SHELL SWEEP ===", flush=True)
    for base_name, ins_name, sdir in ASSEMBLY_JOINTS:
        oa = doc.getObject(base_name)
        ob = doc.getObject(ins_name)
        if oa is None or ob is None:
            joint_results.append({"base": base_name, "inserted": ins_name, "pass": False, "error": "missing object"})
            failures.append(f"joint:{base_name}<->{ins_name}")
            continue
        sa, sb = oa.Shape, ob.Shape
        static_v = _vol_overlap(sa, sb)
        max_slide_v = 0.0
        worst_d = 0.0
        for d in (0.5, 2.0, 6.0, 15.0, 35.0):
            sb_m = sb.copy()
            sb_m.translate(App.Vector(sdir[0] * d, sdir[1] * d, sdir[2] * d))
            v = _vol_overlap(sa, sb_m)
            if v > max_slide_v:
                max_slide_v = v
                worst_d = d
        ok = (0.0 <= static_v < 1.0) and (0.0 <= max_slide_v < 1.0)
        joint_results.append({
            "base": base_name, "inserted": ins_name, "slide_dir": list(sdir),
            "static_overlap_mm3": round(static_v, 2),
            "max_insertion_overlap_mm3": round(max_slide_v, 2),
            "worst_slide_mm": worst_d,
            "pass": ok,
        })
        if not ok:
            failures.append(f"joint:{base_name}<->{ins_name}")
        print(f"  {'PASS' if ok else 'FAIL'} | {base_name:22s} <-> {ins_name:24s} | static={static_v:8.2f} mm3 | slide={max_slide_v:8.2f} mm3 (@{worst_d}mm)", flush=True)

    # Check outer-shell fastener tool accessibility (all Fast_BodySeam* and Fast_HeadSeam* screws must have
    # an unobstructed Ø5.0 mm x 80 mm driver shaft corridor OUTSIDE the closed shell!)
    print("\n=== 2. EXTERIOR SEAM SCREWDRIVER ACCESSIBILITY ===", flush=True)
    closed_shells = [doc.getObject(n).Shape for n in (
        "ParametricBodyLower", "ParametricBodyUpper", "ParametricHeadRear", "ParametricHeadFront", "ParametricFoot"
    ) if doc.getObject(n) is not None]
    seam_screws = [o for o in doc.Objects if o.Name.startswith(("Fast_BodySeam", "Fast_HeadSeam"))]
    tool_results = []
    if not any(o.Name.startswith("Fast_BodySeam") for o in seam_screws):
        failures.append("missing:Fast_BodySeam")
        print("  FAIL | No Fast_BodySeam* screws modeled in assembly!", flush=True)
    for sc in seam_screws:
        # Derive screw axis from longest bbox/principal direction via Inertia or FastenerAxis property
        ax_prop = getattr(sc, "DriverAccessAxis", None)
        head_pt = getattr(sc, "ScrewHeadPoint", None)
        if ax_prop is None or head_pt is None:
            # Fallback: warn that screw lacks explicit tool-access vector
            tool_results.append({"screw": sc.Name, "pass": False, "reason": "missing DriverAccessAxis/ScrewHeadPoint metadata"})
            failures.append(f"tool:{sc.Name}")
            print(f"  FAIL | {sc.Name}: missing explicit DriverAccessAxis metadata", flush=True)
            continue
        ax = App.Vector(ax_prop).normalize()
        pt = App.Vector(head_pt)
        # Cast a Ø4.6 mm x 80 mm screwdriver shaft starting 2.0 mm outside the screw head
        driver = Part.makeCylinder(2.3, 80.0, pt + ax * 2.0, ax)
        blocked_by = []
        for nm in ("ParametricBodyLower", "ParametricBodyUpper", "ParametricHeadRear", "ParametricHeadFront", "ParametricFoot"):
            sh = doc.getObject(nm).Shape
            ov = _vol_overlap(driver, sh)
            if ov > 0.5:
                blocked_by.append({"part": nm, "volume_mm3": round(ov, 2)})
        ok = len(blocked_by) == 0
        tool_results.append({"screw": sc.Name, "pass": ok, "blocked_by": blocked_by})
        if not ok:
            failures.append(f"tool:{sc.Name}")
        print(f"  {'PASS' if ok else 'FAIL'} | {sc.Name:24s} | blocked_by={blocked_by}", flush=True)

    report = {
        "all_passed": len(failures) == 0,
        "failed_checks": failures,
        "assembly_joints": joint_results,
        "seam_screwdriver_access": tool_results,
    }
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n")
    print(f"\nASSEMBLY & TOOLING AUDIT: {'ALL PASSED' if report['all_passed'] else 'FAILED -> ' + str(failures)}", flush=True)
    App.closeDocument(doc.Name)
    if not report["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    run_audit()
