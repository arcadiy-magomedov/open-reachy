"""Bounded reference-only MuJoCo compilation, neutral kinematics, and servo hold."""

import argparse
from importlib.metadata import version
import json
import platform
from pathlib import Path
import sys

import mujoco
import numpy as np
from PIL import Image

from simulation.reference import (
    ACTUATORS, closure_errors, forward_probe, initialize_neutral, kinematics, load_model,
    neutral_targets, rod_errors, validate_mechanisms, verify_provenance,
)

# Declared acceptance bounds, not adjusted automatically in response to failures.
LIMITS = {
    "initial_closure_m": 5e-5, "initial_head_translation_m": 5e-5,
    "initial_head_rotation_rad": 1e-3, "ik_rod_error_m": 1e-8,
    "fk_translation_m": 1e-8, "hold_closure_m": 1e-3,
    "hold_head_translation_m": 5e-3, "hold_joint_error_rad": 0.1,
    "fk_probe_rod_norm_m": 1e-6, "fk_probe_translation_m": 2e-6,
    "fk_probe_rotation_rad": 1e-5,
}


def analytical_diagnostics(targets: np.ndarray, pose: np.ndarray) -> dict:
    engine, params = kinematics()
    rods = np.abs(rod_errors(targets, pose, params))
    fk = np.array(engine.forward_kinematics(targets[1:7].tolist(), 0.0))
    zero = None
    for _ in range(8):
        zero = np.array(engine.forward_kinematics([0.0] * 6, 0.0))
    return {
        "neutral_motor_targets_rad": targets.tolist(),
        "sdk_neutral_world_pose": pose.tolist(),
        "max_rod_length_error_m": float(max(rods)),
        "neutral_fk_translation_error_m": float(np.linalg.norm(fk[:3, 3] - pose[:3, 3])),
        "model_zero_motor_fk_world_z_m": float(zero[2, 3]),
        "note": "SDK neutral is identity plus z=0.177m; MJCF qpos0 is a different closed pose.",
    }


def render(model: mujoco.MjModel, data: mujoco.MjData, output: Path) -> dict:
    camera = mujoco.MjvCamera()
    camera.type = mujoco.mjtCamera.mjCAMERA_FREE
    camera.lookat[:] = [0, 0, 0.23]
    camera.distance, camera.azimuth, camera.elevation = 0.9, 150, -15
    with mujoco.Renderer(model, height=480, width=640) as renderer:
        renderer.update_scene(data, camera=camera)
        pixels = renderer.render()
    Image.fromarray(pixels).save(output / "neutral-hold.png")
    return {"status": "passed", "path": str(output / "neutral-hold.png"),
            "size_pixels": [640, 480], "pixel_std": float(pixels.std())}


def run(output: Path, render_image: bool = False) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "classification": "REFERENCE_ONLY_NOT_PROTOTYPE_READY",
        "physical_dynamics_validated": False,
        "machine": {"os": platform.platform(), "architecture": platform.machine(),
                    "python": sys.version},
        "versions": {name: version(name) for name in [
            "mujoco", "numpy", "reachy-mini-rust-kinematics", "pillow",
        ]},
        "limits": LIMITS, "stages": {}, "failures": [],
    }
    stages, failures = report["stages"], report["failures"]
    try:
        manifest = verify_provenance()
        report["upstream_commit"] = manifest["commit"]
        stages["provenance"] = {"status": "passed", "files": len(manifest["files"])}
        model = load_model()
        topology = validate_mechanisms(model)
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        equality_rows = data.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY
        if np.count_nonzero(equality_rows) != 15 or not np.all(data.eq_active):
            raise ValueError("Expected 15 active equality solver rows from five loop connections")
        zero_head = data.site("head").xpos.copy()
        stages["model_compilation"] = {
            "status": "passed", "nq": model.nq, "nv": model.nv,
            "njnt": model.njnt, "nu": model.nu, "neq": model.neq,
            "active_equality_solver_rows": int(np.count_nonzero(equality_rows)),
            "topology": topology, "qpos0_head_world_m": zero_head.tolist(),
            "qpos0_closure_max_m": float(np.max(np.linalg.norm(closure_errors(model, data), axis=1))),
            "total_body_mass_kg": float(model.body_mass.sum()),
        }
        targets, pose = neutral_targets()
        analytical = analytical_diagnostics(targets, pose)
        probe = forward_probe()
        analytical["nonneutral_fk_probe"] = probe
        if analytical["max_rod_length_error_m"] > LIMITS["ik_rod_error_m"]:
            failures.append("Analytical IK rod-length consistency failed")
        if analytical["neutral_fk_translation_error_m"] > LIMITS["fk_translation_m"]:
            failures.append("Analytical neutral IK/FK round-trip failed")
        for metric, limit in [
            ("rod_error_norm_m", "fk_probe_rod_norm_m"),
            ("translation_error_m", "fk_probe_translation_m"),
            ("rotation_error_rad", "fk_probe_rotation_rad"),
        ]:
            if not np.isfinite(probe[metric]) or probe[metric] > LIMITS[limit]:
                failures.append(f"Nonneutral FK probe failed: {metric}")
        stages["analytical_kinematics"] = {"status": "passed" if not failures else "failed",
                                          **analytical}
        initial = initialize_neutral(model, data, targets, pose)
        for metric, limit in [
            ("closure_max_m", "initial_closure_m"),
            ("head_translation_error_m", "initial_head_translation_m"),
            ("head_rotation_error_rad", "initial_head_rotation_rad"),
        ]:
            if not np.isfinite(initial[metric]) or initial[metric] > LIMITS[limit]:
                failures.append(f"Neutral initialization failed: {metric}")
        stages["neutral_initialization"] = {"status": "passed" if not failures else "failed",
                                            **initial}
        if failures:
            stages["reference_servo_hold"] = {"status": "blocked_by_kinematics"}
        else:
            addresses = np.array([model.joint(name).qposadr[0] for name in ACTUATORS])
            maximum = {"closure_m": 0.0, "head_translation_m": 0.0,
                       "joint_error_rad": 0.0, "speed_rad_s": 0.0,
                       "actuator_force_nm": 0.0, "equality_residual_m": 0.0}
            finite = True
            for _ in range(1000):
                data.ctrl[:] = targets
                mujoco.mj_step(model, data)
                mujoco.mj_forward(model, data)
                if not all(np.all(np.isfinite(x)) for x in [
                    data.qpos, data.qvel, data.qacc, data.actuator_force, data.efc_pos,
                ]):
                    finite = False
                    break
                equality_rows = data.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY
                if np.count_nonzero(equality_rows) != 15 or not np.all(data.eq_active):
                    failures.append("Loop equality solver rows became inactive during hold")
                    break
                values = {
                    "closure_m": float(np.max(np.linalg.norm(closure_errors(model, data), axis=1))),
                    "head_translation_m": float(np.linalg.norm(data.site("head").xpos - pose[:3, 3])),
                    "joint_error_rad": float(np.max(np.abs(data.qpos[addresses] - targets))),
                    "speed_rad_s": float(np.max(np.abs(data.qvel))),
                    "actuator_force_nm": float(np.max(np.abs(data.actuator_force))),
                    "equality_residual_m": float(np.max(np.abs(data.efc_pos[equality_rows]))),
                }
                maximum = {key: max(maximum[key], values[key]) for key in maximum}
            warnings = {mujoco.mjtWarning(i).name: int(data.warning[i].number)
                        for i in range(mujoco.mjtWarning.mjNWARNING)}
            if not finite or any(warnings.values()):
                failures.append("Hold nonfinite state or MuJoCo warning")
            for metric in ["closure_m", "head_translation_m", "joint_error_rad"]:
                if maximum[metric] > LIMITS["hold_" + metric]:
                    failures.append(f"Reference hold exceeded bound: {metric}")
            stages["reference_servo_hold"] = {
                "status": "passed" if not failures else "failed",
                "steps": 1000, "simulated_seconds": float(data.time),
                "timestep_s": float(model.opt.timestep),
                "finite": finite, "warnings": warnings, "maxima": maximum,
                "final_head_world_m": data.site("head").xpos.tolist(),
                "final_joint_positions_rad": data.qpos[addresses].tolist(),
                "gravity_m_s2": model.opt.gravity.tolist(),
                "contact_count": data.ncon,
                "controller": "Unmodified official chosen_actuator position servos; constant analytical neutral targets",
                "physical_validation": "NOT_VALIDATED: upstream perfect_actuator defaults, not identified DIY hardware",
            }
        if render_image:
            try:
                stages["render"] = render(model, data, output)
                if stages["render"]["pixel_std"] < 1:
                    failures.append("Render is effectively blank")
                    stages["render"]["status"] = "failed"
            except Exception as exc:
                stages["render"] = {"status": "failed", "error": str(exc)}
                failures.append(f"Requested rendering failed: {exc}")
        else:
            stages["render"] = {"status": "not_requested"}
    except Exception as exc:
        failures.append(f"{type(exc).__name__}: {exc}")
    report["setup_checks_passed"] = not failures
    (output / "diagnostics.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".artifacts/simulation-smoke"))
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    report = run(args.output, args.render)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["setup_checks_passed"] else 1)


if __name__ == "__main__":
    main()
