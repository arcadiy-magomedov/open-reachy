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


class FakeI2C:
    def __init__(self):
        self.cmds = []
        self.blocks = []

    def write_byte(self, addr, val):
        self.cmds.append((addr, val))

    def write_i2c_block_data(self, addr, cmd, data):
        self.blocks.append((addr, cmd, list(data)))


def test_ht16k33_direct_pi4_i2c_driver():
    from firmware.eyes.ht16k33 import HT16K33DualMatrix

    bus = FakeI2C()
    eyes = HT16K33DualMatrix(bus, left_addr=0x70, right_addr=0x71, brightness=3)
    assert (0x70, 0x21) in bus.cmds and (0x71, 0x21) in bus.cmds
    assert (0x70, 0xE6) in bus.cmds and (0x71, 0xE6) in bus.cmds
    bus.blocks.clear()
    eyes.show((0x01,) * 8, (0x80,) * 8)
    assert len(bus.blocks) == 2
    assert bus.blocks[0][0] == 0x70 and bus.blocks[0][2][0] == 0x80
    assert bus.blocks[1][0] == 0x71 and bus.blocks[1][2][0] == 0x40
    with pytest.raises(ValueError):
        eyes.set_brightness(10)

