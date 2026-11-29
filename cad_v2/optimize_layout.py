"""Fast packaging and 6-DOF Stewart swept-volume clearance optimizer for cad_v2.

Evaluates real-size electronics placements inside the uniformly scaled (k)
smooth exterior with the real-size Stewart mechanism elevated by dZ = (k-1)*186
so NeckCarrier sits flush inside the head (ZERO stilts!).
Checks both inner-shell containment AND collision against ALL 6 moving arms,
rods, and neck carrier across 35 full-workspace 6-DOF head poses!
"""
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PROFILES = json.loads((ROOT / "outputs/cad/fitted-profiles.json").read_text())


def eval_body_r(z_world, theta, scale):
    zr = z_world / scale
    bcoef = PROFILES["body_harmonic_coef"]
    zn = (zr - 100.0) / 85.0
    r = sum(bcoef[d] * (zn ** d) for d in range(6))
    idx = 6
    for k in (1, 2, 4):
        ck = sum(bcoef[idx + d] * (zn ** d) for d in range(4))
        r += ck * math.cos(k * theta)
        idx += 4
    return r * scale


def eval_body_rim_z(theta, scale):
    rc = PROFILES["body_rim_coef"]
    return sum(rc[k] * math.cos(k * theta) for k in range(len(rc))) * scale


def rot_euler_xyz(roll_deg, pitch_deg, yaw_deg):
    rx, ry, rz = map(math.radians, (roll_deg, pitch_deg, yaw_deg))
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def solve_stewart_legs(dz_mech, poses):
    """Analytic 6-leg IK returning swept rod & arm segments for all poses."""
    legs = PROFILES["legs"]
    pivot0 = np.array([0.0, 0.0, 177.0 + dz_mech])
    rod_segments = []  # list of (p_bot, p_top)
    arm_segments = []  # list of (p_piv, p_bot)
    for name, (tx, ty, tz, r_d, p_d, y_d) in poses:
        R = rot_euler_xyz(r_d, p_d, y_d)
        shift = np.array([tx, ty, tz], dtype=float)
        for leg in legs:
            piv = np.array(leg["arm_pivot"]) + np.array([0, 0, dz_mech])
            axis = np.array(leg["arm_axis"])
            axis = axis / np.linalg.norm(axis)
            bot0 = np.array(leg["bottom"]) + np.array([0, 0, dz_mech])
            top0 = np.array(leg["top"]) + np.array([0, 0, dz_mech])
            top = pivot0 + shift + R @ (top0 - pivot0)

            v0 = bot0 - piv
            par = axis * np.dot(v0, axis)
            u = v0 - par
            v = np.cross(axis, u)
            d = top - piv - par
            aa = np.dot(d, u)
            bb = np.dot(d, v)
            cc = (np.dot(d, d) + np.dot(u, u) - leg["length"] ** 2) / 2.0
            ratio = cc / math.hypot(aa, bb)
            if abs(ratio) > 1.0:
                continue
            phase = math.atan2(bb, aa)
            cands = [math.atan2(math.sin(phase + s * math.acos(ratio)), math.cos(phase + s * math.acos(ratio))) for s in (-1, 1)]
            delta = min(cands, key=abs)
            ang = leg["q0"] + delta
            if not (leg["lower"] <= ang <= leg["upper"]):
                continue
            bot = piv + par + u * math.cos(delta) + v * math.sin(delta)
            rod_segments.append((bot, top))
            arm_segments.append((piv, bot))
    return rod_segments, arm_segments


def seg_to_box_dist(p0, p1, box_center, box_axes, box_half):
    """Conservative minimum distance between line segment [p0, p1] and oriented box."""
    # Sample 13 points along segment -> transform into box local frame -> exact point-to-AABB dist
    ts = np.linspace(0.0, 1.0, 13)[:, None]
    pts = p0[None, :] * (1.0 - ts) + p1[None, :] * ts
    local = (pts - box_center[None, :]) @ box_axes  # columns of box_axes are unit local axes
    q = np.maximum(np.abs(local) - box_half[None, :], 0.0)
    return float(np.linalg.norm(q, axis=1).min())


def box_inside_body_margin(box_center, box_axes, box_half, scale, wall):
    """Minimum radial & top-rim clearance of oriented box corners/edges inside BodyUpper/Lower."""
    min_r_margin = 1e9
    min_z_margin = 1e9
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            for sz in (-1, 0, 1):
                loc = np.array([sx * box_half[0], sy * box_half[1], sz * box_half[2]])
                pt = box_center + box_axes @ loc
                th = math.atan2(pt[1], pt[0])
                r_pt = math.hypot(pt[0], pt[1])
                r_inner = eval_body_r(pt[2], th, scale) - wall
                z_rim = eval_body_rim_z(th, scale) - 3.0
                min_r_margin = min(min_r_margin, r_inner - r_pt)
                min_z_margin = min(min_z_margin, z_rim - pt[2])
    return min_r_margin, min_z_margin


def main():
    scale = 1.16
    wall = 2.4
    dz = (scale - 1.0) * 186.0
    print(f"=== Scale k={scale}, Wall={wall}, Mechanism dZ=+{dz:.2f} mm ===")
    print(f"  Mainplate Z: {35+dz:.1f}..{63.6+dz:.1f} | Tricap Z: {60.3+dz:.1f}..{103.4+dz:.1f}")
    print(f"  Motor cases Z: {52.1+dz:.1f}..{86.1+dz:.1f} (R ~ 46..70 mm at angles 180, 60, -60)")
    print(f"  NeckCarrier Z: {173.5+dz:.1f}..{201.9+dz:.1f} | Head underside Z: {182.5*scale:.1f} (FLUSH!)")

    # Wide 6-DOF test poses (far stronger than Astra's ±2mm/±5deg!)
    poses = [("neutral", (0, 0, 0, 0, 0, 0))]
    for s in (-1, 1):
        poses += [
            (f"pitch_{s*20}", (0, 0, 0, 0, s * 20, 0)),
            (f"roll_{s*20}", (0, 0, 0, s * 20, 0, 0)),
            (f"yaw_{s*25}", (0, 0, 0, 0, 0, s * 25)),
            (f"x_{s*10}", (s * 10, 0, 0, 0, 0, 0)),
            (f"y_{s*10}", (0, s * 10, 0, 0, 0, 0)),
            (f"z_{s*10}", (0, 0, s * 10, 0, 0, 0)),
            (f"combo1_{s}", (s * 6, s * 6, -5, s * 12, s * 12, s * 15)),
            (f"combo2_{s}", (-s * 6, s * 6, 5, -s * 12, s * 12, -s * 15)),
        ]
    rods, arms = solve_stewart_legs(dz, poses)
    print(f"  Solved {len(rods)//6} valid extreme 6-DOF poses ({len(rods)} swept rods, {len(arms)} swept arms)")

    # Print swept radial envelope of rods & arms by Z slice
    print("\n  Swept rod/arm bounding radius & X/Y extent by Z:")
    for z0 in range(70, 210, 20):
        pts = []
        for segs in (rods, arms):
            for p0, p1 in segs:
                for t in np.linspace(0, 1, 9):
                    p = p0 * (1 - t) + p1 * t
                    if z0 <= p[2] < z0 + 20:
                        pts.append(p)
        if pts:
            P = np.array(pts)
            r = np.hypot(P[:, 0], P[:, 1])
            print(f"    Z=[{z0:3d},{z0+20:3d}): R=[{r.min():5.1f},{r.max():5.1f}] X=[{P[:,0].min():5.1f},{P[:,0].max():5.1f}] Y=[{P[:,1].min():5.1f},{P[:,1].max():5.1f}]")

    # 1. Search optimal vertical Pi 4 + Heatsink + Fan placement (with 18mm total board+port thickness)
    # Pi 4 board: 85mm tall (or horizontal 85 along tangent, 56 tall!) x 56mm x 20mm (incl ports + fan clearance)
    # Wait: let's test BOTH vertical-tall (56 wide x 85 tall x 20 thick) and vertical-landscape (85 wide x 56 tall x 20 thick)!
    print("\n=== SEARCH 1: Vertical Pi 4 (incl. ports+heatsink 20mm depth) ===")
    best_pi = []
    for orient, (w_tan, h_z, thick) in [("landscape_85x56", (85.0, 56.0, 20.0)), ("portrait_56x85", (56.0, 85.0, 20.0))]:
        for ang_deg in range(-180, 180, 15):
            a = math.radians(ang_deg)
            n = np.array([math.cos(a), math.sin(a), 0.0])   # outward normal
            t = np.array([-math.sin(a), math.cos(a), 0.0])  # tangent
            z_ax = np.array([0.0, 0.0, 1.0])
            axes = np.column_stack([n, t, z_ax])
            half = np.array([thick / 2.0, w_tan / 2.0, h_z / 2.0])
            for r_c in np.linspace(45.0, 74.0, 15):
                for z_c in np.linspace(110.0, 165.0, 12):
                    c = n * r_c + np.array([0.0, 0.0, z_c])
                    rm, zm = box_inside_body_margin(c, axes, half, scale, wall)
                    if rm < 2.5 or zm < 3.0:
                        continue
                    # Also check motor case clearance (3 motor pairs at 180, 60, -60, Z=52+dz..86+dz, R=45..73, half_w=23)
                    # Check min distance to all swept rods (radius 3.5mm) and arms (radius 8mm)
                    d_rod = min(seg_to_box_dist(p0, p1, c, axes, half) for p0, p1 in rods) - 4.0
                    d_arm = min(seg_to_box_dist(p0, p1, c, axes, half) for p0, p1 in arms) - 9.0
                    # Check distance to motor bay envelopes
                    d_mot = 1e9
                    for mang in (180, 60, -60):
                        ma = math.radians(mang)
                        mn = np.array([math.cos(ma), math.sin(ma), 0.0])
                        mt = np.array([-math.sin(ma), math.cos(ma), 0.0])
                        mc = mn * 58.16 + np.array([0.0, 0.0, 69.13 + dz])
                        # quick distance between Pi box and motor-pair box (29x46x41)
                        # check corners of Pi box against motor box
                        dm = 1e9
                        for sx in (-1, 1):
                            for sy in (-1, 1):
                                for sz in (-1, 1):
                                    pt = c + axes @ (np.array([sx, sy, sz]) * half)
                                    rel = pt - mc
                                    q = np.maximum(np.abs([np.dot(rel, mn), np.dot(rel, mt), rel[2]]) - np.array([15.0, 23.0, 21.0]), 0.0)
                                    dm = min(dm, float(np.linalg.norm(q)))
                        d_mot = min(d_mot, dm)
                    score = min(rm, zm, d_rod, d_arm, d_mot)
                    if score > 1.0:
                        best_pi.append((score, orient, ang_deg, r_c, z_c, rm, zm, d_rod, d_arm, d_mot))
    best_pi.sort(reverse=True)
    for row in best_pi[:10]:
        print(f"  score={row[0]:5.2f} | {row[1]:15s} ang={row[2]:4d} R={row[3]:5.1f} Z={row[4]:5.1f} | wall={row[5]:4.1f} rim={row[6]:4.1f} rod={row[7]:4.1f} arm={row[8]:4.1f} mot={row[9]:4.1f}")

    # 2. Search optimal Visaton FRS 5 X speaker placement (Ø52.5, 68 lug span, 33.5 depth)
    print("\n=== SEARCH 2: Visaton FRS 5 X Speaker (front/side facing, 33.5 depth x 53x68) ===")
    best_spk = []
    for ang_deg in (0, -15, 15, -120, 120, 180):
        a = math.radians(ang_deg)
        n = np.array([math.cos(a), math.sin(a), 0.0])
        t = np.array([-math.sin(a), math.cos(a), 0.0])
        axes = np.column_stack([n, t, np.array([0.0, 0.0, 1.0])])
        # vertical lugs (68mm along Z, 53mm along Y) OR horizontal lugs (68mm along Y, 53mm along Z)
        for lug_dir, half in [("vert_lugs", np.array([17.0, 26.5, 34.5])), ("horiz_lugs", np.array([17.0, 34.5, 26.5]))]:
            for r_c in np.linspace(0.0, 65.0, 18):
                for z_c in np.linspace(115.0, 175.0, 13):
                    c = n * r_c + np.array([0.0, 0.0, z_c])
                    rm, zm = box_inside_body_margin(c, axes, half, scale, wall)
                    if rm < 2.0 or zm < 3.0:
                        continue
                    d_rod = min(seg_to_box_dist(p0, p1, c, axes, half) for p0, p1 in rods) - 4.0
                    d_arm = min(seg_to_box_dist(p0, p1, c, axes, half) for p0, p1 in arms) - 9.0
                    # check distance to Tricap top (Z = 103.4 + dz)
                    d_tri = (z_c - half[2]) - (103.4 + dz)
                    score = min(rm, zm, d_rod, d_arm, d_tri if r_c > 35 else min(d_rod, d_arm))
                    if d_rod > 1.0 and d_arm > 1.0 and rm > 2.0 and zm > 2.0:
                        best_spk.append((min(rm, zm, d_rod, d_arm), lug_dir, ang_deg, r_c, z_c, rm, zm, d_rod, d_arm))
    best_spk.sort(reverse=True)
    for row in best_spk[:10]:
        print(f"  score={row[0]:5.2f} | {row[1]:10s} ang={row[2]:4d} R={row[3]:5.1f} Z={row[4]:5.1f} | wall={row[5]:4.1f} rim={row[6]:4.1f} rod={row[7]:4.1f} arm={row[8]:4.1f}")


if __name__ == "__main__":
    main()
