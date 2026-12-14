"""Prosedurel ses efektleri - harici ses dosyasi gerektirmez."""
from __future__ import annotations

import array
import math

import pygame

RATE = 44100


def _envelope(i: int, n: int, attack: float, release: float) -> float:
    a = int(RATE * attack)
    r = int(RATE * release)
    if a > 0 and i < a:
        return i / a
    if r > 0 and i > n - r:
        return max(0.0, (n - i) / r)
    return 1.0


def _sweep(f0: float, f1: float, dur: float, vol: float = 0.25,
           harmonics: tuple[float, ...] = (1.0,), attack: float = 0.005,
           release: float = 0.05) -> array.array:
    """f0'dan f1'e kayan, zarf uygulanmis mono 16-bit ornek dizisi."""
    n = max(1, int(RATE * dur))
    buf = array.array("h", [0]) * n
    phase = 0.0
    for i in range(n):
        frac = i / max(1, n - 1)
        freq = f0 * ((f1 / f0) ** frac) if f0 > 0 and f1 > 0 else f0
        phase += 2.0 * math.pi * freq / RATE
        val = 0.0
        for k, h in enumerate(harmonics, start=1):
            val += h * math.sin(phase * k)
        env = _envelope(i, n, attack, release)
        buf[i] = int(max(-1.0, min(1.0, val * vol * env)) * 32767)
    return buf


def _concat(*chunks: array.array) -> array.array:
    out = array.array("h")
    for chunk in chunks:
        out.extend(chunk)
    return out


class SoundBank:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.quit()
        except Exception:
            pass
        try:
            pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
        except Exception:
            return
        if not pygame.mixer.get_init():
            return

        try:
            self.sounds = {
                "bounce": self._sound(_sweep(300, 380, 0.045, 0.12)),
                "combo2": self._sound(_sweep(620, 780, 0.07, 0.22)),
                "combo3": self._sound(_sweep(760, 960, 0.08, 0.22)),
                "combo4": self._sound(_sweep(900, 1150, 0.09, 0.22)),
                "collect": self._sound(_concat(
                    _sweep(988, 988, 0.055, 0.20, release=0.02),
                    _sweep(1319, 1319, 0.085, 0.20, release=0.05),
                )),
                "trampoline": self._sound(_sweep(170, 880, 0.22, 0.26, harmonics=(1.0, 0.35))),
                "milestone": self._sound(_concat(
                    _sweep(660, 660, 0.06, 0.20, release=0.02),
                    _sweep(880, 880, 0.06, 0.20, release=0.02),
                    _sweep(1100, 1100, 0.12, 0.22, release=0.08),
                )),
                "region": self._sound(_concat(
                    _sweep(523, 523, 0.07, 0.18, release=0.02),
                    _sweep(659, 659, 0.07, 0.18, release=0.02),
                    _sweep(784, 784, 0.07, 0.18, release=0.02),
                    _sweep(1047, 1047, 0.16, 0.20, release=0.10),
                )),
                "over": self._sound(_sweep(360, 110, 0.55, 0.26, harmonics=(1.0, 0.5))),
            }
        except Exception:
            self.sounds = {}
        self.ok = bool(self.sounds)

    @staticmethod
    def _sound(buf: array.array) -> pygame.mixer.Sound:
        sound = pygame.mixer.Sound(buffer=buf.tobytes())
        sound.set_volume(0.65)
        return sound

    def play(self, name: str) -> None:
        if not self.ok or self.muted:
            return
        sound = self.sounds.get(name)
        if sound is not None:
            sound.play()

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted
