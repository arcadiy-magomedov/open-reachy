EXPRESSIONS = ("idle", "happy", "curious", "surprised", "sleepy", "listening", "thinking")

_OVAL = (0, 0, 60, 126, 126, 60, 0, 0)
_PATTERNS = {
    "idle": _OVAL,
    "listening": _OVAL,
    "thinking": (0, 0, 0, 60, 126, 0, 0, 0),
    "happy": (0, 0, 60, 102, 66, 0, 0, 0),
    "curious": _OVAL,
    "surprised": (0, 60, 126, 126, 126, 126, 60, 0),
    "sleepy": (0, 0, 0, 60, 126, 0, 0, 0),
}


def _number(value, lower, upper, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + " must be a number")
    if not lower <= value <= upper:
        raise ValueError(name + " is out of range")
    return value


def eye_rows(expression, gaze_x=0.0, gaze_y=0.0, openness=1.0, side="left"):
    if expression not in EXPRESSIONS:
        raise ValueError("unknown eye expression")
    if side not in ("left", "right"):
        raise ValueError("unknown eye side")
    _number(gaze_x, -1, 1, "gaze_x")
    _number(gaze_y, -1, 1, "gaze_y")
    _number(openness, 0, 1, "openness")
    source = _PATTERNS[expression]
    if expression == "curious" and side == "right":
        source = _PATTERNS["thinking"]
    if openness == 0:
        source = (0, 0, 0, 60, 0, 0, 0, 0)
    elif openness < 1:
        half_height = max(1, int(4 * openness))
        source = tuple(row if abs(y - 3.5) <= half_height else 0
                       for y, row in enumerate(source))
    dx = int(round(gaze_x * 2))
    dy = int(round(gaze_y * 2))
    result = []
    for y in range(8):
        row = source[y - dy] if 0 <= y - dy < 8 else 0
        result.append((row >> dx) if dx >= 0 else (row << -dx) & 255)
    return tuple(result)


def validate_command(command):
    if not isinstance(command, dict):
        raise ValueError("command must be an object")
    allowed = {"version", "type", "expression", "gaze", "brightness", "blink"}
    if set(command) - allowed:
        raise ValueError("unknown command field")
    if type(command.get("version")) is not int or command["version"] != 1 or command.get("type") != "eyes":
        raise ValueError("expected version 1 eyes command")
    expression = command.get("expression")
    if expression not in EXPRESSIONS:
        raise ValueError("unknown eye expression")
    gaze = command.get("gaze", [0, 0])
    if not isinstance(gaze, (list, tuple)) or len(gaze) != 2:
        raise ValueError("gaze must contain two numbers")
    x = _number(gaze[0], -1, 1, "gaze_x")
    y = _number(gaze[1], -1, 1, "gaze_y")
    brightness = command.get("brightness", 2)
    if isinstance(brightness, bool) or not isinstance(brightness, int):
        raise ValueError("brightness must be an integer")
    if not 0 <= brightness <= 5:
        raise ValueError("brightness must be between 0 and 5")
    blink = command.get("blink", False)
    if not isinstance(blink, bool):
        raise ValueError("blink must be boolean")
    return expression, x, y, brightness, blink
