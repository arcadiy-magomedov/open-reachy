# Local LED-eye firmware

Runnable MicroPython source for the Pico 2; host tests verify patterns, command
validation and MAX7219 word ordering. It has **not been tested on a physical
Pico or LED module** and is not an approved wiring/power design.

Install the official Pico 2 MicroPython firmware and copy `main.py`,
`eye_patterns.py` and `max7219.py` onto its filesystem. This is source code,
not a prebuilt UF2. `main.py` starts the eye loop on boot.

## Electrical interface

Use SPI0: GPIO18 clock, GPIO19 data, GPIO17 chip select. All three outputs go
through a verified 3.3V-to-5V translator such as 74AHCT125; never return a 5V
signal to a Pico GPIO. The first/near driver is the left eye; its data output
feeds the far/right driver. Both share clock/select and a rated 5V supply/ground.

Verify module pinout, LED orientation/common-cathode wiring, blue forward
voltage, decoupling and current-setting resistors before connection. The
brightness cap is not a substitute for a correctly sized current-setting
resistor or power supply. Do not power LED modules from GPIO or the Pico's 3.3V
rail. Exact USB distribution and total Pi peripheral current remain unresolved.

## USB command interface

Send newline-delimited JSON over the Pico's USB serial connection:

```json
{"version":1,"type":"eyes","expression":"curious","gaze":[-0.5,0],"brightness":2,"blink":true}
```

Expressions: `idle`, `happy`, `curious`, `surprised`, `sleepy`, `listening`,
`thinking`. Gaze coordinates are -1 to +1; brightness is an integer 0 to 5.
`gaze`, `brightness` and `blink` are optional; version/type/expression are
required. A false-to-true `blink` transition requests one blink; repeated true
commands do not restart it. Invalid commands emit an explicit error and retain the last valid
state. Input lines are capped at 512 characters.

The Pico renders masks locally, schedules a nominal 20ms update period, blinks
automatically and returns to non-interactive idle after three seconds without
a valid command. A two-second hardware watchdog resets a stalled loop. These
timings and USB behavior still require board testing.

Boot emits `ready`; valid commands emit `accepted`; errors emit `error`.
The host must read these replies, handle reconnects and send commands regularly
when the robot should display an interactive state. This firmware does not
control motors or run a neural model.
