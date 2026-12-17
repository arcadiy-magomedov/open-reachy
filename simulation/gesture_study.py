"""Offline fixed-base, six-loop MuJoCo experiment. No physical servo interface."""

import json
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco
import numpy as np

from robot_runtime.planner import quintic, so3_exp
from simulation.reference import closure_errors, kinematics, load_model, rod_errors, verify_provenance

ROOT = Path(__file__).resolve().parents[1]
HEAD = ROOT / "outputs/cad/head-parametric/head-audit.json"
REPORT = ROOT / "outputs/simulation/gesture-study.json"
GESTURES = {"nod": (3, 3.), "shake": (3, 2.5), "bounce": (4, 3.)}
LOADS_G = (250, 300, 350, 400)
CRANKS_MM = (25, 35, 40)
DT = .00025
SETTLE = .4
COUNT = np.deg2rad(300/1024)
# FEETECH SCS0009 A/0, p.3 at 6 V. Stall is a transient ceiling, not a duty rating.
RATED = .75 * .0980665
STALL = 2.3 * .0980665
NO_LOAD = np.deg2rad(60) / .1
KP, KD = 4., .06
ROD_KG, ARM_KG = .005, .004


def gesture(name, t, height, excursion=1.):
    """A complete burst, with a short C2 envelope inside the requested duration."""
    cycles, hz = GESTURES[name]
    u = np.clip(t * hz, 0., cycles)
    phase = 2*np.pi*u
    envelope = excursion * quintic(u, 0., .5) * quintic(cycles-u, 0., .5)
    wave = envelope*np.sin(phase)
    pose = np.eye(4)
    pose[2, 3] = height
    if name == "nod":
        pose[:3, :3] = so3_exp(np.array([0., np.deg2rad(6)*wave*(1-.35*u/cycles), 0.]))
    elif name == "shake":
        pose[:3, :3] = so3_exp(np.array([0., 0., np.deg2rad(9)*wave]))
    else:
        pose[2, 3] += .003*wave
        roll = np.deg2rad(3)*envelope*np.sin(phase/2 + np.pi/4)
        pose[:3, :3] = so3_exp(np.array([roll, 0., 0.]))
    return pose


def _vec(a):
    return " ".join(f"{v:.13g}" for v in a)


def _quat(rotation):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, rotation.flatten())
    return _vec(q)


def mechanism(params, neutral, shell, grams):
    """Place each crank in its own reference motor frame at its own neutral angle."""
    xml = ET.Element("mujoco", model="fixed-base Stewart gesture study")
    ET.SubElement(xml, "compiler", angle="radian")
    ET.SubElement(xml, "option", timestep=str(DT), integrator="RK4", tolerance="1e-10")
    world = ET.SubElement(xml, "worldbody")
    equality = ET.SubElement(xml, "equality")
    actuators = ET.SubElement(xml, "actuator")
    origin = np.array([0., 0., params["head_z_offset"]])
    platform = ET.SubElement(world, "body", name="head", pos=_vec(origin))
    ET.SubElement(platform, "freejoint")
    mass = grams / 1000
    com = np.array(shell["com_from_joint_plane_mm"]) / 1000
    inertia = mass * np.array(shell["inertia_per_kg_about_com_m2"])
    ET.SubElement(platform, "inertial", mass=str(mass), pos=_vec(com),
                  fullinertia=_vec(inertia[(0, 1, 2, 0, 0, 1), (0, 1, 2, 1, 2, 2)]))
    radius = params["motor_arm_length"]
    for i, (motor, q) in enumerate(zip(params["motors"], neutral, strict=True)):
        transform = np.linalg.inv(motor["T_motor_world"])
        rotation = transform[:3, :3] @ so3_exp(np.array([0., 0., q]))
        pivot = transform[:3, 3]
        pin = pivot + radius*rotation[:, 0]
        top = np.array(motor["branch_position"])
        rod = rotation.T @ (origin + top - pin)
        if abs(np.linalg.norm(rod) - params["rod_length"]) > 1e-8:
            raise ValueError("Incorrect crank branch or length")
        arm = ET.SubElement(world, "body", pos=_vec(pivot), quat=_quat(rotation))
        ET.SubElement(arm, "joint", name=motor["name"], axis="0 0 1")
        ET.SubElement(arm, "geom", type="capsule", fromto=f"0 0 0 {radius} 0 0",
                      size=".004", mass=str(ARM_KG), contype="0", conaffinity="0")
        link = ET.SubElement(arm, "body", pos=f"{radius} 0 0")
        ET.SubElement(link, "joint", type="ball")
        ET.SubElement(link, "geom", type="capsule", fromto="0 0 0 " + _vec(rod),
                      size=".0025", mass=str(ROD_KG), contype="0", conaffinity="0")
        ET.SubElement(link, "site", name=f"tip{i}", pos=_vec(rod))
        ET.SubElement(platform, "site", name=f"mount{i}", pos=_vec(top))
        ET.SubElement(equality, "connect", site1=f"tip{i}", site2=f"mount{i}",
                      solref=".001 1", solimp=".99 .99 .001")
        ET.SubElement(actuators, "position", joint=motor["name"], kp=str(KP), kv=str(KD),
                      forcerange=_vec([-STALL, STALL]))
    return mujoco.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))


def trajectory(name, engine, params, joint_limits, *, excursion=1.):
    cycles, hz = GESTURES[name]
    times = np.arange(0., cycles/hz + 2*SETTLE, DT) - SETTLE
    poses = np.array([gesture(name, t, params["head_z_offset"], excursion) for t in times])
    angles = np.array([engine.inverse_kinematics(p.tolist(), 0.) for p in poses])
    if not np.isfinite(angles).all():
        raise ValueError(f"{name}: nonfinite IK")
    errors = [rod_errors(np.r_[0., q], p, params) for q, p in zip(angles, poses, strict=True)]
    if np.max(np.abs(errors)) > 1e-8:
        raise ValueError(f"{name}: incorrect rod lengths")
    if np.any(angles < joint_limits[:, 0]) or np.any(angles > joint_limits[:, 1]):
        raise ValueError(f"{name}: outside reference joint limits")
    return poses, angles


def run_burst(model, poses, angles, rate, name, *, setpoints=None, trace=None):
    data = mujoco.MjData(model)
    stride = round(1 / (rate * DT))
    if not np.isclose(stride*DT, 1/rate):
        raise ValueError("Update rate must divide physics rate")
    # Quantize absolute targets, then shift into the hinge's neutral coordinate.
    commands = angles if setpoints is None else setpoints
    targets = np.rint(commands/COUNT)*COUNT - angles[0]
    start = round(SETTLE/DT)
    torque, displacement, rotation, closure, speed = [], [], [], [], []
    response = []
    dofs = model.jnt_dofadr[model.actuator_trnid[:, 0]]
    for k in range(len(poses)-1):
        if k % stride == 0:
            data.ctrl[:] = targets[k]
        mujoco.mj_step(model, data)
        mujoco.mj_forward(model, data)
        if not np.isfinite(data.qpos).all() or np.any(data.warning.number) or not np.all(data.eq_active):
            raise RuntimeError("MuJoCo failed during burst")
        closure.append(np.max(np.linalg.norm(closure_errors(model, data), axis=1)))
        if k < start:
            continue
        pose = poses[k+1]
        head = data.body("head")
        actual = head.xmat.reshape(3, 3)
        if trace is not None:
            trace.append(np.r_[head.xpos.copy(), actual.ravel(), data.qpos[model.jnt_qposadr[
                model.actuator_trnid[:, 0]]] + angles[0]])
        error = pose[:3, :3].T @ actual
        if name == "bounce":
            response.append(1000 * (head.xpos[2] - poses[0, 2, 3]))
        else:
            response.append(np.rad2deg(np.arcsin(np.clip(
                actual[0, 2] if name == "nod" else actual[1, 0], -1, 1))))
        displacement.append(np.linalg.norm(data.body("head").xpos - pose[:3, 3]))
        rotation.append(np.arccos(np.clip((np.trace(error)-1)/2, -1, 1)))
        torque.append(np.abs(data.actuator_force.copy()))
        speed.append(np.max(np.abs(data.qvel[dofs])))
    if max(closure) > .00025:
        raise RuntimeError("Closed-chain residual exceeds 0.25 mm")
    count, frequency = GESTURES[name]
    swings = [np.ptp(response[round(i/(frequency*DT)):round((i+1)/(frequency*DT))])
              for i in range(count)]
    per_cycle = [response[round(i/(frequency*DT)):round((i+1)/(frequency*DT))]
                 for i in range(count)]
    return {
        "cycle_peak_to_peak_mm" if name == "bounce" else "cycle_peak_to_peak_deg":
            np.round(swings, 2).tolist(),
        "peak_nm": round(float(np.max(torque)), 5),
        "max_servo_rms_nm": round(float(np.sqrt(np.mean(np.square(torque), axis=0)).max()), 5),
        "any_over_rated_ms": round(np.count_nonzero(np.max(torque, axis=1) > RATED)*DT*1000),
        "at_torque_limit_ms": round(np.count_nonzero(
            np.any(torque >= model.actuator_forcerange[:, 1] - 1e-9, axis=1))*DT*1000, 2),
        "complete_cycles": sum(int(min(cycle) < 0 < max(cycle)) for cycle in per_cycle),
        "settled_deg": round(float(np.rad2deg(max(rotation[-round(.05 / DT):]))), 3),
        "settled_mm": round(float(max(displacement[-round(.05 / DT):])*1000), 3),
        "peak_servo_deg_s": round(float(np.rad2deg(max(speed))), 2),
        "peak_rotation_error_deg": round(float(np.rad2deg(max(rotation))), 3),
        "peak_position_error_mm": round(float(max(displacement)*1000), 3),
        "max_closure_um": round(float(max(closure)*1e6), 2),
    }


def study():
    verify_provenance()
    audit = json.loads(HEAD.read_text())
    if not audit["all_passed"]:
        raise ValueError("Head geometry audit failed")
    grille = audit["grilles"]
    shell = grille["uniform_shell_after"]
    reference = load_model()
    limits = np.array([reference.joint(f"stewart_{i}").range for i in range(1, 7)])
    runs = []
    for mm in CRANKS_MM:
        engine, params = kinematics(crank_m=mm/1000)
        paths = {name: trajectory(name, engine, params, limits) for name in GESTURES}
        neutral = paths["nod"][1][0]
        for grams in LOADS_G:
            model = mechanism(params, neutral, shell, grams)
            for name, (poses, angles) in paths.items():
                for rate in (50, 100):
                    runs.append({"crank_mm": mm, "mass_g": grams, "gesture": name, "hz": rate,
                                 **run_burst(model, poses, angles, rate, name)})
    return {
        "status": "Offline comparison only; not physical validation or motor commands",
        "model": "MuJoCo fixed base, six 85 mm rods, reference pivot frames and limits. "
                 "Every radius re-solves IK. Total head load distributed like the perforated CAD shells. "
                 "No collisions, backlash, cable drag, motor thermal model or measured servo dynamics. "
                 "A transient peak above rated is not itself a continuous overload.",
        "inputs": {"shell": shell, "arm_g": ARM_KG*1000, "rod_g": ROD_KG*1000,
                   "position_gain_nm_rad": KP, "damping_nm_s_rad": KD,
                   "step_s": DT, "settle_each_end_s": SETTLE, "quantization_deg": np.rad2deg(COUNT),
                   "reference_6v": {"rated_nm": RATED, "stall_nm": STALL,
                                    "no_load_deg_s": float(np.rad2deg(NO_LOAD))}},
        "gestures": {"nod": "3 cycles at 3 Hz, 6 deg pitch, 35% decay",
                     "shake": "3 cycles at 2.5 Hz, 9 deg yaw",
                     "bounce": "4 cycles at 3 Hz, 3 mm heave plus 3 deg alternating roll"},
        "runs": runs,
    }


if __name__ == "__main__":
    result = study()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"{len(result['runs'])} cases written to {REPORT}")
