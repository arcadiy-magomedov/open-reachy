"""Full MuJoCo physics & 50 Hz C2 expressive-motion simulation for CAD v2 Budget Edition.

Uses:
- Exact pinned closed-chain 6-DOF Stewart kinematics + body yaw (±60 deg)
- Actual validated CAD v2 watertight STLs (ParametricFoot, BodyLower/Upper, HeadRear/Front,
  Glasses, EyeBezels, EyeDiffusers, NativeNeckCarrier) shifted cleanly by -MechanismDZ so
  all closed-chain joints & constraints remain exact
- Live 8x8 blue LED matrix animations from firmware/eyes/eye_patterns.py
- Real CAD v2 Budget Edition mass/inertia properties & explicit FEETECH SCS0009 torque audit
- Smooth C2-continuous 24-second expressive choreography rendered to MP4, GIF & keyframe sheet.
"""
import json
import math
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "firmware/eyes"))

from eye_patterns import eye_rows
from simulation.concept import ACTUATORS, remove_antennas
from simulation.fetch_reference import REFERENCE
from simulation.reference import (
    closure_errors,
    initialize_neutral,
    kinematics,
    neutral_targets,
    verify_provenance,
)

STL_SRC = ROOT / "outputs/cad/stl"
OUT_DIR = ROOT / "outputs/simulation"
MODEL_DIR = OUT_DIR / "model"
ASSETS_DIR = MODEL_DIR / "cad_v2_assets"

MECHANISM_DZ_M = 0.0372        # CAD v2 k=1.20 MechanismDZ = +37.2 mm
SCALE = 1.20
SCS_RATED_NM = 0.063743        # FEETECH SCS0009 0.65 kg*cm @ 4.8 V
SCS_STALL_NM = 0.185346        # FEETECH SCS0009 1.89 kg*cm @ 4.8 V
ARM_RATIO_25_OVER_38 = 25.0 / 38.0

CONTROL_HZ = 50
CONTROL_DT = 1.0 / CONTROL_HZ
RENDER_FPS = 25
DURATION_S = 24.0


def _fmt(vals):
    return " ".join(f"{float(v):.6f}" for v in vals)


def _rot_xyz(roll, pitch, yaw):
    cx, sx = math.cos(roll), math.sin(roll)
    cy, sy = math.cos(pitch), math.sin(pitch)
    cz, sz = math.cos(yaw), math.sin(yaw)
    return np.array([
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ])


def _quintic(u):
    u = float(np.clip(u, 0.0, 1.0))
    return u * u * u * (10.0 - 15.0 * u + 6.0 * u * u)


def choreography(t):
    """Smooth C2-blended 24-second expressive companion sequence.
    Returns (xyz_m, rpy_rad, body_yaw_rad, expression, gaze_xy, blink_bool, label)."""
    # Smooth C2 helper for windowed pulses: sin^2(pi * u) has C1, and quintic-blended waves are C2!
    def seg(t0, t1):
        if t <= t0 or t >= t1:
            return 0.0
        u = (t - t0) / (t1 - t0)
        # Smooth bell peaking at 1 in middle, 0 with zero vel/accel at both ends!
        if u < 0.25:
            return _quintic(u / 0.25)
        if u > 0.75:
            return _quintic((1.0 - u) / 0.25)
        return 1.0

    xyz = np.zeros(3)
    rpy = np.zeros(3)
    byaw = 0.0
    expr = "idle"
    gaze = (0.0, 0.0)
    blink = False
    label = "Neutral Idle & Breathing"

    # Subtle continuous organic breathing heave (always present)
    xyz[2] += 0.0022 * math.sin(2.0 * math.pi * t / 3.8)
    rpy[1] += 0.018 * math.sin(2.0 * math.pi * t / 3.8 - 0.5)

    # 0-3s: Neutral wake-up & blink
    if t < 3.0:
        expr = "idle"
        blink = (1.6 <= t <= 1.85)
        label = "01. Neutral Hold & Auto-Blink"
    # 3-7.5s: Friendly greeting (lift + happy double nod + gentle yaw + happy eyes)
    elif t < 7.5:
        w = seg(3.0, 7.5)
        u = (t - 3.0) / 4.5
        xyz[2] += 0.008 * w
        xyz[0] += 0.006 * w
        rpy[1] += w * (0.14 * math.sin(2.0 * math.pi * u * 2.0) - 0.05)
        rpy[0] += w * 0.08 * math.sin(2.0 * math.pi * u)
        byaw += math.radians(18.0) * w * math.sin(math.pi * u)
        expr = "happy"
        gaze = (0.2 * math.sin(2 * math.pi * u), 0.15)
        label = "02. Friendly Greeting (6-DOF Nod + Happy Eyes)"
    # 7.5-13s: Curious inspection (body yaw +48 deg, head roll tilt, lateral sway, gaze scan)
    elif t < 13.0:
        w = seg(7.5, 13.0)
        u = (t - 7.5) / 5.5
        byaw += math.radians(48.0) * w
        rpy[0] += math.radians(17.0) * w * math.cos(math.pi * u)
        rpy[1] += math.radians(-10.0) * w
        rpy[2] += math.radians(16.0) * w * math.sin(2.0 * math.pi * u)
        xyz[1] += 0.007 * w * math.sin(2.0 * math.pi * u)
        xyz[0] += 0.006 * w
        expr = "curious"
        gaze = (0.75 * math.sin(2.0 * math.pi * u), 0.25)
        blink = (10.2 <= t <= 10.45)
        label = "03. Curious Inspection (+48 deg Yaw + Tilt + Gaze)"
    # 13-17s: Surprised reaction & C2 transition to -48 deg body yaw
    elif t < 17.0:
        w = seg(13.0, 17.0)
        u = (t - 13.0) / 4.0
        byaw += math.radians(-48.0) * w
        xyz[0] += -0.008 * w
        xyz[2] += 0.009 * w
        rpy[1] += math.radians(-15.0) * w
        rpy[2] += math.radians(-14.0) * w
        expr = "surprised"
        gaze = (-0.6, 0.3)
        blink = (15.4 <= t <= 15.65)
        label = "04. Surprised Lean-Back (-48 deg Yaw + C2 Blend)"
    # 17-21.5s: Complex coupled 6-DOF Figure-8 Thinking Weave
    elif t < 21.5:
        w = seg(17.0, 21.5)
        u = (t - 17.0) / 4.5
        ang = 2.0 * math.pi * u
        xyz[0] += 0.007 * w * math.sin(ang)
        xyz[1] += 0.008 * w * math.sin(2.0 * ang)
        xyz[2] += 0.006 * w * math.cos(ang)
        rpy[0] += math.radians(14.0) * w * math.sin(2.0 * ang)
        rpy[1] += math.radians(12.0) * w * math.cos(ang)
        rpy[2] += math.radians(18.0) * w * math.sin(ang)
        byaw += math.radians(28.0) * w * math.sin(ang)
        expr = "thinking"
        gaze = (0.65 * math.cos(ang), 0.55 * math.sin(ang))
        label = "05. Coupled 6-DOF Figure-8 Weave (Thinking)"
    # 21.5-24s: Sleepy sigh & return to neutral
    else:
        w = seg(21.5, 24.0)
        xyz[2] += -0.007 * w
        rpy[1] += math.radians(16.0) * w
        expr = "sleepy"
        gaze = (0.0, -0.4)
        blink = (22.6 <= t <= 23.0)
        label = "06. Sleepy Sigh -> Return to Neutral"

    # Clamp body yaw strictly within selected ±60 deg (120 deg total)
    byaw = float(np.clip(byaw, -math.radians(58.0), math.radians(58.0)))
    return xyz, rpy, byaw, expr, gaze, blink, label


def build_cad_v2_mujoco_model():
    """Build MuJoCo XML integrating actual CAD v2 Budget Edition STL visuals,
    animated 8x8 blue LED matrices, exact ±60 deg yaw limits, and realistic
    CAD v2 head/torso mass budgets on the pinned closed-chain Stewart topology."""
    verify_provenance()
    if MODEL_DIR.exists():
        shutil.rmtree(MODEL_DIR)
    MODEL_DIR.mkdir(parents=True)
    ASSETS_DIR.mkdir(parents=True)

    # Copy pinned reference MuJoCo assets (needed for Stewart rods/arms/balls)
    ref_mjcf = REFERENCE / "mjcf"
    shutil.copytree(ref_mjcf / "assets", MODEL_DIR / "assets")
    xml_src = ref_mjcf / "reachy_mini.xml"
    tree = ET.parse(xml_src)
    root = tree.getroot()

    # Run reference neutral initialization to get exact body world transforms!
    ref_targets, ref_pose = neutral_targets()
    ref_model = mujoco.MjModel.from_xml_path(str(xml_src))
    ref_data = mujoco.MjData(ref_model)
    initialize_neutral(ref_model, ref_data, ref_targets, ref_pose)

    # Remove the 2 antennas (we have 7 actuators: 6 head + 1 body yaw)
    remove_antennas(root)

    # Enforce selected ±60 deg body yaw joint range (actuator inherits range automatically via inheritrange)
    # Set physically realistic external shaft drag (SCS0009 rated torque is NET output-shaft torque;
    # stock XML's 0.10 N*m frictionloss + 0.15 damping was an artificial motor-gearbox proxy!).
    # On yaw_body we include the explicit 0.015 N*m bearing + cable-loop drag budget; on stewart_1..6, 0.002 N*m joint drag.
    for j in root.findall(".//joint"):
        jn = j.get("name", "")
        if jn == "yaw_body":
            j.set("range", f"{-math.radians(60.0):.6f} {math.radians(60.0):.6f}")
            j.set("frictionloss", "0.015")
            j.set("damping", "0.008")
        elif jn.startswith("stewart_"):
            j.set("frictionloss", "0.002")
            j.set("damping", "0.004")
    # Also ensure default class frictionloss/damping don't override our explicit external-load values
    for d_jnt in root.findall(".//default//joint"):
        if d_jnt.get("frictionloss") is not None:
            d_jnt.set("frictionloss", "0.001")
        if d_jnt.get("damping") is not None:
            d_jnt.set("damping", "0.002")

    # Hide ALL stock rough visual shells (keep metal rods, balls, arms!)
    hide_meshes = {
        "body_foot_3dprint", "body_turning_3dprint", "body_down_3dprint", "body_top_3dprint",
        "5w_speaker", "stewart_main_plate_3dprint", "stewart_tricap_3dprint",
        "head_back_3dprint", "head_front_3dprint", "head_mic_3dprint", "glasses_dolder_3dprint",
        "lens_cap_d30_3dprint", "lens_cap_d40_3dprint", "neck_reference_3dprint",
        "arducam", "pp01102_arducam_carter", "m12_fisheye_lens_1_8mm", "big_lens_d40", "small_lens_d30",
        "dc15_a01_case_b_dummy", "dc15_a01_case_f_dummy", "dc15_a01_case_m_dummy", "dc15_a01_led_cap2_dummy",
    }
    for g in root.findall(".//worldbody//geom"):
        if g.get("mesh", "") in hide_meshes:
            g.set("group", "5")
        elif g.get("mesh", "") in ("stewart_link_rod", "stewart_link_ball", "stewart_link_ball__2", "mp01062_stewart_arm_3"):
            g.set("rgba", "0.48 0.52 0.58 1")

    # Normalize compiler meshdir so both stock assets/ and cad_v2_assets/ resolve cleanly
    compiler = root.find("compiler")
    old_md = compiler.get("meshdir", "")
    if old_md:
        for m in root.findall(".//asset/mesh"):
            m.set("file", f"{old_md}/{m.get('file')}")
        compiler.set("meshdir", "")

    # Helper to attach a CAD v2 STL (world mm -> shifted by -MechanismDZ -> body-local m!)
    asset_el = root.find("asset")
    def body_world_frame(body_name):
        bid = ref_model.body(body_name).id
        R = ref_data.xmat[bid].reshape(3, 3)
        p = ref_data.xpos[bid].copy()
        return p, R

    def add_cad_carrier(parent_name, carrier_name):
        parent = root.find(f".//body[@name='{parent_name}']")
        p_w, R_w = body_world_frame(parent_name)
        R_inv = R_w.T
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, R_inv.ravel())
        # Transform CAD v2 world point X_cad -> MuJoCo world X_mj = X_cad - [0, 0, MECHANISM_DZ_M]
        # -> body-local: R_w^T * (X_cad - [0, 0, MECHANISM_DZ_M] - p_w)
        shift_local = R_inv @ (-p_w - np.array([0.0, 0.0, MECHANISM_DZ_M]))
        carrier = ET.SubElement(parent, "body", name=carrier_name, pos=_fmt(shift_local), quat=_fmt(q))
        return carrier

    foot_carrier = add_cad_carrier("body_foot_3dprint", "cad_v2_foot_frame")
    body_carrier = add_cad_carrier("body_down_3dprint", "cad_v2_body_frame")
    head_carrier = add_cad_carrier("xl_330", "cad_v2_head_frame")

    def attach_stl(carrier, stl_stem, rgba):
        src = STL_SRC / f"{stl_stem}.stl"
        dst = ASSETS_DIR / f"{stl_stem}.stl"
        shutil.copy2(src, dst)
        mname = f"cadv2_{stl_stem}"
        ET.SubElement(asset_el, "mesh", name=mname, file=f"cad_v2_assets/{stl_stem}.stl", scale="0.001 0.001 0.001")
        ET.SubElement(carrier, "geom", name=f"geom_{mname}", type="mesh", mesh=mname,
                      rgba=rgba, mass="0", contype="0", conaffinity="0", group="1")

    # Attach smooth CAD v2 visual meshes to their exact rigid frames!
    attach_stl(foot_carrier, "ParametricFoot", "0.14 0.15 0.17 1")
    attach_stl(body_carrier, "ParametricBodyLower", "0.94 0.93 0.90 1")
    attach_stl(body_carrier, "ParametricBodyUpper", "0.94 0.93 0.90 1")
    attach_stl(head_carrier, "ParametricHeadRear", "0.94 0.93 0.90 1")
    attach_stl(head_carrier, "ParametricHeadFront", "0.94 0.93 0.90 1")
    attach_stl(head_carrier, "ParametricGlasses", "0.12 0.13 0.15 1")
    attach_stl(head_carrier, "EyeBezelLeft", "0.10 0.11 0.13 1")
    attach_stl(head_carrier, "EyeBezelRight", "0.10 0.11 0.13 1")
    attach_stl(head_carrier, "EyeDiffuserLeft", "0.06 0.14 0.22 0.35")
    attach_stl(head_carrier, "EyeDiffuserRight", "0.06 0.14 0.22 0.35")
    attach_stl(head_carrier, "NativeNeckCarrier", "0.52 0.56 0.61 1")

    # Real CAD v2 Budget Edition masses on all three carrier frames (0.245 kg moving head total, ~1.35 kg rotating torso, 0.14 kg stationary foot)
    head_body = root.find(".//body[@name='xl_330']")
    head_body.find("inertial").set("mass", "0.195")
    ET.SubElement(head_carrier, "inertial", pos="0 0 0.275", mass="0.050", diaginertia="0.00018 0.00012 0.00022")
    ET.SubElement(body_carrier, "inertial", pos="0 0 0.095", mass="0.550", diaginertia="0.0028 0.0028 0.0032")
    ET.SubElement(foot_carrier, "inertial", pos="0 0 0.012", mass="0.140", diaginertia="0.0004 0.0004 0.0007")

    # Add 2x64 = 128 real animated blue LED eye pixels directly inside head_carrier at exact CAD v2 matrix coords!
    # Head front plane: x0=-8.696, axf=50.0 -> x_front = 41.304 * 1.2 = 49.565 mm; matrix face at x_front - 3.6 = 45.96 mm
    x_pix = (41.304 * SCALE - 3.5) / 1000.0
    hz = (229.5 * SCALE) / 1000.0
    for side, y_ref in (("left", -32.5), ("right", 32.5)):
        y_c = (y_ref * SCALE) / 1000.0
        for r_i in range(8):
            for c_i in range(8):
                py = y_c + (c_i - 3.5) * 0.0025
                # Row 0 is top of eye_patterns -> highest Z!
                pz = hz + (3.5 - r_i) * 0.0025
                ET.SubElement(
                    head_carrier, "geom",
                    name=f"matrix_{side}_led_{r_i}_{c_i}",
                    type="cylinder",
                    size="0.00095 0.0002",
                    pos=_fmt([x_pix, py, pz]),
                    quat=_fmt([0.707107, 0.0, 0.707107, 0.0]),
                    rgba="0.06 0.14 0.22 1",
                    mass="0", contype="0", conaffinity="0", group="1",
                )

    # Studio scene wrapper: clean light desk at Z = -MECHANISM_DZ_M, warm studio lights, crisp camera!
    scene = ET.Element("mujoco", model="reachy_mini_cad_v2_budget")
    ET.SubElement(scene, "include", file="reachy_mini_cadv2.xml")
    vis = ET.SubElement(scene, "visual")
    ET.SubElement(vis, "global", offwidth="1280", offheight="720")
    ET.SubElement(vis, "headlight", diffuse="0.55 0.55 0.58", ambient="0.32 0.32 0.34", specular="0.25 0.25 0.25")
    ET.SubElement(vis, "rgba", haze="0.95 0.96 0.98 1")
    s_assets = ET.SubElement(scene, "asset")
    ET.SubElement(s_assets, "texture", type="skybox", builtin="gradient", rgb1="0.96 0.97 0.99", rgb2="0.88 0.90 0.94", width="512", height="512")
    ET.SubElement(s_assets, "texture", name="desk_tex", type="2d", builtin="checker", rgb1="0.92 0.93 0.95", rgb2="0.87 0.89 0.92", width="512", height="512")
    ET.SubElement(s_assets, "material", name="desk_mat", texture="desk_tex", texrepeat="12 12", reflectance="0.08")
    wb = ET.SubElement(scene, "worldbody")
    ET.SubElement(wb, "light", pos="0.5 -0.6 0.9", dir="-0.5 0.6 -0.8", diffuse="0.7 0.7 0.72", castshadow="true")
    ET.SubElement(wb, "light", pos="-0.5 0.5 0.7", dir="0.5 -0.5 -0.7", diffuse="0.35 0.38 0.42", castshadow="false")
    ET.SubElement(wb, "geom", name="desk_floor", type="plane", pos=_fmt([0, 0, -MECHANISM_DZ_M]),
                  size="1.5 1.5 0.05", material="desk_mat", contype="0", conaffinity="0")
    # Well-framed front-3/4 studio camera: generous headroom above head + full dark foot visible across ±48 deg yaw!
    ET.SubElement(wb, "camera", name="studio_cam", pos="0.62 -0.22 0.22", xyaxes="0.335 0.942 0.0 -0.145 0.052 0.988", fovy="38")

    # Write scene XML + robot_runtime compatible robot.xml & reference provenance
    tree.write(MODEL_DIR / "reachy_mini_cadv2.xml")
    ET.ElementTree(scene).write(MODEL_DIR / "cad_v2_scene.xml")
    ET.ElementTree(scene).write(MODEL_DIR / "robot.xml")
    ref_copy = MODEL_DIR / "reference"
    shutil.copytree(REFERENCE, ref_copy)
    return MODEL_DIR / "cad_v2_scene.xml"


def update_led_geoms(model, led_ids, expr, gaze, openness):
    on_rgba = np.array([0.14, 0.76, 1.0, 1.0])
    off_rgba = np.array([0.05, 0.10, 0.16, 1.0])
    for side in ("left", "right"):
        rows = eye_rows(expr, gaze[0], gaze[1], openness, side)
        for r_i in range(8):
            bits = rows[r_i]
            for c_i in range(8):
                gid = led_ids[(side, r_i, c_i)]
                lit = bool((bits >> (7 - c_i)) & 1)
                model.geom_rgba[gid] = on_rgba if lit else off_rgba


def run_simulation():
    scene_xml = build_cad_v2_mujoco_model()
    model = mujoco.MjModel.from_xml_path(str(scene_xml))
    data = mujoco.MjData(model)
    ref_targets, ref_pose = neutral_targets()
    initialize_neutral(model, data, ref_targets[:7], ref_pose, ACTUATORS)

    engine, params = kinematics()
    act_ids = [model.actuator(name).id for name in ACTUATORS]
    head_site = model.site("head").id
    yaw_jnt = model.joint("yaw_body").qposadr[0]

    # Map LED pixel geom IDs
    led_ids = {}
    for side in ("left", "right"):
        for r_i in range(8):
            for c_i in range(8):
                led_ids[(side, r_i, c_i)] = model.geom(f"matrix_{side}_led_{r_i}_{c_i}").id

    # Renderer & video pipe
    renderer = mujoco.Renderer(model, height=720, width=1280)
    cam_id = model.camera("studio_cam").id

    n_steps = int(round(DURATION_S * CONTROL_HZ))
    sim_substeps = max(1, int(round(CONTROL_DT / model.opt.timestep)))

    frames = []
    keyframes = {}
    keyframe_times = [1.0, 5.0, 9.5, 14.8, 19.2, 22.8]
    cycle_times_ms = []
    max_closure_m = 0.0
    max_trans_err_m = 0.0
    max_rot_err_rad = 0.0
    torques = []  # (N, 7)

    # Neutral reference head pos for tracking error
    neutral_head_pos = data.site_xpos[head_site].copy()
    neutral_head_mat = data.site_xmat[head_site].reshape(3, 3).copy()

    for step in range(n_steps):
        t = step * CONTROL_DT
        t_start = time.perf_counter()

        xyz, rpy, byaw, expr, gaze, blink, label = choreography(t)
        pose = np.eye(4)
        pose[:3, :3] = _rot_xyz(*rpy)
        pose[:3, 3] = xyz + np.array([0.0, 0.0, params["head_z_offset"]])
        head_q = engine.inverse_kinematics(pose.tolist(), 0.0)
        targets = np.array([byaw] + list(head_q), dtype=float)
        for aid, val in zip(act_ids, targets):
            data.ctrl[aid] = val

        for _ in range(sim_substeps):
            mujoco.mj_step(model, data)

        cycle_times_ms.append((time.perf_counter() - t_start) * 1000.0)

        # Measure closed-chain closure, tracking, and dynamic actuator torques
        c_err = float(np.max(closure_errors(model, data)))
        max_closure_m = max(max_closure_m, float(c_err))

        # Expected head pose in world (rotated by actual body yaw!)
        Rz_b = _rot_xyz(0.0, 0.0, float(data.qpos[yaw_jnt]))
        exp_pos = Rz_b @ (neutral_head_pos + xyz)
        exp_mat = Rz_b @ _rot_xyz(*rpy) @ neutral_head_mat
        act_pos = data.site_xpos[head_site]
        act_mat = data.site_xmat[head_site].reshape(3, 3)
        max_trans_err_m = max(max_trans_err_m, float(np.linalg.norm(act_pos - exp_pos)))
        tr = float(np.clip((np.trace(exp_mat.T @ act_mat) - 1.0) / 2.0, -1.0, 1.0))
        max_rot_err_rad = max(max_rot_err_rad, math.acos(tr))

        # Actuator torques (N*m)
        step_tau = np.array([float(data.actuator_force[aid]) for aid in act_ids])
        torques.append(step_tau)

        # Render at 25 FPS (every 2nd 50 Hz control step)
        if step % (CONTROL_HZ // RENDER_FPS) == 0:
            openness = 0.0 if blink else 1.0
            update_led_geoms(model, led_ids, expr, gaze, openness)
            renderer.update_scene(data, camera=cam_id)
            img = Image.fromarray(renderer.render())
            draw = ImageDraw.Draw(img)
            # Clean translucent dark HUD header & footer
            draw.rectangle([16, 14, 720, 74], fill=(15, 23, 42))
            draw.text((28, 22), f"Reachy Mini Pi-4 CAD v2 Budget Edition (k=1.20)  |  t = {t:04.1f}s / {DURATION_S:.0f}s", fill=(248, 250, 252))
            draw.text((28, 46), f"{label}   |   Eyes: {expr.upper()}   |   Body Yaw: {math.degrees(float(data.qpos[yaw_jnt])):+5.1f} deg", fill=(125, 211, 252))

            head_tau_25 = np.abs(step_tau[1:]).max() * ARM_RATIO_25_OVER_38
            yaw_tau = abs(step_tau[0])
            draw.rectangle([16, 666, 760, 706], fill=(15, 23, 42))
            draw.text((28, 678),
                      f"50 Hz C2 Smooth Motion  |  Head Peak Torque (25mm arm): {head_tau_25:.4f} N*m (SCS0009 rated 0.0637)  |  Yaw: {yaw_tau:.4f} N*m",
                      fill=(134, 239, 172))
            frames.append(img)
            for kt in keyframe_times:
                if kt not in keyframes and abs(t - kt) <= 0.05:
                    keyframes[kt] = img.copy()

    renderer.close()

    # Encode MP4 (H.264) & GIF
    mp4_path = OUT_DIR / "motion.mp4"
    gif_path = OUT_DIR / "motion.gif"
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", "1280x720", "-pix_fmt", "rgb24", "-r", str(RENDER_FPS),
        "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for im in frames:
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg mp4 encoding failed"

    # Compact smooth GIF (every 2nd frame -> 12.5 FPS, 640x360)
    gif_frames = [im.resize((640, 360), Image.LANCZOS) for im in frames[::2]]
    gif_frames[0].save(gif_path, save_all=True, append_images=gif_frames[1:], duration=80, loop=0, optimize=True)

    # 2x3 Keyframe Storyboard Preview
    kf_imgs = [keyframes[k] for k in sorted(keyframes)][:6]
    board = Image.new("RGB", (640 * 2, 360 * 3), (255, 255, 255))
    for i, im in enumerate(kf_imgs):
        board.paste(im.resize((640, 360), Image.LANCZOS), ((i % 2) * 640, (i // 2) * 360))
    board.save(OUT_DIR / "preview.png")

    # Compute exact torque & timing diagnostics
    tau_arr = np.abs(np.array(torques))
    head_peak_38 = float(tau_arr[:, 1:].max())
    head_rms_38 = float(np.sqrt(np.mean(tau_arr[:, 1:] ** 2)))
    head_peak_25 = head_peak_38 * ARM_RATIO_25_OVER_38
    head_rms_25 = head_rms_38 * ARM_RATIO_25_OVER_38
    yaw_peak = float(tau_arr[:, 0].max())
    yaw_rms = float(np.sqrt(np.mean(tau_arr[:, 0] ** 2)))

    diag = {
        "model": "CAD v2 Budget Edition (k=1.20, 7x FEETECH SCS0009, antenna-free, zero stilts)",
        "duration_s": DURATION_S,
        "control_hz": CONTROL_HZ,
        "render_fps": RENDER_FPS,
        "frame_count": len(frames),
        "closed_chain_max_closure_um": round(max_closure_m * 1e6, 2),
        "head_tracking_max_translation_err_mm": round(max_trans_err_m * 1000.0, 2),
        "head_tracking_max_rotation_err_deg": round(math.degrees(max_rot_err_rad), 2),
        "cycle_timing_ms": {
            "budget_ms": 20.0,
            "mean_ms": round(float(np.mean(cycle_times_ms)), 3),
            "p99_ms": round(float(np.percentile(cycle_times_ms, 99)), 3),
            "max_ms": round(float(np.max(cycle_times_ms)), 3),
        },
        "scs0009_torque_audit_4_8v": {
            "rated_torque_nm": SCS_RATED_NM,
            "stall_torque_nm": SCS_STALL_NM,
            "head_25mm_arm_peak_nm": round(head_peak_25, 4),
            "head_25mm_arm_rms_nm": round(head_rms_25, 4),
            "head_25mm_rated_margin_x": round(SCS_RATED_NM / max(head_peak_25, 1e-6), 2),
            "head_25mm_stall_margin_x": round(SCS_STALL_NM / max(head_peak_25, 1e-6), 2),
            "head_38mm_stock_arm_peak_nm": round(head_peak_38, 4),
            "body_yaw_dynamic_peak_nm": round(yaw_peak, 4),
            "body_yaw_dynamic_rms_nm": round(yaw_rms, 4),
            "note": "Includes simulated 245g head & 1.35kg rotating torso inertia. Physical bearing seal drag & cable-loop friction (budget <=0.019 Nm) must still be measured on hardware.",
        },
        "artifacts": {
            "mp4": "outputs/simulation/motion.mp4",
            "gif": "outputs/simulation/motion.gif",
            "preview_storyboard": "outputs/simulation/preview.png",
            "mujoco_scene": "outputs/simulation/model/cad_v2_scene.xml",
        },
    }
    (OUT_DIR / "diagnostics.json").write_text(json.dumps(diag, indent=2) + "\n")
    print(json.dumps(diag, indent=2), flush=True)


if __name__ == "__main__":
    run_simulation()
