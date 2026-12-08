"""Regression test enforcing mechanical hardware mount alignment, servo orientation,
optical centering, spec-registry provenance, and CAD validation gates."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS_PATH = ROOT / "cad_v2/hardware_specs.json"
VAL_REPORT = ROOT / "outputs/cad/validation-report.json"
MOUNT_AUDIT = ROOT / "outputs/cad/hardware-mount-audit.json"


def test_hardware_specs_schema_and_provenance():
    data = json.loads(SPECS_PATH.read_text())
    comps = data["components"]
    assert len(comps) >= 15
    valid_statuses = {"datasheet_verified", "manufacturer_step_verified", "provisional_measure_before_print"}
    for name, entry in comps.items():
        status = entry.get("verification_status")
        assert status in valid_statuses, f"{name}: invalid verification_status {status}"
        if status != "provisional_measure_before_print":
            assert entry.get("source"), f"{name}: verified component must cite a primary source"
        else:
            assert entry.get("provisional_fields"), f"{name}: provisional component must list provisional_fields"


def test_cad_hardware_mount_alignment_gate():
    res = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_freecad.py"), str(ROOT / "cad_v2/check_hardware_mounts.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Hardware mount audit failed:\n{res.stdout}\n{res.stderr}"
    audit = json.loads(MOUNT_AUDIT.read_text())
    assert audit["all_passed"] is True, f"Failed mount checks: {audit['failed_checks']}"


def test_cad_validation_report_all_passed():
    report = json.loads(VAL_REPORT.read_text())
    assert report["all_passed"] is True, f"CAD validation report has failures: {report}"


def test_cad_assembly_insertion_and_screwdriver_access_gate():
    res = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_freecad.py"), str(ROOT / "cad_v2/check_assembly_and_tooling.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Assembly/tooling audit failed:\n{res.stdout}\n{res.stderr}"
    audit = json.loads((ROOT / "outputs/cad/assembly-tooling-audit.json").read_text())
    assert audit["all_passed"] is True, f"Failed assembly/tooling checks: {audit['failed_checks']}"

