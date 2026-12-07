"""Master build pipeline for Reachy Mini Pi-4 Parametric CAD v2.

Produces:
- outputs/cad_v2/reachy-mini-parametric.FCStd   (live master-parameterized native CAD)
- outputs/cad_v2/reachy-mini-printable.step     (complete solid STEP of ALL printable parts)
- outputs/cad_v2/stl/<PartName>.stl             (individual watertight manifold print STLs)
- outputs/cad_v2/bom.json                       (complete parts, electronics & fastener BOM)
"""
import json
import sys
from pathlib import Path
import FreeCAD as App
import Import
import MeshPart

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cad_v2.params import MasterParameters
from cad_v2.profiles import fit_reference_profiles, CACHE_JSON
from cad_v2.mechanism import (
    FixedTurnHub, BearingClip, BearingCarrierRiser, YawMotorCassette,
    MotorStructure, NeckCarrier, SpeakerCradle, Pi4FanCarrier, FanShroud,
    LowerBoardTray, ServoHubMount, HeadIMUMount,
)
from cad_v2.shells import (
    ParametricFoot, AudioEdgeClamp, ParametricBodyLower, ParametricBodyUpper,
    ParametricHeadShell, ParametricGlasses, EyeBezelAndDiffuser, MatrixCassette,
    CameraRetainer,
)
from cad_v2.electronics import populate_electronics_and_hardware

OUT = ROOT / "outputs/cad"
NATIVE_PATH = OUT / "reachy-mini-parametric.FCStd"
STEP_PATH = OUT / "reachy-mini-printable.step"
STL_DIR = OUT / "stl"


def build(overrides=None, export_artifacts=True):
    OUT.mkdir(parents=True, exist_ok=True)
    STL_DIR.mkdir(parents=True, exist_ok=True)

    if CACHE_JSON.is_file():
        profile_data = json.loads(CACHE_JSON.read_text())
    else:
        profile_data = fit_reference_profiles(CACHE_JSON)

    doc = App.newDocument("ReachyMiniPi4ParametricV2")
    doc.Label = "Reachy Mini Pi-4 Parametric CAD v2 (Master-Driven, 3D Printable)"

    # 1. Single Master Parameters Object
    p = doc.addObject("App::FeaturePython", "MasterParameters")
    MasterParameters(p, overrides=overrides)
    p.ProfileDataJSON = json.dumps({
        "head": profile_data["head"],
        "body_harmonic_coef": profile_data["body_harmonic_coef"],
        "body_rim_coef": profile_data["body_rim_coef"],
        "foot": profile_data["foot"],
    })
    p.KinematicsDataJSON = json.dumps({"legs": profile_data["legs"]})

    g_print = doc.addObject("App::DocumentObjectGroup", "PrintableParts")

    def add_part(name, cls, *args, exterior=False, platform=False, material="PETG", color=None):
        obj = doc.addObject("Part::FeaturePython", name)
        cls(obj, *args)
        obj.Params = p
        obj.addProperty("App::PropertyBool", "ReviewExterior", "Review").ReviewExterior = exterior
        obj.addProperty("App::PropertyBool", "ReviewPlatform", "Review").ReviewPlatform = platform
        obj.addProperty("App::PropertyString", "PrintMaterial", "Fabrication").PrintMaterial = material
        if color:
            obj.addProperty("App::PropertyString", "RenderColor", "Review").RenderColor = color
        g_print.addObject(obj)
        return obj

    # 2. Exterior & Optical Printable Shells
    add_part("ParametricFoot", ParametricFoot, exterior=True, platform=True, material="PETG", color="dark")
    add_part("ParametricBodyLower", ParametricBodyLower, exterior=True, platform=True, material="PETG", color="white")
    add_part("ParametricBodyUpper", ParametricBodyUpper, exterior=True, platform=False, material="PLA/PETG", color="white")
    add_part("ParametricHeadRear", ParametricHeadShell, "HeadRear", exterior=True, platform=False, material="PLA/PETG", color="white")
    add_part("ParametricHeadFront", ParametricHeadShell, "HeadFront", exterior=True, platform=False, material="PLA/PETG", color="white")
    add_part("ParametricGlasses", ParametricGlasses, exterior=True, platform=False, material="PLA/PETG", color="dark")

    for side in ("Left", "Right"):
        add_part(f"EyeBezel{side}", EyeBezelAndDiffuser, side, False, exterior=True, material="PLA", color="dark")
        add_part(f"EyeDiffuser{side}", EyeBezelAndDiffuser, side, True, exterior=True, material="Translucent PLA/PETG", color="diffuser")
        add_part(f"Matrix{side}Cassette", MatrixCassette, side, False, exterior=False, material="PETG", color="grey")
        add_part(f"Matrix{side}BackRetainer", MatrixCassette, side, True, exterior=False, material="PETG", color="grey")
    add_part("CameraBackRetainer", CameraRetainer, exterior=False, material="PETG", color="grey")

    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        add_part(f"AudioEdgeClamp{tag}", AudioEdgeClamp, sgn, exterior=False, platform=True, material="PETG", color="grey")

    # 3. Internal Structural & Mechanism Printable Parts
    add_part("FixedTurnHub", FixedTurnHub, exterior=False, platform=True, material="PETG", color="dark")
    for ang in (0.0, 120.0, 240.0):
        add_part(f"BearingClip{int(ang)}", BearingClip, ang, exterior=False, platform=True, material="PETG", color="grey")
    add_part("BearingCarrierRiser", BearingCarrierRiser, exterior=False, platform=True, material="PETG", color="grey")
    add_part("YawMotorCassette", YawMotorCassette, exterior=False, platform=True, material="PETG", color="grey")
    add_part("NativeMainplate", MotorStructure, "Mainplate", exterior=False, platform=True, material="PETG", color="grey")
    add_part("NativeTricap", MotorStructure, "Tricap", exterior=False, platform=True, material="PETG", color="grey")
    add_part("NativeNeckCarrier", NeckCarrier, exterior=True, platform=False, material="PETG", color="grey")
    add_part("NativeSpeakerCradle", SpeakerCradle, exterior=False, platform=False, material="PETG", color="grey")
    add_part("Pi4FanCarrier", Pi4FanCarrier, exterior=False, platform=False, material="PETG", color="grey")
    add_part("NativeFanShroud", FanShroud, exterior=False, platform=False, material="PETG", color="grey")
    add_part("LowerBoardTray", LowerBoardTray, exterior=False, platform=False, material="PETG", color="grey")
    add_part("ServoHubMount", ServoHubMount, exterior=False, platform=False, material="PETG", color="grey")
    add_part("HeadIMUMount", HeadIMUMount, exterior=False, platform=False, material="PETG", color="grey")

    doc.recompute()

    # Check if any FeaturePython failed recompute
    failed = [(o.Name, o.State) for o in doc.Objects if "Invalid" in o.State or "Error" in " ".join(o.State)]
    if failed:
        print("RECOMPUTE FAILURES:", failed, flush=True)

    # Verify all printable parts built valid single solids
    part_rows = []
    for o in g_print.Group:
        if o.Shape.isNull():
            # Re-run execute directly to reveal the exact Python traceback!
            o.Proxy.execute(o)
        sh = o.Shape
        assert sh.isValid() and len(sh.Solids) == 1 and sh.Volume > 0, f"Invalid part {o.Name}"
        bb = sh.BoundBox
        part_rows.append({
            "name": o.Name,
            "material": o.PrintMaterial,
            "volume_cm3": round(sh.Volume / 1000.0, 2),
            "size_xyz_mm": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)],
            "fits_core_one_plus": (bb.XLength <= float(p.PrinterMaxX) and bb.YLength <= float(p.PrinterMaxY) and bb.ZLength <= float(p.PrinterMaxZ)),
        })

    # 4. Populate Real-Sized Purchased Hardware & Named Fasteners
    hw_meta = populate_electronics_and_hardware(doc, p)
    doc.recompute()

    if export_artifacts:
        doc.saveAs(str(NATIVE_PATH))
        # Complete solid STEP export of ALL printable parts
        Import.export(list(g_print.Group), str(STEP_PATH))
        # Individual watertight manifold STL export for each printable part
        for o in g_print.Group:
            m = MeshPart.meshFromShape(Shape=o.Shape, LinearDeflection=0.08, AngularDeflection=0.25, Relative=False)
            m.write(str(STL_DIR / f"{o.Name}.stl"))

        bom = {
            "status": "PARAMETRIC_CAD_V2_BUILT",
            "exterior_scale": float(p.ExteriorScale),
            "shell_wall_mm": float(p.ShellWall),
            "mechanism_dz_mm": float(p.MechanismDZ),
            "printable_part_count": len(part_rows),
            "printable_parts": part_rows,
            "total_print_volume_cm3": round(sum(r["volume_cm3"] for r in part_rows), 1),
            "electronics_count": hw_meta["electronics_count"],
            "fastener_count": hw_meta["fastener_count"],
            "electronics": hw_meta["electronics"],
            "fasteners": hw_meta["fasteners"],
        }
        (OUT / "bom.json").write_text(json.dumps(bom, indent=2) + "\n")
        print(f"BUILT {len(part_rows)} printable parts ({bom['total_print_volume_cm3']} cm3), "
              f"{hw_meta['electronics_count']} hardware models, {hw_meta['fastener_count']} fasteners.", flush=True)
    return doc


if __name__ == "__main__":
    build()
