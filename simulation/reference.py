"""Offline verification and thin adaptation of the pinned official analytical API."""

import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco
import numpy as np
from reachy_mini_rust_kinematics import ReachyMiniRustKinematics

from simulation.fetch_reference import COMMIT, REFERENCE, REPO, SOURCES

ACTUATORS = ["yaw_body"] + [f"stewart_{i}" for i in range(1, 7)] + [
    "right_antenna", "left_antenna",
]


def verify_provenance(directory: Path = REFERENCE) -> dict:
    manifest = json.loads((directory / "provenance.json").read_text())
    if manifest["repository"] != REPO or manifest["commit"] != COMMIT:
        raise ValueError("Reference repository or commit mismatch")
    inventory = {entry["path"]: entry for entry in manifest["files"]}
    required = set(SOURCES)
    required.update(
        "mjcf/assets/" + mesh.attrib["file"]
        for mesh in ET.parse(directory / "mjcf/reachy_mini.xml").findall(".//asset/mesh")
    )
    if set(inventory) != required:
        raise ValueError("Reference inventory differs from required model and source dependencies")
    for entry in manifest["files"]:
        if entry["commit"] != COMMIT:
            raise ValueError(f"Mixed reference revisions: {entry['path']}")
        content = (directory / entry["path"]).read_bytes()
        if len(content) != entry["bytes"] or hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError(f"Reference integrity failure: {entry['path']}")
        if entry["lfs_sha256"] and entry["lfs_sha256"] != entry["sha256"]:
            raise ValueError(f"LFS integrity mismatch: {entry['path']}")
        git_content = content
        if entry["lfs_sha256"]:
            git_content = (
                "version https://git-lfs.github.com/spec/v1\n"
                f"oid sha256:{entry['lfs_sha256']}\nsize {entry['bytes']}\n"
            ).encode()
        blob = b"blob " + str(len(git_content)).encode() + b"\0" + git_content
        if hashlib.sha1(blob).hexdigest() != entry["git_blob_sha1"]:
            raise ValueError(f"Git blob identity mismatch: {entry['path']}")
    return manifest


def kinematics(*, crank_m: float | None = None) -> tuple[ReachyMiniRustKinematics, dict]:
    params = json.loads((REFERENCE / "kinematics_data.json").read_text())
    if crank_m is not None:
        if not np.isfinite(crank_m) or crank_m <= 0:
            raise ValueError("Crank radius must be finite and positive")
        params["motor_arm_length"] = crank_m
    engine = ReachyMiniRustKinematics(params["motor_arm_length"], params["rod_length"])
    for motor in params["motors"]:
        engine.add_branch(
            motor["branch_position"], np.linalg.inv(motor["T_motor_world"]).tolist(),
            1 if motor["solution"] else -1,
        )
    pose = np.eye(4)
    pose[2, 3] = params["head_z_offset"]
    engine.reset_forward_kinematics(pose.tolist())
    return engine, params


def neutral_targets() -> tuple[np.ndarray, np.ndarray]:
    engine, params = kinematics()
    # The SDK adds head_z_offset to its identity (neutral) pose before IK.
    pose = np.eye(4)
    pose[2, 3] = params["head_z_offset"]
    targets = np.array([0.0] + engine.inverse_kinematics(pose.tolist(), 0.0) + [0.0, 0.0])
    return targets, pose


def rod_errors(targets: np.ndarray, pose: np.ndarray, params: dict) -> np.ndarray:
    errors = []
    for motor, theta in zip(params["motors"], targets[1:7], strict=True):
        tip_in_motor = np.array([
            params["motor_arm_length"] * np.cos(theta),
            params["motor_arm_length"] * np.sin(theta), 0, 1,
        ])
        # Despite its name, T_motor_world maps world into the motor frame.
        tip_in_world = np.linalg.inv(motor["T_motor_world"]) @ tip_in_motor
        branch_in_world = pose @ np.array(motor["branch_position"] + [1])
        errors.append(np.linalg.norm(tip_in_world[:3] - branch_in_world[:3])
                      - params["rod_length"])
    return np.array(errors)


def forward_probe() -> dict:
    engine, params = kinematics()
    pose = np.eye(4)
    yaw = 0.03
    pose[:3, :3] = [[np.cos(yaw), -np.sin(yaw), 0],
                    [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]
    pose[:3, 3] = [0.001, -0.002, params["head_z_offset"] + 0.003]
    joints = engine.inverse_kinematics(pose.tolist(), 0.0)
    targets = np.array([0.0] + joints + [0.0, 0.0])
    # Each Rust call performs at most one Newton/line-search update, not a solve.
    for iteration in range(128):
        actual = np.array(engine.forward_kinematics(joints, 0.0))
        residual = np.linalg.norm(rod_errors(targets, actual, params))
        if residual <= 1e-6:
            break
    relative_rotation = actual[:3, :3] @ pose[:3, :3].T
    return {
        "iterations": iteration + 1, "rod_error_norm_m": float(residual),
        "translation_error_m": float(np.linalg.norm(actual[:3, 3] - pose[:3, 3])),
        "rotation_error_rad": float(np.arccos(
            np.clip((np.trace(relative_rotation) - 1) / 2, -1, 1))),
        "expected_world_pose": pose.tolist(), "recovered_world_pose": actual.tolist(),
        "source_stop_criterion": "Rust v1.0.3 src/lib.rs:384 stops at six-rod error norm <=1e-6m",
    }


def load_model() -> mujoco.MjModel:
    return mujoco.MjModel.from_xml_path(str(REFERENCE / "mjcf/scenes/empty.xml"))


def validate_mechanisms(model: mujoco.MjModel, actuator_names=ACTUATORS) -> dict:
    actual = [model.actuator(i).name for i in range(model.nu)]
    if actual != list(actuator_names):
        raise ValueError(f"Unexpected actuator order/mechanisms: {actual}")
    passive = {f"passive_{i}" for i in range(1, 8)}
    joints = {model.joint(i).name for i in range(model.njnt)}
    if joints != set(actuator_names) | passive:
        raise ValueError(f"Unexpected joint topology: {joints}")
    for name in actuator_names:
        joint = model.joint(name)
        actuator = model.actuator(name)
        if joint.type[0] != mujoco.mjtJoint.mjJNT_HINGE or actuator.trnid[0] != joint.id:
            raise ValueError(f"Actuator does not transmit to its hinge: {name}")
        if actuator.gainprm[0] <= 0 or actuator.biasprm[1] >= 0:
            raise ValueError(f"Not a reference position servo: {name}")
    for name in passive:
        if model.joint(name).type[0] != mujoco.mjtJoint.mjJNT_BALL:
            raise ValueError(f"Expected passive ball joint: {name}")
    if model.neq != 5:
        raise ValueError("Expected five explicit closed-chain connect equalities")
    pairs = []
    for i in range(5):
        a, b = model.site(f"closing_{i+1}_1").id, model.site(f"closing_{i+1}_2").id
        if (model.eq_type[i] != mujoco.mjtEq.mjEQ_CONNECT
                or model.eq_objtype[i] != mujoco.mjtObj.mjOBJ_SITE
                or model.eq_obj1id[i] != a or model.eq_obj2id[i] != b
                or not model.eq_active0[i]):
            raise ValueError(f"Missing or inactive loop connection {i+1}")
        pairs.append([model.site(a).name, model.site(b).name])
    # The sixth leg is the spanning-tree attachment, not a missing sixth equality.
    sixth_branch = int(model.joint("passive_7").bodyid[0])
    if model.body_parentid[sixth_branch] != model.joint("passive_6").bodyid[0]:
        raise ValueError("Sixth tree branch does not join passive_6 to passive_7")
    head_body = int(model.site("head").bodyid[0])
    ancestor = head_body
    while ancestor and ancestor != model.joint("passive_7").bodyid[0]:
        ancestor = int(model.body_parentid[ancestor])
    if not ancestor:
        raise ValueError("Head is not attached through sixth-leg passive_7")
    return {"actuators": actual, "passive_ball_joints": sorted(passive),
            "equality_site_pairs": pairs, "sixth_leg": "tree attachment via passive_7"}


def closure_errors(model: mujoco.MjModel, data: mujoco.MjData) -> np.ndarray:
    return np.array([
        data.site_xpos[model.eq_obj1id[i]] - data.site_xpos[model.eq_obj2id[i]]
        for i in range(model.neq)
    ])


def initialize_neutral(model: mujoco.MjModel, data: mujoco.MjData,
                       targets: np.ndarray, pose: np.ndarray,
                       actuator_names=ACTUATORS) -> dict:
    addresses = np.array([model.joint(name).qposadr[0] for name in actuator_names])
    active_dofs = {int(model.joint(name).dofadr[0]) for name in actuator_names}
    passive_dofs = np.array([i for i in range(model.nv) if i not in active_dofs])
    data.qpos[addresses] = targets
    data.ctrl[:] = targets
    head_id = model.site("head").id
    jp, jr = np.zeros((3, model.nv)), np.zeros((3, model.nv))
    for iteration in range(120):
        mujoco.mj_forward(model, data)
        rotation = data.site_xmat[head_id].reshape(3, 3)
        # All requested rotations are close to identity; this is the SO(3) log.
        skew = np.array([rotation[2, 1] - rotation[1, 2],
                         rotation[0, 2] - rotation[2, 0],
                         rotation[1, 0] - rotation[0, 1]]) / 2
        angle = np.arccos(np.clip((np.trace(rotation) - 1) / 2, -1, 1))
        rotation_error = skew if angle < 1e-8 else skew * angle / np.sin(angle)
        residual = np.concatenate([
            closure_errors(model, data).ravel(),
            data.site_xpos[head_id] - pose[:3, 3], rotation_error,
        ])
        jacobians = []
        for i in range(model.neq):
            mujoco.mj_jacSite(model, data, jp, jr, int(model.eq_obj1id[i]))
            first = jp.copy()
            mujoco.mj_jacSite(model, data, jp, jr, int(model.eq_obj2id[i]))
            jacobians.append(first - jp)
        mujoco.mj_jacSite(model, data, jp, jr, head_id)
        jacobian = np.vstack(jacobians + [jp.copy(), jr.copy()])[:, passive_dofs]
        delta = np.linalg.lstsq(jacobian, -residual, rcond=1e-8)[0]
        if np.linalg.norm(delta) < 1e-10:
            break
        delta *= min(1.0, 0.2 / max(np.linalg.norm(delta), 1e-12))
        velocity = np.zeros(model.nv)
        velocity[passive_dofs] = delta
        mujoco.mj_integratePos(model, data.qpos, velocity, 1.0)
    data.qvel[:] = 0
    mujoco.mj_forward(model, data)
    rotation = data.site("head").xmat.reshape(3, 3)
    angle = np.arccos(np.clip((np.trace(rotation) - 1) / 2, -1, 1))
    return {"iterations": iteration + 1,
            "closure_max_m": float(np.max(np.linalg.norm(closure_errors(model, data), axis=1))),
            "head_translation_error_m": float(np.linalg.norm(data.site("head").xpos - pose[:3, 3])),
            "head_rotation_error_rad": float(angle)}
