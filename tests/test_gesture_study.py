import json

import mujoco
import numpy as np
import pytest

from simulation.gesture_study import GESTURES, HEAD, gesture, mechanism, trajectory
from simulation.reference import closure_errors, kinematics, load_model


@pytest.mark.parametrize("name,axis", [("nod", (0, 2)), ("shake", (1, 0)), ("bounce", (2, 3))])
def test_burst_returns_to_rest_after_full_cycles(name, axis):
    count, hz = GESTURES[name]
    rest = gesture(name, -1., .177)
    samples = [gesture(name, t, .177) for t in np.linspace(0., count / hz, count * 100 + 1)]
    assert np.allclose(samples[0], rest)
    assert np.allclose(samples[-1], rest)
    values = np.array([p[axis] - rest[axis] for p in samples]).reshape(-1)
    cycles = values[:-1].reshape(count, -1)
    assert np.all(cycles[:, 25] > 0)
    assert np.all(cycles[:, 75] < 0)
    if name == "bounce":
        assert np.sign([p[2, 1] for p in samples[25::100]]).tolist() == [1, -1, 1, -1]


def test_crank_change_resolves_neutral_and_all_six_passive_rods():
    shell = json.loads(HEAD.read_text())["grilles"]["uniform_shell_after"]
    reference = load_model()
    limits = np.array([reference.joint(f"stewart_{i}").range for i in range(1, 7)])
    neutral = []
    for length in (.025, .040):
        engine, params = kinematics(crank_m=length)
        _, angles = trajectory("nod", engine, params, limits)
        neutral.append(angles[0])
        model = mechanism(params, angles[0], shell, 350)
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        assert model.neq == 6
        assert np.max(np.abs(closure_errors(model, data))) < 1e-8
        assert np.allclose(data.xipos[model.body("head").id] - data.body("head").xpos,
                           np.array(shell["com_from_joint_plane_mm"]) / 1000)
    assert not np.allclose(*neutral)


def test_rated_shake_tracks_three_cycles_and_maps_back_to_the_linkage():
    from simulation.bench_gestures import extrema, simulate
    from simulation.gesture_study import RATED

    shell = json.loads(HEAD.read_text())["grilles"]["uniform_shell_after"]
    ref = load_model()
    limits = np.array([ref.joint(f"stewart_{i}").range for i in range(1, 7)])
    engine, params = kinematics(crank_m=.040)
    poses, angles = trajectory("shake", engine, params, limits, excursion=.5)
    model = mechanism(params, angles[0], shell, 400)
    model.actuator_forcerange[:] = [-RATED, RATED]
    trace = []
    result = simulate("shake", model, poses, angles, params, shell, 400, 100, limits, trace)
    assert result["complete_cycles"] == 3
    assert result["cycle_peak_to_peak_deg"][1] == pytest.approx(9., abs=.5)
    assert result["peak_rotation_error_deg"] < .5
    assert not result["any_over_rated_ms"]
    measured = extrema(trace, "shake", params, limits)
    low, high = measured["cad_extrema_mm_deg"]
    assert low[5] < -4 and high[5] > 4
    assert measured["max_pin_error_um"] < 50
