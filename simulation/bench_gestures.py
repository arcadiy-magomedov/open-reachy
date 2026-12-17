"""Offline trajectory preview for the 40 mm Stewart bench. No servo I/O."""

import json
import numpy as np

from simulation.gesture_study import (
    COUNT, DT, GESTURES, HEAD, KD, KP, LOADS_G, NO_LOAD, RATED, REPORT, STALL,
    mechanism, run_burst, trajectory,
)
from simulation.reference import kinematics, load_model, verify_provenance


def _derivative(values):
    return np.gradient(values, DT, axis=0, edge_order=2)


def preview(params, shell, mass_kg, poses, angles, rate):
    """Estimate a position bias via virtual work for a preplanned trajectory.

    Distribute the head wrench among the six rods and project the axial load
    onto each crank. The feedback plant still integrates rod and crank masses;
    the feedforward estimate deliberately uses only the head.
    """
    rotation = poses[:, :3, :3]
    offset = rotation @ (np.array(shell["com_from_joint_plane_mm"]) * .001)
    acceleration = _derivative(_derivative(poses[:, :3, 3] + offset))
    force = mass_kg * (acceleration + [0, 0, 9.81])
    omega_matrix = _derivative(rotation) @ rotation.transpose(0, 2, 1)
    omega = omega_matrix[:, (2, 0, 1), (1, 2, 0)]
    inertia = mass_kg * np.array(shell["inertia_per_kg_about_com_m2"])
    world_inertia = rotation @ inertia @ rotation.transpose(0, 2, 1)
    moment = _derivative((world_inertia @ omega[..., None])[..., 0]) + np.cross(offset, force)

    frames = np.linalg.inv([m["T_motor_world"] for m in params["motors"]])
    arms = params["motor_arm_length"] * (
        np.cos(angles)[..., None] * frames[:, :3, 0] + np.sin(angles)[..., None] * frames[:, :3, 1])
    branches = np.array([m["branch_position"] for m in params["motors"]])
    top = branches @ rotation.transpose(0, 2, 1)
    rod = top + poses[:, None, :3, 3] - frames[:, :3, 3] - arms
    unit = rod / np.linalg.norm(rod, axis=2, keepdims=True)
    wrench = np.concatenate((unit, np.cross(top, unit)), axis=2).transpose(0, 2, 1)
    loads = np.linalg.solve(wrench, np.c_[force, moment][..., None])[..., 0]
    torque = loads * np.sum(np.cross(arms, unit) * frames[:, :3, 2], axis=2)
    command = angles + (torque + KD * _derivative(angles)) / KP
    # The bus holds each sample. Use the mean target over the next period,
    # including the constant final hold, rather than lagging by half a period.
    stride = round(1 / (rate * DT))
    padded = np.pad(command, ((0, -len(command) % stride), (0, 0)), mode="edge")
    samples = padded.reshape(-1, stride, 6).mean(axis=1)
    return np.repeat(samples, stride, axis=0)[:len(command)]


def simulate(name, model, poses, angles, params, shell, estimate_g, rate, limits, trace=None):
    commands = preview(params, shell, estimate_g/1000, poses, angles, rate)
    quantized = np.rint(commands / COUNT) * COUNT
    if not np.isfinite(commands).all() or np.any(quantized < limits[:, 0]) or np.any(
            quantized > limits[:, 1]):
        raise ValueError(f"{name}: preview outside reference limits")
    return run_burst(model, poses, angles, rate, name, setpoints=commands, trace=trace)


def extrema(samples, name, params, limits):
    """Map measured MuJoCo poses back to CAD, not the commanded trajectory."""
    data = np.asarray(samples)
    positions, frames, joints = data[:, :3], data[:, 3:12].reshape(-1, 3, 3), data[:, 12:]
    if np.any(joints < limits[:, 0]) or np.any(joints > limits[:, 1]):
        raise ValueError("Simulated motor outside reference travel")
    motor = np.linalg.inv([m["T_motor_world"] for m in params["motors"]])
    tips = motor[:, :3, 3] + params["motor_arm_length"] * (
        np.cos(joints)[..., None] * motor[:, :3, 0] + np.sin(joints)[..., None] * motor[:, :3, 1])
    branches = np.array([m["branch_position"] for m in params["motors"]])
    ends = positions[:, None, :] + branches @ frames.transpose(0, 2, 1)
    residual = np.max(np.abs(np.linalg.norm(ends-tips, axis=2) - params["rod_length"]))
    if residual > .00005:
        raise RuntimeError(f"Measured ball spacing error: {residual*1000} mm")
    pitch = np.arcsin(np.clip(-frames[:, 2, 0], -1., 1.))
    roll = np.arctan2(frames[:, 2, 1], frames[:, 2, 2])
    yaw = np.arctan2(frames[:, 1, 0], frames[:, 0, 0])
    xyz = (positions - [0., 0., params["head_z_offset"]])*1000
    poses = np.c_[xyz, np.rad2deg(np.c_[roll, pitch, yaw])]
    axes = {"nod": [4], "shake": [5], "bounce": [2, 3]}[name]
    return {
        "max_pin_error_um": round(float(residual*1e6), 3),
        "cad_extrema_mm_deg": [poses[i].round(6).tolist() for axis in axes
                               for i in (poses[:, axis].argmin(), poses[:, axis].argmax())],
    }


def benchmark():
    verify_provenance()
    audit = json.loads(HEAD.read_text())
    if not audit["all_passed"]:
        raise ValueError("Head audit failed")
    shell = audit["grilles"]["uniform_shell_after"]
    reference = load_model()
    limits = np.array([reference.joint(f"stewart_{i}").range for i in range(1, 7)])
    engine, params = kinematics(crank_m=.040)
    rate = 100
    rows = []
    for name, (cycles, _) in GESTURES.items():
        for profile, scale, cap in (("diagnostic", 1., STALL), ("bench", .5, RATED)):
            poses, angles = trajectory(name, engine, params, limits, excursion=scale)
            for grams in LOADS_G:
                model = mechanism(params, angles[0], shell, grams)
                model.actuator_forcerange[:] = [-cap, cap]
                trace = []
                result = simulate(name, model, poses, angles, params, shell, grams, rate, limits, trace)
                result.update(extrema(trace, name, params, limits))
                if profile == "bench":
                    swings = result["cycle_peak_to_peak_mm" if name == "bounce" else "cycle_peak_to_peak_deg"]
                    if not (result["complete_cycles"] == cycles and
                            min(swings) >= {"nod": 3., "shake": 6., "bounce": 2.}[name] and
                            result["peak_rotation_error_deg"] < .5 and result["peak_position_error_mm"] < .5
                            and result["settled_mm"] < .4 and result["settled_deg"] < .4
                            and result["peak_servo_deg_s"] < np.rad2deg(NO_LOAD)
                            and not result["any_over_rated_ms"]):
                        raise RuntimeError(f"{name}, {grams} g: bench tracking failed {result}")
                rows.append({"profile": profile, "gesture": name, "mass_g": grams, **result})
    return {
        "scope": "Fixed-base simulation, not physical load, current or temperature validation.",
        "control": "Quantized 100 Hz position targets with rigid-head feedforward and period averaging. "
                   "Assumes known mass and uniform CAD shell mass distribution, not measured motor gains.",
        "geometry_mm": {"crank": params["motor_arm_length"]*1000, "rod": round(params["rod_length"]*1000, 4)},
        "shell": shell,
        "profiles": {
            "diagnostic": {"excursion": 1., "limit_nm": STALL, "purpose": "transient demand only"},
            "bench": {"excursion": .5, "limit_nm": RATED, "purpose": "same cadence, reduced travel"},
        },
        "runs": rows,
    }


if __name__ == "__main__":
    report = benchmark()
    path = REPORT.with_name("bench-gestures.json")
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(f"{len(report['runs'])} offline cases written to {path}")
