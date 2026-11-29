"""Illustrative blue 8x8 LED expressions, not MAX7219/Pico firmware."""

import numpy as np
from robot_runtime.schema import LEDState


def eye_patterns(time_s: float) -> np.ndarray:
    return pixels_for_state(eye_state_at(time_s))


def eye_state_at(time_s: float) -> LEDState:
    return LEDState("happy" if 9 <= time_s % 12 < 11 else "idle",
                    (float(np.sin(time_s*.65)), float(.15*np.sin(time_s*.31))),
                    2, bool(4.6 <= time_s % 5 < 4.82))


def pixels_for_state(state: LEDState) -> np.ndarray:
    from firmware.eyes.eye_patterns import eye_rows

    state.validate()
    rows = [eye_rows(state.expression, gaze_x=state.gaze[0], gaze_y=state.gaze[1],
                     openness=0. if state.blink else 1., side=side)
            for side in ("left", "right")]
    return np.array([[[bool(value & (1 << (7-column))) for column in range(8)]
                     for value in eye] for eye in rows])


def eye_ids(model) -> np.ndarray:
    return np.array([[[model.geom(f"{eye}_led_{row}_{column}").id
                      for column in range(8)] for row in range(8)]
                     for eye in ("matrix_left", "matrix_right")])


def set_led_pixels(model, patterns, ids: np.ndarray, brightness: float = 1.) -> None:
    patterns = np.asarray(patterns, dtype=bool)
    model.geom_rgba[ids.ravel()] = np.where(
        patterns.reshape(-1, 1), [0., .65*brightness, brightness, 1.], [.015, .025, .035, 1.])


def animate_eyes(model, time_s: float, ids: np.ndarray) -> None:
    state = eye_state_at(time_s)
    set_led_pixels(model, pixels_for_state(state), ids, state.brightness/5)
