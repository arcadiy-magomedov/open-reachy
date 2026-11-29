from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from robot_runtime.mujoco_backend import MuJoCoBackend
from robot_runtime.planner import OrganicGenerator, RetargetableGenerator, command_from_features
from robot_runtime.run import run_paced
from robot_runtime.schema import LEDState, MotionObservation


def test_live_retarget_preserves_command_jet_and_can_retarget_again():
    generator = RetargetableGenerator(OrganicGenerator("A"))
    time_s = 6.2
    before = generator.state_at(time_s)
    generator.retarget(time_s, OrganicGenerator("B"), 4.)
    after = generator.state_at(time_s)
    assert np.allclose(before.features, after.features, atol=1e-12)
    assert np.allclose(before.velocity, after.velocity, atol=1e-6)
    assert np.allclose(before.acceleration, after.acceleration, atol=1e-4)
    assert np.linalg.norm(before.velocity) > .005
    target = command_from_features(8., np.array([-.002, .001, .180, .03, -.02, .04, -.08]),
                                   "target", LEDState("curious", (.5, 0.), 1, False))
    before = generator.state_at(8.)
    generator.retarget(8., target, 4.)
    assert np.allclose(before.features, generator.state_at(8.).features, atol=1e-12)
    assert np.allclose(before.velocity, generator.state_at(8.).velocity, atol=1e-6)
    assert np.allclose(generator.generate(12.1).pose_matrix(), target.pose_matrix(), atol=1e-12)
    assert generator.generate(12.1).leds == target.leds
    assert np.linalg.norm(generator.state_at(12.1).velocity) < 1e-10


@pytest.mark.parametrize("changes", [
    {"position_m": (1., 0., .177)}, {"orientation_wxyz": (0., 0., 0., 0.)},
    {"body_yaw_rad": float("nan")}, {"timestamp_s": -1.},
    {"leds": LEDState("invalid")}, {"leds": LEDState(brightness=6)},
])
def test_invalid_retarget_is_rejected_without_changing_existing_plan(changes):
    generator = RetargetableGenerator(OrganicGenerator())
    previous = generator.features(8.).copy()
    invalid = replace(generator.generate(6.), **changes)
    with pytest.raises(ValueError):
        generator.retarget(6., invalid, 4.)
    assert np.array_equal(generator.features(8.), previous)
    assert generator.events == []


def test_eye_protocol_is_high_level_not_streamed_pixels():
    message = LEDState("thinking", (.2, -.3), 2, True).usb_message()
    assert message == {"version": 1, "type": "eyes", "expression": "thinking", "gaze": [.2, -.3],
                       "brightness": 2, "blink": True}
    assert "pixels" not in message
    from firmware.eyes.eye_patterns import validate_command
    assert validate_command(message) == ("thinking", .2, -.3, 2, True)


class FakeClock:
    def __init__(self):
        self.value = 0.

    def __call__(self):
        return self.value

    def sleep(self, seconds):
        self.value += seconds


class TimedBackend:
    def __init__(self, clock, work_s):
        self.clock, self.work_s, self.time, self.holds = clock, work_s, 0., 0
        self.metrics = {}
        self.model = SimpleNamespace(opt=SimpleNamespace(timestep=.002))

    def observe(self):
        return MotionObservation(self.time, (0., 0., .177), (1., 0., 0., 0.), 0.,
                                 (0.,)*7, (0.,)*7)

    def advance(self, command, period):
        command.validate()
        self.clock.value += self.work_s
        self.time += period
        return self.observe()

    def hold(self):
        self.holds += 1


@pytest.mark.parametrize("work_s", [.003, .025])
def test_paced_runner_reports_actual_cycle_work_and_missed_deadlines(work_s):
    clock = FakeClock()
    backend = TimedBackend(clock, work_s)
    report, rows = run_paced(backend, OrganicGenerator(), .2, clock=clock, sleep=clock.sleep)
    assert report["passed"] and len(rows) == 10
    assert report["work_ms"]["mean"] == pytest.approx(work_s*1000)
    assert report["simulation_elapsed_s"] == pytest.approx(.2)
    if work_s < .02:
        assert report["deadline_misses"] == 0
        assert report["cycle_interval_mean_ms"] == pytest.approx(20.)
        assert report["wall_elapsed_s"] == pytest.approx(.2)
    else:
        assert report["deadline_misses"] == 10
        assert report["wall_elapsed_s"] > report["simulation_elapsed_s"]
        assert report["cycle_interval_mean_ms"] == pytest.approx(25.)


def test_generator_exception_aborts_and_holds_without_executing_command():
    class BrokenGenerator:
        def generate(self, timestamp_s, observation):
            raise RuntimeError("generator failed")

    clock = FakeClock()
    backend = TimedBackend(clock, .003)
    report, rows = run_paced(backend, BrokenGenerator(), .2, clock=clock, sleep=clock.sleep)
    assert not report["passed"] and report["cycles"] == 0 and not rows
    assert "generator failed" in report["errors"][0]
    assert backend.time == 0 and backend.holds > 0


def test_real_mujoco_backend_rejects_fast_command_and_keeps_previous_controls():
    backend = MuJoCoBackend.load(Path("outputs/simulation/model"))
    generator = OrganicGenerator()
    first = generator.generate(0.)
    backend.apply(first)
    controls = backend.data.ctrl.copy()
    invalid = replace(first, timestamp_s=.02, position_m=(.005, 0., .177))
    with pytest.raises(ValueError, match="speed"):
        backend.apply(invalid)
    assert np.array_equal(backend.data.ctrl, controls)
    with pytest.raises(ValueError, match="timestamps"):
        backend.apply(first)
    for i in range(1, 11):
        observation = backend.advance(generator.generate(i*.02), .02)
    assert observation.onnx_vector().shape == (22,)
    assert observation.simulation_time_s == pytest.approx(.2)
    assert backend.metrics["closure_m"] < .001
