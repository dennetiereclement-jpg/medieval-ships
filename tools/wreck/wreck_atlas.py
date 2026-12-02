"""Atlas commun des details d'epave (1.38.0) : textures/entity/wreck_details.png, 512 x 512, FIGE.

Une seule image pour les 20 navires : chaque materiau est une tuile de 32 x 32 texels (16 x 16 tuiles), tous les texels
opaques (alpha 255). Les generateurs n'y touchent jamais : ils nomment un materiau (MATERIALS) et wrecklib pose les UV.
Repeindre l'atlas : python3 tools/wreck/wreck_atlas.py (deterministe ; reserve a l'agent fondation, l'atlas est partage).

Materiaux (nom -> tuile) : voir MATERIALS ci-dessous. Les materiaux "glow_*" sont faits pour des cubes nommes glow* (pleine
lumiere, pulsation des os pulse_* / flicker_*) ; les autres sont eclaires par le monde.
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PATH = os.path.join(ROOT, "src/main/resources/assets/medievalships/textures/entity/wreck_details.png")
SIZE = 512
TILE = 32

# nom -> (colonne, ligne) de la tuile ; l'ordre est fige (les patchs ecrits pointent dans ces tuiles)
MATERIALS = {
    # ligne 0 : bois, cordages, toile, metal
    "rope": (0, 0), "rope_dark": (1, 0), "cloth": (2, 0), "cloth_dirty": (3, 0), "wood_old": (4, 0), "wood_dark": (5, 0),
    "wood_fresh": (6, 0), "wood_grey": (7, 0), "iron": (8, 0), "iron_rust": (9, 0), "rust": (10, 0), "chain": (11, 0),
    "brass_tarnished": (12, 0), "copper_green": (13, 0), "leather": (14, 0), "canvas_envelope": (15, 0),
    # ligne 1 : fond marin
    "algae": (0, 1), "algae_brown": (1, 1), "kelp": (2, 1), "seaweed_red": (3, 1), "barnacle": (4, 1), "shell": (5, 1),
    "coral_pink": (6, 1), "coral_orange": (7, 1), "coral_purple": (8, 1), "coral_yellow": (9, 1), "sand": (10, 1), "silt": (11, 1),
    "sponge": (12, 1), "starfish": (13, 1), "pearl_shell": (14, 1), "stone_sea": (15, 1),
    # ligne 2 : jungle
    "moss": (0, 2), "moss_light": (1, 2), "moss_dark": (2, 2), "vine": (3, 2), "leaf": (4, 2), "leaf_dark": (5, 2), "fern": (6, 2),
    "root": (7, 2), "bark": (8, 2), "flower_red": (9, 2), "flower_yellow": (10, 2), "flower_white": (11, 2), "flower_purple": (12, 2),
    "flower_blue": (13, 2), "grass": (14, 2), "lichen": (15, 2),
    # ligne 3 : maudites, materiaux lumineux (cubes glow*)
    "glow_crystal_sang": (0, 3), "glow_crystal_impie": (1, 3), "glow_crystal_necrotique": (2, 3), "glow_crystal_spectral": (3, 3),
    "glow_vein_sang": (4, 3), "glow_vein_impie": (5, 3), "glow_vein_necrotique": (6, 3), "glow_vein_spectral": (7, 3),
    "glow_flame_sang": (8, 3), "glow_flame_impie": (9, 3), "glow_flame_necrotique": (10, 3), "glow_flame_spectral": (11, 3),
    "glow_lantern": (12, 3), "glow_ember": (13, 3), "glow_ghost": (14, 3), "glow_rune": (15, 3),
    # ligne 4 : maudites, materiaux sombres
    "corrupt_sang": (0, 4), "corrupt_impie": (1, 4), "corrupt_necrotique": (2, 4), "corrupt_spectral": (3, 4), "ash": (4, 4),
    "bone": (5, 4), "black": (6, 4), "obsidian": (7, 4), "skull": (8, 4), "tar": (9, 4), "soot": (10, 4), "web": (11, 4),
    "ghost_cloth": (12, 4), "dark_iron": (13, 4), "dead_wood": (14, 4), "ember_rock": (15, 4),
}
VARIANT_COLOR = {"sang": (192, 18, 30), "impie": (102, 212, 42), "necrotique": (155, 59, 255), "spectral": (53, 230, 216)}


def tile_rect(name):
    """Le rectangle (u0, v0, u1, v1) en texels de la tuile d'un materiau."""
    c, r = MATERIALS[name]
    return (c * TILE, r * TILE, c * TILE + TILE, r * TILE + TILE)


# ---------------------------------------------------------------- peinture (deterministe)
def _rng(name):
    h = 2166136261
    for b in name.encode():
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return np.random.default_rng(h)


def _noise(rng, scale, n=TILE):
    """Bruit lisse periodique n x n (interpolation bilineaire d'une grille aleatoire)."""
    g = max(1, int(round(n / scale)))
    grid = rng.random((g + 1, g + 1))
    grid[-1, :] = grid[0, :]
    grid[:, -1] = grid[:, 0]
    y, x = np.mgrid[0:n, 0:n] / n * g
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = grid[y0, x0], grid[y0, x0 + 1]
    c, d = grid[y0 + 1, x0], grid[y0 + 1, x0 + 1]
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def _base(rng, col, var=18, scale=6):
    n = _noise(rng, scale) * 0.6 + _noise(rng, 2) * 0.4
    out = np.zeros((TILE, TILE, 3))
    for i in range(3):
        out[..., i] = col[i] + (n - 0.5) * 2 * var
    return out


def _stripes(t, rng, col, axis=0, period=4, k=0.7):
    idx = np.arange(TILE)
    m = (idx % period) == 0
    if axis == 0:
        t[:, m] = t[:, m] * k
    else:
        t[m, :] = t[m, :] * k


def _dots(t, rng, col, density, size=1):
    n = int(TILE * TILE * density)
    for _ in range(n):
        x, y = rng.integers(0, TILE - size + 1, 2)
        t[y:y + size, x:x + size] = col


def paint(name):
    rng = _rng(name)
    c = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # noqa: E731
    if name == "rope":
        t = _base(rng, c("8a7350"), 14)
        for y in range(TILE):
            for x in range(TILE):
                if (x + y) % 6 < 2:
                    t[y, x] *= 0.72
    elif name == "rope_dark":
        t = _base(rng, c("4e4232"), 10)
        for y in range(TILE):
            for x in range(TILE):
                if (x + y) % 6 < 2:
                    t[y, x] *= 0.7
    elif name == "cloth":
        t = _base(rng, c("cfc7b4"), 12, 8)
        _stripes(t, rng, None, 0, 8, 0.9)
    elif name == "cloth_dirty":
        t = _base(rng, c("a39a86"), 18, 5)
        _stripes(t, rng, None, 0, 8, 0.88)
    elif name in ("wood_old", "wood_dark", "wood_fresh", "wood_grey", "dead_wood"):
        col = {"wood_old": "7a6046", "wood_dark": "4a3828", "wood_fresh": "c49a62", "wood_grey": "8a8478", "dead_wood": "5c564c"}[name]
        t = _base(rng, c(col), 10, 3)
        g = _noise(rng, 2)
        for i in range(3):
            t[..., i] *= 0.85 + 0.3 * np.repeat(g[:1, :], TILE, 0)
        _stripes(t, rng, None, 1, 8, 0.75)
    elif name == "iron":
        t = _base(rng, c("5e6066"), 10)
    elif name == "iron_rust":
        t = _base(rng, c("5a5450"), 10)
        r = _noise(rng, 5) > 0.55
        t[r] = t[r] * 0.4 + np.array(c("8a4a26")) * 0.6
    elif name == "rust":
        t = _base(rng, c("8a4a26"), 22, 4)
    elif name == "chain":
        t = _base(rng, c("4a4a4e"), 8)
        for y in range(TILE):
            if y % 4 == 0:
                t[y, :] *= 0.6
    elif name == "brass_tarnished":
        t = _base(rng, c("8a7440"), 16)
        g = _noise(rng, 6) > 0.6
        t[g] = t[g] * 0.5 + np.array(c("4e7a62")) * 0.5
    elif name == "copper_green":
        t = _base(rng, c("4e8a72"), 18, 5)
    elif name == "leather":
        t = _base(rng, c("6a4630"), 12)
    elif name == "canvas_envelope":
        t = _base(rng, c("9a8a6a"), 14, 6)
        _stripes(t, rng, None, 0, 6, 0.86)
    elif name in ("algae", "algae_brown", "kelp", "seaweed_red"):
        col = {"algae": "3e7a32", "algae_brown": "6a5a26", "kelp": "4a6a22", "seaweed_red": "8a2a2e"}[name]
        t = _base(rng, c(col), 22, 3)
        _stripes(t, rng, None, 0, 5, 0.75)
    elif name == "barnacle":
        t = _base(rng, c("b4ae9e"), 16, 2)
        for _ in range(26):
            x, y = rng.integers(1, TILE - 2, 2)
            t[y - 1:y + 2, x - 1:x + 2] = np.array(c("dcd6c4"))
            t[y, x] = np.array(c("5a564c"))
    elif name == "shell":
        t = _base(rng, c("d8c4ae"), 14, 4)
        _stripes(t, rng, None, 1, 3, 0.85)
    elif name in ("coral_pink", "coral_orange", "coral_purple", "coral_yellow"):
        col = {"coral_pink": "e06a8a", "coral_orange": "e8803a", "coral_purple": "9a4ac4", "coral_yellow": "e0c63a"}[name]
        t = _base(rng, c(col), 26, 3)
        _dots(t, rng, np.array(c(col)) * 1.15, 0.05)
    elif name == "sand":
        t = _base(rng, c("c8b88a"), 14, 2)
    elif name == "silt":
        t = _base(rng, c("6a6e5a"), 12, 4)
    elif name == "sponge":
        t = _base(rng, c("c8a83a"), 20, 2)
        _dots(t, rng, np.array(c("7a6420")), 0.06)
    elif name == "starfish":
        t = _base(rng, c("d0603a"), 20, 2)
    elif name == "pearl_shell":
        t = _base(rng, c("e4dcd4"), 10, 6)
    elif name == "stone_sea":
        t = _base(rng, c("5e6a68"), 16, 4)
    elif name in ("moss", "moss_light", "moss_dark", "lichen", "grass"):
        col = {"moss": "4e7a2a", "moss_light": "7aa23a", "moss_dark": "2e4a1c", "lichen": "a0aa5a", "grass": "5e9a32"}[name]
        t = _base(rng, c(col), 24, 2)
    elif name in ("vine", "leaf", "leaf_dark", "fern"):
        col = {"vine": "3e6a26", "leaf": "4e8a2e", "leaf_dark": "2e5a1e", "fern": "4a8a3a"}[name]
        t = _base(rng, c(col), 20, 3)
        if name != "vine":
            for y in range(TILE):
                t[y, TILE // 2] *= 0.7
    elif name in ("root", "bark"):
        t = _base(rng, c("5a4430" if name == "root" else "4a3a2a"), 14, 3)
        _stripes(t, rng, None, 0, 3, 0.78)
    elif name.startswith("flower_"):
        col = {"flower_red": "c42a2a", "flower_yellow": "e8c83a", "flower_white": "e8e4dc", "flower_purple": "9a4ac4",
               "flower_blue": "3a6ad4"}[name]
        t = _base(rng, c(col), 18, 3)
        t[12:20, 12:20] = np.array(c("e8c83a")) if name != "flower_yellow" else np.array(c("8a5a1a"))
    elif name.startswith("glow_crystal_") or name.startswith("glow_vein_") or name.startswith("glow_flame_"):
        v = name.split("_")[-1]
        col = np.array(VARIANT_COLOR[v], float)
        n = _noise(rng, 4)
        if "crystal" in name:
            t = np.zeros((TILE, TILE, 3))
            for i in range(3):
                t[..., i] = col[i] * (0.65 + 0.5 * n) + 40 * n
            for k in range(0, TILE, 8):
                t[k:k + 1, :] = np.minimum(255, col * 1.3 + 60)
        elif "vein" in name:
            t = np.zeros((TILE, TILE, 3))
            for i in range(3):
                t[..., i] = col[i] * (0.8 + 0.4 * n) + 30
        else:
            t = np.zeros((TILE, TILE, 3))
            y = np.mgrid[0:TILE, 0:TILE][0] / TILE
            for i in range(3):
                t[..., i] = col[i] * (0.55 + 0.6 * (1 - y)) + 120 * (1 - y) ** 3
    elif name == "glow_lantern":
        t = _base(rng, c("e8b04a"), 20, 4)
    elif name == "glow_ember":
        t = _base(rng, c("e85a1a"), 30, 2)
    elif name == "glow_ghost":
        t = _base(rng, c("b8f4ec"), 14, 5)
    elif name == "glow_rune":
        t = _base(rng, c("3ae8d0"), 20, 3)
    elif name.startswith("corrupt_"):
        v = name.split("_")[1]
        t = _base(rng, c("2a2426"), 10, 3)
        n = _noise(rng, 7)
        m = np.abs(n - 0.5) < 0.04
        t[m] = np.array(VARIANT_COLOR[v]) * 0.8
    elif name == "ash":
        t = _base(rng, c("6a6662"), 14, 2)
    elif name == "bone":
        t = _base(rng, c("d8d0b8"), 12, 4)
    elif name == "black":
        t = _base(rng, c("16141a"), 6, 4)
    elif name == "obsidian":
        t = _base(rng, c("221a2e"), 12, 3)
    elif name == "skull":
        t = _base(rng, c("cfc6ac"), 10, 5)
    elif name == "tar":
        t = _base(rng, c("1e1a16"), 8, 4)
    elif name == "soot":
        t = _base(rng, c("2e2c2a"), 10, 3)
    elif name == "web":
        t = _base(rng, c("c8c8c8"), 10, 3)
    elif name == "ghost_cloth":
        t = _base(rng, c("9ad8d0"), 16, 6)
    elif name == "dark_iron":
        t = _base(rng, c("2e3034"), 8, 4)
    elif name == "ember_rock":
        t = _base(rng, c("3a2a24"), 12, 3)
    else:
        t = _base(rng, (128, 128, 128), 10)
    return np.clip(t, 0, 255).astype(np.uint8)


def build(path=PATH):
    img = np.zeros((SIZE, SIZE, 4), np.uint8)
    img[..., 3] = 255
    img[..., :3] = 80
    for name, (c, r) in MATERIALS.items():
        img[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE, :3] = paint(name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img, "RGBA").save(path)
    return img


def load():
    if not os.path.exists(PATH):
        return build()
    return np.array(Image.open(PATH).convert("RGBA"))


if __name__ == "__main__":
    build()
    print("atlas:", PATH)
