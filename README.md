# Summer Jump Idle — City Tour

A **summer-themed** 2D vertical climbing arcade game written in **Python + Pygame**. The player automatically bounces upward across sunlit stone ledges while the city skyline transitions every 25 steps. Rapid consecutive climbs build combo multipliers, dust bursts, and shockwave rings.

---

## Requirements

- Python 3.10+
- `pygame` or `pygame-ce`

```powershell
pip install pygame-ce
# or: pip install pygame
```

---

## Running

```powershell
python main.py
```

Headless quick smoke-test verification (no window required):

```powershell
python main.py --smoke
```

---

## Controls

| Key | Action |
| :--- | :--- |
| `A` / `D` or `←` / `→` | Steer left / right |
| — | Auto-jump on platform contact |
| `P` | Pause / resume |
| `M` | Mute / unmute audio |
| `R` | Restart after game over |
| `ESC` | Quit |

---

## Cities & Regions (Cycles Every 25 Steps)

1. **Los Angeles** — Sunset Beach (palm silhouettes, warm orange skies)
2. **San Francisco** — Golden Gate (suspension bridge, golden-hour light)
3. **Las Vegas** — Neon Strip (pyramid, towers, Ferris wheel, twilight)
4. **New York** — Illuminated Skyline (Empire State silhouette, hazy blue sky)
5. **Chicago** — Lakefront (Willis Tower, lake ripples)

The tour loops continuously at steps `25 → 50 → 75 …`.

---

## Gameplay & Scoring

- Landing on each new higher platform awards **`10 × combo`** points.
- Landings within `1.45 s` increment the streak multiplier (`x2 COMBO`, `x3 COMBO` … capped at `x10`); missing the window resets the combo.
- **Combo Milestones:** Reaching `x5` and `x10` triggers amplified visual flashes and screen shake.
- **Sun Medallions:** Collectible tokens hovering above ledges award **`50 × combo`** points and increment the HUD star counter.
- **Trampoline Platforms:** Orange spring ledges launch the player far higher (`BOING!`).
- **Region Bonus:** Entering a new city awards `+120` bonus points.
- **Progressive Difficulty:** Platform gaps widen and ledge widths narrow as height increases.
- **Dynamic Platform Types:** Fragile stone ledges crumble ~`0.22 s` after the first bounce; moving ledges glide horizontally.
- **Persistence:** Best score and highest step record are saved locally in `highscore.json`.

---

## Visual & Audio Design

- Warm summer sky gradients, glowing sun, and drifting soft clouds.
- Character dressed in t-shirt, shorts, red cap, and sunglasses.
- Sun-warmed stone/rooftop ledges with floating pollen motes and seagulls.
- Multi-layer procedural parallax skylines tailored to each city.
- **100% procedural sound effects** (`audio.py`) for jumps, combos, stars, trampolines, city transitions, and game over — no external audio assets required.

---

## File Structure

```text
summer-jump-idle/
├── main.py        # Game loop, camera, HUD, region/combo logic, CLI entry point
├── regions.py     # 5 city palettes & procedural parallax skylines
├── entities.py    # Player, platforms, medallions, seagulls, particles
├── audio.py       # Procedural sound synthesizer (zero external audio files)
├── settings.py    # Constants & terminal stage-logging helper
└── README.md
```

---

## Terminal Stage Logs

During play, the console logs `[ASAMA]` status lines covering startup controls, city transitions (`Basamak 25: yeni bolge -> San Francisco ...`), pause/resume events, game-over summaries (score, best score, max step, region), and `--smoke` self-check milestones.
