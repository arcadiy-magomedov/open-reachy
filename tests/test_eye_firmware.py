import pytest

from firmware.eyes.eye_patterns import eye_rows, validate_command
from firmware.eyes.max7219 import DualMatrix


def test_blink_gaze_and_asymmetric_expression():
    assert eye_rows("idle", openness=0) == (0, 0, 0, 60, 0, 0, 0, 0)
    assert eye_rows("idle", gaze_x=1)[3] == eye_rows("idle")[3] >> 2
    assert eye_rows("curious", side="left") != eye_rows("curious", side="right")
    assert eye_rows("happy") != eye_rows("idle")


@pytest.mark.parametrize("patch", [
    {"expression": "unknown"}, {"gaze": [float("nan"), 0]},
    {"gaze": [0, 2]}, {"brightness": 15}, {"brightness": True},
    {"blink": "yes"}, {"version": 2}, {"version": True}, {"extra": 1},
])
def test_invalid_command_is_rejected(patch):
    command = {"type": "eyes", "version": 1, "expression": "happy"}
    command.update(patch)
    with pytest.raises(ValueError):
        validate_command(command)


def test_valid_command_preserves_reaction():
    assert validate_command({"type": "eyes", "version": 1, "expression": "curious",
                             "gaze": [-0.5, 1], "brightness": 3, "blink": True}) == (
                                 "curious", -0.5, 1, 3, True)


class FakeSPI:
    def __init__(self):
        self.writes = []
        self.fail = False

    def write(self, payload):
        if self.fail:
            raise OSError("SPI disconnected")
        self.writes.append(payload)


def test_driver_chain_order_and_release_on_failure():
    spi = FakeSPI()
    selected = []
    display = DualMatrix(spi, selected.append)
    spi.writes.clear()
    display.show((1,) * 8, (2,) * 8)
    assert spi.writes[0] == bytes((1, 2, 1, 1))
    assert spi.writes[-1] == bytes((8, 2, 8, 1))
    spi.fail = True
    with pytest.raises(OSError, match="disconnected"):
        display.show((0,) * 8, (0,) * 8)
    assert selected[-1] == 1
