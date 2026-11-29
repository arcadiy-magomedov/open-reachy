"""Validate CAD automation with a test fixture, not a robot manufacturing part."""

import argparse
import json
import math
from pathlib import Path

import FreeCAD as App
import Import
import Mesh
import MeshPart
import Part
import Sketcher


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def build(output_dir):
    version = ".".join(App.Version()[:3])
    require(version == "1.1.4", f"Expected FreeCAD 1.1.4, found {version}")
    output_dir.mkdir(parents=True, exist_ok=True)
    document = App.newDocument("AutomationFixture")
    try:
        assembly = document.addObject("App::Part", "FixtureAssembly")
        body = document.addObject("PartDesign::Body", "MountingCoupon")
        assembly.addObject(body)
        profile = document.addObject("Sketcher::SketchObject", "PlateProfile")
        body.addObject(profile)
        vertices = [(0, 0), (40, 0), (40, 30), (0, 30)]
        for index, start in enumerate(vertices):
            end = vertices[(index + 1) % len(vertices)]
            geometry = profile.addGeometry(
                Part.LineSegment(
                    App.Vector(*start, 0), App.Vector(*end, 0)
                ),
                False,
            )
            profile.addConstraint(Sketcher.Constraint("Block", geometry))
        pad = body.newObject("PartDesign::Pad", "PlatePad")
        pad.Profile = profile
        pad.Length = 4
        document.recompute()
        require(pad.Shape.isValid(), "Pad geometry is invalid")

        holes = body.newObject("Sketcher::SketchObject", "HoleProfile")
        holes.setExpression("Placement.Base.z", "PlatePad.Length")
        for x, y in [(8, 8), (32, 8), (32, 22), (8, 22)]:
            geometry = holes.addGeometry(
                Part.Circle(App.Vector(x, y, 0), App.Vector(0, 0, 1), 1.5),
                False,
            )
            holes.addConstraint(Sketcher.Constraint("Block", geometry))
        pocket = body.newObject("PartDesign::Pocket", "ThroughHoles")
        pocket.Profile = holes
        pocket.setExpression("Length", "PlatePad.Length")
        document.recompute()
        body.Tip = pocket
        require(body.Shape.isValid(), "Pocket geometry is invalid")
        require(len(body.Shape.Solids) == 1, "Coupon is not a single solid")
        expected_volume = 40 * 30 * 4 - 4 * math.pi * 1.5 ** 2 * 4
        require(
            math.isclose(body.Shape.Volume, expected_volume, abs_tol=1e-6),
            "Through holes do not match the expected analytic volume",
        )

        replica = document.addObject("App::Link", "SecondCoupon")
        replica.setLink(body)
        assembly.addObject(replica)
        replica.Placement = App.Placement(App.Vector(60, 0, 0), App.Rotation())
        document.recompute()
        clearance = body.Shape.distToShape(replica.Shape)[0]
        require(math.isclose(clearance, 20, abs_tol=1e-6),
                f"Linked instance placement is incorrect: clearance={clearance}")
        native_path = output_dir / "automation-fixture.FCStd"
        document.saveAs(str(native_path))
    finally:
        App.closeDocument(document.Name)

    reopened = App.openDocument(str(native_path))
    try:
        body = reopened.getObject("MountingCoupon")
        replica = reopened.getObject("SecondCoupon")
        reopened.recompute()
        require(body.Tip.Name == "ThroughHoles",
                "Feature history was not preserved in the native document")
        require(replica.LinkedObject == body,
                "Assembly link did not survive native save/reopen")
        pad = reopened.getObject("PlatePad")
        pad.Length = 6
        reopened.recompute()
        edited_volume = body.Shape.Volume
        require(body.Shape.isValid(), "Native parameter edit produced invalid geometry")
        require(math.isclose(edited_volume, expected_volume * 1.5, abs_tol=1e-6),
                "Dependent features did not follow the native thickness edit")
        pad.Length = 4
        reopened.recompute()
        step_path = output_dir / "automation-fixture.step"
        Import.export([reopened.getObject("FixtureAssembly")], str(step_path))
        step_shape = Part.Shape()
        step_shape.read(str(step_path))
        require(step_shape.isValid(), "STEP round-trip produced invalid geometry")
        require(len(step_shape.Solids) == 2,
                "STEP round-trip did not preserve both assembly solids")
        require(math.isclose(step_shape.Volume, 2 * expected_volume, abs_tol=1e-5),
                "STEP round-trip changed assembly volume")

        stl_path = output_dir / "automation-coupon.stl"
        mesh = MeshPart.meshFromShape(
            Shape=body.Shape,
            LinearDeflection=0.05,
            AngularDeflection=0.1,
            Relative=False,
        )
        mesh.write(str(stl_path))
        reloaded_mesh = Mesh.Mesh(str(stl_path))
        require(reloaded_mesh.isSolid(), "Exported STL is not a closed solid mesh")
        diagnostics = {
            "stage": "cad-automation-smoke-passed",
            "freecad_version": version,
            "robot_manufacturing_ready": False,
            "fixture_only": True,
            "coupon_volume_mm3": body.Shape.Volume,
            "expected_coupon_volume_mm3": expected_volume,
            "edited_thickness_volume_mm3": edited_volume,
            "assembly_solids": len(step_shape.Solids),
            "instance_clearance_mm": clearance,
            "stl_closed": True,
            "stl_facets": reloaded_mesh.CountFacets,
            "outputs": {
                "native": native_path.name,
                "step": step_path.name,
                "stl": stl_path.name,
            },
        }
        (output_dir / "diagnostics.json").write_text(
            json.dumps(diagnostics, indent=2) + "\n"
        )
        print(json.dumps(diagnostics, indent=2))
    finally:
        App.closeDocument(reopened.Name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        default=Path(".artifacts/freecad-smoke"))
    args = parser.parse_args()
    build(args.output_dir.resolve())


if __name__ == "__main__":
    main()
