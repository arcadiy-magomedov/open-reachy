import json
from pathlib import Path
import shutil

import pytest

from simulation.fetch_reference import REFERENCE
from simulation.reference import (
    forward_probe, load_model, neutral_targets, validate_mechanisms, verify_provenance,
)
from simulation.smoke import analytical_diagnostics, run


@pytest.fixture
def artifact_directory(request):
    path = Path(".artifacts/simulation-tests") / request.node.name
    path.mkdir(parents=True, exist_ok=True)
    yield path
    shutil.rmtree(path)


def test_verified_inventory_covers_actual_model_dependencies():
    manifest = verify_provenance()
    assert all(not (REFERENCE / item["path"]).read_bytes().startswith(
        b"version https://git-lfs.github.com/spec/v1"
    ) for item in manifest["files"])
    assert validate_mechanisms(load_model())["sixth_leg"].startswith("tree attachment")


@pytest.mark.parametrize("corruption", ["mixed_commit", "changed_source", "missing_asset"])
def test_provenance_rejects_inconsistent_reference(artifact_directory, corruption):
    reference = artifact_directory / "reference"
    shutil.copytree(REFERENCE, reference)
    manifest_path = reference / "provenance.json"
    manifest = json.loads(manifest_path.read_text())
    if corruption == "mixed_commit":
        manifest["files"][0]["commit"] = "0" * 40
        manifest_path.write_text(json.dumps(manifest))
    elif corruption == "changed_source":
        (reference / "kinematics_data.json").write_text("{}")
    else:
        manifest["files"] = [entry for entry in manifest["files"]
                             if entry["path"] != "mjcf/assets/antenna.stl"]
        manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        verify_provenance(reference)


def test_neutral_ik_matches_all_six_rod_lengths_and_fk():
    targets, pose = neutral_targets()
    measured = analytical_diagnostics(targets, pose)
    assert measured["max_rod_length_error_m"] < 1e-8
    assert measured["neutral_fk_translation_error_m"] < 1e-8
    assert measured["model_zero_motor_fk_world_z_m"] < pose[2, 3] - 0.02


def test_analytical_fk_recovers_perturbed_ik_without_resetting_to_answer():
    measured = forward_probe()
    assert measured["rod_error_norm_m"] <= 1e-6
    assert measured["translation_error_m"] < 2e-6
    assert measured["rotation_error_rad"] < 1e-5


@pytest.mark.parametrize("defect", ["disabled_loop", "wrong_site", "wrong_transmission"])
def test_model_topology_rejects_broken_loops_or_motor_mapping(defect):
    model = load_model()
    if defect == "disabled_loop":
        model.eq_active0[2] = False
    elif defect == "wrong_site":
        model.eq_obj2id[0] = model.site("head").id
    else:
        model.actuator_trnid[1, 0] = model.joint("yaw_body").id
    with pytest.raises(ValueError):
        validate_mechanisms(model)


def test_bounded_neutral_hold_uses_servos_and_preserves_closed_chain(artifact_directory):
    report = run(artifact_directory)
    assert report["setup_checks_passed"], report["failures"]
    assert report["stages"]["neutral_initialization"]["status"] == "passed"
    hold = report["stages"]["reference_servo_hold"]
    assert hold["status"] == "passed"
    assert hold["simulated_seconds"] == pytest.approx(2.0)
    assert hold["maxima"]["actuator_force_nm"] > 0
    assert not report["physical_dynamics_validated"]
    assert json.loads((artifact_directory / "diagnostics.json").read_text()) == report


def test_smoke_records_failure_instead_of_accepting_disabled_loop(artifact_directory, monkeypatch):
    model = load_model()
    model.eq_active0[0] = False
    monkeypatch.setattr("simulation.smoke.load_model", lambda: model)
    report = run(artifact_directory)
    assert not report["setup_checks_passed"]
    assert any("loop connection" in failure for failure in report["failures"])
    assert "reference_servo_hold" not in report["stages"]
