"""Actual closed-chain MuJoCo execution, with no physical-servo implementation."""

from contextlib import nullcontext
from pathlib import Path

import mujoco
import numpy as np

from robot_runtime.led import eye_ids, pixels_for_state, set_led_pixels
from robot_runtime.schema import ACTUATORS, LEDState, MotionCommand, MotionLimits, MotionObservation
from simulation.reference import (
    closure_errors, initialize_neutral, kinematics, neutral_targets,
    rod_errors, validate_mechanisms, verify_provenance,
)


class MuJoCoBackend:
    def __init__(self, model: mujoco.MjModel, data: mujoco.MjData | None = None,
                 initialize: bool = True, limits: MotionLimits = MotionLimits()):
        validate_mechanisms(model, ACTUATORS)
        self.model, self.data = model, data if data is not None else mujoco.MjData(model)
        self.limits, self.lock = limits, nullcontext
        self.addresses = np.array([model.joint(name).qposadr[0] for name in ACTUATORS])
        self.dofs = np.array([model.joint(name).dofadr[0] for name in ACTUATORS])
        self.engine, self.params = kinematics()
        self.led_ids = eye_ids(model)
        self.last_command = self.last_targets = None
        self.metrics = dict(closure_m=0., translation_error_m=0.,
                            rotation_error_rad=0., actuator_force_nm=0., ik_rod_error_m=0.)
        if initialize:
            targets, pose = neutral_targets()
            result = initialize_neutral(model, self.data, targets[:7], pose, ACTUATORS)
            if result["closure_max_m"] > 1e-5:
                raise ValueError("Could not initialize closed-chain neutral")
            for _ in range(round(1./model.opt.timestep)):
                mujoco.mj_step(model, self.data)
            self.data.time = 0.
            mujoco.mj_forward(model, self.data)

    @classmethod
    def load(cls, directory: Path):
        directory = directory.resolve()
        verify_provenance(directory / "reference")
        return cls(mujoco.MjModel.from_xml_path(str(directory / "robot.xml")))

    def prepare(self, command: MotionCommand) -> np.ndarray:
        command.validate(self.limits)
        if self.last_command is not None and command.timestamp_s <= self.last_command.timestamp_s:
            raise ValueError("Motion timestamps must increase")
        pose = command.pose_matrix()
        targets = np.array([command.body_yaw_rad]+self.engine.inverse_kinematics(
            pose.tolist(), command.body_yaw_rad))
        if not np.all(np.isfinite(targets)):
            raise ValueError("Nonfinite analytical IK")
        limited = self.model.actuator_ctrllimited.astype(bool)
        if np.any(targets[limited] < self.model.actuator_ctrlrange[limited, 0]) or np.any(
                targets[limited] > self.model.actuator_ctrlrange[limited, 1]):
            raise ValueError("IK exceeds native joint/actuator range")
        if self.last_command is not None:
            dt = command.timestamp_s-self.last_command.timestamp_s
            previous_pose = self.last_command.pose_matrix()
            rotation = pose[:3, :3]@previous_pose[:3, :3].T
            angle = np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1))
            if (np.linalg.norm(pose[:3, 3]-previous_pose[:3, 3])/dt > self.limits.linear_speed_max_m_s
                    or angle/dt > self.limits.rotation_speed_max_rad_s
                    or abs(command.body_yaw_rad-self.last_command.body_yaw_rad)/dt >
                    self.limits.body_yaw_speed_max_rad_s):
                raise ValueError("Command exceeds conservative task-space speed limits")
            if np.max(np.abs(targets-self.last_targets))/dt > self.limits.joint_speed_max_rad_s:
                raise ValueError("IK command exceeds conservative joint-speed limit")
        yaw = command.body_yaw_rad
        unyaw = np.array([[np.cos(yaw), np.sin(yaw), 0],
                         [-np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
        local = pose.copy()
        local[:3, :3], local[:3, 3] = unyaw@pose[:3, :3], unyaw@pose[:3, 3]
        error = float(np.max(np.abs(rod_errors(targets, local, self.params))))
        if error > 1e-8:
            raise ValueError("Analytical closed-chain rod consistency failed")
        self.metrics["ik_rod_error_m"] = max(self.metrics["ik_rod_error_m"], error)
        return targets

    def apply(self, command: MotionCommand) -> np.ndarray:
        targets = self.prepare(command)
        pixels = pixels_for_state(command.leds)
        self.data.ctrl[:] = targets
        set_led_pixels(self.model, pixels, self.led_ids, command.leds.brightness/5)
        self.last_command, self.last_targets = command, targets.copy()
        return targets

    def step(self, count: int = 1) -> None:
        for _ in range(count):
            mujoco.mj_step(self.model, self.data)
            mujoco.mj_forward(self.model, self.data)
            if not all(np.all(np.isfinite(x)) for x in
                       (self.data.qpos, self.data.qvel, self.data.qacc, self.data.actuator_force)):
                raise RuntimeError("Nonfinite MuJoCo state")
            rows = self.data.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY
            if not np.all(self.data.eq_active) or np.count_nonzero(rows) != 15:
                raise RuntimeError("Closed-chain equality lost")
            closure = float(np.max(np.linalg.norm(closure_errors(self.model, self.data), axis=1)))
            self.metrics["closure_m"] = max(self.metrics["closure_m"], closure)
            self.metrics["actuator_force_nm"] = max(
                self.metrics["actuator_force_nm"], float(np.max(np.abs(self.data.actuator_force))))
            if closure > .001:
                raise RuntimeError("Simulated closure exceeded 1mm")
            if self.last_command is not None:
                desired = self.last_command.pose_matrix()
                translation = float(np.linalg.norm(self.data.site("head").xpos-desired[:3, 3]))
                rotation = self.data.site("head").xmat.reshape(3, 3)@desired[:3, :3].T
                angle = float(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))
                self.metrics["translation_error_m"] = max(self.metrics["translation_error_m"], translation)
                self.metrics["rotation_error_rad"] = max(self.metrics["rotation_error_rad"], angle)
                if translation > .006 or angle > .08:
                    raise RuntimeError("Simulated tracking exceeded conservative demo bounds")
            if any(self.data.warning[i].number for i in range(mujoco.mjtWarning.mjNWARNING)):
                raise RuntimeError("MuJoCo warning")

    def advance(self, command: MotionCommand, period_s: float) -> MotionObservation:
        count = round(period_s/self.model.opt.timestep)
        if count < 1 or abs(count*self.model.opt.timestep-period_s) > 1e-10:
            raise ValueError("Runner period must be an integer number of physics steps")
        if self.last_command is not None and abs(
                command.timestamp_s-self.last_command.timestamp_s-period_s) > 1e-9:
            raise ValueError("Command timestamps do not match execution period")
        with self.lock():
            self.apply(command)
            self.step(count)
        return self.observe()

    def observe(self) -> MotionObservation:
        quaternion = np.zeros(4)
        mujoco.mju_mat2Quat(quaternion, self.data.site("head").xmat)
        return MotionObservation(float(self.data.time), tuple(self.data.site("head").xpos),
                                 tuple(quaternion), float(self.data.qpos[self.addresses[0]]),
                                 tuple(self.data.qpos[self.addresses]),
                                 tuple(self.data.qvel[self.dofs]))

    def hold(self) -> None:
        with self.lock():
            self.data.ctrl[:] = self.data.qpos[self.addresses]
            set_led_pixels(self.model, pixels_for_state(LEDState()), self.led_ids, .4)
