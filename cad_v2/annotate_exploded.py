"""Generate high-resolution pinpoint-labeled electronics exploded poster
outputs/cad/renders/exploded-labeled.png from exploded-full.png + exploded-anchors.json."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RENDERS = ROOT / "outputs/cad/renders"
SRC = RENDERS / "exploded-full.png"
ANCHORS_PATH = RENDERS / "exploded-anchors.json"
OUT = RENDERS / "exploded-labeled.png"

COLORS = {
    "head": (22, 118, 210),
    "torso": (21, 128, 61),
    "power": (180, 83, 9),
    "foot": (124, 58, 237),
}

CATEGORIES = {
    "2x Adafruit 959 Blue 8x8 I2C Eyes (0x70/0x71)": "head",
    "GY-521 MPU-6050 Head IMU (I2C 0x68)": "head",
    "Pi Camera Module rev 1.3 (OV5647)": "head",
    "Official Pi 4 Case Fan (25x25)": "torso",
    "Raspberry Pi 4 Model B + Heatsink": "torso",
    "Visaton FRS 5 X Speaker (8 Ohm)": "torso",
    "6x FEETECH SCS0009 (Head Servos)": "torso",
    "8-Port 5264-3P Servo Bus Hub": "power",
    "Waveshare Bus Servo Adapter (A)": "power",
    "Buck 1: TPS40057 5V 5A Buck (~EUR 5)": "power",
    "Buck 2: Hobbywing 5A UBEC 6V (~EUR 11)": "power",
    "FEETECH SCS0009 (Body Yaw Servo)": "torso",
    "6817 Bearing (85x110x13 mm)": "foot",
    "Seeed ReSpeaker Lite (XMOS XU316)": "foot",
    "Rear Panel (12V DC / Switch / LED)": "foot",
}


def load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
        "/Library/Fonts/Arial Bold.ttf" if bold else "/Library/Fonts/Arial.ttf",
    ]
    for p in candidates:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    img = Image.open(SRC).convert("RGB")
    meta = json.loads(ANCHORS_PATH.read_text())
    anchors = meta["anchors"]
    w, h = img.size

    # Crop excess left/right whitespace tightly around the exploded model while preserving exact anchor coords!
    u0, v0, u1, v1 = meta["uv_bounds"]
    x_crop0 = max(0, int((u0 - 0.03) * w))
    x_crop1 = min(w, int((u1 + 0.03) * w))
    y_crop0 = max(0, int((v0 - 0.03) * h))
    y_crop1 = min(h, int((v1 + 0.03) * h))
    cropped = img.crop((x_crop0, y_crop0, x_crop1, y_crop1))
    cw_img, ch_img = cropped.size

    pad_l, pad_r, pad_t, pad_b = 980, 980, 175, 90
    cw, ch = cw_img + pad_l + pad_r, ch_img + pad_t + pad_b
    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    canvas.paste(cropped, (pad_l, pad_t))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(56, bold=True)
    f_sub = load_font(32, bold=False)
    f_lbl = load_font(34, bold=True)

    draw.text((50, 32), "Open Reachy — Exploded View & Electronics Callouts", fill=(20, 24, 33), font=f_title)
    draw.text(
        (50, 102),
        "Single 12 V 5 A Brick -> Dual Internal Bucks (5 V Pi 4 + 6 V Servos)  |  8-Port Servo Hub  |  Direct Pi 4 I2C Eyes + Head IMU",
        fill=(75, 85, 99),
        font=f_sub,
    )

    # Split callouts cleanly to left vs right side based on anchor X relative to model center
    u_mid = 0.5 * (u0 + u1)
    left_items, right_items = [], []
    for label, a in anchors.items():
        ax = pad_l + (a["u"] * w - x_crop0)
        ay = pad_t + (a["v"] * h - y_crop0)
        rec = (ay, ax, label)
        if a["u"] < u_mid:
            left_items.append(rec)
        else:
            right_items.append(rec)

    left_items.sort(key=lambda r: r[0])
    right_items.sort(key=lambda r: r[0])

    def spread_y(items, y_min=200, y_max=ch - 95, min_gap=112):
        ys = [r[0] for r in items]
        if not ys:
            return []
        for i in range(1, len(ys)):
            if ys[i] < ys[i - 1] + min_gap:
                ys[i] = ys[i - 1] + min_gap
        if ys[-1] > y_max:
            shift = ys[-1] - y_max
            ys = [y - shift for y in ys]
            for i in range(len(ys) - 2, -1, -1):
                if ys[i] > ys[i + 1] - min_gap:
                    ys[i] = ys[i + 1] - min_gap
        if ys[0] < y_min:
            ys[0] = y_min
            for i in range(1, len(ys)):
                if ys[i] < ys[i - 1] + min_gap:
                    ys[i] = ys[i - 1] + min_gap
        return ys

    def draw_side(items, is_left: bool):
        ys = spread_y(items)
        for (ay, ax, label), ly in zip(items, ys):
            col = COLORS[CATEGORIES.get(label, "torso")]
            bbox = draw.textbbox((0, 0), label, font=f_lbl)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            pw, ph = tw + 44, th + 28
            if is_left:
                px1 = pad_l - 60
                px0 = max(36, px1 - pw)
                elbow_x = px1 + 36
                conn_x = px1
            else:
                px0 = pad_l + cw_img + 60
                px1 = min(cw - 36, px0 + pw)
                elbow_x = px0 - 36
                conn_x = px0
            py0, py1 = ly - ph / 2, ly + ph / 2
            # Leader polyline + crisp anchor target dot
            draw.line([(conn_x, ly), (elbow_x, ly), (ax, ay)], fill=col, width=6)
            draw.ellipse([ax - 12, ay - 12, ax + 12, ay + 12], fill=col, outline=(255, 255, 255), width=4)
            # Rounded pill badge
            draw.rounded_rectangle([px0, py0, px1, py1], radius=16, fill=(250, 251, 253), outline=col, width=4)
            draw.text((px0 + 22, py0 + 10), label, fill=(17, 24, 39), font=f_lbl)

    draw_side(left_items, True)
    draw_side(right_items, False)

    canvas.save(OUT)
    print(f"SAVED {OUT} ({cw}x{ch})")


if __name__ == "__main__":
    main()
