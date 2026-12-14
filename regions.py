"""Sehir bolgeleri: yaz paletleri ve prosedurel parallax arka planlar."""
from __future__ import annotations

import math
import random

import pygame

from settings import HEIGHT, STEPS_PER_REGION, WIDTH

# Arka plan katman yuksekligi (dikeyde tekrar eder)
TILE_H = 720

REGIONS = [
    {
        "key": "la",
        "name": "Los Angeles",
        "tag": "Gun Batimi Sahili",
        "sky_top": (86, 164, 255),
        "sky_bottom": (255, 198, 150),
        "skyline": (74, 58, 84),
        "surface": (238, 214, 182),
        "edge": (178, 138, 100),
        "accent": (255, 138, 76),
        "particle": (255, 214, 140),
        "window": (255, 232, 170),
    },
    {
        "key": "sf",
        "name": "San Francisco",
        "tag": "Altin Kapi",
        "sky_top": (64, 146, 224),
        "sky_bottom": (255, 186, 128),
        "skyline": (50, 70, 92),
        "surface": (230, 226, 208),
        "edge": (158, 150, 132),
        "accent": (236, 96, 74),
        "particle": (255, 236, 180),
        "window": (255, 226, 160),
    },
    {
        "key": "lv",
        "name": "Las Vegas",
        "tag": "Neon Seridi",
        "sky_top": (56, 40, 116),
        "sky_bottom": (255, 140, 132),
        "skyline": (44, 24, 60),
        "surface": (232, 214, 200),
        "edge": (166, 124, 140),
        "accent": (255, 209, 102),
        "particle": (255, 198, 236),
        "window": (255, 120, 220),
    },
    {
        "key": "ny",
        "name": "New York",
        "tag": "Isikli Gokdelenler",
        "sky_top": (78, 148, 226),
        "sky_bottom": (204, 222, 244),
        "skyline": (56, 66, 92),
        "surface": (224, 224, 216),
        "edge": (152, 152, 152),
        "accent": (255, 190, 84),
        "particle": (255, 240, 200),
        "window": (255, 214, 120),
    },
    {
        "key": "chi",
        "name": "Chicago",
        "tag": "Gol Kiyisi",
        "sky_top": (66, 158, 212),
        "sky_bottom": (178, 224, 238),
        "skyline": (38, 58, 64),
        "surface": (228, 224, 206),
        "edge": (150, 148, 126),
        "accent": (106, 208, 228),
        "particle": (204, 240, 255),
        "window": (255, 226, 150),
    },
]


def region_for(step: int) -> dict:
    """Verilen basamak numarasinin bolge paletini dondurur (dongusel)."""
    idx = max(0, step) // STEPS_PER_REGION
    return REGIONS[idx % len(REGIONS)]


def region_number(step: int) -> int:
    idx = max(0, step) // STEPS_PER_REGION
    return idx % len(REGIONS) + 1


_SKY_CACHE: dict[str, pygame.Surface] = {}
_SKYLINE_CACHE: dict[str, pygame.Surface] = {}


def draw_sky(surf: pygame.Surface, region: dict) -> None:
    key = region["key"]
    if key not in _SKY_CACHE:
        _SKY_CACHE[key] = _build_sky(region)
    surf.blit(_SKY_CACHE[key], (0, 0))


def draw_skyline(surf: pygame.Surface, region: dict, camera_y: float, parallax: float = 0.34) -> None:
    key = region["key"]
    if key not in _SKYLINE_CACHE:
        _SKYLINE_CACHE[key] = _build_skyline(region)
    tile = _SKYLINE_CACHE[key]
    off = int((-camera_y * parallax) % TILE_H)
    for y in (off - TILE_H, off, off + TILE_H):
        surf.blit(tile, (0, y))


# ---------------------------------------------------------------------------
# Insa yardimcilari
# ---------------------------------------------------------------------------

def _build_sky(region: dict) -> pygame.Surface:
    s = pygame.Surface((WIDTH, HEIGHT))
    top, bottom = region["sky_top"], region["sky_bottom"]
    for y in range(HEIGHT):
        t = y / max(1, HEIGHT - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(s, color, (0, y), (WIDTH, y))

    # Yaz gunesi + hale
    sun = pygame.Surface((240, 240), pygame.SRCALPHA)
    for radius, alpha in ((108, 22), (82, 34), (58, 62), (42, 255)):
        pygame.draw.circle(sun, (255, 244, 194, alpha), (120, 120), radius)
    s.blit(sun, (WIDTH - 196, 92))

    # Yumusak yaz bulutlari
    rng = random.Random(region["key"] + "-clouds")
    for _ in range(5):
        cx = rng.randrange(20, WIDTH - 20)
        cy = rng.randrange(150, int(HEIGHT * 0.46))
        w = rng.randint(80, 160)
        cloud = pygame.Surface((w, 46), pygame.SRCALPHA)
        for i in range(4):
            ew = int(w * rng.uniform(0.45, 0.7))
            eh = rng.randint(16, 26)
            ex = rng.randint(0, w - ew)
            ey = rng.randint(6, 18)
            pygame.draw.ellipse(cloud, (247, 250, 255, rng.randint(70, 120)), (ex, ey, ew, eh))
        s.blit(cloud, (cx - w // 2, cy))

    return s


def _build_skyline(region: dict) -> pygame.Surface:
    s = pygame.Surface((WIDTH, TILE_H), pygame.SRCALPHA)
    base = TILE_H
    rng = random.Random(region["key"] + "-skyline")
    painter = {
        "la": _paint_la,
        "sf": _paint_sf,
        "lv": _paint_lv,
        "ny": _paint_ny,
        "chi": _paint_chi,
    }[region["key"]]
    painter(s, rng, base, region)

    # Tepeye dogru sky rengine karisan yaz pusu
    haze = pygame.Surface((WIDTH, 240), pygame.SRCALPHA)
    top = region["sky_top"]
    for y in range(240):
        a = int(255 * (1 - y / 240) ** 1.5 * 0.9)
        pygame.draw.line(haze, (*top, a), (0, y), (WIDTH, y))
    s.blit(haze, (0, 0))
    return s


def _windows(s, rng, x0, y0, w, h, color, chance=0.3):
    for wy in range(y0 + 6, y0 + h - 5, 15):
        for wx in range(x0 + 5, x0 + w - 5, 13):
            if rng.random() < chance:
                pygame.draw.rect(s, color, (wx, wy, 2, 5))


def _paint_la(s, rng, base, r):
    sil = r["skyline"]
    x = -12
    while x < WIDTH + 12:
        w = rng.randint(26, 64)
        h = rng.randint(30, 108)
        pygame.draw.rect(s, sil, (x, base - h, w, h))
        _windows(s, rng, x, base - h, w, h, r["window"], 0.26)
        x += w + rng.randint(8, 22)

    for px in (42, 146, 258, 352, 442):
        top = base - rng.randint(118, 176)
        crown = (px - 8, top)
        pygame.draw.line(s, sil, (px, base), crown, 7)
        for i in range(7):
            a = math.radians(-155 + i * 22)
            ex = crown[0] + math.cos(a) * 31
            ey = crown[1] + math.sin(a) * 17 + 12
            pygame.draw.line(s, sil, crown, (ex, ey), 4)


def _paint_sf(s, rng, base, r):
    sil = r["skyline"]
    col = r["accent"]
    pygame.draw.polygon(s, sil, [
        (0, base), (0, base - 80), (110, base - 142), (230, base - 72),
        (340, base - 132), (470, base - 64), (WIDTH, base - 92), (WIDTH, base),
    ])

    deck = base - 70
    pygame.draw.rect(s, col, (0, deck, WIDTH, 6))
    tops = []
    for tx in (150, 330):
        pygame.draw.rect(s, col, (tx - 4, deck - 150, 8, 156))
        pygame.draw.rect(s, col, (tx - 15, deck - 138, 30, 7))
        pygame.draw.rect(s, col, (tx - 12, deck - 86, 24, 6))
        tops.append((tx, deck - 150))

    def cable(p0, p1, sag, steps=30):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t + sag * math.sin(math.pi * t)
            pts.append((x, y))
        pygame.draw.lines(s, col, False, pts, 3)

    cable(tops[0], tops[1], 44)
    cable((-10, deck - 6), tops[0], 0, 18)
    cable((WIDTH + 10, deck - 6), tops[1], 0, 18)

    # Asma halatlar
    for tx in tops:
        for i in range(-3, 4):
            x = tx[0] + i * 26
            if 0 <= x <= WIDTH:
                pygame.draw.line(s, col, (x, deck - 3), (x, deck - 26), 1)


def _paint_lv(s, rng, base, r):
    sil = r["skyline"]
    acc = r["accent"]

    # Isin
    pygame.draw.polygon(s, (*acc, 34), [(210, base - 250), (192, base - 20), (228, base - 20)])
    # Piramit
    pygame.draw.polygon(s, sil, [(105, base - 18), (315, base - 18), (210, base - 246)])

    towers = [(18, 32, 160), (68, 22, 212), (330, 28, 182), (380, 20, 130)]
    for tx, tw, th in towers:
        pygame.draw.rect(s, sil, (tx, base - th, tw, th))
        pygame.draw.rect(s, acc, (tx, base - th, tw, 4))
        _windows(s, rng, tx, base - th, tw, th, r["window"], 0.4)

    # Donme dolabi
    cx, cy, rad = 430, base - 196, 50
    pygame.draw.circle(s, acc, (cx, cy), rad, 3)
    for i in range(8):
        a = math.radians(i * 45)
        pygame.draw.line(s, acc, (cx, cy), (cx + math.cos(a) * rad, cy + math.sin(a) * rad), 2)
    pygame.draw.rect(s, sil, (cx - 14, cy + rad, 28, base - cy - rad))
    pygame.draw.line(s, sil, (cx - 30, cy + rad), (cx + 30, cy + rad), 8)


def _paint_ny(s, rng, base, r):
    sil = r["skyline"]
    x = -12
    while x < WIDTH + 12:
        w = rng.randint(30, 60)
        h = rng.randint(110, 300)
        pygame.draw.rect(s, sil, (x, base - h, w, h))
        if rng.random() < 0.42:
            sw = max(12, w // 2)
            sh = rng.randint(12, 40)
            pygame.draw.rect(s, sil, (x + (w - sw) // 2, base - h - sh, sw, sh))
        if rng.random() < 0.4:
            axp = x + w // 2
            ah = rng.randint(18, 52)
            pygame.draw.line(s, sil, (axp, base - h), (axp, base - h - ah), 2)
            pygame.draw.circle(s, (255, 96, 96), (axp, base - h - ah), 2)
        _windows(s, rng, x, base - h, w, h, r["window"], 0.3)
        x += w + rng.randint(4, 14)

    # Empire State benzeri kule
    cx = 250
    pygame.draw.rect(s, sil, (cx - 34, base - 120, 68, 120))
    pygame.draw.rect(s, sil, (cx - 26, base - 190, 52, 74))
    pygame.draw.rect(s, sil, (cx - 17, base - 236, 34, 50))
    pygame.draw.rect(s, sil, (cx - 5, base - 300, 10, 66))
    pygame.draw.circle(s, r["accent"], (cx, base - 302), 3)
    _windows(s, rng, cx - 34, base - 120, 68, 120, r["window"], 0.4)


def _paint_chi(s, rng, base, r):
    sil = r["skyline"]
    acc = r["accent"]

    # Gol dalgalari
    for i in range(3):
        pts = [
            (x, base - 10 - i * 11 + math.sin(x * 0.05 + i * 1.7) * 4)
            for x in range(0, WIDTH + 9, 9)
        ]
        pygame.draw.lines(s, (*acc, 95), False, pts, 2)

    # Willis benzeri kademeli kule
    cx = 248
    pygame.draw.rect(s, sil, (cx - 46, base - 70, 92, 62))
    pygame.draw.rect(s, sil, (cx - 38, base - 150, 76, 82))
    pygame.draw.rect(s, sil, (cx - 30, base - 228, 60, 80))
    pygame.draw.rect(s, sil, (cx - 20, base - 296, 40, 70))
    pygame.draw.line(s, sil, (cx - 12, base - 296), (cx - 12, base - 348), 4)
    pygame.draw.line(s, sil, (cx + 12, base - 296), (cx + 12, base - 336), 4)
    _windows(s, rng, cx - 38, base - 296, 76, 296, r["window"], 0.22)

    # Yan binalar
    x = -12
    while x < WIDTH + 12:
        if x + 70 < cx - 50 or x > cx + 52:
            w = rng.randint(26, 58)
            h = rng.randint(50, 150)
            pygame.draw.rect(s, sil, (x, base - h, w, h))
            _windows(s, rng, x, base - h, w, h, r["window"], 0.25)
            x += w + rng.randint(8, 20)
        else:
            x += 20
