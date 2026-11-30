"""Generates the premium UI textures (candy buttons, panels, bevelled tiles, icons, background).

  python tools/make_ui.py

Everything is drawn with signed-distance fields at 4x and box-downsampled, so edges are smooth.
Output: assets/ui/*.png
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "ui")
os.makedirs(OUT, exist_ok=True)
SS = 4


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def lighten(c, k):
    return c + (1 - c) * k


def darken(c, k):
    return c * (1 - k)


def grid(w, h):
    y, x = np.mgrid[0:h * SS, 0:w * SS].astype(np.float32)
    return (x + 0.5) / SS, (y + 0.5) / SS


def sd_rrect(x, y, cx, cy, hw, hh, r):
    qx = np.abs(x - cx) - (hw - r)
    qy = np.abs(y - cy) - (hh - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def sd_circle(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


def sd_segment(x, y, ax, ay, bx, by, r):
    pax, pay = x - ax, y - ay
    bax, bay = bx - ax, by - ay
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay), 0, 1)
    return np.hypot(pax - bax * h, pay - bay * h) - r


def cov(d):
    """coverage from a distance field in output pixels (already supersampled grid)."""
    return np.clip(0.5 - d * SS, 0, 1)


def down(a):
    h, w = a.shape[:2]
    return a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean(axis=(1, 3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rgb = np.zeros((h * SS, w * SS, 3), np.float32)
        self.a = np.zeros((h * SS, w * SS), np.float32)
        self.x, self.y = grid(w, h)

    def layer(self, alpha, color):
        """alpha-over composite a layer (alpha: HxW, color: 3 or HxWx3)."""
        alpha = np.clip(alpha, 0, 1)
        col = np.broadcast_to(color, self.rgb.shape)
        out_a = alpha + self.a * (1 - alpha)
        safe = np.where(out_a > 1e-6, out_a, 1)
        self.rgb = (col * alpha[..., None] + self.rgb * (self.a * (1 - alpha))[..., None]) / safe[..., None]
        self.a = out_a

    def shadow(self, d, offset, blur, strength, color=(0.35, 0.18, 0.08)):
        sh = cov(d)
        img = Image.fromarray((down(sh) * 255).astype(np.uint8))
        img = img.filter(ImageFilter.GaussianBlur(blur))
        arr = np.asarray(img).astype(np.float32) / 255.0
        arr = np.roll(arr, int(offset), axis=0)
        arr = np.kron(arr, np.ones((SS, SS), np.float32))
        self.layer(arr * strength, np.array(color))

    def save(self, name):
        rgb = down(self.rgb * self.a[..., None])
        a = down(self.a)
        rgb = np.where(a[..., None] > 1e-6, rgb / np.maximum(a[..., None], 1e-6), 0)
        img = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
        Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name))
        print("WROTE", name)


def candy(name, w, h, r, color, lip=12, gloss=0.38, pad=18, shadow=0.28, rim=True):
    """Glossy 3D button/panel: soft shadow, darker lip underneath, gradient face, gloss band."""
    c = Canvas(w, h)
    base = hexc(color) if isinstance(color, str) else color
    cx, hw = w / 2, w / 2 - pad
    top, bottom = pad * 0.6, h - pad * 1.4
    face_h = bottom - top - lip
    d_full = sd_rrect(c.x, c.y, cx, (top + bottom) / 2, hw, (bottom - top) / 2, r)
    if shadow:
        c.shadow(d_full, pad * 0.45, pad * 0.45, shadow)
    # lip (side of the candy)
    c.layer(cov(d_full), darken(base, 0.24))
    # face
    fcy = top + face_h / 2
    d_face = sd_rrect(c.x, c.y, cx, fcy, hw, face_h / 2, r)
    t = np.clip((c.y - top) / face_h, 0, 1)[..., None]
    face_col = lighten(base, 0.18) * (1 - t) + darken(base, 0.04) * t
    c.layer(cov(d_face), face_col)
    if rim:
        # light inner rim at the top edge
        ring = cov(d_face) * np.clip(1 - np.abs(d_face + 2.2) / 1.6, 0, 1) * np.clip(1 - t[..., 0] * 1.6, 0, 1)
        c.layer(ring * 0.55, np.array([1, 1, 1]))
    if gloss:
        g_h = face_h * 0.42
        d_g = sd_rrect(c.x, c.y, cx, top + 6 + g_h / 2, hw - 10, g_h / 2, max(4, min(r - 8, g_h / 2)))
        gt = np.clip((c.y - top - 6) / g_h, 0, 1)
        c.layer(cov(d_g) * gloss * (1 - gt) ** 1.3, np.array([1, 1, 1]))
    c.save(name)
    return {"pad": pad, "lip": lip, "r": r}


def tile():
    """Cell tile (white, modulated by region colour in-game) + separate gloss overlay."""
    s = 128
    c = Canvas(s, s)
    r = 22
    d = sd_rrect(c.x, c.y, s / 2, s / 2, s / 2 - 1, s / 2 - 1, r)
    t = (c.y / s)[..., None]
    col = np.ones(3) * (1.0 - 0.06 * t)
    c.layer(cov(d), col)
    # bottom bevel band (darker) and inner top light edge
    inner = sd_rrect(c.x, c.y, s / 2, s / 2 - 4, s / 2 - 7, s / 2 - 9, r - 6)
    band = cov(d) * np.clip(inner * 0.35, 0, 1)
    lower = np.clip((c.y - s * 0.45) / (s * 0.55), 0, 1)
    c.layer(band * lower * 0.28, np.array([0.0, 0.0, 0.0]))
    c.save("tile.png")

    g = Canvas(s, s)
    d_in = sd_rrect(g.x, g.y, s / 2, s * 0.3, s / 2 - 10, s * 0.2, 16)
    gt = np.clip((g.y - 8) / (s * 0.42), 0, 1)
    g.layer(cov(d_in) * 0.32 * (1 - gt) ** 1.2, np.array([1, 1, 1]))
    rim = cov(d) * np.clip(1 - np.abs(d + 2.0) / 1.5, 0, 1) * np.clip(1 - g.y / (s * 0.5), 0, 1)
    g.layer(rim * 0.5, np.array([1, 1, 1]))
    g.save("tile_gloss.png")


def xmark():
    s = 160
    c = Canvas(s, s)
    k = s * 0.27
    w = s * 0.085
    d = np.minimum(sd_segment(c.x, c.y, s / 2 - k, s / 2 - k, s / 2 + k, s / 2 + k, w),
                   sd_segment(c.x, c.y, s / 2 - k, s / 2 + k, s / 2 + k, s / 2 - k, w))
    c.shadow(d, s * 0.035, s * 0.03, 0.30, (0.1, 0.05, 0.05))
    # puffy shading: brighter top-left, soft grey bottom
    shade = np.clip(1.0 - (c.y - s * 0.25) / (s * 0.75) * 0.14, 0.86, 1.0)
    edge = np.clip(-d / w, 0, 1) ** 0.5
    col = np.dstack([shade * (0.93 + 0.07 * edge)] * 3) * np.array([1.0, 0.99, 0.985])
    c.layer(cov(d), col)
    # specular highlight running along the strokes' upper side
    dh = np.minimum(sd_segment(c.x, c.y, s / 2 - k * 0.8, s / 2 - k * 0.8 - w * 0.35, s / 2 - k * 0.1, s / 2 - k * 0.1 - w * 0.35, w * 0.28),
                    sd_segment(c.x, c.y, s / 2 + k * 0.1, s / 2 - k * 0.1 - w * 0.35, s / 2 + k * 0.8, s / 2 - k * 0.8 - w * 0.35, w * 0.28))
    c.layer(cov(dh) * 0.9, np.array([1, 1, 1]))
    c.save("x.png")


def xmark_flat():
    s = 160
    c = Canvas(s, s)
    k = s * 0.25
    w = s * 0.075
    d = np.minimum(sd_segment(c.x, c.y, s / 2 - k, s / 2 - k, s / 2 + k, s / 2 + k, w),
                   sd_segment(c.x, c.y, s / 2 - k, s / 2 + k, s / 2 + k, s / 2 - k, w))
    c.layer(cov(d), np.ones(3))
    c.save("x_flat.png")


def soft_shadow():
    s = 128
    c = Canvas(s, s)
    d = np.hypot((c.x - s / 2) / (s * 0.42), (c.y - s / 2) / (s * 0.2)) - 1
    a = np.clip(1 - (d + 1) / 1.0, 0, 1) ** 1.6
    c.layer(a * 0.55, np.array([0.25, 0.12, 0.06]))
    c.save("soft_shadow.png")


def circle_button():
    s = 200
    c = Canvas(s, s)
    R = s * 0.42
    d = sd_circle(c.x, c.y, s / 2, s / 2, R)
    c.shadow(d, 7, 6, 0.22)
    c.layer(cov(d), hexc("#EADBD0"))
    dface = sd_circle(c.x, c.y, s / 2, s / 2 - 4, R - 3)
    t = np.clip((c.y - (s / 2 - R)) / (2 * R), 0, 1)[..., None]
    c.layer(cov(dface), np.ones(3) * (1 - 0.05 * t))
    dg = np.hypot((c.x - s / 2) / (R * 0.75), (c.y - (s / 2 - R * 0.45)) / (R * 0.45)) - 1
    c.layer(cov(dg * 20) * 0.0, np.ones(3))
    c.save("circle_btn.png")


def badge():
    s = 96
    c = Canvas(s, s)
    d = sd_circle(c.x, c.y, s / 2, s / 2, s * 0.42)
    c.shadow(d, 3, 3, 0.25)
    c.layer(cov(d), np.ones(3))
    di = sd_circle(c.x, c.y, s / 2, s / 2, s * 0.42 - 5)
    t = np.clip((c.y - s * 0.12) / (s * 0.76), 0, 1)[..., None]
    c.layer(cov(di), hexc("#FF5A5F") * (1 - t) + hexc("#D92B39") * t)
    dg = sd_rrect(c.x, c.y, s / 2, s * 0.33, s * 0.24, s * 0.1, s * 0.1)
    c.layer(cov(dg) * 0.35, np.ones(3))
    c.save("badge.png")


def heart(name, col_top, col_bot, gloss=True):
    s = 128
    c = Canvas(s, s)
    # exact heart SDF (Inigo Quilez), y up, tip at origin
    px = np.abs((c.x - s / 2) / (s * 0.62))
    py = (s * 0.86 - c.y) / (s * 0.62)
    d1 = np.hypot(px - 0.25, py - 0.75) - math.sqrt(2) / 4
    m = 0.5 * np.maximum(px + py, 0)
    d2 = np.sqrt(np.minimum((px) ** 2 + (py - 1.0) ** 2, (px - m) ** 2 + (py - m) ** 2)) * np.sign(px - py)
    d = np.where(py + px > 1.0, d1, d2) * s * 0.62
    c.shadow(d, 3, 3, 0.18)
    t = np.clip((c.y - s * 0.1) / (s * 0.85), 0, 1)[..., None]
    c.layer(cov(d), hexc(col_top) * (1 - t) + hexc(col_bot) * t)
    if gloss:
        dg = np.hypot((c.x - s * 0.36) / (s * 0.1), (c.y - s * 0.38) / (s * 0.065)) - 1
        c.layer(cov(dg * 6) * 0.6, np.ones(3))
    c.save(name)


def icon_arrow():
    s = 128
    c = Canvas(s, s)
    col = hexc("#7B4B4B")
    w = s * 0.055
    d = np.minimum.reduce([
        sd_segment(c.x, c.y, s * 0.3, s / 2, s * 0.72, s / 2, w),
        sd_segment(c.x, c.y, s * 0.3, s / 2, s * 0.48, s * 0.32, w),
        sd_segment(c.x, c.y, s * 0.3, s / 2, s * 0.48, s * 0.68, w)])
    c.layer(cov(d), col)
    c.save("icon_back.png")


def icon_gear():
    s = 128
    c = Canvas(s, s)
    col = hexc("#7B4B4B")
    ang = np.arctan2(c.y - s / 2, c.x - s / 2)
    rr = np.hypot(c.x - s / 2, c.y - s / 2)
    teeth = s * 0.3 + s * 0.065 * np.clip(np.cos(ang * 8) * 2.2, -1, 1)
    d = rr - teeth
    d = np.maximum(d, -(rr - s * 0.11))
    c.layer(cov(d), col)
    c.save("icon_gear.png")


def icon_lock():
    s = 96
    c = Canvas(s, s)
    col = hexc("#8A5A5A")
    body = sd_rrect(c.x, c.y, s / 2, s * 0.64, s * 0.3, s * 0.23, s * 0.08)
    ring = np.abs(np.hypot(c.x - s / 2, c.y - s * 0.4) - s * 0.17) - s * 0.055
    ring = np.maximum(ring, c.y - s * 0.45)
    shaft = np.minimum(sd_segment(c.x, c.y, s / 2 - s * 0.17, s * 0.4, s / 2 - s * 0.17, s * 0.5, s * 0.055),
                       sd_segment(c.x, c.y, s / 2 + s * 0.17, s * 0.4, s / 2 + s * 0.17, s * 0.5, s * 0.055))
    d = np.minimum.reduce([body, ring, shaft])
    hole = sd_circle(c.x, c.y, s / 2, s * 0.62, s * 0.055)
    d = np.maximum(d, -hole)
    c.layer(cov(d), col)
    c.save("icon_lock.png")


def icon_clock():
    s = 96
    c = Canvas(s, s)
    gold = hexc("#FFC23D")
    d = sd_circle(c.x, c.y, s / 2, s * 0.56, s * 0.34)
    knob = sd_rrect(c.x, c.y, s / 2, s * 0.14, s * 0.08, s * 0.06, s * 0.03)
    c.layer(cov(np.minimum(d, knob)), hexc("#C9861A"))
    c.layer(cov(sd_circle(c.x, c.y, s / 2, s * 0.56, s * 0.27)), np.array([1, 0.98, 0.93]))
    hands = np.minimum(sd_segment(c.x, c.y, s / 2, s * 0.56, s / 2, s * 0.38, s * 0.035),
                       sd_segment(c.x, c.y, s / 2, s * 0.56, s * 0.64, s * 0.62, s * 0.035))
    c.layer(cov(hands), hexc("#7B4B4B"))
    _ = gold
    c.save("icon_clock.png")


def background():
    w, h = 540, 960
    c = Canvas(w, h)
    t = (c.y / h)[..., None]
    c.layer(np.ones_like(c.x), hexc("#FFF7F0") * (1 - t) + hexc("#F6E4D6") * t)
    rnd = random.Random(7)
    paw = hexc("#E9CDB8")
    for i in range(26):
        px, py = rnd.uniform(0, w), rnd.uniform(0, h)
        sc = rnd.uniform(14, 24)
        rot = rnd.uniform(-0.6, 0.6)
        cs, sn = math.cos(rot), math.sin(rot)

        def pt(dx, dy):
            return px + (dx * cs - dy * sn) * sc, py + (dx * sn + dy * cs) * sc
        pads = [sd_rrect(c.x, c.y, *pt(0, 0.35), 0.62 * sc, 0.5 * sc, 0.45 * sc)]
        for dx, dy in ((-0.85, -0.45), (-0.3, -0.95), (0.3, -0.95), (0.85, -0.45)):
            cx2, cy2 = pt(dx, dy)
            pads.append(sd_circle(c.x, c.y, cx2, cy2, 0.27 * sc))
        c.layer(cov(np.minimum.reduce(pads)) * 0.35, paw)
    c.save("bg.png")


def sparkle():
    s = 64
    c = Canvas(s, s)
    x = np.abs(c.x - s / 2) / (s / 2)
    y = np.abs(c.y - s / 2) / (s / 2)
    star = np.clip(1 - (np.sqrt(x) + np.sqrt(y)) / 0.95, 0, 1)
    glow = np.clip(1 - np.hypot(x, y) * 1.6, 0, 1) ** 2
    c.layer(np.clip(star * 3 + glow * 0.6, 0, 1), np.array([1, 0.97, 0.8]))
    c.save("sparkle.png")


def confetti():
    c = Canvas(24, 16)
    d = sd_rrect(c.x, c.y, 12, 8, 10, 6, 3)
    c.layer(cov(d), np.ones(3))
    c.layer(cov(sd_rrect(c.x, c.y, 12, 5.5, 8, 2, 1.5)) * 0.35, np.ones(3))
    c.save("confetti.png")


def _noise1d(rng, n=64):
    vals = rng.uniform(-1, 1, n + 1)
    return lambda x: np.interp(np.mod(x, n), np.arange(n + 1), vals)


def brush_stroke(name, p0, p1, seed, s=192):
    """One painted brush stroke: pressed rounded start, tapering dry tail, rough edges, bristle streaks."""
    rng = np.random.default_rng(seed)
    c = Canvas(s, s)
    ax, ay = p0[0] * s, p0[1] * s
    bx, by = p1[0] * s, p1[1] * s
    L = math.hypot(bx - ax, by - ay)
    tx, ty = (bx - ax) / L, (by - ay) / L
    nx, ny = -ty, tx
    px, py = c.x - ax, c.y - ay
    u = (px * tx + py * ty) / L                       # 0 at start .. 1 at end
    bow = rng.uniform(-0.035, 0.035) * s
    v = px * nx + py * ny - bow * np.sin(np.clip(u, 0, 1) * math.pi)   # signed distance across
    W = s * rng.uniform(0.075, 0.085)
    uc = np.clip(u, 0, 1)
    width = W * (0.72 + 0.28 * np.sin(np.minimum(uc * 1.6, 1) * math.pi * 0.5)) * (1 - 0.62 * uc ** 1.7)
    edge_l, edge_r = _noise1d(rng), _noise1d(rng)
    rough = np.where(v > 0, edge_l(uc * 38), edge_r(uc * 38)) * W * 0.09
    d_side = np.abs(v) - (width + rough)
    # rounded cap at the start, ragged tail at the end
    d_start = -(u * L) - 0.0
    cap = np.hypot(np.minimum(u * L, 0), v) - width
    d = np.where(u < 0, cap, np.maximum(d_side, (u - 1) * L - W * 0.2 * (1 + _noise1d(rng)(v / W * 3))))
    _ = d_start
    a = cov(d)
    # bristle streaks: dry gaps along the stroke, stronger towards the tail
    k = v / np.maximum(width, 1e-3)
    streak = np.maximum(0, np.sin(k * rng.uniform(9, 12) + _noise1d(rng)(k * 4) * 2.0)) ** 6
    dry = np.clip((uc - 0.45) / 0.55, 0, 1) ** 1.3
    a = a * (1 - streak * (0.12 + 0.75 * dry))
    # paint density: slightly heavier at the pressed start
    shade = 0.94 + 0.06 * (1 - uc)
    c.layer(a, np.dstack([shade] * 3))
    c.save(name)


def brush_x():
    for i in range(3):
        j = (i - 1) * 0.02
        brush_stroke("x_brush_a%d.png" % i, (0.24 + j, 0.22), (0.78, 0.8 - j), 100 + i)
        brush_stroke("x_brush_b%d.png" % i, (0.77, 0.23 - j), (0.23 + j, 0.79), 200 + i)


def music_notes():
    s = 128
    for name, beamed in (("note1.png", False), ("note2.png", True)):
        c = Canvas(s, s)
        heads = [(0.36, 0.76)] + ([(0.76, 0.66)] if beamed else [])
        d = None
        for hx, hy in heads:
            x = (c.x - hx * s) / (s * 0.13)
            y = (c.y - hy * s) / (s * 0.095)
            cs, sn = math.cos(-0.45), math.sin(-0.45)
            xr, yr = x * cs - y * sn, x * sn + y * cs
            dh = (np.hypot(xr, yr) - 1) * s * 0.095
            stem = sd_segment(c.x, c.y, hx * s + s * 0.115, hy * s, hx * s + s * 0.115, (hy - 0.55) * s, s * 0.03)
            dd = np.minimum(dh, stem)
            d = dd if d is None else np.minimum(d, dd)
        if beamed:
            beam = sd_segment(c.x, c.y, 0.475 * s, 0.21 * s, 0.875 * s, 0.11 * s, s * 0.05)
            d = np.minimum(d, beam)
        else:
            flag = sd_segment(c.x, c.y, 0.475 * s, 0.21 * s, 0.66 * s, 0.42 * s, s * 0.035)
            d = np.minimum(d, flag)
        c.shadow(d, 3, 3, 0.25, (0.3, 0.15, 0.0))
        c.layer(cov(d), np.ones(3))
        c.save(name)


if __name__ == "__main__":
    brush_x()
    music_notes()
    confetti()
    meta = {}
    buttons = {
        "orange": "#FF9F1C", "blue": "#5B8DEF", "purple": "#A47BEA", "green": "#38C063",
        "gray": "#BBA79C", "red": "#F25C5C",
    }
    for k, v in buttons.items():
        meta["btn_" + k] = candy("btn_%s.png" % k, 240, 180, 62, v, lip=14, gloss=0.42)
    meta["panel_white"] = candy("panel_white.png", 160, 160, 34, "#FFFFFF", lip=7, gloss=0.0, pad=22, shadow=0.16, rim=False)
    meta["panel_cream"] = candy("panel_cream.png", 140, 140, 28, "#FFF8F1", lip=6, gloss=0.0, pad=14, shadow=0.12, rim=False)
    meta["pill_brown"] = candy("pill_brown.png", 200, 120, 40, "#8C5A42", lip=6, gloss=0.25, pad=12, shadow=0.2)
    meta["pill_green"] = candy("pill_green.png", 160, 90, 30, "#3CBF5E", lip=5, gloss=0.3, pad=8, shadow=0.15)
    meta["pill_tan"] = candy("pill_tan.png", 160, 90, 30, "#D9BCA9", lip=5, gloss=0.25, pad=8, shadow=0.12)
    meta["ped_gold"] = candy("ped_gold.png", 200, 200, 44, "#FFC83A", lip=16, gloss=0.35, pad=16, shadow=0.25)
    meta["ped_blue"] = candy("ped_blue.png", 200, 200, 44, "#8DB5F4", lip=16, gloss=0.35, pad=16, shadow=0.25)
    meta["ped_orange"] = candy("ped_orange.png", 200, 200, 44, "#FF9E5A", lip=16, gloss=0.35, pad=16, shadow=0.25)
    tile()
    xmark()
    xmark_flat()
    soft_shadow()
    circle_button()
    badge()
    heart("heart.png", "#FF8FA3", "#F0566F")
    heart("heart_empty.png", "#FBD3DA", "#F4B5C0", gloss=False)
    icon_arrow()
    icon_gear()
    icon_lock()
    icon_clock()
    background()
    sparkle()
    with open(os.path.join(OUT, "README.txt"), "w") as f:
        f.write("Generated by tools/make_ui.py - edit the script, not these files.\n")
        for k, v in meta.items():
            f.write("%s pad=%d lip=%d r=%d\n" % (k, v["pad"], v["lip"], v["r"]))
