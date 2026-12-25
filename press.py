"""Flat ink, foil and a little winter theatre. Coordinates in a 1280 x 720 print."""

from contextlib import contextmanager
from functools import lru_cache
from math import atan2, cos, pi, sin, tau

import cairo as ca
import cv2
import numpy as np

from sound import TMP, load

cv2.setNumThreads(1)
INK = "102D36"
PINE = "125058"
FIR = "117569"
MINT = "80C9B4"
ICE = "B8E1D2"
CREAM = "FFF4D7"
PAPER = "F5E5C1"
WHITE = "FFFBEA"
GOLD = "F5B936"
BUTTER = "FFE18A"
RUST = "B56324"
RED = "DE392C"
BRICK = "AB2725"
ROSE = "F77B52"
SKY = "439B99"
DARK = "0C414B"
SLAB = "Cooper"
BOLD = "Rubik"
SERIF = "Georgia"
FANCY = "Brush Script MT"
NUM = "Cooper"
c = None
t = beat = bass = voice = treble = hit = 0.0
S = 1


def sat(x):
    return max(0, min(1, x))


def smooth(x):
    return sat(x) ** 2 * (3 - 2 * sat(x))


def ease(a, b):
    return smooth((t - a) / (b - a))


def mix(a, b, u):
    return a + (b - a) * u


def bump(a, d=0.45):
    return sin(pi * sat((t - a) / d)) ** 2


def spring(x):
    x = sat(x)
    return 1 - (1 - x) ** 3 * cos(x * 5)


def pop(a, d=0.44):
    return max(0.001, spring((t - a) / d))


@lru_cache(None)
def rgb(col):
    return tuple(b / 255 for b in bytes.fromhex(col))


def source(v):
    if isinstance(v, str):
        c.set_source_rgb(*rgb(v))
    elif isinstance(v, tuple):
        c.set_source_rgba(*rgb(v[0]), sat(v[1]))
    else:
        c.set_source(v)


@contextmanager
def at(x=0, y=0, s=1, r=0, sy=None):
    c.save()
    c.translate(x, y)
    if r:
        c.rotate(r)
    c.scale(s, s if sy is None else sy)
    yield
    c.restore()


def finish(fill, edge=None, w=3):
    if fill:
        source(fill)
        if edge:
            c.fill_preserve()
        else:
            c.fill()
    if edge:
        source(edge)
        c.set_line_width(w)
        c.stroke()


def path(p, col=None, edge=None, w=3, close=True):
    c.new_path()
    c.move_to(*p[0])
    for a in p[1:]:
        if len(a) == 2:
            c.line_to(*a)
        else:
            c.curve_to(*a)
    if close:
        c.close_path()
    finish(col, edge, w)


def line(p, col=INK, w=3):
    path(p, None, col, w, False)


def box(x, y, w, h, col, edge=None, b=3, r=0):
    c.new_path()
    if r:
        r = min(w / 2, h / 2, r)
        for i, (a, d) in enumerate(
            ((x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r))
        ):
            c.arc(a, d, r, (i - 1) * pi / 2, i * pi / 2)
        c.close_path()
    else:
        c.rectangle(x, y, w, h)
    finish(col, edge, b)


def disk(x, y, r, col, edge=None, w=3):
    c.new_path()
    c.arc(x, y, r, 0, tau)
    finish(col, edge, w)


def oval(x, y, rx, ry, col, edge=None, w=3):
    with at(x, y, rx, 0, max(ry, 0.001)):
        c.arc(0, 0, 1, 0, tau)
    finish(col, edge, w)


def arc(x, y, r, a, b, col, w=3):
    c.new_path()
    c.arc(x, y, r, a, b)
    finish(None, col, w)


def radial(x, y, r, k=6, a=0):
    return [(x + r * cos(a + i * tau / k), y + r * sin(a + i * tau / k)) for i in range(k)]


def star(x, y, r, col=GOLD, a=0, k=4, ratio=0.24):
    path(
        [
            (x + rr * cos(a + i * pi / k), y + rr * sin(a + i * pi / k))
            for i in range(2 * k)
            for rr in [r if i % 2 == 0 else r * ratio]
        ],
        col,
    )


def arrow(a, b, col=INK, w=5):
    line([a, b], col, w)
    with at(*b, w / 4, atan2(b[1] - a[1], b[0] - a[0])):
        path([(4, 0), (-11, -8), (-11, 8)], col)


@lru_cache(None)
def dots(col=INK, alpha=0.37, size=6, r=0.277):
    n = 40
    surface = ca.ImageSurface(ca.FORMAT_ARGB32, n, n)
    ctx = ca.Context(surface)
    ctx.set_source_rgba(*rgb(col), alpha)
    for x, y in [(10, 10), (30, 30)]:
        ctx.arc(x, y, r * 20, 0, tau)
        ctx.fill()
    p = ca.SurfacePattern(surface)
    p.set_extend(ca.EXTEND_REPEAT)
    p.set_matrix(ca.Matrix(xx=20 / size, yy=20 / size))
    p.set_filter(ca.FILTER_BILINEAR)
    return p


def foil(x, y, r, sweep=0):
    grad = ca.LinearGradient(x - r, y - 0.35 * r, x + r, y + 0.35 * r)
    for u, col in [
        (0, RUST),
        (0.09, GOLD),
        (0.21, BUTTER),
        (0.33, WHITE),
        (0.37, GOLD),
        (0.61, RUST),
        (0.7, GOLD),
        (0.82, WHITE),
        (0.89, BUTTER),
        (1, GOLD),
    ]:
        grad.add_color_stop_rgb(u + 0.055 * sin(beat * 0.72 + sweep) * sin(pi * u), *rgb(col))
    return grad


@lru_cache(8192)
def letterform(string, font):
    cc = ca.Context(ca.RecordingSurface(ca.CONTENT_ALPHA, None))
    cc.select_font_face(
        font,
        ca.FONT_SLANT_NORMAL,
        ca.FONT_WEIGHT_BOLD if font in (BOLD, SERIF, "Arial") else ca.FONT_WEIGHT_NORMAL,
    )
    cc.set_font_size(120)
    cc.move_to(0, 0)
    cc.text_path(string)
    return cc.copy_path(), cc.path_extents()


def label(x, y, string, h, col=INK, limit=1200, font=BOLD, shadow=None, edge=None, b=2, slant=0):
    p, (x0, y0, x1, y1) = letterform(string, font)
    scale = min(h / (y1 - y0), limit / (x1 - x0))
    with at(x, y, scale, slant):
        c.translate(-(x0 + x1) / 2, -(y0 + y1) / 2)
        if shadow:
            with at(2 / scale, 3 / scale):
                c.append_path(p)
                finish(shadow)
        c.append_path(p)
        finish(col, edge, b / scale)


def flag(x, y, s, w, col=RED, h=50, sz=25):
    with at(x, y):
        for d in (-1, 1):
            with at(d * w / 2, 0, d, 0, 1):
                path(
                    [(-22, -9), (28, -9), (17, 10), (30, h / 2 + 14), (-17, h / 2 + 14)],
                    BRICK if col == RED else INK,
                )
                path([(-17, h / 2), (-17, h / 2 + 14), (0, h / 2)], INK)
        box(-w / 2, -h / 2, w, h, col)
        label(0, 0, s, sz, WHITE, w - 24)


def pine(x, y, scale, angle=0, col=FIR):
    with at(x, y, scale, angle):
        line([(0, 0), (44, -6, 91, 3, 128, 0)], col, 4)
        for i in range(14):
            u = i * 8 + 3
            h = 1 - i / 18
            for d in (-1, 1):
                path([(u - 5, 0), (u + 18, d * (19 + 7 * sin(i)) * h), (u + 9, 0)], col)
        for i in (3, 8, 11):
            disk(i * 8, -6, 5, RED)


def holly(x, y, s=1, r=0):
    with at(x, y, s, r):
        for a in (-0.85, 0.23):
            with at(0, 0, 1, a):
                path(
                    [
                        (0, 0),
                        (14, -3, 14, -10, 14, -17),
                        (29, -8, 34, -17, 37, -23),
                        (40, -13, 49, -9, 63, -10),
                        (53, -4, 47, 3, 46, 15),
                        (37, 10, 29, 16, 27, 20),
                        (23, 11, 9, 8, 0, 0),
                    ],
                    FIR,
                    INK,
                    2,
                )
                line([(1, 0), (24, 0, 39, -6, 52, -7)], ICE, 2)
        for a, b in [(-4, -8), (11, -3), (0, 9)]:
            disk(a, b, 10, RED, BRICK, 1.5)
            disk(a - 3, b - 4, 2.6, WHITE)


def flake(x, y, r, col, rot=0):
    with at(x, y, r / 40, rot):
        for i in range(6):
            line([(0, 0), (40, 0)], col, 3)
            line([(34, 10), (24, 0), (34, -10)], col, 3)
            c.rotate(pi / 3)


def tree(x, y, h, col=FIR, snow=True):
    with at(x, y, h / 200):
        box(-4, -60, 8, 60, col)
        for j in range(3):
            w = 57 - 12 * j
            v = -19 - 45 * j
            path([(-w, v), (0, v - 91), (w, v)], col)
            path([(0, v - 91), (w, v), (0, v)], dots(INK, 0.39, 6))
            if snow:
                path(
                    [
                        (0, v - 92),
                        (-w * 0.55, v - 41),
                        (-6, v - 52),
                        (0, v - 47),
                        (9, v - 56),
                        (w * 0.48, v - 48),
                    ],
                    CREAM,
                )


def chalet(x, y, s, col):
    with at(x, y, s):
        box(-53, -60, 106, 60, col)
        box(25, -106, 12, 45, col)
        path([(-61, -58), (-6, -116), (64, -58)], col)
        line([(-63, -56), (-6, -116), (63, -57)], CREAM, 9)
        box(-10, -34, 22, 34, INK)
        for a in (-34, 31):
            box(a - 8, -43, 16, 18, BUTTER)
            line([(a, -44), (a, -25)], col, 2)
        disk(-5, -76, 9, BUTTER)


def surface(w=1280, h=720):
    return ca.ImageSurface(ca.FORMAT_RGB24, int(w * S), int(h * S))


def context(sur):
    k = ca.Context(sur)
    k.scale(S, S)
    k.set_line_cap(ca.LINE_CAP_ROUND)
    k.set_line_join(ca.LINE_JOIN_ROUND)
    return k


@lru_cache(7)
def backdrop(mode, scale):
    global c
    old = c
    sur = surface()
    c = context(sur)
    night = mode in ("night", "dusk")
    col = dict(day=ICE, night=DARK, dusk=INK, blush="F2BB8A", paper=PAPER, blue=SKY)[mode]
    box(0, 0, 1280, 720, col)
    # Dithered mountains, off-register plate behind the snow.
    if mode != "paper":
        disk(1060, 148, 94, BUTTER if night else CREAM)
        disk(1074, 150, 92, dots(RUST, 0.31, 5))
        disk(1055, 141, 85, CREAM if night else WHITE)
    rng = np.random.default_rng(41)
    for k in range(54):
        x, y = rng.integers(0, 1280), rng.integers(0, 420)
        if k % 4:
            disk(x, y, rng.uniform(1, 3), (CREAM, 0.62))
        else:
            star(x, y, rng.uniform(6, 18), (WHITE, 0.75) if night else (GOLD, 0.7))
    for i, peak in enumerate((100, 380, 790, 1150)):
        top = (268, 371, 369, 245)[i]
        w = (350, 314, 427, 376)[i]
        p = [(peak - w, 532), (peak, top), (peak + w, 532)]
        path(p, (MINT, 0.14 if night else 0.29))
        path(p, dots(MINT if night else FIR, 0.42 if night else 0.22, 5.2))
        path(
            [
                (peak, top),
                (peak + w * 0.24, mix(top, 532, 0.24)),
                (peak + 16, top + 41),
                (peak, top + 66),
                (peak - 20, top + 48),
                (peak - w * 0.29, mix(top, 532, 0.29)),
            ],
            (WHITE, 0.4),
        )
    ridge = [
        (-10, 419),
        (188, 376, 429, 549, 698, 490),
        (997, 428, 1043, 353, 1290, 427),
        (1290, 720),
        (-10, 720),
    ]
    path(ridge, PINE if night else MINT)
    path(ridge, dots(INK, 0.24, 5))
    for i in range(36):
        x = -15 + i * 38
        y = 490 - 49 * cos(x / 180)
        tree(x, y, int(rng.uniform(48, 136)), PINE if night else SKY, False)
    for i, x in enumerate([43, 185, 332, 967, 1120, 1230]):
        chalet(x, 492 + 32 * sin(i), (0.75, 0.56, 0.42, 0.54, 0.81, 0.5)[i], (FIR, RED, PINE)[i % 3])
    path(
        [
            (-10, 469),
            (330, 408, 502, 576, 823, 505),
            (1035, 457, 1177, 458, 1290, 446),
            (1290, 720),
            (-10, 720),
        ],
        ICE,
    )
    for x, y, h in [
        (2, 541, 297),
        (89, 530, 189),
        (1232, 533, 251),
        (1288, 550, 347),
        (1145, 526, 111),
    ]:
        tree(x, y, h, INK if night else FIR)
    path(
        [
            (0, 523),
            (266, 479, 371, 572, 661, 535),
            (897, 505, 1114, 480, 1280, 527),
            (1280, 720),
            (0, 720),
        ],
        CREAM,
    )
    path(
        [
            (0, 554),
            (302, 493, 454, 606, 866, 548),
            (1033, 526, 1169, 534, 1280, 515),
            (1280, 720),
            (0, 720),
        ],
        dots(FIR, 0.27, 4),
    )
    path([(0, 563), (440, 524, 739, 608, 1280, 535), (1280, 720), (0, 720)], WHITE)
    for d in (1, -1):
        with at(0 if d == 1 else 1280, 4, d, 0, 1):
            pine(-27, 13, 1.74, 0.12, PINE if not night else FIR)
            pine(-10, -22, 1.49, 1.16, FIR)
            pine(0, 0, 1.38, 0.61, INK)
            holly(77, 56, 1.1, 1.35)
            pine(-20, 708, 1.8, -0.2)
            pine(-20, 705, 1.35, -0.81, INK)
            holly(72, 671, 1.17, -0.29)
    c = old
    return sur


def sky(mode):
    c.save()
    c.identity_matrix()
    c.set_source_surface(backdrop(mode, S))
    c.paint()
    c.restore()
    for i in range(68):
        x = (i * 461.25 + 13 * t + 14 * sin(t * 0.59 + i)) % 1320 - 20
        y = (i * 73.17 + (13 + (i % 7) * 5) * t) % 585 - 35
        if i % 11:
            disk(x, y, 1 + i % 4 * 0.63, (WHITE, 0.83))
        else:
            flake(x, y, 12 + 4 * sin(i), (WHITE, 0.73), i + t * 0.14)


@lru_cache(2)
def grain(width):
    rng = np.random.default_rng(20261225)
    h = width * 9 // 16
    fine = rng.normal(0, 4.4, (h, width))
    for k, w in [(3, 3.1), (14, 1.9), (70, 1.6)]:
        fine += cv2.resize(
            rng.normal(0, w, (h // k, width // k)), (width, h), interpolation=cv2.INTER_CUBIC
        )
    for _ in range(width * 2):
        x, y = rng.integers(width), rng.integers(h)
        cv2.line(
            fine,
            (x, y),
            (x + int(rng.normal(0, 2)), y + int(rng.normal(0, 1))),
            float(rng.normal(0, 22)),
        )
    return cv2.cvtColor(np.clip(fine + 128, 0, 255).astype("uint8"), cv2.COLOR_GRAY2BGRA)


def robin(x, y, s=1, angle=0, flap=0, sing=1, baton=False, look=1, hop=0):
    """A redbreast, local footprint x = -182..158, feet at +142."""
    blink = sat(1 - abs((t + 0.15) % 3.72 - 1.7) * 10)
    with at(x, y, s * look, angle, s):
        for i in (-1, 1):
            with at(i * 32, 73, 1, hop * i * 0.44):
                line([(0, 0), (-4, 67), (22, 67)], INK, 7)
                line([(-13, 67), (-4, 67), (9, 59)], INK, 5)
        with at(0, -5 * bass, 1 + 0.018 * bass, -0.026 * sin(t * 2.6), 1 - 0.025 * bass):
            # Cut feathers, cream belly, scarlet bib and cheek.
            with at(-68, 48, 1, 0.17 * sin(t * 3.1) - 0.13 * flap):
                path(
                    [(5, -8), (-108, -68), (-117, -38), (-80, -18), (-120, -22), (-122, 1), (-13, 24)],
                    INK,
                )
                line([(-96, -44), (-32, -11)], MINT, 4)
            body = [
                (-101, 27),
                (-110, -63, -54, -133, 36, -112),
                (103, -100, 107, -41, 106, 14),
                (105, 98, 24, 118, -35, 92),
                (-71, 76, -90, 60, -101, 27),
            ]
            path(body, CREAM, INK, 6)
            c.save()
            path(body)
            c.clip()
            disk(-63, -40, 116, PINE)
            disk(-71, -39, 117, dots(INK, 0.63, 5.3, 0.34))
            oval(55, -29, 95, 105, RED)
            oval(81, -38, 76, 80, ROSE)
            oval(68, -38, 83, 90, RED)
            path(
                [(-119, 15), (10, 122, 74, 53, 125, -6), (125, 133), (-125, 133)],
                dots(BRICK, 0.52, 5.3),
            )
            c.restore()
            with at(97, -40, 1, 0.04):
                gap = 0.035 + sing * (voice * 0.49 + hit * 0.11)
                with at(0, 5, 1, gap):
                    path([(0, -4), (42, 2), (4, 18)], GOLD, INK, 3)
                with at(0, 3, 1, -gap * 0.61):
                    path([(-3, 1), (6, -21, 32, -10, 53, -1)], BUTTER, INK, 3)
            if blink > 0.7:
                arc(53, -58, 16, pi * 1.12, pi * 1.9, INK, 6)
            else:
                oval(53, -59, 22, 26 * (1 - blink), CREAM)
                oval(58, -58, 14, 19 * (1 - blink), INK)
                disk(63, -65, 4.5, WHITE)
            for i in range(3):
                line([(41 + i * 10, -21), (46 + i * 10, -28)], BRICK, 3.2)
            # Knitted cap with separate printed underside, pompom on a spring.
            with at(0, -93, 1, 0.11 + 0.04 * sin(beat * 1.7)):
                path(
                    [
                        (-92, 7),
                        (-83, -98, -151, -72, -138, -28),
                        (-159, -94, -71, -157, 11, -94),
                        (48, -67, 58, -40, 78, -10),
                    ],
                    RED,
                    INK,
                    5,
                )
                path(
                    [(-90, 11), (-79, -83, -85, -81, -115, -84), (-40, -105, -33, -49, -28, -6)],
                    dots(BRICK, 0.85, 5, 0.37),
                )
                line([(-75, -86), (-55, -102, -10, -83, 5, -65)], ROSE, 7)
                path(
                    [
                        (-95, -6),
                        (-89, -32, 39, -45, 80, -22),
                        (89, -13, 89, 3, 78, 12),
                        (34, 1, -45, 6, -80, 23),
                        (-94, 25, -100, 3, -95, -6),
                    ],
                    WHITE,
                    INK,
                    4,
                )
                for i in range(10):
                    line(
                        [
                            (-78 + 16 * i, 9 - 13 * sin(i * 0.27)),
                            (-81 + i * 16, -3 - 13 * sin(i * 0.27)),
                        ],
                        PAPER,
                        5,
                    )
                disk(-139, -28 + 7 * sin(t * 4), 21, WHITE, INK, 3)
                disk(-144, -19 + 7 * sin(t * 4), 17, dots(RUST, 0.49, 4))
                holly(-57, -12, 0.65, -0.9)
            with at(-72, 13, 1, 0.14 * sin(t * 5)):
                path(
                    [
                        (0, 0),
                        (-49, 11, -59, -28, -96, -24),
                        (-88, -1),
                        (-102, 10),
                        (-45, 19, -43, 49, 6, 25),
                    ],
                    FIR,
                    INK,
                    3,
                )
                line([(-74, -20), (-79, 9)], CREAM, 7)
            path(
                [(-100, -2), (-35, -4, 8, 40, 97, 1), (94, 22), (40, 72, -51, 29, -99, 24)], FIR, INK, 4
            )
            for i in range(8):
                xx = -83 + i * 23
                yy = 6 + 13 * sin((i - 1) * 0.45)
                line([(xx, yy), (xx - 4, yy + 17)], ICE, 6)
            with at(-65, 17, 1, -0.16 - flap * 1.1):
                if baton:
                    line([(81, 34), (236, 65)], INK, 7)
                    line([(121, 42), (235, 65)], BUTTER, 3)
                    star(236, 65, 16 + 8 * treble, GOLD)
                path(
                    [
                        (-12, 0),
                        (17, -28, 45, 15, 104, 25),
                        (93, 42, 81, 48, 68, 47),
                        (70, 59, 52, 64, 41, 58),
                        (40, 66, 27, 70, 9, 58),
                        (-16, 43, -28, 13, -12, 0),
                    ],
                    INK,
                )
                path([(2, 3), (21, -3, 41, 24, 74, 29), (39, 36, 12, 19, 2, 3)], FIR)
                for i in range(3):
                    line([(8 + 16 * i, 27 + i * 5), (15 + i * 16, 34 + i * 5)], ICE, 3)


def bell(x, y, s=1, angle=0, wings=True):
    with at(x, y, s, angle):
        if wings:
            for d in (-1, 1):
                with at(35 * d, -16, d, -d * (0.32 + 0.34 * sin(24 * t + x * 0.02)), 1):
                    path([(0, 0), (78, -108, 112, -14, 28, 0), (84, 8, 68, 49, 4, 13)], WHITE, INK, 3)
                    line([(3, 6), (27, -9, 50, -14, 61, -30)], MINT, 4)
        disk(0, -57, 13, GOLD, INK, 4)
        disk(0, -57, 6, INK)
        with at(0, 21, 1, 0.4 * sin(t * 9)):
            line([(0, 0), (0, 42)], INK, 6)
            disk(0, 41, 13, RED, INK, 4)
        body = [(-63, 42), (-39, 14, -57, -49, 0, -51), (57, -49, 39, 14, 63, 42)]
        path(body, foil(0, -8, 62), INK, 5)
        path(
            [(-43, 16), (-48, -9, -34, -37, -14, -42), (-28, -9, -11, 15, 14, 33), (-50, 34)],
            dots(RUST, 0.62, 4.5),
        )
        label(0, -5, "Ω", 45, INK, 66, SERIF)
        box(-66, 32, 132, 18, GOLD, INK, 4, 8)
        line([(-56, 38), (49, 38)], BUTTER, 4)
        star(35, -26, 6 + treble * 11, WHITE)


def comb(x, y, r, col=CREAM, edge=INK):
    p = radial(x, y, r, 6, pi / 6)
    path([(a + 3, b + 5) for a, b in p], (PINE, 0.5))
    path(p, col, edge, 3)
    path(radial(x, y, r * 0.85, 6, pi / 6), None, RUST if col == CREAM else INK, 2)


def gear(x, y, r, angle=0, col=FIR):
    with at(x, y, r / 60, angle):
        for i in range(10):
            box(-9, -61, 18, 22, col)
            c.rotate(tau / 10)
        disk(0, 0, 48, col)
        disk(0, 0, 30, BUTTER)
        path(radial(0, 0, 18, 6), INK)


def gem(x, y, r, index, col=INK):
    with at(x, y, r / 40):
        if index == 1:
            path(radial(0, 0, 38, 6, pi / 6), None, col, 4)
            label(0, 0, "Ω", 32, col, 42, SERIF)
        if index == 2:
            gear(0, 0, 37, t * 0.5, col)
        if index == 3:
            path(
                [(-30, -26), (0, -37), (30, -26), (30, 9, 25, 23, 0, 38), (-25, 23, -30, 9, -30, -26)],
                col,
            )
            line([(-14, -2), (-4, 9), (15, -12)], BUTTER, 6)
        if index == 4:
            p = radial(0, 0, 31, 3, -pi / 2)
            path(p, None, col, 6)
            for a, b in p:
                disk(a, b, 10, col)
        if index == 5:
            for j in range(3):
                path(
                    [(-34, j * 17 - 9), (0, j * 17 - 25), (34, j * 17 - 9), (0, j * 17 + 7)],
                    GOLD if not j else col,
                    CREAM,
                    2,
                )


def rim(x, y, r, i, progress=1):
    if progress < 0.002:
        return
    start = -pi * 0.5
    count = 1 if i < 3 else 12
    grad = foil(x, y, r, i)
    c.save()
    c.set_line_cap(ca.LINE_CAP_BUTT)
    for j in range(count):
        a = start + tau * j / count
        b = start + tau * min(progress, (j + (1 if i < 3 else 0.85)) / count)
        if b <= a or (i == 5 and j in (1, 2)):
            continue
        arc(x + 1.6, y + 2.3, r, a, b, INK, 0.216 * r)
        arc(x, y, r, a, b, RUST, 0.21 * r)
        arc(x, y, r, a, b, grad, 0.173 * r)
        arc(x, y, r * 0.938, a, b, BUTTER, 0.018 * r)
    c.restore()
    if progress > 0.92:
        a = beat * 0.48 + i * 2.4
        if i != 5 or cos(a) < 0 or sin(a) > 0:
            star(x + cos(a) * r, y + sin(a) * r, r * (0.07 + 0.18 * treble), WHITE, a)


def ornament(x, y, r, i, solo=0, progress=1, fill=True, rot=0):
    with at(x, y, 1, rot):
        disk(0, -r * 1.17, r * 0.115, None, RUST, max(2, r * 0.045))
        box(-r * 0.15, -r * 1.19, r * 0.3, r * 0.15, GOLD, INK, 1.4)
        if fill:
            disk(1, 2, r * 0.94, RED if solo else (CREAM if i <= 2 else DARK))
            disk(0, 0, r * 0.83, None, (WHITE, 0.66) if solo or i >= 3 else (RUST, 0.44), 1.4)
            col = CREAM if solo or i >= 3 else INK
            if r > 64:
                gem(0, -r * 0.26, r * 0.4, i, col)
                label(0, r * 0.385, str(i), r * 0.42, col, r * 0.9, NUM)
            else:
                label(0, 0, str(i), r * 0.95, col, r * 1.2, NUM)
        rim(0, 0, r, i, progress)


def thread(points, col=GOLD):
    line(points, INK, 4.6)
    line(points, col, 2.6)


def string(count, active=0, center=640, yy=68):
    for j in range(count):
        i = j + 1
        x = center + (j - (count - 1) * 0.5) * 99
        y = yy + 10 * cos((j - (count - 1) * 0.5) * 0.87)
        a = 0.13 * sin(beat * 1.21 - j * 0.92)
        with at(x, -12, 1, a):
            thread([(0, 0), (0, max(0, y - 20))])
            ornament(0, y + 12, 36 if i == active else 30, i, i == active)
    # string end


@lru_cache(1)
def score():
    words = load(TMP / "type.json")
    typed = {}
    for k, (w, curves) in words.items():
        cc = ca.Context(ca.RecordingSurface(ca.CONTENT_ALPHA, None))
        end = None
        for x, y, *pts in curves:
            if end != [x, y]:
                if end:
                    cc.close_path()
                cc.move_to(x * 100, y * 100)
            cc.curve_to(*(p * 100 for p in pts))
            end = pts[-2:]
        cc.close_path()
        typed[k] = (w, cc.copy_path())
    cues = load("timing/cues.json")["cues"]
    beats = np.array([v["time_s"] for v in load("timing/beat-map.json")["beats"]])
    return typed, cues, beats, np.load(TMP / "motion.npy")


def lyrics():
    typed, cues, _, _ = score()
    for j, q in enumerate(cues):
        if q["show"] <= t < q["hide"]:
            # The snow margin has its own plate, including on transition frames.
            c.save()
            c.rectangle(0, 580, 1280, 140)
            c.clip()
            c.identity_matrix()
            c.set_source_surface(backdrop("day", S))
            c.paint()
            c.restore()
            words = q["words"]
            large = q["text"] == "Five golden rings!"
            widths = [typed[w["text"]][0] for w in words]
            extra = 1.36 if "separator" in q else 0
            length = sum(widths) + 0.63 * (len(words) - 1) + extra
            h = min(53 if large else 42, 967 / length)
            x = (1280 - length * h) / 2
            y = 625
            for word, ww in zip(words, widths):
                a, b = word["start"], word["end"]
                live = a - 1 / 60 <= t < b - 1 / 60
                passed = t >= b - 1 / 60
                col = FIR if passed else INK
                w = ww * h
                if live:
                    col = WHITE
                    box(x - 10, y - 0.75 * h, w + 20, 1.72 * h, BRICK, None, 0, 6)
                    u = sat((t - a + 0.035) / (b - a))
                    line([(x - 5, y + h * 1.07), (x - 5 + (w + 10) * u, y + h * 1.07)], GOLD, 5)
                    star(x - 5 + (w + 10) * u, y + h * 1.07, 9, BUTTER, t * 2)
                with at(x, y, h / 100):
                    c.append_path(typed[word["text"]][1])
                    finish(col)
                x += w + 0.63 * h
                if extra and word is words[0]:
                    line([(x, y + 0.11 * h), (x + 0.79 * h, y + 0.11 * h)], INK, h * 0.145)
                    x += extra * h
            return


def start_frame(n, width):
    global c, S, t, beat, bass, voice, treble, hit
    t = n / 30
    S = width / 1280
    _, _, beats, env = score()
    beat = float(np.interp(t, beats, np.arange(len(beats))))
    bass, voice, treble, hit = env[round(t * 100)].tolist()
    out = surface()
    c = context(out)
    return out


def finish_frame(out, width):
    lyrics()
    out.flush()
    bgra = np.ndarray((width * 9 // 16, width, 4), np.uint8, buffer=out.get_data())
    cv2.addWeighted(bgra, 1, grain(width), 1, -128, dst=bgra)
    return bgra


def cover(ending=False):
    sky("night")
    z = 1 if ending else ease(0.18, 1.46)
    # Tall type and a conductor's spotlight.
    disk(333, 329, 235, (MINT, 0.41))
    disk(333, 329, 234, dots(INK, 0.38, 6))
    rim(333, 329, 233, 5, 1 if ending else ease(0, 1.15))
    for i in range(12):
        a = i * tau / 12 + 0.06 * sin(t * 1.5)
        star(333 + 255 * cos(a), 329 + 251 * sin(a), 9 + treble * 10, BUTTER, a)
    oval(329, 552, 138, 16, (PINE, 0.21))
    with at(327, 370, 1.26):
        robin(
            0,
            -5 * sin(t * 3),
            1,
            0.035 * sin(t * 3),
            0.26 + 0.15 * sin(beat * 1.36),
            0 if ending else 0.8,
            True,
        )
    for i, (word, y, h, col) in enumerate(
        [("Five", 136, 102, CREAM), ("Golden", 272, 110, GOLD), ("Rings", 403, 123, CREAM)]
    ):
        with at(854, y, 1 if ending else pop(0.07 + i * 0.31, 0.85), -0.067):
            with at(4, 5):
                label(0, 0, word, h, RED, 565, SLAB, INK, INK, 5)
            label(0, 0, word, h, col, 565, SLAB, None, INK, 1.6)
    if z:
        with at(860, 512, z, -0.04):
            flag(0, 0, "O M E G A    C H R I S T M A S", 492, RED, 64, 26)
    for i in range(5):
        x = 640 + (i - 2) * 92
        y = 629 + 4 * cos(beat + i)
        ornament(
            x,
            y,
            31 + 4 * bass if ending else 31,
            i + 1,
            ending and bump(218.11 + i * 0.79, 0.77) > 0.48,
            1 if ending else ease(1.45 + i * 0.27, 2.11 + i * 0.27),
        )
    for d in [-1, 1]:
        with at(374 if d == 1 else 906, 636, -d, 0, 1):
            pine(0, 0, 0.95, 0)
    if t > 3.15 and not ending:
        x = 499 + 43 * sin(t * 1.3)
        bell(x, 133 + 32 * cos(beat * 0.91), 0.51 * pop(3.15), 0.21 * sin(beat * 2))
    if ending:
        holly(1128, 487, 1.02, 0.27)


def gift():
    sky("day")
    jump = ease(12.22, 13.78) - ease(14.21, 14.82)
    u = ease(14.81, 16.24)
    v = ease(16.74, 18.32)
    robin(337 + 56 * jump, 360 - 24 * jump, 1.13, 0.085 * jump, 0.28 + 0.15 * sin(beat * 1.65))
    oval(815, 525, 192, 17, (FIR, 0.2))
    with at(816, 427 + 89 * v, 1 - 0.999 * v, 0.07 * jump * sin(t * 11)):
        box(-153, -70, 306, 166, RED, INK, 5)
        box(-148, -20, 296, 110, dots(BRICK, 0.8, 6, 0.33))
        for i in range(5):
            flake(-119 + 61 * i, 31, 22, CREAM, i * 0.89)
        box(-25, -70, 50, 166, GOLD, INK, 3)
        with at(
            -168 * u,
            -77 - 232 * u + 13 * sin(beat * 3) * jump,
            1 - 0.999 * ease(15.45, 16.33),
            -u * 1.02,
        ):
            box(-172, -31, 344, 57, RED, INK, 5)
            box(-27, -31, 54, 57, GOLD, INK, 3)
            for d in (-1, 1):
                with at(0, -27, d, 0, 1):
                    path([(0, 0), (80, -137, 163, -5, 0, 0)], None, GOLD, 18)
            holly(0, -22, 1.1)
    if t > 15.25:
        comb_r = 124 * ease(16.65, 17.73)
        if comb_r:
            comb(804, 304, comb_r)
        bell(
            810 + 13 * sin(5 * t),
            mix(368, 295, ease(15.23, 16.25)) + 12 * sin(3 * t),
            pop(15.24) * 1.06,
            0.18 * sin(t * 6),
        )


def colony():
    sky("day" if t < 33.23 else "blush")
    u = ease(18.45, 21.8)
    gap = ease(24.3, 25.34) - ease(26.64, 30.95)
    solo = ease(32.4, 33.68) - ease(35.48, 37.5)
    cx = 804 - 147 * u - 11 * gap + 84 * solo
    cy = 301 + 16 * sin(t * 1.38)
    r = 124 - 37 * u + 58 * gap + 42 * solo
    robin(
        337 - 153 * u,
        360 + 85 * u,
        1.13 - 0.54 * u,
        0.05 * cos(t * 4),
        0.1 + 0.24 * sin(beat * 1.45),
        1,
        True,
    )
    for k, (x, y) in enumerate(radial(cx, cy, r * 1.83, 6, 0)):
        z = pop(18.83 + k * 0.79, 0.65) * (1 - gap) * (1 - solo * 0.9)
        if z > 0.02:
            with at(x, y, z, 0.045 * sin(beat * 2 + k)):
                comb(0, 0, r * 0.99, CREAM if k % 2 else BUTTER)
                bell(
                    0,
                    -3 + 5 * sin(k + t * 5),
                    r * 0.007 * (1 + 0.15 * max(0, sin(beat * 2 + k))),
                    0.21 * sin(k + beat * 1.4),
                    False,
                )
    comb(cx, cy, r * (1 + 0.045 * bass))
    bell(cx, cy - 3 + 9 * sin(3 * t), r * 0.0087, 0.13 * sin(t * 6))
    if t < 25.10:
        if t > 19.24:
            with at(640, 611, pop(19.24)):
                label(0, 0, "Omega in a hive", 54, PINE, 700, SLAB, GOLD)
    else:
        string(1, 1, 274)
        if t < 29.36:
            rim(cx, cy, r * 1.09, 1, ease(25.29, 27.14))
            for i in range(5):
                star(
                    cx + 211 * cos(0.54 * i - 1),
                    cy + 211 * sin(0.54 * i - 1),
                    17 + 9 * treble,
                    GOLD,
                    beat,
                )
        elif t > 33:
            for i in range(4):
                u = ((t - 33) * 0.6 + i / 4) % 1
                with at(
                    cx + r + u * 185, cy - 160 * u - 50 * sin(pi * u), sin(pi * u) * 0.77 + 0.001, 0.3
                ):
                    disk(0, 0, 13, RED)
                    line([(11, 0), (11, -48), (30, -39)], RED, 7)
        if t > 37:
            robin(1096, 439 - 18 * bass, 0.58, -0.13, 0.23, 1, False, -1)


def wrench(x, y, a):
    with at(x, y, 1, a):
        path(
            [
                (-23, 9),
                (-53, -26, -17, -54, 0, -51),
                (-16, -20),
                (8, -8),
                (31, -36),
                (48, -24, 39, -1, 18, 12),
                (18, 142),
                (21, 184, -18, 176, -17, 148),
            ],
            MINT,
            INK,
            6,
        )
        disk(0, 146, 9, INK)
        line([(-7, 27), (-7, 119)], CREAM, 5)


def revision():
    sky("paper")
    string(2, 2)
    robin(291, 383, 1, 0.06, 0.18 + 0.17 * sin(beat * 1.6), 1, True)
    u = ease(42.28, 43.7)
    v = ease(43.7, 45.46)
    with at(789 - 132 * v, 313, 1 - 0.32 * v):
        disk(0, 0, 171, PINE, INK, 5)
        rim(0, 0, 174, 2)
        p = [(-110, 58), (-107, -55), (-30, -91), (88, -88), (118, 3), (66, 85), (-10, 104)]
        for i in range(6):
            a, b = p[i], p[i + 1]
            if i in [1, 2] and t > 43.22:
                a, b = (p[1], (4, -34)) if i == 1 else ((4, -34), p[3])
            line([a, b], ICE, 6)
            d = (beat * 0.8) % 1
            disk(mix(a[0], b[0], d), mix(a[1], b[1], d), 5 + 4 * treble, GOLD)
        for x, y in p:
            disk(x, y, 10, CREAM, INK, 2)
        if t > 43.22:
            star(4, -34, 24 + 9 * bump(43.22), GOLD)
        gear(68, 75, 63, u * 2, RED)
        gear(119, -8, 38, -u * 3, GOLD)
        bell(-55, 17, 0.75, -0.13, False)
        if t < 44.99:
            with at(68, 75, pop(41.55) * (1 - 0.999 * ease(44.05, 45))):
                wrench(0, 0, -1.88 + 1.47 * u)
    if t < 45.2:
        flag(785, 525, "Flexible self-modification", 493, PINE, 55, 30)
    else:
        with at(981, 307, pop(45.21)):
            line([(-201, -12), (-91, -12)], INK, 5)
            arrow((-170, -12), (-95, -12), RED, 7)
            disk(-192 + 90 * ((beat * 0.45) % 1), -12, 8, GOLD)
            ornament(0, -14, 84, 4)
            flag(0, 130, "STAGE 4", 175, PINE, 47, 24)
        flag(637, 528, "Ben already uses Iter for AI R&D, including stage 4", 894, PINE, 58, 31)


def sled(x, y, s, tilt):
    with at(x, y, s, tilt):
        for k in range(12):
            u = (t * 1.62 + k / 12) % 1
            if u > 0.03:
                star(
                    -191 - 247 * u,
                    33 - 70 * sin(pi * u) + 22 * sin(k * 7),
                    14 * (1 - u) + 1,
                    CREAM,
                    k + t * 4,
                )
        with at(6, 4 * bass):
            line(
                [
                    (-199, 36),
                    (-143, 48),
                    (153, 48),
                    (228, 48, 225, -24, 197, -13),
                    (172, -7, 198, 17, 207, -1),
                ],
                INK,
                16,
            )
            line(
                [
                    (-199, 32),
                    (-143, 44),
                    (153, 44),
                    (228, 44, 225, -28, 197, -17),
                    (172, -11, 198, 13, 207, -5),
                ],
                GOLD,
                8,
            )
        for k in [-123, 115]:
            line([(k, 0), (k, 43)], INK, 11)
        robin(-43, -149, 0.97, 0.045 * sin(t * 5), 0.4 * sin(t * 5), 0)
        path(
            [
                (-210, -100),
                (-135, -42, -69, -34, 65, -47),
                (176, -48, 145, -137, 232, -122),
                (192, -75, 182, 13, 100, 15),
                (-148, 15),
            ],
            RED,
            INK,
            6,
        )
        line([(-189, -79), (-133, -38, -17, -22, 102, -43)], GOLD, 6)
        for j in range(-3, 4):
            star(j * 38, -13, 11, CREAM)
        holly(160, -70, 1.03)
        bell(274, -170 - 29 * sin(t * 5), 0.65, 0.1 * sin(beat * 2))


def flight():
    u = ease(73.1, 75.6)
    sky("night")
    for i in range(13):
        x = 1420 - ((i * 134 + 109 * t) % 1740)
        y = 211 + 63 * sin(i * 12.35 + 1.6 * t)
        star(x, y, 7 + 18 * treble, BUTTER, 0.15 * i)
    for k in range(2):
        for i in range(7):
            x = 1430 - ((i * 330 + t * (151 + 186 * k)) % 2310)
            tree(x, 533, 120 + 95 * k + 28 * sin(i * 11), FIR if k else PINE)
    # Two ski tracks become musical staves during the string climb.
    if t > 72.7:
        for j in range(5):
            line(
                [(0, 434 + j * 14), (322, 170 + j * 14, 786, 550 + j * 14, 1280, 198 + j * 14)],
                (BUTTER, u * 0.82),
                2,
            )
    a = ease(66.03, 68.43)
    b = ease(79.35, 81.61)
    x = mix(-245, 545, a) + 79 * sin(t * 1.6) + 1070 * b
    y = 471 - 112 * u + 28 * sin(beat * 0.96) + 17 * bass
    # Pull back with the rising strings so the cap clears the plate.
    crane = 0.79 * (ease(72.1, 74.3) - 0.76 * ease(76.1, 78.5) + 0.45 * ease(78.5, 79.5))
    sled(
        x + 38 * crane,
        y + 32 * crane,
        1.07 + 0.19 * sin(t * 0.86) - 0.36 * crane,
        -0.1 * u + 0.072 * sin(beat * 1.43),
    )
    string(2, 0, 289 - 68 * crane)
    if t > 68.3 and t < 79.7:
        with at(640, 625, min(pop(68.3), pop(79.7, -0.51))):
            label(0, 0, "Next stop, the sandbox", 49, PINE, 840, SLAB, GOLD)
    # end flight


def refrain(which):
    start, hook = [(49.69, 53.33), (115.24, 118.83), (174.62, 178.23)][which]
    sky(("night", "blue", "dusk")[which])
    lift = ease(start, hook - 0.3)
    take = [
        [57.8, 59.3, 61.34],
        [122.88, 124.91, 126.98, 129.10, 132.58],
        [179.71, 182.26, 184.32, 186.34, 188.47, 191.91],
    ][which]
    active = next((len(take) - i - 1 for i in range(len(take) - 1) if take[i] <= t < take[i + 1]), 0)
    span = 171 + 36 * lift
    voice_y = mix(396, 468, lift)
    size = mix(0.94, 0.535, lift)
    # A catenary opens in response to the choir.
    pts = [(-30, 36)]
    for i in range(5):
        x = 640 + (i - 2) * span
        y = 42 + (1 - (i - 2) ** 2 * 0.25) * 57
        pts.append((x, y))
    pts.append((1310, 36))
    thread(pts)
    for i in range(5):
        x, y = pts[i + 1]
        d = i + 1
        solo = d == active
        onset = hook + [0, 0.205, 0.41, 0.59, 0.79][i]
        known = d <= [2, 4, 5][which]
        extension = pop(onset, 0.42) if t >= onset else 0
        base = 32 + 39 * lift
        r = base + (21 if solo else 0) + 9 * bump(onset, 0.6)
        length = 46 + (57 if solo else 26) * lift + 40 * extension
        a = 0.085 * sin(beat * 1.14 - 0.6 * i) + 0.074 * bump(onset, 0.6)
        if not known and t < onset:
            continue
        with at(x, y, 1, a):
            thread([(0, 0), (0, max(1, length - r * 1.15))])
            ornament(0, length, r, d, solo, 1 if known else ease(onset, onset + 0.26), known)
            if known and onset <= t < onset + 0.45:
                arc(
                    0,
                    length,
                    r * 0.78,
                    -pi / 2,
                    -pi / 2 + ease(onset, onset + 0.38) * tau,
                    (GOLD, 1 - ease(onset + 0.21, onset + 0.45)),
                    6,
                )
            if not known and t >= onset + 0.26:
                disk(0, length, r * 0.84, DARK)
                label(0, length, "?", r, CREAM, r, SLAB)
            if solo:
                for k, (xx, yy) in enumerate(radial(0, length, r + 27, 8, 0.22 * t)):
                    star(xx, yy, 8 + 9 * treble, BUTTER, k)
    three = take[-4] if which else 0
    rx = (
        640
        - 202 * (ease(three - 0.44, three) - ease(three + 2.02, three + 2.46))
        + 15 * sin(beat * 0.84)
    )
    if t < hook and which == 2:
        for i in [-1, 1]:
            robin(640 + i * 323, 436, 0.6, i * 0.12, 0.12, 1, False, -i)
    if hook - 0.1 < t < hook + 1.85:
        sparkle = ease(hook - 0.1, hook + 1.65)
        for j in range(22):
            x = 81 + j * 53
            y = 348 + 60 * sin(j * 2.2) - 120 * sin(pi * sparkle)
            star(x, y, 18 * sin(pi * sparkle) ** 2 + 1, BUTTER, beat + j)
    if not which and t > 61.31:
        for i in [-1, 1]:
            if t > 64:
                d = (t - 64) * 1.4
                if i < 0:
                    d *= -1
            else:
                d = beat * 1.7
            bell(640 + i * 258, 447 + 11 * sin(d), 0.89, 0.4 * sin(d), False)
    robin(
        rx, voice_y - 13 * bass, size, 0.068 * sin(beat * 1.44), 0.18 + 0.1 * sin(beat * 2.42), 1, True
    )
    if active:
        names = ["", "Core", "Self-edit", "GOLEM", "Atomspace", "LLM caps"]
        x = 914 if active < 4 else 320
        flag(x, 485, names[active], 234, PINE, 52, 30)
    elif t >= hook + 1 and t < take[0]:
        flag(910, 476, "3–5 in research", 293, RED, 53, 28)


def proposal(x, y, approved=False):
    with at(x, y, 1, 0.1 * sin(beat * 2)):
        box(-43, -33, 86, 66, CREAM, INK, 4, 6)
        path([(0, -24), (22, 12), (-22, 12)], FIR if approved else RED) if not approved else star(
            0, 0, 27, FIR, -pi / 2, 5, 0.5
        )


def sandbox():
    sky("paper")
    string(3, 3, 622)
    # Distinct input and output routes. The same bell remains on the live side.
    robin(1091, 406, 0.67, -0.08, 0.24 + 0.1 * sin(t * 4), 1, True, -1)
    with at(292, 314):
        comb(0, 0, 111)
        bell(0, -3 + 9 * sin(t * 3), 0.89, 0.12 * sin(t * 4))
        flag(0, 149, "Iter", 140, PINE, 43, 26)
    arrow((391, 280), (552, 280), PINE, 6)
    if t >= 94:
        arrow((552, 365), (401, 365), FIR, 7)
    x, y = 689, 307
    with at(x, y):
        disk(0, 0, 178, ICE, INK, 6)
        arc(0, 0, 157, 3.7, 4.72, WHITE, 10)
        arc(0, 0, 159, 5.05, 5.37, WHITE, 6)
        path([(-142, 102), (-34, 81, 41, 118, 139, 108), (42, 181, -69, 185, -142, 102)], CREAM)
        for j in range(21):
            disk(128 * cos(4.31 * j), 86 * sin(2 * j + t) * cos(4.31 * j), 2.3, WHITE)
        box(-143, 120, 286, 48, PINE, INK, 4, 12)
        label(0, 143, "SANDBOX", 24, WHITE, 227)
        label(-42, -78, "Goal", 24, INK, 95)
        star(32, -78, 26, FIR, -pi / 2, 5, 0.5)
    if t < 89.91:
        u = ease(82.68, 85.8)
        v = ease(88.07, 89.89)
        if v < 0.99:
            with at(mix(401, x, u), 282 + 40 * u + 126 * v, v * -1 + 1):
                proposal(0, 0)
        if t > 86.37:
            with at(790, 350, pop(86.37)):
                disk(0, 0, 44, RED, INK, 3)
                for d in (-1, 1):
                    line([(-19, -18 * d), (19, 18 * d)], WHITE, 9)
    else:
        u = ease(90, 91.35)
        v = ease(95, 97.93)
        proposal(401 + 288 * u - 388 * v, 280 + 43 * u + 42 * v + 23 * sin(pi * v), True)
        if t > 93.48:
            with at(790, 350, pop(93.48)):
                disk(0, 0, 44, FIR, INK, 3)
                line([(-22, -1), (-4, 19), (22, -19)], WHITE, 9)
        if t > 97.5:
            rim(292, 314, 119, 2, ease(97.5, 98.48))
    if t < 85.78:
        s = "Stage 3   /   Research on guardrails"
    elif t < 90:
        s = "Goal mismatch   /   Reject"
    elif t < 93.5:
        s = "Record the edit and check the goal"
    else:
        s = "Only an accepted edit returns"
    flag(640, 532, s, 687, PINE, 55, 29)
    if t >= 85.78:
        flag(293, 152, "GOLEM  •  Research", 328, RED, 50, 26)


def network(x, y, s, build=1):
    with at(x, y, s):
        pts = [(0, -93), (-100, -10), (-48, 86), (69, 72), (110, -33)]
        for i, j in ((0, 1), (0, 4), (1, 2), (2, 3), (3, 4), (2, 4), (0, 3)):
            a, b = pts[i], pts[j]
            if max(i, j) > build * 5 + 0.1:
                continue
            line([a, b], PINE, 6)
            d = (beat * 0.37 + 0.27 * i) % 1
            disk(mix(a[0], b[0], d), mix(a[1], b[1], d), 6, GOLD)
        for i, (x0, y0) in enumerate(pts):
            if i > build * 5 + 0.1:
                continue
            with at(x0, y0, 1 + 0.05 * sin(beat * 1.4 + i)):
                disk(0, 0, 35, CREAM, INK, 4)
                if i == 0:
                    star(0, 0, 29, RED, -pi / 2, 5, 0.48)
                elif i == 1:
                    label(0, 0, "Ω", 35, PINE, 44, SERIF)
                elif i == 2:
                    flake(0, 0, 26, FIR)
                elif i == 3:
                    gem(0, 0, 29, 3, PINE)
                else:
                    holly(-12, 2, 0.54)


def machine(x, y, s=1):
    with at(x, y, s):
        box(-129, -90, 258, 198, RED, INK, 5, 22)
        box(-118, -80, 236, 156, dots(INK, 0.42, 5))
        line([(-115, 108), (118, 108)], INK, 14)
        box(-114, -69, 228, 88, INK, None, 0, 9)
        label(0, -24, "LLM", 54, CREAM, 182, SLAB)
        for j in range(7):
            disk(j * 30 - 90, 60, 10, BUTTER if sin(beat * 3.2 - j) > 0 else BRICK, INK, 2)
        holly(90, -89, 0.82, -0.22)


def control():
    sky("paper")
    string(4, 4, 640)
    u = ease(106.66, 107.28)
    x = mix(729, 337, u)
    network(x, 307, 1.08, ease(98.75, 102.6))
    if t < 106.76:
        # The research feedback link from Iter up to the four-stage design.
        ornament(247, 286, 77, 2)
        arrow((358, 277), (532, 277), RED, 6)
        disk(362 + 160 * ((beat * 0.58) % 1), 277, 10, GOLD, INK, 2)
        label(440, 230, "R&D", 31, INK, 139)
        flag(247, 419, "Iter", 129, PINE, 45, 26)
        if t < 102.82:
            flag(695, 515, "Stage 4   /   Goals and memory research", 729, PINE, 57, 30)
        else:
            flag(695, 515, "GoalChainer + MetaMo   /   Medium-term memory", 814, PINE, 57, 30)
        robin(1089, 396, 0.68, -0.1, 0.11, 1, False, -1)
    else:
        flag(322, 142, "Atomspace controls", 388, PINE, 52, 29)
        flag(969, 142, "Valued tool", 273, RED, 52, 29)
        machine(965, 317, pop(106.74))
        arrow((508, 273), (791, 273), PINE, 7)
        arrow((791, 385), (508, 385), PINE, 7)
        label(650, 233, "Request", 29, INK, 185)
        label(650, 428, "Advice", 29, INK, 187)
        v = ((t - 106.8) / 3.88) % 1
        if v < 0.5:
            star(mix(508, 791, v * 2), 273, 27, RED, -pi / 2, 5, 0.52)
        else:
            with at(mix(791, 508, v * 2 - 1), 385):
                box(-22, -19, 44, 38, CREAM, INK, 3)
                for i in (-9, 0, 9):
                    line([(-13, i), (13, i)], FIR, 3)
        flag(641, 523, "Stage 4   /   Ongoing research", 568, RED, 54, 28)
    # end control


def weights():
    sky("paper")
    string(4 if t < 139.49 else 5, 4 if t < 139.49 else 5)
    network(290, 312, 1.02)
    flag(294, 147, "Atomspace", 293, PINE, 51, 30)
    v = ease(134.95, 137.38)
    if t < 136.42:
        machine(943, 316, 1 - 0.999 * v)
        label(645, 514, "Inside the language model", 37, PINE, 850, SLAB)
    else:
        with at(934, 317, pop(136.43, 0.76)):
            box(-191, -135, 382, 268, PINE, INK, 6, 16)
            box(-200, -143, 400, 112, RED, INK, 4, 9)
            for j in range(5):
                for i in range(8):
                    x, y = -163 + i * 46, -115 + j * 50
                    change = (
                        sum(t >= a for a in [140.71, 142.74, 144.76, 146.67, 147.41]) if j < 2 else 0
                    )
                    a = (i * 13 + j * 31 + change * (11 + i)) % 7
                    box(x - 17, y - 17, 34, 34, (CREAM if j < 2 else MINT), None, 0, 3)
                    disk(x, y, 4 + a * 1.42, (RED if j < 2 else INK))
            label(0, -185, "LLM upper layers", 32, INK, 369)
            box(-199, 137, 398, 48, CREAM, INK, 2, 6)
            label(0, 161, "Lower layers stay fixed", 28, INK, 382)
        if t > 138:
            arrow((468, 259), (693, 213), PINE, 6)
            for j, a in enumerate([140.71, 142.74, 144.76, 146.67, 147.41]):
                d = (t - a + 1.4) / 1.4
                if 0 <= d <= 1:
                    with at(425 + 390 * d, 287 - 71 * d - 56 * sin(pi * d), 1, -0.14):
                        disk(0, 0, 30, CREAM, INK, 3)
                        gem(0, 0, 25, [1, 4, 3, 4, 1][j])
                if a < t < a + 0.29:
                    star(806 + 63 * j, 206, 32 * bump(a, 0.29), WHITE)
        if t < 139.49:
            label(645, 546, "Inside the language model", 33, PINE, 780, SLAB)
        else:
            flag(647, 544, "Continual fine-tuning   /   Stage 5 research", 766, PINE, 54, 28)


def scale_test():
    sky("dusk")
    string(5, 5, 640)
    label(640, 165, "Ben’s report on LLM caps", 43, CREAM, 841, SLAB, INK)
    for i, x in enumerate([379, 901]):
        if i and t < 149.77:
            continue
        with at(x, 311, pop(149.77) if i else 1):
            if i:
                rim(0, 0, 94, 5)
            else:
                rim(0, 0, 94, 1)
            disk(0, 0, 81, CREAM if not i else INK)
            if i:
                label(0, 0, "?", 99, BUTTER, 121, SLAB)
            else:
                for k in range(3):
                    for j in range(4):
                        box(-51 + 26 * j, k * 25 - 38, 22, 22, FIR if k else RED)
                        disk(
                            -40 + 26 * j,
                            k * 25 - 27,
                            3 + ((j * 3 + k + int(beat) * (k == 0)) % 5),
                            BUTTER,
                        )
            flag(
                0,
                133,
                ["GPT-3 scale works OK", "Frontier scale untested"][i],
                407,
                [PINE, RED][i],
                56,
                31,
            )
    if t < 152:
        bell(641, 330 + 11 * sin(beat * 2), 0.82, 0.2 * sin(beat * 2))
    else:
        with at(640, 330, pop(152)):
            for j in range(3):
                path(radial(0, 47 - j * 45, 32, 4), GOLD if j == 0 else None, WHITE, 3)
    flag(
        640,
        533,
        "More compute needed" if t < 154.5 else "Stages 3–5 are ongoing research",
        663,
        RED,
        57,
        30,
    )


def interlude():
    sky("night")
    # Gold musical staff turns into a wreath. One beat behind the lead.
    u = ease(158.18, 159.62)
    v = ease(164.87, 168.5)
    w = ease(172.32, 174.6)
    for i in range(14):
        a = t * 0.25 + tau * i / 14
        flake(640 + 518 * cos(a), 287 + 231 * sin(a), 14 + 9 * treble, (ICE, 0.78), -a)
    pts = []
    for i in range(5):
        a = (i - 2) * tau / 5 - pi / 2 + tau * ease(167.77, 172.85)
        x = mix(640 + (i - 2) * 216, 640 + 352 * cos(a), v * (1 - w))
        y = mix(192 + 49 * sin(beat * 1.26 - i * 1.1), 295 + 185 * sin(a), v * (1 - w))
        pts.append((x, mix(111, y, u)))
    if v > 0.92 and w < 0.15:
        thread([*pts, pts[0]])
    else:
        thread([(-60, 151), *pts, (1340, 139)])
    for i, (x, y) in enumerate(pts):
        # Keep the ornaments distinct while the two outside pairs trade depth.
        clearance = min(
            ((x - px) ** 2 + (y - py) ** 2) ** 0.5 for k, (px, py) in enumerate(pts) if i != k
        )
        ornament(
            x,
            y,
            min(73 + 6 * sin(beat * 1.26 - i * 1.1) + 3 * bass, 0.405 * clearance),
            i + 1,
            (int(beat) % 5 == i),
            1,
            True,
            0.11 * sin(beat + i),
        )
    if v > 0.1 and w < 0.99:
        bell(640, 290, 0.86 * v * (1 - w), 0.27 * sin(beat))
    if v < 0.91:
        robin(636, 452, 0.62 * (1 - v), 0.11 * sin(beat), 0.25, 0, True, 1, sin(beat * 2.5))
    if 158.54 < t < 174.42:
        if t < 164.96:
            label(640, 622, "A carol for the Commons", 45, INK, 852, SLAB, GOLD)
        elif t < 169.62:
            label(640, 622, "Based on Ben Goertzel’s roadmap", 42, INK, 926, SLAB, GOLD)
        else:
            label(640, 622, "A musical illustration", 44, INK, 859, SLAB, GOLD)


def lesson():
    sky("blush")
    string(5)
    p = ease(196.43, 199.26)
    robin(
        639,
        414,
        0.86,
        0.045 * sin(t * 3),
        0.24 + 0.1 * sin(t * 4),
        1,
        False,
        1 if t < 195.54 or t > 198.38 else -1,
    )
    for j, x in enumerate((973, 300)):
        u = ease(194.33 + j * 1.14, 194.88 + j * 1.14)
        y = 351 - (152 if j else 22) * p + 9 * sin(t * 3 + j)
        oval(x, 491, 106, 17, (INK, 0.17))
        with at(x, y):
            comb(0, 0, 114, CREAM)
            bell(0, 2, 0.85, 0.14 * sin(beat + j))
        if u > 0:
            a = mix(635, x, u)
            b = mix(254, y - 52, u) - 64 * sin(pi * u)
            star(a, b, 26, RED, -pi / 2, 5, 0.48)
        if p > 0.42:
            line([(x, 490), (x, y + 125)], PINE, 4)
            for k in range(1, 5):
                h = 490 - k * (365 - y) / 5
                line([(x - 10, h), (x + 10, h)], PINE, 4)
    if t < 196.53:
        label(640, 175, "One lesson", 40, INK, 391, SLAB)
    else:
        label(640, 174, "?", 77, RED, 142, SLAB, GOLD, INK)
        flag(640, 532, "Different results after teaching   /   Why is unknown", 873, PINE, 56, 30)


def constellation():
    sky("night")
    string(5)
    u = ease(202.74, 206.99)
    for k in range(3):
        x, y = 286 + k * 351, 342 + 32 * cos(k * 3)
        if k > 0:
            for j in range(15):
                d = j / 14
                if d < u:
                    disk(x - 352 * (1 - d), y - 86 * sin(pi * d), 3 + treble * 2, BUTTER)
        with at(x, y - 19, mix(0.94, 0.89, u), 0.05 * sin(t * 3 + k)):
            for i, (a, b) in enumerate(radial(0, 0, 91)):
                with at(a, b, pop(202.66 + 0.23 * i + 0.22 * k)):
                    comb(0, 0, 50, BUTTER)
                    bell(0, 3, 0.31, 0.35 * sin(t * 4 + k + i), False)
            comb(0, 0, 51)
            label(0, 0, "?", 39, RED, 64, SLAB)
    flag(640, 151, "Could collective intelligence emerge?", 764, PINE, 57, 32)
    flag(640, 521, "Hives and supercolonies   /   An expectation, still unproven", 936, RED, 58, 29)


def greeting():
    sky("night")
    string(5)
    u = ease(211.36, 215.88)
    for i in range(7):
        a = -pi / 2 + (i - 3) * 0.41
        star(640 + 443 * cos(a), 468 + 256 * sin(a), 11 + 8 * sin(t * 2 + i), BUTTER, 0.12 * i)
    with at(639, 408, 1 + 0.23 * u):
        robin(-124, -19, 0.94, 0.05 + 0.06 * u, 0.18 + 0.11 * voice, 1 if t > 215.88 or t < 212 else 0)
        bell(127, -60 + 12 * sin(t * 2), 1.19, 0.13 * sin(t * 3))
        if t > 211.76:
            with at(23, -172, pop(211.76, 0.81), -0.13):
                path([(0, 28), (-75, -18, -24, -55, 0, -22), (24, -55, 75, -18, 0, 28)], RED, CREAM, 3)
    if 212.83 < t < 215.79:
        label(640, 629, "With love from the hive", 45, PINE, 760, SLAB, GOLD)


def pass_change():
    # Open a circular aperture in the ink. Lyrics print separately, on top.
    for a in [9.13, 41.15, 66.03, 81.55, 133.2, 158.18, 192.23, 218.11]:
        distance = abs(t - a)
        if distance >= 0.29:
            continue
        r = 17 + 795 * smooth(distance / 0.29)
        c.save()
        box(0, 0, 1280, 565, None)
        c.clip()
        c.set_fill_rule(ca.FILL_RULE_EVEN_ODD)
        c.rectangle(-2, -2, 1284, 724)
        c.new_sub_path()
        c.arc(640, 334, r, 0, tau)
        finish(DARK)
        rim(640, 334, r, 1)
        if r < 270:
            for x, y in radial(640, 334, r + 67, 12, t):
                star(x, y, 16, CREAM)
        c.restore()


def film(n, width=1920):
    out = start_frame(n, width)
    if t < 9.13:
        cover()
    elif t < 18.38:
        gift()
    elif t < 41.15:
        colony()
    elif t < 49.69:
        revision()
    elif t < 66.03:
        refrain(0)
    elif t < 81.55:
        flight()
    elif t < 98.80:
        sandbox()
    elif t < 115.24:
        control()
    elif t < 133.20:
        refrain(1)
    elif t < 147.64:
        weights()
    elif t < 158.18:
        scale_test()
    elif t < 174.62:
        interlude()
    elif t < 192.23:
        refrain(2)
    elif t < 202.74:
        lesson()
    elif t < 209.41:
        constellation()
    elif t < 218.11:
        greeting()
    else:
        cover(True)
    pass_change()
    return finish_frame(out, width)
