"""Yaz Tirmanisi - yaz temali, 2D dikey tirmanma oyunu.

Calistirmak icin:  python main.py
Dogrulama icin:    python main.py --smoke
"""
from __future__ import annotations

import argparse
import json
import os
import random
import traceback

import pygame

import regions
from audio import SoundBank
from entities import (
    AmbientParticles, Birds, Collectible, FloatingText, ParticleSystem,
    Platform, Player,
)
from settings import (
    BOUNCE_V, CAMERA_ANCHOR, CAMERA_LERP, COMBO_CAP, COMBO_MILESTONES,
    COMBO_WINDOW, DIFFICULTY_STEPS, FPS, GAP_MAX, GAP_MIN, HEIGHT,
    HORIZONTAL_SPREAD, PLATFORM_W_MAX, PLATFORM_W_MIN, REGION_BONUS,
    SCORE_PER_LANDING, STAR_SCORE, STEPS_PER_REGION, TITLE, TRAMPOLINE_BOUNCE,
    WIDTH, log_stage,
)

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self._font_cache: dict[tuple[int, bool], pygame.font.Font] = {}

        self.best, self.best_steps = self._load_stats()
        self.running = True
        self.air = AmbientParticles(95)
        self.sounds = SoundBank()
        self.birds = Birds(4)
        self._flash_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._reset_world()

        log_stage("Oyun hazir. A/D veya yon tuslari: hareket | P: duraklat | M: ses | R: yeniden | ESC: cikis")
        log_stage("Ses efektleri aktif" if self.sounds.ok else "Ses aygiti yok - sessiz mod")
        log_stage("Bolge 1/5: Los Angeles - Gun Batimi Sahili")

    # ------------------------------------------------------------------ setup
    def _font(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (int(size), bold)
        if key not in self._font_cache:
            self._font_cache[key] = pygame.font.SysFont(
                "segoeui,arial,dejavusans", int(size), bold=bold
            )
        return self._font_cache[key]

    def _palette(self) -> dict:
        return regions.REGIONS[self.region_idx % len(regions.REGIONS)]

    def _reset_world(self) -> None:
        self.state = "playing"
        self.time = 0.0
        self.camera_y = 0.0
        self.shake = 0.0
        self.flash = 0.0
        self.score = 0
        self.combo = 0
        self.max_landed = -1
        self.last_land_time = None
        self.last_land_index = -1
        self.region_idx = 0
        self.platforms: list[Platform] = []
        self.next_plat_idx = 0
        self.collectibles: list[Collectible] = []
        self.stars = 0
        self.trail_timer = 0.0
        self.texts: list[FloatingText] = []
        self.fx = ParticleSystem()
        self.player = Player(WIDTH / 2, HEIGHT - 96)

        first = regions.REGIONS[0]
        start_w = 132
        start = Platform(0, WIDTH / 2 - start_w / 2, HEIGHT - 70, start_w, first)
        self.platforms.append(start)
        self.next_plat_idx = 1
        self.player.rect.midbottom = (start.rect.centerx, start.rect.top)
        self.player.vy = BOUNCE_V

        self._fill_platforms()
        self.banner = {
            "text": first["name"],
            "sub": f"BOLGE 1/{len(regions.REGIONS)}  -  {first['tag']}",
            "life": 2.8,
            "max": 2.8,
        }

    def _spawn_next_platform(self) -> None:
        idx = self.next_plat_idx
        prev = self.platforms[-1]
        progress = min(1.0, idx / DIFFICULTY_STEPS)

        gap = random.randint(
            GAP_MIN + int(14 * progress),
            GAP_MAX + int(18 * progress),
        )
        y = prev.y - gap
        x = prev.x + random.randint(-HORIZONTAL_SPREAD, HORIZONTAL_SPREAD)

        kind = "solid"
        if idx > 5:
            roll = random.random()
            if idx > 8 and roll < 0.07:
                kind = "trampoline"
            elif roll < 0.19:
                kind = "moving"
            elif roll < 0.32:
                kind = "cracked"

        w_min = max(62, PLATFORM_W_MIN - int(8 * progress))
        w_max = max(w_min + 6, PLATFORM_W_MAX - int(22 * progress))
        w = random.randint(w_min, w_max)
        x = max(8, min(WIDTH - w - 8, x))
        platform = Platform(idx, x, y, w, regions.region_for(idx), kind)
        if kind == "moving":
            margin = platform.amp + 8
            platform.base_x = max(margin, min(WIDTH - w - margin, platform.base_x))
            platform.x = platform.base_x
            platform._sync()

        self.platforms.append(platform)
        self.next_plat_idx += 1

        if kind == "solid" and idx > 3 and random.random() < 0.18:
            pal = platform.region
            self.collectibles.append(Collectible(
                platform.rect.centerx,
                platform.rect.top - random.randint(26, 42),
                pal["accent"],
            ))

    def _fill_platforms(self) -> None:
        while self.platforms[-1].y > self.camera_y - 420:
            self._spawn_next_platform()

    # ------------------------------------------------------------------ input
    def _handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.key == pygame.K_p:
                if self.state == "playing":
                    self.state = "paused"
                    log_stage("Oyun duraklatildi")
                elif self.state == "paused":
                    self.state = "playing"
                    log_stage("Oyun devam ediyor")
            elif event.key == pygame.K_m:
                muted = self.sounds.toggle_mute()
                log_stage("Ses kapatildi" if muted else "Ses acildi")
            elif event.key in (pygame.K_r, pygame.K_SPACE) and self.state == "over":
                self._reset_world()
                log_stage("Yeniden baslatildi. Bolge 1/5: Los Angeles")

    # ----------------------------------------------------------------- update
    def update(self, dt: float) -> None:
        self.air.update(dt, wind=7.0 if self.state == "playing" else 2.0)
        self.birds.update(dt if self.state == "playing" else dt * 0.25)

        if self.state == "paused":
            return
        if self.state == "over":
            self.fx.update(dt)
            self._update_texts(dt)
            return

        self.time += dt
        keys = pygame.key.get_pressed()
        prev_bottom = self.player.rect.bottom
        self.player.update(keys)
        self._collide(prev_bottom)

        for item in self.collectibles:
            item.update(dt, self.time)
        self._collect_items()

        if self.combo >= 4:
            self.trail_timer -= dt
            if self.trail_timer <= 0:
                self.trail_timer = 0.045
                self.fx.spark(
                    (self.player.rect.centerx, self.player.rect.centery + 6),
                    self._palette()["accent"],
                )

        # ekran kenarlari
        if self.player.rect.left < 0:
            self.player.rect.left = 0
            self.player.vx = abs(self.player.vx) * 0.5
        elif self.player.rect.right > WIDTH:
            self.player.rect.right = WIDTH
            self.player.vx = -abs(self.player.vx) * 0.5

        # kamera sadece yukari kayar
        target = self.player.rect.centery - HEIGHT * CAMERA_ANCHOR
        if target < self.camera_y:
            self.camera_y += (target - self.camera_y) * CAMERA_LERP

        for platform in self.platforms:
            platform.update(dt, self.time)

        cut = self.camera_y + HEIGHT + 260
        self.platforms = [
            p for p in self.platforms
            if p.y < cut and (p.alive or p.break_timer is not None)
        ]
        self.collectibles = [
            c for c in self.collectibles if c.alive and c.y < cut
        ]

        if self.player.rect.top > self.camera_y + HEIGHT + 60:
            self._game_over()
            return

        self.fx.update(dt)
        self._update_texts(dt)
        self._fill_platforms()

        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 38.0)
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 1.9)
        if self.banner["life"] > 0:
            self.banner["life"] -= dt

    def _update_texts(self, dt: float) -> None:
        for text in self.texts:
            text.update(dt)
        self.texts = [t for t in self.texts if not t.dead]

    def _collect_items(self) -> None:
        for item in self.collectibles:
            if not item.alive or not self.player.rect.colliderect(item.rect):
                continue
            item.alive = False
            self.stars += 1
            gain = STAR_SCORE * max(1, self.combo)
            self.score += gain
            self.texts.append(FloatingText(
                self._font(22, True), f"+{gain}",
                (item.x, item.y - 14), (255, 226, 120),
            ))
            self.fx.burst((item.x, item.y), (255, 220, 120), 12, power=3.4)
            self.fx.shockwave((item.x, item.y), (255, 226, 140), max_r=34.0)
            self.sounds.play("collect")
        self.collectibles = [c for c in self.collectibles if c.alive]

    def _collide(self, prev_bottom: int) -> None:
        p = self.player
        if p.vy < 0:
            return
        for platform in self.platforms:
            if not platform.alive:
                continue
            top = platform.rect.top
            if (
                prev_bottom <= top + 2
                and p.rect.bottom >= top
                and p.rect.right > platform.rect.left + 2
                and p.rect.left < platform.rect.right - 2
            ):
                p.rect.bottom = top
                p.bounce()
                self._touch_platform(platform)
                break

    def _touch_platform(self, platform: Platform) -> None:
        now = self.time
        is_new = platform.index > self.max_landed
        in_window = (
            self.last_land_time is not None
            and (now - self.last_land_time) <= COMBO_WINDOW
        )

        if is_new and in_window:
            self.combo = min(COMBO_CAP, self.combo + 1)
        else:
            self.combo = 1

        if is_new:
            self.max_landed = platform.index
            self.score += SCORE_PER_LANDING * self.combo

        self.last_land_time = now
        self.last_land_index = platform.index

        pal = platform.region
        cx = platform.rect.centerx
        self.sounds.play("bounce")
        self.fx.burst((cx, platform.rect.top), pal["particle"], 8 + min(self.combo, 6) * 2, power=3.2)

        if platform.kind == "trampoline":
            self.player.vy = TRAMPOLINE_BOUNCE
            self.player.squash = 0.75
            self.fx.burst((cx, platform.rect.top), pal["accent"], 16, power=4.6)
            self.texts.append(FloatingText(
                self._font(20, True), "BOING!",
                (cx, platform.rect.top - 20), pal["accent"], life=0.7, rise=40,
            ))
            self.sounds.play("trampoline")

        if self.combo >= 2:
            self.texts.append(FloatingText(
                self._font(26, True), f"x{self.combo} COMBO!",
                (cx, platform.rect.top - 26), pal["accent"],
            ))
            self.shake = min(11.0, 2.5 + self.combo * 0.8)
            self.fx.shockwave((cx, platform.rect.top), pal["accent"], max_r=42.0 + self.combo * 6.0)
            self.sounds.play(
                "combo2" if self.combo <= 2
                else "combo3" if self.combo <= 4
                else "combo4"
            )

        if self.combo in COMBO_MILESTONES:
            self.flash = 0.55
            self.shake = 14.0
            self.texts.append(FloatingText(
                self._font(34, True), f"COMBO x{self.combo}!",
                (WIDTH // 2, platform.rect.top - 64),
                (255, 226, 120), life=1.4, rise=80,
            ))
            self.sounds.play("milestone")

        if platform.kind == "cracked":
            platform.break_timer = 0.22
            self.fx.burst((cx, platform.rect.top), (222, 196, 160), 14, power=4.2)

        self._check_region(platform.index)

    def _check_region(self, step: int) -> None:
        target = step // STEPS_PER_REGION
        while self.region_idx < target:
            self.region_idx += 1
            reg = regions.REGIONS[self.region_idx % len(regions.REGIONS)]
            num = self.region_idx % len(regions.REGIONS) + 1
            self.banner = {
                "text": reg["name"],
                "sub": f"BOLGE {num}/{len(regions.REGIONS)}  -  {reg['tag']}",
                "life": 2.8,
                "max": 2.8,
            }
            self.flash = 0.9
            self.score += REGION_BONUS
            self.texts.append(FloatingText(
                self._font(20, True), f"BOLGE BONUSU +{REGION_BONUS}",
                (self.player.rect.centerx, self.player.rect.top - 34),
                (255, 226, 120), life=1.3, rise=44,
            ))
            self.fx.burst(
                (self.player.rect.centerx, self.player.rect.centery),
                reg["accent"], 22, power=5.0,
            )
            self.sounds.play("region")
            log_stage(f"Basamak {step}: yeni bolge -> {reg['name']} ({reg['tag']})")

    def _game_over(self) -> None:
        self.state = "over"
        new_best = self.score > self.best
        self.best = max(self.best, self.score)
        self.best_steps = max(self.best_steps, max(0, self.max_landed))
        self._save_stats()
        reg = self._palette()
        log_stage(
            f"Oyun bitti. Skor {self.score} | En iyi {self.best} | "
            f"Basamak {max(0, self.max_landed)} | Bolge {reg['name']} | "
            f"Yildiz {self.stars}"
        )
        self.fx.burst(
            (self.player.rect.centerx, self.player.rect.centery),
            (255, 120, 120), 26, power=6.0,
        )
        self.sounds.play("over")
        self.new_best = new_best

    # ------------------------------------------------------------------- draw
    def draw(self) -> None:
        pal = self._palette()
        regions.draw_sky(self.screen, pal)
        regions.draw_skyline(self.screen, pal, self.camera_y)
        self.birds.draw(self.screen)

        shake = self.shake
        sx = random.uniform(-shake, shake) if shake > 0.4 else 0.0
        sy = random.uniform(-shake, shake) if shake > 0.4 else 0.0
        ox, oy = int(sx), int(-self.camera_y + sy)

        for platform in self.platforms:
            if platform.alive:
                platform.draw(self.screen, ox, oy, platform.region)

        for item in self.collectibles:
            if item.alive:
                item.draw(self.screen, ox, oy, self.time)

        self.player.draw(self.screen, ox, oy, pal, self.time)
        self.fx.draw(self.screen, ox, oy)
        for text in self.texts:
            text.draw(self.screen, ox, oy)

        self.air.draw(self.screen, pal)

        if self.flash > 0.02:
            self._flash_layer.fill((255, 246, 214, int(min(1.0, self.flash) * 105)))
            self.screen.blit(self._flash_layer, (0, 0))

        self._draw_banner(pal)
        self._draw_hud(pal)

        if self.state == "paused":
            self._draw_pause()
        elif self.state == "over":
            self._draw_game_over(pal)

        pygame.display.flip()

    def _draw_banner(self, pal: dict) -> None:
        b = self.banner
        if b["life"] <= 0:
            return
        elapsed = b["max"] - b["life"]
        alpha = min(1.0, elapsed / 0.2, b["life"] / 0.55)
        if alpha <= 0:
            return
        a = int(255 * alpha)
        panel_w = int(WIDTH * 0.86)
        layer = pygame.Surface((panel_w, 122), pygame.SRCALPHA)
        layer.fill((10, 18, 32, int(175 * alpha)))
        pygame.draw.rect(
            layer, (*pal["accent"], int(220 * alpha)),
            layer.get_rect(), width=2, border_radius=10,
        )
        big = self._font(34, True).render(b["text"].upper(), True, (255, 255, 255))
        big.set_alpha(a)
        sub = self._font(16).render(b["sub"], True, pal["accent"])
        sub.set_alpha(a)
        layer.blit(big, big.get_rect(midtop=(panel_w // 2, 22)))
        layer.blit(sub, sub.get_rect(midtop=(panel_w // 2, 74)))
        self.screen.blit(layer, layer.get_rect(center=(WIDTH // 2, int(HEIGHT * 0.30))))

    def _draw_hud(self, pal: dict) -> None:
        panel = pygame.Surface((WIDTH, 96), pygame.SRCALPHA)
        panel.fill((8, 15, 30, 150))
        self.screen.blit(panel, (0, 0))

        score = self._font(38, True).render(str(self.score), True, (255, 255, 255))
        self.screen.blit(score, (16, 6))
        label = self._font(13).render("SKOR", True, (148, 163, 184))
        self.screen.blit(label, (18, 50))
        best = self._font(13).render(
            f"EN IYI {self.best}   |   YILDIZ {self.stars}", True, pal["accent"]
        )
        self.screen.blit(best, (18, 68))

        num = self.region_idx % len(regions.REGIONS) + 1
        name = self._font(18, True).render(pal["name"].upper(), True, pal["accent"])
        self.screen.blit(name, (WIDTH - 16 - name.get_width(), 12))
        steps = max(0, self.max_landed)
        info = self._font(13).render(
            f"BASAMAK {steps}   |   BOLGE {num}/{len(regions.REGIONS)}",
            True, (203, 213, 225),
        )
        self.screen.blit(info, (WIDTH - 16 - info.get_width(), 36))

        in_region = steps % STEPS_PER_REGION
        bar = pygame.Rect(WIDTH - 176, 58, 160, 8)
        pygame.draw.rect(self.screen, (30, 41, 59), bar, border_radius=4)
        frac = in_region / STEPS_PER_REGION
        if frac > 0:
            pygame.draw.rect(
                self.screen, pal["accent"],
                (bar.x, bar.y, int(bar.w * frac), bar.h), border_radius=4,
            )
        nxt = self._font(12).render(
            f"sonraki bolge: {STEPS_PER_REGION - in_region} basamak",
            True, (148, 163, 184),
        )
        self.screen.blit(nxt, (WIDTH - 16 - nxt.get_width(), 71))

        # COMBO gostergesi
        if (
            self.combo >= 2
            and self.last_land_time is not None
            and self.time - self.last_land_time < COMBO_WINDOW
        ):
            frac_left = 1.0 - (self.time - self.last_land_time) / COMBO_WINDOW
            size = int(26 + 12 * frac_left)
            combo = self._font(size, True).render(
                f"x{self.combo} COMBO", True, (255, 226, 120),
            )
            rect = combo.get_rect(midtop=(WIDTH // 2, 104))
            self.screen.blit(combo, rect)
            pygame.draw.rect(
                self.screen, (255, 226, 120),
                (rect.centerx - 62, rect.bottom + 6, int(124 * frac_left), 4),
                border_radius=2,
            )

        # ilk saniyelerde kontrol ipucu
        if self.state == "playing" and self.time < 8.0:
            a = int(255 * min(1.0, (8.0 - self.time) / 2.0))
            hint = self._font(12).render(
                "A/D: yonlendir  |  ZIPLAMA OTOMATIK  |  P: duraklat  |  M: ses",
                True, (226, 232, 240),
            )
            hint.set_alpha(a)
            self.screen.blit(hint, hint.get_rect(midbottom=(WIDTH // 2, HEIGHT - 16)))

    def _draw_pause(self) -> None:
        layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        layer.fill((4, 9, 18, 185))
        self.screen.blit(layer, (0, 0))
        title = self._font(44, True).render("DURAKLATILDI", True, (226, 232, 240))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 24)))
        sub = self._font(18).render("Devam etmek icin P", True, (148, 163, 184))
        self.screen.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 36)))

    def _draw_game_over(self, pal: dict) -> None:
        layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        layer.fill((4, 9, 18, 200))
        self.screen.blit(layer, (0, 0))

        panel = pygame.Rect(0, 0, int(WIDTH * 0.82), 404)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(self.screen, (12, 22, 38), panel, border_radius=16)
        pygame.draw.rect(self.screen, pal["accent"], panel, width=2, border_radius=16)

        title = self._font(44, True).render("DÜŞTÜN!", True, (248, 113, 113))
        self.screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 18)))

        rows = [
            ("SKOR", str(self.score)),
            ("EN İYİ", str(self.best)),
            ("YILDIZ", str(self.stars)),
            ("BASAMAK", str(max(0, self.max_landed))),
            ("REKOR BASAMAK", str(self.best_steps)),
            ("BÖLGE", pal["name"]),
        ]
        y = panel.y + 88
        for label_text, value_text in rows:
            label = self._font(14).render(label_text, True, (148, 163, 184))
            value = self._font(21, True).render(value_text, True, (241, 245, 249))
            self.screen.blit(label, (panel.x + 30, y + 4))
            self.screen.blit(value, value.get_rect(topright=(panel.right - 30, y)))
            y += 34

        if getattr(self, "new_best", False):
            nb = self._font(16, True).render("YENİ REKOR!", True, (250, 204, 21))
            self.screen.blit(nb, nb.get_rect(midtop=(panel.centerx, y + 2)))

        hint = self._font(15).render("R: YENİDEN BAŞLAT   |   ESC: ÇIKIŞ", True, (203, 213, 225))
        self.screen.blit(hint, hint.get_rect(midbottom=(panel.centerx, panel.bottom - 16)))

    # ------------------------------------------------------------------- misc
    def _load_stats(self) -> tuple[int, int]:
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return int(data.get("best", 0)), int(data.get("best_steps", 0))
        except Exception:
            return 0, 0

    def _save_stats(self) -> None:
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {"best": int(self.best), "best_steps": int(self.best_steps)}, f
                )
        except Exception:
            pass

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self._handle_event(event)
            self.update(dt)
            self.draw()
        pygame.quit()


def run_smoke() -> None:
    """Basliksiz hizli dogrulama: fizik, combo ve bolge gecislerini test eder."""
    log_stage("SMOKE: basliksiz dogrulama basliyor")
    game = Game()

    for _ in range(180):
        game.update(1.0 / FPS)
        game.draw()

    for idx in range(1, 90):
        while game.next_plat_idx <= idx:
            game._spawn_next_platform()
        platform = next(p for p in game.platforms if p.index == idx)
        game.time += 0.55
        game.player.rect.midbottom = (platform.rect.centerx, platform.rect.top)
        game._touch_platform(platform)
        if idx % 7 == 0:
            game.update(1.0 / FPS)
            game.draw()

    log_stage(
        f"SMOKE: combo={game.combo} skor={game.score} "
        f"bolge_idx={game.region_idx} max_basamak={game.max_landed} yildiz={game.stars}"
    )
    if game.region_idx < 3:
        raise AssertionError("Bolge dongusu testi basarisiz")

    # Toplanabilir testi
    star = Collectible(game.player.rect.centerx, game.player.rect.centery, (255, 220, 120))
    game.collectibles.append(star)
    game._collect_items()
    if game.stars < 1:
        raise AssertionError("Toplanabilir testi basarisiz")
    log_stage(f"SMOKE: toplanabilir calisti, yildiz={game.stars} skor={game.score}")

    # Trambolin testi
    tramp = Platform(
        game.max_landed, game.player.rect.left, game.player.rect.top, 100,
        regions.REGIONS[0], "trampoline",
    )
    game._touch_platform(tramp)
    if game.player.vy != TRAMPOLINE_BOUNCE:
        raise AssertionError("Trambolin testi basarisiz")
    log_stage(f"SMOKE: trambolin calisti, vy={game.player.vy}")

    game.player.rect.y = game.camera_y + HEIGHT + 120
    game.update(1.0 / FPS)
    log_stage(f"SMOKE: durum={game.state} (beklenen: over)")
    if game.state != "over":
        raise AssertionError("Oyun sonu testi basarisiz")

    pygame.quit()
    log_stage("SMOKE: TAMAM")


def main() -> None:
    parser = argparse.ArgumentParser(description="Yaz Tirmanisi")
    parser.add_argument("--smoke", action="store_true", help="basliksiz dogrulama calistir")
    args = parser.parse_args()

    if args.smoke:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        run_smoke()
        return

    try:
        Game().run()
    except Exception:
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
