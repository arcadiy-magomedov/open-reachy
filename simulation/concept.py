"""Explicit antenna-free seven-actuator derivation, leaving pinned files untouched."""

import xml.etree.ElementTree as ET

import mujoco
import numpy as np

from simulation.reference import ACTUATORS as REFERENCE_ACTUATORS

ACTUATORS = REFERENCE_ACTUATORS[:7]
FIXED_ANTENNA_ASSEMBLY_MASS_KG = .016


def parallel_axis(position: np.ndarray) -> np.ndarray:
    return np.dot(position, position)*np.eye(3)-np.outer(position, position)


def remove_antennas(root: ET.Element) -> dict:
    head = root.find(".//body[@name='xl_330']")
    removed_branch_mass = 0.
    for name in ("dc15_a01_horn_dummy_7", "dc15_a01_horn_dummy_8"):
        body = head.find(f"body[@name='{name}']")
        if body is None:
            raise ValueError(f"Missing expected pinned antenna branch {name}")
        removed_branch_mass += float(body.find("inertial").get("mass"))
        head.remove(body)
    for actuator in list(root.find("actuator")):
        if actuator.get("name") in ("right_antenna", "left_antenna"):
            root.find("actuator").remove(actuator)
    fixed_cases = [geom for geom in head.findall("geom")
                   if geom.get("mesh") == "dc15_a01_case_m_dummy"]
    if len(fixed_cases) != 2:
        raise ValueError("Expected exactly two fixed antenna case frames on the head")
    inertial = head.find("inertial")
    mass = float(inertial.get("mass"))
    center = np.fromstring(inertial.get("pos"), sep=" ")
    xx, yy, zz, xy, xz, yz = np.fromstring(inertial.get("fullinertia"), sep=" ")
    tensor = np.array([[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]])
    at_origin = tensor+mass*parallel_axis(center)
    first_moment = mass*center
    box = np.array([.025, .025, .035])
    allocation = FIXED_ANTENNA_ASSEMBLY_MASS_KG
    box_tensor = allocation*np.diag([
        box[1]**2+box[2]**2, box[0]**2+box[2]**2,
        box[0]**2+box[1]**2])/12
    for case in fixed_cases:
        position = np.fromstring(case.get("pos"), sep=" ")
        quaternion = np.fromstring(case.get("quat"), sep=" ")
        rotation = np.zeros(9)
        mujoco.mju_quat2Mat(rotation, quaternion/np.linalg.norm(quaternion))
        rotation = rotation.reshape(3, 3)
        at_origin -= rotation@box_tensor@rotation.T+allocation*parallel_axis(position)
        first_moment -= allocation*position
        mass -= allocation
    center = first_moment/mass
    tensor = at_origin-mass*parallel_axis(center)
    if mass <= 0 or np.min(np.linalg.eigvalsh(tensor)) <= 0:
        raise ValueError("Estimated antenna subtraction produced invalid head inertia")
    inertial.set("mass", str(mass))
    inertial.set("pos", " ".join(map(str, center)))
    inertial.set("fullinertia", " ".join(map(str, [
        tensor[0, 0], tensor[1, 1], tensor[2, 2],
        tensor[0, 1], tensor[0, 2], tensor[1, 2],
    ])))
    removed_fixed_geoms = []
    for geom in list(head.findall("geom")):
        mesh = geom.get("mesh", "")
        if mesh.startswith(("antenna", "dc15", "phs", "bts", "b3b")):
            removed_fixed_geoms.append(mesh)
            head.remove(geom)
    for asset in list(root.find("asset")):
        if (asset.get("file", "").startswith("antenna")
                or asset.get("name", "").startswith("antenna")):
            root.find("asset").remove(asset)
    return {
        "removed_actuators": ["right_antenna", "left_antenna"],
        "removed_moving_branch_mass_kg": removed_branch_mass,
        "removed_estimated_fixed_assembly_mass_kg": 2*allocation,
        "removed_total_mass_kg": removed_branch_mass+2*allocation,
        "remaining_reference_head_lump_mass_kg": mass,
        "remaining_reference_head_com_m": center.tolist(),
        "remaining_reference_head_inertia_tensor_kg_m2": tensor.tolist(),
        "removed_fixed_visual_geoms": removed_fixed_geoms,
        "estimate_caveat": "16g per fixed antenna case/motor/hardware allocated "
                           "provisionally to retained lump; not a measured servo mass "
                           "or exact horn breakdown. Estimated rotated box inertia "
                           "subtracted by parallel-axis theorem; moving branches and "
                           "their complete reference inertias removed exactly.",
    }
