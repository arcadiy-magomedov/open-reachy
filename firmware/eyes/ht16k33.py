"""Direct Raspberry Pi 4 I2C driver for 2x Adafruit Mini 8x8 Blue LED Matrix
with HT16K33 I2C Backpack (ADA959) at addresses 0x70 (left) and 0x71 (right).

Eliminates Raspberry Pi Pico 2, bare SN74AHCT125N DIP chip, and MAX7219 boards:
connects straight to Pi 4 I2C1 (pins 1/3/5/6: 3.3V, SDA, SCL, GND).
"""
from __future__ import annotations

from typing import Protocol, Sequence


class I2CBusLike(Protocol):
    def write_byte(self, addr: int, val: int) -> None: ...
    def write_i2c_block_data(self, addr: int, cmd: int, data: list[int]) -> None: ...


def _ht16k33_row_byte(bits: int) -> int:
    """Adafruit Mini 8x8 backpack rotates column bit 0 into bit 7 of the HT16K33 row byte."""
    return ((bits >> 1) | ((bits & 1) << 7)) & 0xFF


class HT16K33DualMatrix:
    """Drives left (0x70) and right (0x71) Adafruit 959 blue 8x8 I2C backpacks."""

    CMD_SYSTEM_ON = 0x21
    CMD_DISPLAY_ON = 0x81
    CMD_BRIGHTNESS = 0xE0

    def __init__(
        self,
        bus: I2CBusLike,
        left_addr: int = 0x70,
        right_addr: int = 0x71,
        brightness: int = 2,
    ) -> None:
        self.bus = bus
        self.left_addr = left_addr
        self.right_addr = right_addr
        for addr in (self.left_addr, self.right_addr):
            self.bus.write_byte(addr, self.CMD_SYSTEM_ON)
            self.bus.write_byte(addr, self.CMD_DISPLAY_ON)
        self.set_brightness(brightness)
        self.show((0,) * 8, (0,) * 8)

    def set_brightness(self, brightness: int) -> None:
        if isinstance(brightness, bool) or not isinstance(brightness, int):
            raise ValueError("brightness must be an integer")
        if not 0 <= brightness <= 5:
            raise ValueError("brightness must be between 0 and 5 (kid eye-safety cap)")
        # Scale 0..5 safety cap cleanly across HT16K33 0..15 dimming steps (max 10/15)
        hw_level = min(15, brightness * 2)
        for addr in (self.left_addr, self.right_addr):
            self.bus.write_byte(addr, self.CMD_BRIGHTNESS | hw_level)

    def _write_eye(self, addr: int, rows: Sequence[int]) -> None:
        if len(rows) != 8 or any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 255 for v in rows):
            raise ValueError("matrix requires eight byte rows (0..255)")
        buf: list[int] = []
        for row in rows:
            buf.append(_ht16k33_row_byte(row))
            buf.append(0x00)  # unused upper byte in 16-bit HT16K33 row register
        self.bus.write_i2c_block_data(addr, 0x00, buf)

    def show(self, left: Sequence[int], right: Sequence[int]) -> None:
        self._write_eye(self.left_addr, left)
        self._write_eye(self.right_addr, right)
