"""Oyun nesneleri: oyuncu, platformlar, parcaciklar ve yazi efektleri."""
from __future__ import annotations

import math
import random

import pygame

from settings import (
    AIR_FRICTION, BOUNCE_V, GRAVITY, MAX_FALL_V, MAX_VX, MOVE_ACCEL,
    PLATFORM_H, PLAYER_H, PLAYER_W, WIDTH, HEIGHT,
)


class Player:
    """Otomatik ziplayan, sag-sol yonlendirilen yaz tirmanicisi."""

    def __init__(self, x: float, bottom_y: float):
        self.rect = pygame.Rect(0, 0, PLAYER_W, PLAYER_H)
        self.rect.midbottom = (int(x), int(bottom_y))
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.squash = 0.0

    def update(self, keys) -> None:
        accel = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            accel -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            accel += 1.0

        if accel:
            self.vx += accel * MOVE_ACCEL
            self.facing = 1 if accel > 0 else -1
        else:
            self.vx *= AIR_FRICTION
            if abs(self.vx) < 0.05:
                self.vx = 0.0

        self.vx = max(-MAX_VX, min(MAX_VX, self.vx))
        self.vy = min(MAX_FALL_V, self.vy + GRAVITY)

        self.rect.x += int(round(self.vx))
        self.rect.y += int(round(self.vy))

        if self.squash > 0:
            self.squash = max(0.0, self.squash - 0.06)

    def bounce(self) -> None:
        self.vy = BOUNCE_V
        self.squash = 0.45

    def draw(self, surf: pygame.Surface, ox: int, oy: int, palette: dict, t: float) -> None:
        x = self.rect.x + ox
        y = self.rect.y + oy
        w, h = self.rect.width, self.rect.height
        cx = x + w // 2
        skin = (255, 214, 178)

        # ciplak bacaklar + sort
        leg_y = y + h - 10
        pygame.draw.rect(surf, skin, (x + 10, leg_y, 5, 10), border_radius=2)
        pygame.draw.rect(surf, skin, (x + w - 15, leg_y, 5, 10), border_radius=2)
        pygame.draw.rect(surf, (37, 99, 235), (x + 6, y + h - 16, w - 12, 9), border_radius=3)

        # tisort
        body = pygame.Rect(x + 6, y + 12, w - 12, h - 24)
        pygame.draw.rect(surf, (255, 111, 97), body, border_radius=8)
        pygame.draw.rect(surf, (255, 176, 138), (body.x + 2, body.y + 2, body.w - 4, 6), border_radius=3)
        pygame.draw.rect(surf, (255, 246, 240), (body.x + 4, body.centery - 1, body.w - 8, 3), border_radius=1)

        # kol hareketi
        swing = math.sin(t * 9.0) * 2.5
        if self.facing > 0:
            pygame.draw.rect(surf, skin, (x + w - 8, y + 16 + int(swing), 5, 11), border_radius=2)
        else:
            pygame.draw.rect(surf, skin, (x + 3, y + 16 - int(swing), 5, 11), border_radius=2)

        # kafa
        head = pygame.Rect(0, 0, 22, 20)
        head.center = (cx, y + 8)
        pygame.draw.ellipse(surf, skin, head)

        # sapka (siper yone gore)
        pygame.draw.ellipse(surf, (239, 68, 68), (head.x - 1, head.y - 7, 24, 12))
        brim_dir = 1 if self.facing > 0 else -1
        brim_x = head.right - 4 if brim_dir > 0 else head.x - 5
        pygame.draw.rect(surf, (239, 68, 68), (brim_x, head.y + 1, 9, 4), border_radius=2)
        pygame.draw.rect(surf, (255, 246, 240), (head.x + 4, head.y - 6, 14, 3), border_radius=1)

        # gunes gozlugu
        gx = head.x + 3 if self.facing > 0 else head.x + 7
        pygame.draw.rect(surf, (17, 24, 39), (gx, head.y + 8, 12, 5), border_radius=2)
        pygame.draw.rect(surf, (255, 214, 120), (gx + 2, head.y + 9, 3, 1))


class Platform:
    """Gunesli tas/cati cikintisi: sabit, hareketli veya kirilgan."""

    def __init__(self, index: int, x: float, y: float, w: int, region: dict, kind: str = "solid"):
        self.index = index
        self.base_x = float(x)
        self.x = float(x)
        self.y = float(y)
        self.w = int(w)
        self.region = region
        self.kind = kind
        self.alive = True
        self.break_timer = None
        self.phase = random.random() * math.tau
        self.amp = random.randint(42, 92) if kind == "moving" else 0
        self.speed = random.uniform(1.0, 2.1)
        self.rect = pygame.Rect(0, 0, self.w, PLATFORM_H)
        self._sync()

    def _sync(self) -> None:
        self.rect.topleft = (int(round(self.x)), int(round(self.y)))

    def update(self, dt: float, t: float) -> None:
        if self.alive and self.kind == "moving":
            self.x = self.base_x + math.sin(t * self.speed + self.phase) * self.amp
        if self.break_timer is not None:
            self.break_timer -= dt
            self.y += 110.0 * dt
            if self.break_timer <= 0:
                self.alive = False
                self.break_timer = None
        self._sync()

    def draw(self, surf: pygame.Surface, ox: int, oy: int, palette: dict) -> None:
        r = self.rect.move(ox, oy)
        surface = palette["surface"]
        edge = palette["edge"]
        pygame.draw.rect(surf, surface, r, border_radius=6)
        pygame.draw.rect(surf, edge, r, width=2, border_radius=6)
        pygame.draw.line(surf, (255, 250, 235), (r.x + 3, r.y + 3), (r.right - 3, r.y + 3), 2)

        # gunes isiginda kucuk tas benekleri
        for ix in range(r.x + 10, r.right - 8, 17):
            pygame.draw.circle(surf, edge, (ix, r.centery + 2), 1)

        if self.kind == "cracked":
            mid = r.centerx
            pygame.draw.line(surf, edge, (mid - 12, r.top + 2), (mid - 4, r.bottom - 2), 1)
            pygame.draw.line(surf, edge, (mid - 4, r.bottom - 2), (mid + 6, r.top + 3), 1)
        elif self.kind == "moving":
            for dx in (-8, 0, 8):
                pygame.draw.circle(surf, palette["accent"], (r.centerx + dx, r.centery + 1), 1)
        elif self.kind == "trampoline":
            acc = palette["accent"]
            pygame.draw.rect(surf, acc, (r.x + 5, r.y + 2, r.w - 10, 5), border_radius=2)
            for sx in range(r.x + 14, r.right - 9, 22):
                pygame.draw.line(surf, acc, (sx, r.bottom - 3), (sx + 5, r.bottom + 3), 2)
                pygame.draw.line(surf, acc, (sx + 5, r.bottom + 3), (sx + 10, r.bottom - 3), 2)


class FloatingText:
    """Yukari suruklenip solan yazi ('x3 COMBO!' gibi)."""

    def __init__(self, font: pygame.font.Font, text: str, pos: tuple[float, float],
                 color: tuple[int, int, int], life: float = 0.95, rise: float = 58.0):
        self.x, self.y = pos
        self.life = self.max_life = life
        self.rise = rise
        self.surface = font.render(text, True, color)

    def update(self, dt: float) -> None:
        self.life -= dt
        self.y -= self.rise * dt

    @property
    def dead(self) -> bool:
        return self.life <= 0

    def draw(self, surf: pygame.Surface, ox: int, oy: int) -> None:
        a = max(0, min(255, int(255 * self.life / self.max_life)))
        if a <= 0:
            return
        img = self.surface.copy()
        img.set_alpha(a)
        rect = img.get_rect(center=(int(self.x + ox), int(self.y + oy)))
        surf.blit(img, rect)


class ParticleSystem:
    """Dunya-uzayinda toz patlamalari ve halka dalgalari."""

    def __init__(self):
        self.items: list[list] = []
        self.rings: list[list] = []
        self.layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    def burst(self, pos, color, count: int = 10, power: float = 3.0) -> None:
        for _ in range(count):
            ang = random.uniform(math.pi * 1.02, math.pi * 1.98)
            speed = random.uniform(0.35, 1.0) * power * 60.0
            self.items.append([
                float(pos[0]), float(pos[1]),
                math.cos(ang) * speed, math.sin(ang) * speed,
                random.uniform(0.35, 0.8), 0.0, random.uniform(1.5, 3.4), color,
            ])

    def shockwave(self, pos, color, max_r: float = 60.0) -> None:
        self.rings.append([float(pos[0]), float(pos[1]), 6.0, max_r, 0.42, 0.42, color])

    def spark(self, pos, color) -> None:
        """Combo izi icin tek bir yukari suzulen zerrecik."""
        self.items.append([
            float(pos[0]) + random.uniform(-5, 5), float(pos[1]) + random.uniform(-5, 5),
            random.uniform(-16, 16), random.uniform(-36, -10),
            random.uniform(0.25, 0.5), 0.0, random.uniform(1.2, 2.4), color,
        ])

    def update(self, dt: float) -> None:
        alive = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[5] += 520.0 * dt  # yer cekimi
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[5] * dt
            alive.append(p)
        self.items = alive

        rings = []
        for r in self.rings:
            r[4] -= dt
            if r[4] <= 0:
                continue
            r[2] = 6.0 + (r[3] - 6.0) * (1.0 - r[4] / r[5])
            rings.append(r)
        self.rings = rings

    def draw(self, surf: pygame.Surface, ox: int, oy: int) -> None:
        if not self.items and not self.rings:
            return
        self.layer.fill((0, 0, 0, 0))
        for x, y, _vx, _vy, life, _acc, size, color in self.items:
            a = max(0, min(255, int(255 * life / 0.8)))
            if a <= 0:
                continue
            r = max(1, int(size * (0.5 + 0.5 * min(1.0, life / 0.5))))
            pygame.draw.circle(self.layer, (*color, a), (int(x + ox), int(y + oy)), r)
        for x, y, radius, _max_r, life, max_life, color in self.rings:
            a = max(0, min(200, int(200 * life / max_life)))
            if a <= 0:
                continue
            pygame.draw.circle(self.layer, (*color, a), (int(x + ox), int(y + oy)), int(radius), max(2, int(4 * life / max_life)))
        surf.blit(self.layer, (0, 0))


class AmbientParticles:
    """Yaz melteminde suzulen polen/toz zerreleri (ekran uzayi)."""

    def __init__(self, count: int = 95):
        self.motes = [
            [
                random.uniform(0, WIDTH), random.uniform(0, HEIGHT),
                random.uniform(0.7, 2.2), random.uniform(-14.0, 26.0),
                random.uniform(-14.0, 14.0), random.uniform(0, math.tau),
            ]
            for _ in range(count)
        ]
        self.layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.t = 0.0

    def update(self, dt: float, wind: float = 0.0) -> None:
        self.t += dt
        for m in self.motes:
            m[5] += dt * 1.4
            m[0] += (m[4] + wind + math.sin(m[5]) * 12.0) * dt
            m[1] += m[3] * dt
            if m[1] > HEIGHT + 4:
                m[1] = -4.0
                m[0] = random.uniform(0, WIDTH)
            elif m[1] < -4:
                m[1] = HEIGHT + 4.0
                m[0] = random.uniform(0, WIDTH)
            if m[0] < -4:
                m[0] += WIDTH + 8
            elif m[0] > WIDTH + 4:
                m[0] -= WIDTH + 8

    def draw(self, surf: pygame.Surface, region: dict) -> None:
        tint = region["particle"]
        self.layer.fill((0, 0, 0, 0))
        for x, y, r, _speed, _drift, phase in self.motes:
            a = int(120 + 90 * (0.5 + 0.5 * math.sin(phase)))
            pygame.draw.circle(self.layer, (*tint, a), (int(x), int(y)), max(1, int(r)))
        surf.blit(self.layer, (0, 0))


class Collectible:
    """Toplanabilir gunes madalyonu: bonus puan verir."""

    SIZE = 24

    def __init__(self, x: float, y: float, color: tuple[int, int, int]):
        self.x = float(x)
        self.base_y = float(y)
        self.y = float(y)
        self.color = color
        self.phase = random.random() * math.tau
        self.alive = True
        self.rect = pygame.Rect(0, 0, self.SIZE, self.SIZE)
        self.rect.center = (int(x), int(y))

    def update(self, dt: float, t: float) -> None:
        self.y = self.base_y + math.sin(t * 2.6 + self.phase) * 6.0
        self.rect.center = (int(self.x), int(self.y))

    def draw(self, surf: pygame.Surface, ox: int, oy: int, t: float) -> None:
        cx, cy = int(self.x + ox), int(self.y + oy)
        rot = t * 2.2 + self.phase
        for i in range(8):
            a = rot + i * math.pi / 4.0
            x1 = cx + math.cos(a) * 12
            y1 = cy + math.sin(a) * 12
            x2 = cx + math.cos(a) * 17
            y2 = cy + math.sin(a) * 17
            pygame.draw.line(surf, self.color, (x1, y1), (x2, y2), 2)
        pygame.draw.circle(surf, (255, 226, 132), (cx, cy), 10)
        pygame.draw.circle(surf, (255, 248, 214), (cx, cy), 6)
        pygame.draw.circle(surf, self.color, (cx - 2, cy - 2), 2)


class Birds:
    """Gokyuzunde suzulen yaz martilari (ekran uzayi)."""

    def __init__(self, count: int = 4):
        self.layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.items = [
            [
                random.uniform(0, WIDTH), random.uniform(110, 380),
                random.uniform(12, 30), random.uniform(0, math.tau),
                random.uniform(0.7, 1.25),
            ]
            for _ in range(count)
        ]
        self.t = 0.0

    def update(self, dt: float) -> None:
        self.t += dt
        for bird in self.items:
            bird[0] += bird[2] * dt
            if bird[0] > WIDTH + 30:
                bird[0] = -30.0
                bird[1] = random.uniform(110, 380)

    def draw(self, surf: pygame.Surface) -> None:
        self.layer.fill((0, 0, 0, 0))
        col = (46, 58, 82, 190)
        for x, y, _speed, phase, scale in self.items:
            flap = math.sin(self.t * 5.5 + phase) * 5.0 * scale
            wing = 9.0 * scale
            px, py = int(x), int(y)
            pygame.draw.lines(self.layer, col, False, [
                (px - wing, py + flap), (px, py), (px + wing, py + flap),
            ], max(1, int(2 * scale)))
        surf.blit(self.layer, (0, 0))
