from __future__ import annotations

import argparse
import math
from pathlib import Path
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


WIDTH, HEIGHT = (480, 854)
SEED_LAND_SECONDS = 4.2
SEED_BURY_SECONDS = 2.3
SPROUT_START_SECONDS = 7.6
GROW_SECONDS = 39.0
END_HOLD_SECONDS = 7.0
WILT_SECONDS = 15.0
RESTART_HOLD_SECONDS = 3.0
AUTO_WILT_AT = GROW_SECONDS + END_HOLD_SECONDS
TOTAL_SECONDS = AUTO_WILT_AT + WILT_SECONDS + RESTART_HOLD_SECONDS
ANIMATION_SPEED = 1.0
FPS = 25
PALETTE_BLUE = (40, 145, 255)
OUTPUT_STEM = 'lily_blue_v5_2'
TAU = 2 * math.pi
rng = np.random.default_rng(34915)
BASE = Path(__file__).resolve().parent
GROUND_Y = HEIGHT * 0.836
SCALE = HEIGHT / 8.15
CENTER_X = WIDTH * 0.5
STEM_HEIGHT = 3.56
SEED_Y = 0.02


def clamp(v, low=0.0, high=1.0):
    return np.clip(v, low, high)

def smooth01(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def stage(t, a, b):
    return float(smooth01((t - a) / (b - a)))

def mix_color(c1, c2, q):
    return c1 * (1 - q) + c2 * q

def draw_dot(d, x, y, radius, color, opacity=255):
    r = radius
    if r < 0.65:
        d.point((round(x), round(y)), fill=(*color, int(opacity)))
    else:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*color, int(opacity)))

class Geometry:
    def __init__(self):
        self.petals = []
        angles = [90, 35, 146, -11, 193, -85]
        lengths = [1.72, 1.64, 1.59, 1.44, 1.48, 1.22]
        depth = [-0.24, 0.18, -0.3, 0.17, -0.22, 0.44]
        for i, (deg, length, dep) in enumerate(zip(angles, lengths, depth)):
            n = 870
            u = rng.uniform(0.018, 0.994, n).astype(np.float32)
            v = rng.uniform(-1, 1, n).astype(np.float32)
            outline = np.arange(n) < 160
            v[outline] = np.sign(v[outline]) * rng.uniform(0.9, 1, outline.sum())
            phi = math.radians(deg)
            self.petals.append({
                'u': u,
                'v': v,
                'angle': phi,
                'length': length,
                'depth': dep,
                'order': i,
                'phase': rng.uniform(0, TAU, n).astype(np.float32),
                'fall': rng.uniform(0.7, 1.25, n).astype(np.float32),
            })
        self.leaves = []
        leaf_data = [
            (0.64, 151, 1.12, 0.16),
            (1.02, 20, 1.19, 0.15),
            (1.54, 195, 0.91, 0.13),
            (1.91, -28, 0.92, 0.12),
        ]
        for i, (stem_at, deg, lng, lift) in enumerate(leaf_data):
            n = 630
            self.leaves.append({
                'height': stem_at,
                'theta': math.radians(deg),
                'length': lng,
                'lift': lift,
                'u': rng.uniform(0.02, 0.99, n).astype(np.float32),
                'v': rng.uniform(-1, 1, n).astype(np.float32),
                'shimmer': rng.uniform(0, TAU, n).astype(np.float32),
            })
        self.soil = self._soil_points()
        self.stars = self._stars()
        self.ring_points = self._rings()

    @staticmethod
    def _soil_points():
        r = np.random.default_rng(444)
        n = 1550
        x = r.uniform(-0.04, 1.04, n) * WIDTH
        y = r.uniform(0.825, 1.04, n) * HEIGHT
        hill = GROUND_Y - 24 * (1 - ((x - CENTER_X) / (WIDTH * 0.72)) ** 2)
        ok = y > hill
        return (
            x[ok],
            y[ok],
            r.uniform(0.4, 1.25, ok.sum()),
            r.integers(0, 4, ok.sum()),
        )

    @staticmethod
    def _stars():
        r = np.random.default_rng(180)
        n = 220
        return (
            r.uniform(0, WIDTH, n),
            r.uniform(0, GROUND_Y - 5, n),
            r.uniform(0.4, 1.3, n),
            r.uniform(0, TAU, n),
        )

    @staticmethod
    def _rings():
        arr = []
        rings = [
            (0.43 * WIDTH, 0.245 * HEIGHT, -0.48, -0.19 * HEIGHT),
            (0.37 * WIDTH, 0.275 * HEIGHT, 0.68, -0.14 * HEIGHT),
            (0.36 * WIDTH, 0.185 * HEIGHT, 0.17, -0.19 * HEIGHT),
        ]
        for radius1, radius2, angle, center_offset in rings:
            theta = np.linspace(0, TAU, 510)
            x0 = radius1 * np.cos(theta)
            y0 = radius2 * np.sin(theta)
            x = CENTER_X + x0 * math.cos(angle) - y0 * math.sin(angle)
            y = HEIGHT * 0.45 + center_offset + x0 * math.sin(angle) + y0 * math.cos(angle)
            inside = (x >= 0) & (x < WIDTH) & (y >= 0) & (y < GROUND_Y)
            arr.append((x[inside], y[inside]))
        return arr
geo = Geometry()


def background():
    bg = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 6, 255))
    d = ImageDraw.Draw(bg, 'RGBA')
    for xs, ys in geo.ring_points:
        for j in range(0, len(xs), 2):
            if j % 17 == 0:
                continue
            draw_dot(d, float(xs[j]), float(ys[j]), 0.42, (75, 118, 240), 85)
    x, y, r, phase = geo.stars
    for i in range(len(x)):
        tone = round(105 + 80 * float(math.sin(float(phase[i])) ** 2))
        draw_dot(d, float(x[i]), float(y[i]), float(r[i]), (min(140, tone), min(180, tone + 25), 255), 110)
    for px, py in [(0.15, 0.07), (0.71, 0.09), (0.28, 0.29), (0.82, 0.31), (0.09, 0.41)]:
        x, y = (px * WIDTH, py * HEIGHT)
        d.line((x - 4, y, x + 4, y), fill=(87, 133, 235, 115), width=1)
        d.line((x, y - 4, x, y + 4), fill=(87, 133, 235, 115), width=1)
    d.ellipse((-WIDTH * 0.18, GROUND_Y - 19, WIDTH * 1.18, HEIGHT + 160), fill=(15, 12, 22, 255))
    sx, sy, sr, sc = geo.soil
    cols = [(79, 72, 96), (74, 94, 133), (138, 129, 166), (53, 91, 141)]
    for i in range(len(sx)):
        draw_dot(d, float(sx[i]), float(sy[i]), float(sr[i]), cols[int(sc[i])], 145)
    return bg
BASE_BG = background()


def soil_surface_at(x):
    left, right = (-WIDTH * 0.18, WIDTH * 1.18)
    top, bottom = (GROUND_Y - 19, HEIGHT + 160)
    cx = (left + right) * 0.5
    cy = (top + bottom) * 0.5
    a = (right - left) * 0.5
    b = (bottom - top) * 0.5
    q = (x - cx) / a
    return cy - b * math.sqrt(max(0.0, 1 - q * q))
SOIL_FOREGROUND_MASK = Image.new('L', (WIDTH, HEIGHT), 0)
_mask_draw = ImageDraw.Draw(SOIL_FOREGROUND_MASK)
_mask_draw.ellipse((-WIDTH * 0.18, GROUND_Y - 19, WIDTH * 1.18, HEIGHT + 160), fill=255)

def draw_golden_seed(im, x, y, theta, strength=1.0):
    if strength <= 0:
        return
    sw, sh = (92, 78)
    seed = Image.new('RGBA', (sw, sh), (0, 0, 0, 0))
    paint = ImageDraw.Draw(seed, 'RGBA')
    paint.ellipse((14, 19, 78, 60), fill=(141, 81, 16, 255), outline=(255, 214, 94, 255), width=2)
    paint.ellipse((17, 20, 74, 56), fill=(239, 163, 36, 255))
    paint.ellipse((21, 22, 70, 49), fill=(255, 208, 68, 255))
    paint.ellipse((25, 23, 58, 31), fill=(255, 250, 181, 225))
    paint.arc((18, 20, 75, 57), 190, 330, fill=(255, 235, 136, 230), width=2)
    for xx, yy, rr in [(32, 28, 1.6), (48, 24, 1.1), (64, 36, 1.1), (57, 43, 0.8)]:
        paint.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(255, 254, 217, 190))
    seed = seed.rotate(math.degrees(theta), resample=Image.Resampling.BICUBIC, expand=True)
    seed = seed.resize(
        (max(1, round(seed.width * 0.74)), max(1, round(seed.height * 0.74))),
        Image.Resampling.LANCZOS,
    )
    padding = 30
    padded = Image.new('RGBA', (seed.width + 2 * padding, seed.height + 2 * padding), (0, 0, 0, 0))
    padded.alpha_composite(seed, (padding, padding))
    far = padded.filter(ImageFilter.GaussianBlur(17))
    far.putalpha(far.getchannel('A').point(lambda a: int(a * 0.85 * strength)))
    near = padded.filter(ImageFilter.GaussianBlur(6))
    near.putalpha(near.getchannel('A').point(lambda a: int(a * 0.72 * strength)))
    sx = round(x - padded.width / 2)
    sy = round(y - padded.height / 2)
    im.alpha_composite(far, (sx, sy))
    im.alpha_composite(near, (sx, sy))
    if strength < 1:
        seed.putalpha(seed.getchannel('A').point(lambda a: int(a * strength)))
    im.alpha_composite(seed, (sx + padding, sy + padding))

def point_project(points, angle, pitch=0.0):
    ca, sa = (math.cos(angle), math.sin(angle))
    x = points[:, 0] * ca + points[:, 2] * sa
    z = -points[:, 0] * sa + points[:, 2] * ca
    cp, sp = (math.cos(pitch), math.sin(pitch))
    y = points[:, 1] * cp - z * sp
    z = points[:, 1] * sp + z * cp
    p = 8.4 / (8.4 - z * 0.31)
    X = CENTER_X + SCALE * x * p
    Y = GROUND_Y - SCALE * (y + 0.17 * z) * p
    return (X, Y, z)

def petal_cloud(item, flower_pos, opening, elapsed, wilt):
    u = item['u']
    v = item['v']
    p = float(smooth01(opening))
    baseang = math.pi / 2
    ang = baseang + (item['angle'] - baseang) * p
    L = item['length'] * (0.64 + 0.36 * p)
    width = (0.075 + 0.51 * p) * np.sin(np.pi * u) ** 0.79 * (0.48 + 0.62 * u)
    x = L * u * math.cos(ang)
    y = L * u * math.sin(ang)
    x += np.cos(ang + math.pi / 2) * width * v
    y += np.sin(ang + math.pi / 2) * width * v
    tipcurl = 0.11 * p * u ** 2 * np.cos(elapsed * 0.35 + item['order'])
    x += -math.sin(ang) * tipcurl
    y += math.cos(ang) * tipcurl
    z = item['depth'] * u * p + 0.37 * np.sin(np.pi * u) * p - 0.16 * u * u * p + 0.16 * v * v * np.sin(np.pi * u) * p
    if wilt > 0:
        onset = 0.1 + item['order'] * 0.067
        detach = stage(wilt, onset, onset + 0.15)
        age = float(clamp((wilt - onset) / (0.98 - onset)))
        droop = stage(wilt, 0.035, 0.57)
        centre_x = 0.46 * L * math.cos(ang)
        centre_y = 0.46 * L * math.sin(ang)
        tilt = detach * (0.72 + 0.26 * age) * (1 if item['order'] % 2 else -1)
        tilt += 0.14 * age * math.sin(age * 10 + item['order'])
        ct, st = (math.cos(tilt), math.sin(tilt))
        xx = x - centre_x
        yy = y - centre_y
        x = centre_x + xx * ct - yy * st
        y = centre_y + xx * st + yy * ct
        falling_distance = 0.14 * detach + 6.3 * age ** 2
        y -= 0.16 * droop * u + falling_distance * item['fall']
        x += detach * ((item['order'] - 2.5) * 0.46 + 0.16 * math.sin(age * 7 + item['order']))
        x += 0.1 * age * np.sin(elapsed * 1.4 + item['order'] + u * 1.3)
        z += detach * (0.18 * math.sin(item['order'] * 2) + 0.08 * u)
        attachment = 1 - detach
        x += 0.43 * droop * attachment
        y -= 0.29 * droop * attachment
        x += 0.12 * droop * u ** 2 * math.cos(item['order'] + 1)
    XYZ = np.column_stack((x, y + flower_pos[1], z))
    core = 1 - np.minimum(1, np.abs(v))
    t = u
    color = np.zeros((len(u), 3), dtype=np.float32)
    color[:, 0] = 56 + 131 * core * core + 44 * (1 - t)
    color[:, 1] = 97 + 68 * t + 37 * core
    color[:, 2] = 210 + 38 * core + 40 * t
    rim = np.abs(v) > 0.82
    color[rim, 1] += 46
    color[rim, 0] += 13
    color[:, 0] += 14 * np.sin(u * 13 + v * 4 + item['order'])
    grey = np.array([81, 85, 115], dtype=np.float32)
    dull = 0.9 * stage(wilt, 0.12, 0.86)
    color = color * (1 - dull) + grey * dull
    colors = np.uint8(clamp(color, 0, 255))
    radii = np.where(rim, 1.02, 0.72).astype(np.float32)
    rad_light = np.abs(v) < 0.14
    radii[rad_light] = 0.95
    return (XYZ, colors, radii)

def leaf_cloud(item, phase, wilt=0.0, leaf_index=0):
    u = item['u']
    v = item['v']
    growth = float(smooth01(phase))
    if growth <= 0.001:
        return None
    length = item['length'] * growth
    az = item['theta']
    x = 0.018 * np.sin(item['height'] * 1.8) + length * u * np.cos(az)
    z = length * u * np.sin(az)
    y = item['height'] + u * item['lift'] - 0.19 * np.sin(np.pi * u)
    width = 0.28 * growth * np.sin(np.pi * u) ** 0.77
    x += v * width * -math.sin(az)
    z += v * width * math.cos(az)
    y += 0.022 * np.sin(np.pi * u) * v
    if wilt > 0:
        onset = 0.29 + leaf_index * 0.06
        detach = stage(wilt, onset, onset + 0.15)
        age = float(clamp((wilt - onset) / (0.975 - onset)))
        droop = stage(wilt, 0.1, 0.64)
        ratio = item['height'] / STEM_HEIGHT
        x += 0.43 * droop * ratio ** 2 * (1 - detach)
        y -= 0.29 * droop * ratio ** 2 * (1 - detach)
        y -= 0.12 * detach + 4.5 * age ** 2
        x += detach * (0.28 if leaf_index % 2 else -0.28) + 0.1 * age * math.sin(age * 12 + leaf_index)
        z += detach * (0.16 * math.sin(2 * age + leaf_index))
    points = np.column_stack((x, y, z))
    cols = np.zeros((len(u), 3), dtype=np.uint8)
    cols[:, 0] = np.uint8(clamp(35 + 25 * np.abs(v), 0, 255))
    cols[:, 1] = np.uint8(clamp(123 + 70 * (1 - np.abs(v)) + 25 * u, 0, 255))
    cols[:, 2] = np.uint8(clamp(198 + 48 * u, 0, 255))
    if wilt > 0:
        grey = np.array([95, 100, 117], np.float32)
        fade = stage(wilt, 0.16, 0.93) * 0.92
        cols = np.uint8(clamp(cols.astype(np.float32) * (1 - fade) + grey * fade, 0, 255))
    radius = np.full(len(u), 0.85, dtype=np.float32)
    radius[np.abs(v) > 0.87] = 1.1
    return (points, cols, radius)

def stem_cloud(stem_height, t, wilt=0.0):
    if stem_height <= 0.02 or wilt >= 0.998:
        return None
    n = 890
    u = np.linspace(0, 1, n, dtype=np.float32)
    h = stem_height * u
    x = 0.045 * np.sin(h * 1.3 + t * 0.18)
    z = 0.035 * np.sin(h * 2.1)
    points = np.column_stack((x, h, z))
    cols = np.empty((n, 3), dtype=np.uint8)
    cols[:] = np.array([34, 178, 250], dtype=np.uint8)
    cols[:, 0] = np.uint8(35 + 35 * u)
    r = np.maximum(0.9, 2.1 - 1.0 * u)
    if wilt > 0:
        bend = stage(wilt, 0.12, 0.65)
        disappear = stage(wilt, 0.63, 0.996)
        points[:, 0] += 0.43 * u * u * bend
        points[:, 1] -= 0.29 * u * u * bend
        points[:, 1] *= 1 - 1.13 * disappear
        dark = np.array([61, 62, 82], dtype=np.float32)
        dull = stage(wilt, 0.13, 0.82) * 0.96
        cols = np.uint8(clamp(cols.astype(np.float32) * (1 - dull) + dark * dull, 0, 255))
        r = r * (1 - 0.72 * disappear)
    return (points, cols, r)

def stamen_cloud(opening, flower_height, t, wilt):
    opening = float(clamp((opening - 0.24) / 0.6))
    if opening <= 0 or wilt >= 0.73:
        return None
    pts = []
    cols = []
    rs = []
    for i in range(6):
        a = TAU * i / 6
        for s in np.linspace(0.02, 1, 49):
            r = (0.05 + 0.34 * s * s) * opening
            x = r * math.cos(a)
            z = r * math.sin(a)
            y = flower_height + (0.78 * s - 0.14 * s * s) * opening - wilt * 0.8 * s
            pts.append((x, y, z))
            cols.append((242, 187 + int(34 * s), 135))
            rs.append(0.9 if s < 0.9 else 1.3)
        tip = (
            0.38 * math.cos(a) * opening,
            flower_height + 0.64 * opening - wilt * 0.8,
            0.38 * math.sin(a) * opening,
        )
        for j in range(28):
            rndj = j / 28 * TAU
            rr = 0.035 * np.sqrt((j + 1) / 28)
            pts.append((
                tip[0] + rr * math.cos(rndj),
                tip[1] + 0.07 * math.sin(rndj),
                tip[2] + rr * math.sin(rndj),
            ))
            cols.append((255, 221, 149))
            rs.append(1.35)
    p = np.asarray(pts, np.float32)
    c = np.asarray(cols, np.uint8)
    radii = np.asarray(rs, np.float32)
    if wilt > 0:
        droop = stage(wilt, 0.14, 0.69)
        p[:, 0] += 0.43 * droop
        p[:, 1] -= 0.29 * droop + 0.32 * droop
        fade = stage(wilt, 0.29, 0.7)
        c = np.uint8(clamp(
            c.astype(np.float32) * (1 - fade)
            + np.array([77, 69, 83], dtype=np.float32) * fade,
            0,
            255,
        ))
        radii *= max(0.01, 1 - 0.99 * fade)
    return (p, c, radii)

def particles_from_seed(time_s, alpha=1.0):
    r = np.random.default_rng(997)
    n = 300
    x = r.normal(0, 0.29, n)
    y = r.uniform(-0.22, 0.42, n)
    z = r.normal(0, 0.22, n)
    if time_s > 0.2:
        y += 0.11 * np.sin(time_s * 0.7 + r.uniform(0, TAU, n))
    xyz = np.column_stack((x, y, z))
    cols = np.zeros((n, 3), dtype=np.uint8)
    cols[:] = [94, 134, 254]
    return (xyz, cols, np.full(n, 0.68, np.float32))

def lily_state(t, manual_wilt_at=None):
    stem = stage(t, SPROUT_START_SECONDS, 25.0)
    bud = stage(t, 23.5, 31.0)
    openup = stage(t, 30.0, GROW_SECONDS)
    start = manual_wilt_at if manual_wilt_at is not None else AUTO_WILT_AT
    wilt = stage(t, start, start + WILT_SECONDS)
    return (stem, bud, openup, wilt)

def render(t, camera_offset=0.0, manual_wilt_at=None, camera_pitch=0.0):
    stem, bud, opening, wilt = lily_state(t, manual_wilt_at)
    angle = camera_offset
    im = BASE_BG.copy()
    d = ImageDraw.Draw(im, 'RGBA')
    landing_y = soil_surface_at(CENTER_X) - 12
    fall = stage(t, 0.15, SEED_LAND_SECONDS)
    fall_ease = fall ** 2.35
    seed_y = HEIGHT * 0.12 * (1 - fall_ease) + landing_y * fall_ease
    bury = stage(t, SEED_LAND_SECONDS, SEED_LAND_SECONDS + SEED_BURY_SECONDS)
    seed_y += bury * 55.0
    if t <= SEED_LAND_SECONDS + SEED_BURY_SECONDS + 0.05:
        alpha = 1.0 - stage(
            t,
            SEED_LAND_SECONDS + SEED_BURY_SECONDS - 0.25,
            SEED_LAND_SECONDS + SEED_BURY_SECONDS + 0.04,
        )
        draw_golden_seed(im, CENTER_X, seed_y, t * 2.65 + bury * 0.75, alpha)
        d = ImageDraw.Draw(im, 'RGBA')
    impact_age = t - SEED_LAND_SECONDS
    if 0.0 <= impact_age < 2.15:
        dust_layer = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
        dust_draw = ImageDraw.Draw(dust_layer, 'RGBA')
        r = np.random.default_rng(2604)
        for j in range(110):
            dx = float(r.uniform(-0.78, 0.78)) * 52 * impact_age
            vy = float(r.uniform(0.25, 1.0))
            size = float(r.uniform(0.5, 1.25))
            px = CENTER_X + dx
            py = landing_y - 19 * vy * impact_age + 14 * impact_age ** 2
            opacity = int(125 * (1 - impact_age / 2.15) ** 1.8)
            col = (165, 143, 98) if j % 4 == 0 else (114, 125, 167)
            draw_dot(dust_draw, px, py, size, col, opacity)
        im = Image.alpha_composite(im, dust_layer)
        d = ImageDraw.Draw(im, 'RGBA')
    objects = []
    flower_halo_clouds = []
    height = STEM_HEIGHT * stem
    if stem > 0.001:
        stem_obj = stem_cloud(height, t, wilt)
        if stem_obj is not None:
            objects.append(stem_obj)
        for leaf_i, leaf in enumerate(geo.leaves):
            grow = stage(height, leaf['height'], leaf['height'] + 0.52)
            cloud = leaf_cloud(leaf, grow, wilt, leaf_i)
            if cloud is not None:
                objects.append(cloud)
    if bud > 0.01:
        for p in geo.petals:
            xyz, cols, rr = petal_cloud(p, (0, height - 0.05, 0), opening, t, wilt)
            size = 0.12 + 0.88 * bud
            xyz[:, 0] *= size
            xyz[:, 2] *= size
            xyz[:, 1] = height - 0.05 + (xyz[:, 1] - (height - 0.05)) * size
            if opening < 0.01:
                cols = np.uint8(clamp(cols * 0.72, 0, 255))
            objects.append((xyz, cols, rr))
            flower_halo_clouds.append(xyz[::5].copy())
        st = stamen_cloud(opening, height - 0.05, t, wilt)
        if st is not None and wilt < 0.73:
            objects.append(st)
    if objects:
        bloom_glow = stage(opening, 0.1, 0.75) * (1 - stage(wilt, 0.25, 0.93))
        if flower_halo_clouds and bloom_glow > 0.002:
            halo_xyz = np.concatenate(flower_halo_clouds, axis=0)
            HX, HY, _ = point_project(halo_xyz, angle, camera_pitch)
            aura = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
            aura_d = ImageDraw.Draw(aura, 'RGBA')
            breathing = 0.88 + 0.12 * math.sin(t * 0.56)
            opacity = int(190 * bloom_glow * breathing)
            for j in range(len(HX)):
                if 2 < HX[j] < WIDTH - 2 and 2 < HY[j] < HEIGHT - 2:
                    col = (65, 134, 255) if j % 3 else (156, 99, 255)
                    draw_dot(aura_d, float(HX[j]), float(HY[j]), 4.5, col, opacity)
            aura = aura.filter(ImageFilter.GaussianBlur(8))
            im = Image.alpha_composite(im, aura)
        points = np.concatenate([o[0] for o in objects], axis=0)
        colors = np.concatenate([o[1] for o in objects], axis=0)
        radii = np.concatenate([o[2] for o in objects], axis=0)
        X, Y, Z = point_project(points, angle, camera_pitch)
        valid = (X > 1) & (X < WIDTH - 1) & (Y > 3) & (Y < HEIGHT - 1)
        X = X[valid]
        Y = Y[valid]
        Z = Z[valid]
        colors = colors[valid]
        radii = radii[valid]
        order = np.argsort(Z)
        latefade = 1 - stage(wilt, 0.79, 0.997)
        light = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
        gl = ImageDraw.Draw(light, 'RGBA')
        for j in order[::3]:
            col = tuple((int(k) for k in colors[j]))
            draw_dot(gl, float(X[j]), float(Y[j]), float(max(1.3, radii[j] * 2.3)), col, int(75 * latefade))
        halo = light.filter(ImageFilter.GaussianBlur(6))
        im = Image.alpha_composite(im, halo)
        d = ImageDraw.Draw(im, 'RGBA')
        for j in order:
            col = tuple((int(k) for k in colors[j]))
            rr = float(radii[j])
            draw_dot(d, float(X[j]), float(Y[j]), rr, col, int(215 * latefade))
        if opening > 0.4 and wilt < 0.96:
            r = np.random.default_rng(519)
            for i in range(110):
                x = r.uniform(-1.75, 1.75)
                y = r.uniform(-1.1, 1.35)
                px, py, _ = point_project(np.array([[x, height + y, 0]], dtype=np.float32), angle, camera_pitch)
                pulse = math.sin(t * 0.9 + i * 0.17)
                yy = float(py[0]) + 7 * pulse
                xx = float(px[0])
                if 0 <= xx < WIDTH and 0 <= yy < HEIGHT:
                    draw_dot(d, xx, yy, 0.48, (98, 151, 255), int((50 + 50 * opening) * (1 - stage(wilt, 0.23, 0.96))))
    im.paste(BASE_BG, (0, 0), SOIL_FOREGROUND_MASK)
    if wilt >= 0.998:
        return BASE_BG.convert('RGB')
    return im.convert('RGB')

def export_gif(preview=False):
    if preview:
        count = 86
        times = np.linspace(0, TOTAL_SECONDS, count)
        duration = 120
        out = BASE / (OUTPUT_STEM + '_preview.gif')
    else:
        count = round(TOTAL_SECONDS * 8)
        times = np.linspace(0, TOTAL_SECONDS, count)
        duration = 125
        out = BASE / (OUTPUT_STEM + '.gif')
    frames = []
    for i, at in enumerate(times):
        frame = render(float(at))
        if preview:
            frame = frame.resize((360, 640), Image.Resampling.LANCZOS)
        frames.append(frame.quantize(colors=128, method=Image.Quantize.FASTOCTREE))
        if i % 10 == 0:
            print(f'Rendering {i + 1}/{len(times)}...', flush=True)
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=duration,
        disposal=2,
        loop=0,
        optimize=False,
    )
    print('Saved:', out)

def play_live():
    try:
        import pygame
    except ImportError:
        print('Pygame is not installed. Run: py -m pip install pygame')
        print('Or make a short demo GIF: py Lily_V5_2.py --preview')
        return
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Cosmic Blue Lily V5.2 | No auto rotation | Drag to rotate')
    clock = pygame.time.Clock()
    t = 0.0
    speed = ANIMATION_SPEED
    playing = True
    camera_offset = 0.0
    camera_pitch = 0.0
    dragging = False
    manual_wilt_at = None
    print('Mouse drag / LEFT RIGHT: rotate (NO AUTO ROTATION)')
    print('UP DOWN: speed | SPACE: pause | W: wilt/fall | R: restart | S: screenshot | ESC: quit')
    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.09)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return
                elif event.key == pygame.K_SPACE:
                    playing = not playing
                elif event.key == pygame.K_r:
                    t = 0.0
                    manual_wilt_at = None
                    playing = True
                    camera_offset = 0.0
                    camera_pitch = 0.0
                elif event.key == pygame.K_w:
                    if t < GROW_SECONDS:
                        t = GROW_SECONDS
                    manual_wilt_at = t
                    playing = True
                elif event.key == pygame.K_LEFT:
                    camera_offset -= math.radians(12)
                elif event.key == pygame.K_RIGHT:
                    camera_offset += math.radians(12)
                elif event.key == pygame.K_UP:
                    speed = min(3.0, round(speed + 0.2, 2))
                elif event.key == pygame.K_DOWN:
                    speed = max(0.2, round(speed - 0.2, 2))
                elif event.key == pygame.K_s:
                    path = BASE / 'lily_v5_2_screenshot.png'
                    pygame.image.save(screen, str(path))
                    print('Saved screenshot:', path)
                pygame.display.set_caption(
                    f'Cosmic Blue Lily V5.2 | speed {speed:.1f}x | '
                    'mouse/arrows rotate | NO auto rotation'
                )
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                dragging = True
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                camera_offset += event.rel[0] * 0.012
                camera_pitch = float(np.clip(camera_pitch - event.rel[1] * 0.006, -0.45, 0.42))
        if playing:
            t += dt * speed
        finish = (
            manual_wilt_at + WILT_SECONDS + RESTART_HOLD_SECONDS
            if manual_wilt_at is not None
            else TOTAL_SECONDS
        )
        if t >= finish:
            t = 0.0
            manual_wilt_at = None
        frame = render(t, camera_offset, manual_wilt_at, camera_pitch)
        surf = pygame.image.frombuffer(frame.tobytes(), frame.size, 'RGB')
        screen.blit(surf, (0, 0))
        pygame.display.flip()

def main():
    parser = argparse.ArgumentParser(
        description='Cosmic Blue Lily V5.2: grow, bloom, and fall; manual 3D rotation only'
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--gif', action='store_true', help='Export full-length GIF')
    group.add_argument('--preview', action='store_true', help='Export short preview GIF')
    args = parser.parse_args()
    if args.gif or args.preview:
        export_gif(args.preview)
    else:
        play_live()


if __name__ == '__main__':
    main()
