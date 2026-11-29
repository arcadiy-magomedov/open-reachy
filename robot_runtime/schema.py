"""Timestamped high-level motion interface in metres, radians and head-world frame."""

from dataclasses import dataclass
from typing import Protocol

import numpy as np

ACTUATORS = ("yaw_body", "stewart_1", "stewart_2", "stewart_3",
             "stewart_4", "stewart_5", "stewart_6")


@dataclass(frozen=True)
class MotionLimits:
    position_min_m: tuple[float, float, float] = (-.008, -.008, .165)
    position_max_m: tuple[float, float, float] = (.008, .008, .189)
    rotation_max_rad: float = .2
    body_yaw_max_rad: float = .2
    linear_speed_max_m_s: float = .02
    rotation_speed_max_rad_s: float = .3
    body_yaw_speed_max_rad_s: float = .6
    joint_speed_max_rad_s: float = 1.


@dataclass(frozen=True)
class LEDState:
    expression: str = "idle"
    gaze: tuple[float, float] = (0., 0.)
    brightness: int = 2
    blink: bool = False

    def validate(self) -> None:
        if self.expression not in ("idle", "happy", "curious", "surprised", "sleepy", "listening", "thinking"):
            raise ValueError("Unknown eye expression")
        gaze = np.asarray(self.gaze, dtype=float)
        if gaze.shape != (2,) or not np.all(np.isfinite(gaze)) or np.any(np.abs(gaze) > 1):
            raise ValueError("Eye gaze must be two finite values in [-1,1]")
        if any(isinstance(value, (bool, np.bool_)) for value in self.gaze):
            raise ValueError("Eye gaze cannot contain booleans")
        if (type(self.brightness) is not int or not 0 <= self.brightness <= 5
                or type(self.blink) is not bool):
            raise ValueError("Eye brightness must be integer 0..5 and blink boolean")

    def usb_message(self) -> dict:
        self.validate()
        return {"version": 1, "type": "eyes", "expression": self.expression,
                "gaze": list(self.gaze), "brightness": self.brightness, "blink": self.blink}


@dataclass(frozen=True)
class MotionCommand:
    timestamp_s: float
    position_m: tuple[float, float, float]
    orientation_wxyz: tuple[float, float, float, float]
    body_yaw_rad: float
    leds: LEDState
    label: str = ""

    def validate(self, limits: MotionLimits = MotionLimits()) -> None:
        position = np.asarray(self.position_m, dtype=float)
        quaternion = np.asarray(self.orientation_wxyz, dtype=float)
        if position.shape != (3,) or quaternion.shape != (4,):
            raise ValueError("Expected XYZ position and WXYZ quaternion")
        if not np.all(np.isfinite(np.r_[position, quaternion, self.timestamp_s, self.body_yaw_rad])):
            raise ValueError("Nonfinite high-level motion command")
        if self.timestamp_s < 0 or abs(np.linalg.norm(quaternion)-1.) > 1e-6:
            raise ValueError("Negative timestamp or nonunit orientation quaternion")
        angle = 2*np.arccos(np.clip(abs(quaternion[0]), 0., 1.))
        if (np.any(position < limits.position_min_m) or np.any(position > limits.position_max_m)
                or angle > limits.rotation_max_rad or abs(self.body_yaw_rad) > limits.body_yaw_max_rad):
            raise ValueError("Command exceeds conservative simulation task-space limits")
        if not isinstance(self.leds, LEDState):
            raise ValueError("Missing typed high-level eye state")
        self.leds.validate()

    def pose_matrix(self) -> np.ndarray:
        w, x, y, z = self.orientation_wxyz
        pose = np.eye(4)
        pose[:3, :3] = [
            [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
            [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
            [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
        ]
        pose[:3, 3] = self.position_m
        return pose


@dataclass(frozen=True)
class MotionObservation:
    simulation_time_s: float
    head_position_m: tuple[float, float, float]
    head_orientation_wxyz: tuple[float, float, float, float]
    body_yaw_rad: float
    joint_positions_rad: tuple[float, ...]
    joint_velocities_rad_s: tuple[float, ...]

    def onnx_vector(self) -> np.ndarray:
        return np.asarray((*self.head_position_m, *self.head_orientation_wxyz,
                           self.body_yaw_rad, *self.joint_positions_rad,
                           *self.joint_velocities_rad_s), dtype=np.float32)


class MotionGenerator(Protocol):
    def generate(self, timestamp_s: float,
                 observation: MotionObservation | None = None) -> MotionCommand: ...
