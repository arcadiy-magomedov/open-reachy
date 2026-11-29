import json
import sys

from eye_patterns import eye_rows, validate_command
from max7219 import DualMatrix


def run():
    import select
    import time
    from machine import Pin, SPI, WDT

    spi = SPI(0, baudrate=1000000, polarity=0, phase=0,
              sck=Pin(18), mosi=Pin(19))
    display = DualMatrix(spi, Pin(17, Pin.OUT, value=1))
    watchdog = WDT(timeout=2000)
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)
    expression, x, y, brightness = "idle", 0, 0, 2
    last_command = time.ticks_ms()
    blink_start = time.ticks_add(last_command, -1000)
    auto_blink = last_command
    blink_command_active = False
    buffer = ""
    discarding = False
    deadline = last_command
    print(json.dumps({"type": "ready", "version": 1}))
    while True:
        now = time.ticks_ms()
        for _ in range(128):
            if not poll.poll(0):
                break
            character = sys.stdin.read(1)
            if not character:
                break
            if character == "\n":
                if buffer and not discarding:
                    try:
                        command = validate_command(json.loads(buffer))
                        expression, x, y, brightness, blink = command
                        display.set_brightness(brightness)
                        last_command = now
                        if blink and not blink_command_active:
                            blink_start = now
                        blink_command_active = blink
                        print(json.dumps({"type": "accepted", "version": 1}))
                    except (ValueError, TypeError) as error:
                        print(json.dumps({"type": "error", "message": str(error)}))
                buffer = ""
                discarding = False
            elif not discarding:
                buffer += character
                if len(buffer) > 512:
                    print(json.dumps({"type": "error", "message": "command exceeds 512 characters"}))
                    buffer = ""
                    discarding = True
        if time.ticks_diff(now, last_command) > 3000:
            expression, x, y = "idle", 0, 0
            blink_command_active = False
        if time.ticks_diff(now, auto_blink) >= 3500:
            blink_start = now
            auto_blink = now
        elapsed = time.ticks_diff(now, blink_start)
        openness = 1
        if 0 <= elapsed < 80:
            openness = 1 - elapsed / 80
        elif 80 <= elapsed < 120:
            openness = 0
        elif 120 <= elapsed < 220:
            openness = (elapsed - 120) / 100
        display.show(eye_rows(expression, x, y, openness, "left"),
                     eye_rows(expression, x, y, openness, "right"))
        watchdog.feed()
        deadline = time.ticks_add(deadline, 20)
        delay = time.ticks_diff(deadline, time.ticks_ms())
        if delay > 0:
            time.sleep_ms(delay)
        else:
            deadline = time.ticks_ms()


if __name__ == "__main__":
    run()
