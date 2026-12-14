"""Oyun sabitleri ve kucuk yardimci fonksiyonlar."""
from __future__ import annotations

import pygame

WIDTH, HEIGHT = 480, 800
FPS = 60
TITLE = "Yaz Tirmanisi | Sehirler Turu"

# --- Fizik (piksel / kare) ---
GRAVITY = 0.68
BOUNCE_V = -16.5
MOVE_ACCEL = 0.85
MAX_VX = 7.0
AIR_FRICTION = 0.90
MAX_FALL_V = 24.0

PLAYER_W, PLAYER_H = 34, 38

CAMERA_ANCHOR = 0.45
CAMERA_LERP = 0.16

PLATFORM_H = 14
PLATFORM_W_MIN, PLATFORM_W_MAX = 78, 112
GAP_MIN, GAP_MAX = 72, 128
HORIZONTAL_SPREAD = 165

# --- Oyun kurallari ---
STEPS_PER_REGION = 25   # her 25 basamakta sehir/bolge degisir
COMBO_WINDOW = 1.45     # ard arda inisler arasinda izin verilen sure (sn)
COMBO_CAP = 10
SCORE_PER_LANDING = 10
COMBO_MILESTONES = (5, 10)

TRAMPOLINE_BOUNCE = -24.5
REGION_BONUS = 120
STAR_SCORE = 50

# Zorluk artisi (basamak ilerledikce bosluk buyur, platform daralir)
DIFFICULTY_STEPS = 160


def log_stage(text: str) -> None:
    """Ana terminale asama bilgisi bas (ASCII guvenli)."""
    print(f"[ASAMA] {text}", flush=True)
