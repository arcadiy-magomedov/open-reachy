"""Reusable bounded generators and C2 retargeting from the executing command jet."""

from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from robot_runtime.schema import LEDState, MotionCommand, MotionLimits, MotionObservation
from robot_runtime.led import eye_state_at

DURATION = 36.
TRANSITION = (14., 18.)
SEQUENCES = ("organic sequence A", "C2 transition A -> B", "organic sequence B")
CONTINUITY_LIMITS = {
    "translation_velocity_jump_m_s": 1e-6,
    "rotation_vector_velocity_jump_rad_s": 1e-5,
    "body_yaw_velocity_jump_rad_s": 1e-5,
    "translation_acceleration_jump_m_s2": 1e-5,
    "rotation_vector_acceleration_jump_rad_s2": 1e-4,
    "body_yaw_acceleration_jump_rad_s2": 1e-4,
}


def quintic(time_s: float, start: float, end: float) -> float:
    u = float(np.clip((time_s-start)/(end-start), 0., 1.))
    return u**3*(10.-15.*u+6.*u*u)


def skew(vector: np.ndarray) -> np.ndarray:
    x, y, z = vector
    return np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])


def so3_exp(vector: np.ndarray) -> np.ndarray:
    angle = np.linalg.norm(vector)
    matrix = skew(vector)
    if angle < 1e-10:
        return np.eye(3)+matrix+.5*matrix@matrix
    return (np.eye(3)+np.sin(angle)/angle*matrix
            +(1.-np.cos(angle))/angle**2*matrix@matrix)


def so3_log(rotation: np.ndarray) -> np.ndarray:
    vector = np.array([rotation[2, 1]-rotation[1, 2],
                       rotation[0, 2]-rotation[2, 0],
                       rotation[1, 0]-rotation[0, 1]])/2
    sine = np.linalg.norm(vector)
    angle = np.arctan2(sine, np.clip((np.trace(rotation)-1)/2, -1., 1.))
    return vector if sine < 1e-10 else vector*angle/sine


def sequence_features(time_s: float, head_z_offset: float, sequence: str) -> np.ndarray:
    t = float(np.clip(time_s, 0., DURATION))
    a = np.array([
        .0032*np.sin(.55*t), .003*np.sin(.39*t+.9), .0028*np.sin(.47*t+1.6),
        .05*np.sin(.43*t+.6), .055*np.sin(.37*t-.4), .065*np.sin(.31*t),
        .14*np.sin(.28*t+.2),
    ])
    b = np.array([
        -.003*np.sin(.42*t+.3), .0033*np.sin(.52*t-1.2), .0027*np.sin(.60*t-.2),
        .055*np.sin(.53*t+1.1), .05*np.sin(.46*t+1.8), .075*np.sin(.41*t-.7),
        .16*np.sin(.33*t+1.1),
    ])
    envelope = quintic(t, 0., 3.)*(1.-quintic(t, 32., 34.))
    values = envelope*(a if sequence == "A" else b)
    values[2] += head_z_offset
    return values


def command_from_features(time_s: float, features: np.ndarray, label: str,
                          leds: LEDState | None = None) -> MotionCommand:
    rotation = so3_exp(features[3:6])
    w = np.sqrt(1.+np.trace(rotation))/2
    quaternion = np.r_[w, [rotation[2, 1]-rotation[1, 2],
                           rotation[0, 2]-rotation[2, 0],
                           rotation[1, 0]-rotation[0, 1]]/(4*w)]
    quaternion /= np.linalg.norm(quaternion)
    return MotionCommand(float(time_s), tuple(map(float, features[:3])),
                         tuple(map(float, quaternion)), float(features[6]),
                         eye_state_at(time_s) if leds is None else leds, label)


@dataclass(frozen=True)
class MotionJet:
    features: np.ndarray
    velocity: np.ndarray
    acceleration: np.ndarray


def sample_jet(curve, timestamp_s: float, h: float = .001) -> MotionJet:
    values = [curve(timestamp_s+i*h) for i in (-2, -1, 0, 1, 2)]
    velocity = (values[0]-8*values[1]+8*values[3]-values[4])/(12*h)
    acceleration = (-values[0]+16*values[1]-30*values[2]+16*values[3]-values[4])/(12*h*h)
    return MotionJet(values[2], velocity, acceleration)


class OrganicGenerator:
    def __init__(self, sequence: str = "A", head_z_offset: float = .177):
        if sequence not in ("A", "B"):
            raise ValueError("Unknown organic sequence")
        self.sequence, self.head_z_offset = sequence, head_z_offset

    def features(self, timestamp_s: float) -> np.ndarray:
        return sequence_features(timestamp_s, self.head_z_offset, self.sequence)

    def generate(self, timestamp_s: float,
                 observation: MotionObservation | None = None) -> MotionCommand:
        label = f"organic sequence {self.sequence}"
        if timestamp_s < 3:
            label = f"C2 lead-in to {self.sequence}"
        elif timestamp_s >= 34:
            label = "settled neutral"
        elif timestamp_s >= 32:
            label = "C2 return to neutral"
        return command_from_features(timestamp_s, self.features(timestamp_s), label)


class RetargetableGenerator:
    """Keep executing state/velocity/acceleration; join a pose or another moving curve."""

    def __init__(self, base: OrganicGenerator, limits: MotionLimits = MotionLimits()):
        self._curve, self._label = base.features, lambda t: base.generate(t).label
        self._eye = lambda t: base.generate(t).leds
        self.limits, self.events = limits, []

    def features(self, timestamp_s: float) -> np.ndarray:
        return self._curve(timestamp_s)

    def state_at(self, timestamp_s: float) -> MotionJet:
        return sample_jet(self._curve, timestamp_s)

    def generate(self, timestamp_s: float,
                 observation: MotionObservation | None = None) -> MotionCommand:
        return command_from_features(timestamp_s, self.features(timestamp_s),
                                     self._label(timestamp_s), self._eye(timestamp_s))

    def retarget(self, timestamp_s: float, target: MotionCommand | OrganicGenerator,
                 duration_s: float = 4.) -> None:
        if not np.isfinite(timestamp_s) or timestamp_s < 0 or not np.isfinite(duration_s) or duration_s < .25:
            raise ValueError("Retarget timestamp/duration invalid")
        old_curve, old_label, old_eye = self._curve, self._label, self._eye
        start = sample_jet(old_curve, timestamp_s)
        if isinstance(target, MotionCommand):
            target.validate(self.limits)
            rotation = so3_log(target.pose_matrix()[:3, :3])
            final = np.r_[target.position_m, rotation, target.body_yaw_rad]
            target_curve = lambda t: final.copy()
            target_label = lambda t: "retargeted pose hold"
            target_eye = lambda t: target.leds
        else:
            target.generate(timestamp_s+duration_s).validate(self.limits)
            target_curve, target_label = target.features, lambda t: target.generate(t).label
            target_eye = lambda t: target.generate(t).leds
        end = sample_jet(target_curve, timestamp_s+duration_s)
        coefficients = np.zeros((6, 7))
        coefficients[:3] = [start.features, start.velocity*duration_s,
                             start.acceleration*duration_s**2/2]
        residual = np.array([
            end.features-coefficients[:3].sum(axis=0),
            end.velocity*duration_s-coefficients[1]-2*coefficients[2],
            end.acceleration*duration_s**2-2*coefficients[2],
        ])
        coefficients[3:] = np.linalg.solve([[1, 1, 1], [3, 4, 5], [6, 12, 20]], residual)

        def polynomial(t):
            u = (t-timestamp_s)/duration_s
            return np.array([u**i for i in range(6)])@coefficients

        for t in np.linspace(timestamp_s, timestamp_s+duration_s, 101):
            command_from_features(t, polynomial(t), "validation").validate(self.limits)
            jet = sample_jet(polynomial, t)
            if (np.linalg.norm(jet.velocity[:3]) > self.limits.linear_speed_max_m_s
                    or np.linalg.norm(jet.velocity[3:6]) > self.limits.rotation_speed_max_rad_s
                    or abs(jet.velocity[6]) > self.limits.body_yaw_speed_max_rad_s):
                raise ValueError("Retarget curve exceeds conservative speed limits")

        self._curve = lambda t: old_curve(t) if t < timestamp_s else (
            polynomial(t) if t <= timestamp_s+duration_s else target_curve(t))
        self._label = lambda t: old_label(t) if t < timestamp_s else (
            "C2 retarget A -> B" if t < timestamp_s+duration_s else target_label(t))
        self._eye = lambda t: old_eye(t) if t < timestamp_s else target_eye(t)
        self.events.append({"time_s": float(timestamp_s), "duration_s": float(duration_s),
                            "source": "current executing commanded pose, velocity and acceleration",
                            "start_features_xyz_rotvec_yaw": start.features.tolist(),
                            "start_velocity_m_rad_s": start.velocity.tolist(),
                            "start_acceleration_m_rad_s2": start.acceleration.tolist(),
                            "target_features_xyz_rotvec_yaw": end.features.tolist(),
                            "target_velocity_m_rad_s": end.velocity.tolist(),
                            "target_acceleration_m_rad_s2": end.acceleration.tolist(),
                            "rotation": "SO(3) exponential/log chart, bounded to 0.2rad; "
                                        "quintic chart jets yield C2 rotations"})


def default_generator(params: dict) -> RetargetableGenerator:
    generator = RetargetableGenerator(OrganicGenerator("A", params["head_z_offset"]))
    generator.retarget(TRANSITION[0], OrganicGenerator("B", params["head_z_offset"]),
                       TRANSITION[1]-TRANSITION[0])
    return generator


@lru_cache(maxsize=4)
def _cached_generator(head_z_offset: float) -> RetargetableGenerator:
    return default_generator({"head_z_offset": head_z_offset})


def organic_pose(time_s: float, params: dict) -> tuple[np.ndarray, float, str]:
    command = _cached_generator(params["head_z_offset"]).generate(time_s)
    return command.pose_matrix(), command.body_yaw_rad, command.label


def task_features(time_s: float, params: dict) -> np.ndarray:
    return _cached_generator(params["head_z_offset"]).features(time_s)


def continuity_report(params: dict, h: float = .001) -> dict:
    events = []
    for time_s in (3., *TRANSITION, 32., 34.):
        value = task_features(time_s, params)
        left = [task_features(time_s-i*h, params) for i in (1, 2, 3)]
        right = [task_features(time_s+i*h, params) for i in (1, 2, 3)]
        velocity_left = (3*value-4*left[0]+left[1])/(2*h)
        velocity_right = (-3*value+4*right[0]-right[1])/(2*h)
        acceleration_left = (2*value-5*left[0]+4*left[1]-left[2])/h**2
        acceleration_right = (2*value-5*right[0]+4*right[1]-right[2])/h**2
        events.append({
            "time_s": time_s,
            "translation_velocity_jump_m_s": float(np.linalg.norm((velocity_left-velocity_right)[:3])),
            "rotation_vector_velocity_jump_rad_s": float(np.linalg.norm((velocity_left-velocity_right)[3:6])),
            "body_yaw_velocity_jump_rad_s": float(abs(velocity_left[-1]-velocity_right[-1])),
            "translation_acceleration_jump_m_s2": float(np.linalg.norm((acceleration_left-acceleration_right)[:3])),
            "rotation_vector_acceleration_jump_rad_s2": float(np.linalg.norm((acceleration_left-acceleration_right)[3:6])),
            "body_yaw_acceleration_jump_rad_s2": float(abs(acceleration_left[-1]-acceleration_right[-1])),
            "translation_speed_at_event_m_s": float(np.linalg.norm((velocity_left+velocity_right)[:3]/2)),
            "rotation_vector_speed_at_event_rad_s": float(np.linalg.norm((velocity_left+velocity_right)[3:6]/2)),
        })
    return {
        "generator": "Deterministic continuous XYZ/rotation/body-yaw curves; NOT a learned policy",
        "transition_start_s": TRANSITION[0], "transition_end_s": TRANSITION[1],
        "transition": "Retarget from executing A(t) pose/velocity/acceleration "
                      "to moving B(t) endpoint jets. Quintic XYZ/body yaw and "
                      "bounded SO(3) log-chart jets, rotations mapped by exp.",
        "initial_ramp_s": [0., 3.], "final_ramp_s": [32., 34.],
        "final_settle_s": [34., DURATION],
        "finite_difference_h_s": h, "events": events,
        "continuity_limits": CONTINUITY_LIMITS,
        "state_resets_during_motion": 0,
        "model_training_or_download": False,
    }
