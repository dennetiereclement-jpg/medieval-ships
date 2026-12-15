"""Montures 1.50.0 (equipe V1) : atlas de texture peint par script, en pixel art, pour les vehicules 11 a 15
(charrette_voyage, chariot_bache, diligence_imperiale, chariot_grue, fourgon_blinde).

Chaque vehicule a son propre atlas 512 x 512 (textures/entity/montures/<id>.png). Les materiaux sont peints a
16 pixels par bloc (densite des textures de Minecraft) avec une palette tiree des images de reference : bois dore
renforce, ferrures grises rivetees, laiton et dorures polis, toile beige tachee, tole d'acier claire, velours rouge,
vitraux, lanternes allumees, lion heraldique d'or sur champ rouge (peint, jamais en banniere pendante).

Modes de placage (voir vlib.Model.face_uv) :
  * tile    : la texture se repete a l'echelle du monde (16 px par bloc) ; continuite d'une boite a l'autre ;
  * band    : u se repete a l'echelle du monde, v couvre toute la hauteur de la region (poutres, sangles, galons :
              les bords sombres et le liseré clair suivent toujours les aretes de la piece) ;
  * bandv   : la meme chose tournee (pieces verticales) ;
  * stretch : toute la region sur la face (decors : emblemes, vitres, chapeaux de moyeu, caisses).
"""
import math

import numpy as np

PPB = 16          # pixels par bloc (tile, band)
TEX = 512         # cote de l'atlas


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


# ---------------------------------------------------------------- palette (relevee sur les images de reference)
PAL = dict(
    wood=rgb("a0602c"), wood_l=rgb("c88a42"), wood_ll=rgb("dcaa5e"), wood_d=rgb("6a3e1a"), wood_dd=rgb("40240e"),
    dwood=rgb("7a5234"), dwood_l=rgb("a07450"), dwood_d=rgb("4e3420"), dwood_dd=rgb("2e1e12"),   # 1.50.3 : bois plus chaud
    gold=rgb("d6a530"), gold_l=rgb("f2cf62"), gold_ll=rgb("fff0a8"), gold_d=rgb("986a1a"), gold_dd=rgb("5e3e0e"),
    brass=rgb("b48a40"), brass_l=rgb("d8b064"), brass_d=rgb("6e5a2c"),   # 1.50.3 : laiton patine
    iron=rgb("6e6a64"), iron_l=rgb("9c968c"), iron_ll=rgb("c4bdb0"), iron_d=rgb("46423e"), iron_dd=rgb("2a2826"),
    rust=rgb("8a5a30"),
    steel=rgb("9a8f78"), steel_l=rgb("bcb198"), steel_d=rgb("6c624f"), steel_dd=rgb("40382d"),   # 1.53 : fer plus sombre (photo)
    canvas=rgb("f0d6a0"), canvas_l=rgb("fcecc4"), canvas_d=rgb("d6b47c"), canvas_s=rgb("b08a56"),
    red=rgb("962418"), red_l=rgb("c03c26"), red_d=rgb("5e140c"), red_dd=rgb("3c0c08"),
    glow=rgb("ffc860"), glow_l=rgb("fff0b8"), glow_d=rgb("e88a2c"), glow_w=rgb("fffbe8"),
    glass=rgb("4a6a7a"), sky=rgb("8ab4d8"),
    leather=rgb("6a4024"), leather_l=rgb("8e5a34"), leather_d=rgb("3e2412"),
    rope=rgb("b8955a"), rope_l=rgb("dcc08a"), rope_d=rgb("7a5c32"),
    burlap=rgb("a88a5c"), burlap_l=rgb("c4a678"), burlap_d=rgb("76603c"),
    soot=rgb("2a2624"), shadow=rgb("1c140e"),
    green=rgb("4e6a34"),
    mwood=rgb("a85428"), mwood_l=rgb("cc743c"), mwood_d=rgb("78381a"), mwood_dd=rgb("46200e"),
)


class Cv:
    """Toile de peinture : tableau (h, w, 4) en flottants 0..255, generateur pseudo-aleatoire fixe."""

    def __init__(self, w, h, seed):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), float)
        self.a[..., 3] = 255
        self.rng = np.random.default_rng(seed)

    def fill(self, c):
        self.a[..., :3] = c

    def px(self, x, y, c, alpha=255):
        x, y = int(x) % self.w, int(y) % self.h
        self.a[y, x, :3] = c
        self.a[y, x, 3] = alpha

    def pxc(self, x, y, c):
        """Pixel sans repliement (hors cadre : ignore)."""
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[int(y), int(x), :3] = c

    def blend(self, x, y, c, t):
        x, y = int(x) % self.w, int(y) % self.h
        self.a[y, x, :3] = mix(self.a[y, x, :3], c, t)

    def rect(self, x0, y0, x1, y1, c):
        self.a[max(0, y0):max(0, y1), max(0, x0):max(0, x1), :3] = c

    def jitter(self, k):
        n = self.rng.normal(0, k, (self.h, self.w, 1))
        self.a[..., :3] += n

    def mult(self, x0, y0, x1, y1, f):
        self.a[y0:y1, x0:x1, :3] *= f

    def clear(self, x, y):
        self.a[int(y), int(x), 3] = 0

    def rivet(self, x, y, base=None, light=None, dark=None):
        """Rivet 2 x 2 : reflet en haut a gauche, ombre en bas a droite."""
        base = PAL["iron_l"] if base is None else base
        light = PAL["iron_ll"] if light is None else light
        dark = PAL["iron_dd"] if dark is None else dark
        self.pxc(x, y, light)
        self.pxc(x + 1, y, base)
        self.pxc(x, y + 1, base)
        self.pxc(x + 1, y + 1, dark)

    def out(self):
        return np.clip(self.a, 0, 255)


# ---------------------------------------------------------------- bois
def _planks(cv, base, light, dark, seam, ph=4, vertical=False, nails=True, knots=True, joints=True):
    """Planches de ph pixels, fil du bois le long des planches, joints decales, clous, noeuds."""
    W, H = (cv.h, cv.w) if vertical else (cv.w, cv.h)
    a = np.zeros((H, W, 3), float)
    rng = cv.rng
    rows = H // ph
    for r in range(rows):
        y0 = r * ph
        tone = rng.uniform(-0.18, 0.18)
        col = mix(base, light if tone > 0 else dark, abs(tone))
        a[y0:y0 + ph, :] = col
        # fil du bois : stries horizontales de longueur variable
        for _ in range(int(W / 5)):
            y = y0 + rng.integers(0, ph)
            x = rng.integers(0, W)
            L = rng.integers(3, 14)
            t = rng.uniform(0.15, 0.4)
            c = dark if rng.random() < 0.6 else light
            for k in range(L):
                a[y, (x + k) % W] = mix(a[y, (x + k) % W], c, t)
        # aretes : liseré clair en haut, joint sombre en bas
        a[y0, :] = mix(a[y0, :], light, 0.35)
        a[y0 + ph - 1, :] = mix(a[y0 + ph - 1, :], seam, 0.85)
        # bouts de planches decales
        if joints:
            xj = (r * 37 + rng.integers(0, 9)) % W
            for xx in (xj, (xj + W // 2 + rng.integers(-6, 6)) % W):
                a[y0:y0 + ph - 1, xx] = seam
                a[y0:y0 + ph - 1, (xx + 1) % W] = mix(a[y0:y0 + ph - 1, (xx + 1) % W], light, 0.3)
                if nails and ph >= 3:
                    a[y0 + 1, (xx - 2) % W] = PAL["iron_d"]
                    a[y0 + 1, (xx + 3) % W] = PAL["iron_d"]
        if knots and rng.random() < 0.35:
            kx = rng.integers(0, W)
            ky = y0 + ph // 2
            a[ky, kx % W] = seam
            a[ky, (kx + 1) % W] = mix(seam, dark, 0.5)
            a[max(y0, ky - 1), kx % W] = mix(a[max(y0, ky - 1), kx % W], dark, 0.5)
    a += rng.normal(0, 3.0, a.shape)
    if vertical:
        a = a.transpose(1, 0, 2)
    cv.a[..., :3] = a


def p_planks(cv):
    _planks(cv, PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"])
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_planks_v(cv):
    _planks(cv, PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"], vertical=True)


def p_dplanks(cv):
    _planks(cv, PAL["dwood"], PAL["dwood_l"], PAL["dwood_d"], PAL["dwood_dd"])
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_dplanks_v(cv):
    _planks(cv, PAL["dwood"], PAL["dwood_l"], PAL["dwood_d"], PAL["dwood_dd"], vertical=True)


def p_mplanks(cv):
    _planks(cv, PAL["mwood"], PAL["mwood_l"], PAL["mwood_d"], PAL["mwood_dd"], nails=False)
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_mplanks_v(cv):
    _planks(cv, PAL["mwood"], PAL["mwood_l"], PAL["mwood_d"], PAL["mwood_dd"], vertical=True, nails=False)


def p_mpanel(cv):
    """Panneau d'acajou a plate-bande : champ vertical, chanfreins clair (haut, gauche) et sombre, filet d'or."""
    w, h = cv.w, cv.h
    _planks(cv, PAL["mwood"], PAL["mwood_l"], PAL["mwood_d"], PAL["mwood_dd"], ph=8, vertical=True, nails=False,
            joints=False)
    a = cv.a
    for k in range(3):
        t = 0.5 - 0.12 * k
        a[k, k:w - k, :3] = mix(a[k, k:w - k, :3], PAL["mwood_l"], t)
        a[k:h - k, k, :3] = mix(a[k:h - k, k, :3], PAL["mwood_l"], t)
        a[h - 1 - k, k:w - k, :3] = mix(a[h - 1 - k, k:w - k, :3], PAL["mwood_dd"], t + 0.2)
        a[k:h - k, w - 1 - k, :3] = mix(a[k:h - k, w - 1 - k, :3], PAL["mwood_dd"], t + 0.2)
    cv.rect(4, 4, w - 4, 5, PAL["gold_l"])
    cv.rect(4, h - 5, w - 4, h - 4, PAL["gold_d"])
    cv.rect(4, 4, 5, h - 4, PAL["gold"])
    cv.rect(w - 5, 4, w - 4, h - 4, PAL["gold_d"])


def p_mbeam_h(cv):
    _beam(cv, PAL["mwood_d"], PAL["mwood_l"], PAL["mwood_dd"], PAL["mwood_dd"])
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_mbeam_v(cv):
    _beam(cv, PAL["mwood_d"], PAL["mwood_l"], PAL["mwood_dd"], PAL["mwood_dd"], vertical=True)


def p_floor(cv):
    _planks(cv, mix(PAL["wood"], PAL["wood_d"], 0.35), PAL["wood"], PAL["wood_dd"], PAL["wood_dd"], ph=5)


def _beam(cv, base, light, dark, seam, vertical=False):
    """Poutre en bande : fil du bois le long de u, arete claire en haut, ombre en bas, extremites sans joint."""
    W, H = (cv.h, cv.w) if vertical else (cv.w, cv.h)
    a = np.zeros((H, W, 3), float)
    rng = cv.rng
    a[:] = base
    for _ in range(W * H // 6):
        y = rng.integers(0, H)
        x = rng.integers(0, W)
        L = rng.integers(3, 12)
        c = dark if rng.random() < 0.6 else light
        t = rng.uniform(0.15, 0.45)
        for k in range(L):
            a[y, (x + k) % W] = mix(a[y, (x + k) % W], c, t)
    a[0, :] = mix(a[0, :], light, 0.55)
    a[1, :] = mix(a[1, :], light, 0.2)
    a[H - 1, :] = mix(a[H - 1, :], seam, 0.75)
    a[H - 2, :] = mix(a[H - 2, :], dark, 0.3)
    # fentes et petits noeuds
    for _ in range(W // 16):
        x = rng.integers(0, W)
        y = rng.integers(2, H - 2)
        a[y, x] = seam
        a[y, (x + 1) % W] = mix(seam, dark, 0.5)
    a += rng.normal(0, 3.0, a.shape)
    if vertical:
        a = a.transpose(1, 0, 2)
    cv.a[..., :3] = a


def p_beam_h(cv):
    _beam(cv, PAL["wood"], PAL["wood_ll"], PAL["wood_d"], PAL["wood_dd"])
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_beam_v(cv):
    _beam(cv, PAL["wood"], PAL["wood_ll"], PAL["wood_d"], PAL["wood_dd"], vertical=True)


def p_lbeam_h(cv):
    _beam(cv, PAL["wood_l"], PAL["wood_ll"], PAL["wood"], PAL["wood_d"])
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_lbeam_v(cv):
    _beam(cv, PAL["wood_l"], PAL["wood_ll"], PAL["wood"], PAL["wood_d"], vertical=True)


def p_dbeam_h(cv):
    _beam(cv, PAL["dwood"], PAL["dwood_l"], PAL["dwood_d"], PAL["dwood_dd"])
    _edge_shade(cv, top=0.1, bottom=0.16)      # 1.50.3 : reflet en haut, ombre en bas


def p_dbeam_v(cv):
    _beam(cv, PAL["dwood"], PAL["dwood_l"], PAL["dwood_d"], PAL["dwood_dd"], vertical=True)


def p_end(cv):
    """Bois de bout : cernes concentriques."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2)
            t = 0.5 + 0.5 * math.sin(r * 1.7)
            c = mix(PAL["wood_d"], PAL["wood_l"], 0.3 + 0.4 * t)
            if i in (0, w - 1) or j in (0, h - 1):
                c = PAL["wood_dd"]
            cv.px(i, j, c)
    cv.jitter(3)


def p_dend(cv):
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2)
            t = 0.5 + 0.5 * math.sin(r * 1.7)
            c = mix(PAL["dwood_d"], PAL["dwood_l"], 0.3 + 0.4 * t)
            if i in (0, w - 1) or j in (0, h - 1):
                c = PAL["dwood_dd"]
            cv.px(i, j, c)
    cv.jitter(3)


def p_spoke(cv):
    """Rayon de roue (bande verticale : fil du bois le long de v). 1.54.10 (V1i, photos) : bois brun (ton par defaut,
    voir roues_bois), arete claire d'un cote et ombre de l'autre, a la place des rayons de laiton dore."""
    _rayon_bois(cv, "brun")


# ---------------------------------------------------------------- metaux
def _metal(cv, base, light, dark, k=5.0, pits=0.02, rust=0.0):
    cv.fill(base)
    cv.jitter(k)
    rng = cv.rng
    n = int(cv.w * cv.h * pits)
    for _ in range(n):
        x, y = rng.integers(0, cv.w), rng.integers(0, cv.h)
        cv.blend(x, y, dark, rng.uniform(0.3, 0.7))
    for _ in range(n // 2):
        x, y = rng.integers(0, cv.w), rng.integers(0, cv.h)
        cv.blend(x, y, light, rng.uniform(0.2, 0.5))
    for _ in range(int(cv.w * cv.h * rust)):
        x, y = rng.integers(0, cv.w), rng.integers(0, cv.h)
        cv.blend(x, y, PAL["rust"], rng.uniform(0.3, 0.6))
        cv.blend(x + 1, y, PAL["rust"], rng.uniform(0.1, 0.4))


def p_iron(cv):
    _metal(cv, PAL["iron"], PAL["iron_l"], PAL["iron_d"], k=3.5, pits=0.025)    # 1.51 : fer net, sans rouille
    _edge_shade(cv, top=0.12, bottom=0.12)


def p_ironriv(cv):
    _metal(cv, PAL["iron"], PAL["iron_l"], PAL["iron_d"], k=3.5, pits=0.025)
    for y in range(3, cv.h, 8):
        for x in range(3, cv.w, 8):
            cv.rivet(x, y)


def p_darkiron(cv):
    _metal(cv, PAL["iron_d"], PAL["iron"], PAL["iron_dd"], pits=0.06)


def _edge_shade(cv, top=0.14, bottom=0.2, rows=2):
    """1.50.2 : reflet sur l'arete haute, ombre sur les rangs du bas (lecture des biseaux et des volumes)."""
    a = cv.a[..., :3].astype(float)
    a[0] = a[0] + (255.0 - a[0]) * top
    for k in range(rows):
        a[cv.h - 1 - k] *= 1.0 - bottom * (rows - k) / rows
    cv.a[..., :3] = np.clip(a, 0, 255).astype(cv.a.dtype)


def p_steel(cv):
    """Tole d'acier claire du fourgon : poussiere, coulures, quelques taches de rouille."""
    _metal(cv, PAL["steel"], PAL["steel_l"], PAL["steel_d"], k=4.0, pits=0.06, rust=0.015)
    rng = cv.rng
    for _ in range(cv.w // 6):                     # coulures verticales
        x = rng.integers(0, cv.w)
        y = rng.integers(0, cv.h)
        for k in range(rng.integers(3, 10)):
            cv.blend(x, y + k, PAL["steel_d"], 0.35)
    _edge_shade(cv)


def p_steelriv(cv):
    p_steel(cv)
    for y in range(3, cv.h, 8):
        for x in range(3, cv.w, 8):
            cv.rivet(x, y, PAL["steel_l"], rgb("e0d8c4"), PAL["steel_dd"])


def p_steelplate(cv):
    """1.53 (photo) : grande plaque de fer du fourgon, bord sombre, rivets serres tout autour, reflet en haut."""
    p_steel(cv)
    w, h = cv.w, cv.h
    cv.rect(0, 0, w, 1, PAL["steel_dd"])
    cv.rect(0, h - 1, w, h, PAL["steel_dd"])
    cv.rect(0, 0, 1, h, PAL["steel_dd"])
    cv.rect(w - 1, 0, w, h, PAL["steel_dd"])
    cv.rect(1, 1, w - 1, 2, PAL["steel_l"])
    for x in range(4, w - 2, 6):
        cv.rivet(x, 3, PAL["steel_l"], rgb("e0d8c4"), PAL["steel_dd"])
        cv.rivet(x, h - 5, PAL["steel_l"], rgb("e0d8c4"), PAL["steel_dd"])
    for y in range(10, h - 6, 6):
        cv.rivet(3, y, PAL["steel_l"], rgb("e0d8c4"), PAL["steel_dd"])
        cv.rivet(w - 5, y, PAL["steel_l"], rgb("e0d8c4"), PAL["steel_dd"])


def p_gold(cv):
    """1.51 : laiton dore propre, demi-tons doux, reflet franc sur l'arete haute, ombre en bas."""
    _metal(cv, PAL["gold"], PAL["gold_l"], PAL["gold_d"], k=3.0, pits=0.012)
    _edge_shade(cv, top=0.32, bottom=0.2)


def p_brass(cv):
    _metal(cv, PAL["brass"], PAL["brass_l"], PAL["brass_d"], k=3.0, pits=0.015)   # 1.51 : propre, a reflet
    _edge_shade(cv, top=0.3, bottom=0.2)


def p_brassplate(cv):
    """Toit blinde en laiton : plaques de 2 blocs, bords sombres, reflets, rivets aux joints."""
    _metal(cv, PAL["gold"], PAL["gold_l"], PAL["gold_d"], k=5.0, pits=0.04)
    rng = cv.rng
    for _ in range(cv.w * cv.h // 30):
        x, y = rng.integers(0, cv.w), rng.integers(0, cv.h)
        cv.blend(x, y, PAL["gold_ll"], 0.4)
    for _ in range(cv.w * cv.h // 50):
        x, y = rng.integers(0, cv.w), rng.integers(0, cv.h)
        cv.blend(x, y, PAL["gold_dd"], 0.5)
    for x in range(0, cv.w, 32):
        cv.a[:, x, :3] = PAL["gold_dd"]
        cv.a[:, (x + 1) % cv.w, :3] = mix(PAL["gold_d"], PAL["gold"], 0.4)
        for y in range(4, cv.h, 8):
            cv.rivet(x + 3, y, PAL["gold_l"], PAL["gold_ll"], PAL["gold_dd"])
    # 1.53 (photo) : volutes gravees au milieu de chaque plaque (deux crosses affrontees et une tige)
    for x0 in range(0, cv.w, 32):
        for y0 in range(0, cv.h, 32):
            cx, cy = x0 + 16, y0 + 16
            for t in np.linspace(0, 1.6 * math.pi, 40):
                r = 2.0 + 1.6 * t
                for sgn in (-1, 1):
                    px = cx + sgn * (6 - r * math.cos(t))
                    py = cy - 3 + r * math.sin(t) * 0.8
                    cv.blend(int(px), int(py), PAL["gold_dd"], 0.75)
                    cv.blend(int(px), int(py) + 1, PAL["gold_ll"], 0.35)
            for yy in range(cy - 2, cy + 9):
                cv.blend(cx, yy, PAL["gold_dd"], 0.7)
                cv.blend(cx + 1, yy, PAL["gold_ll"], 0.3)
    _edge_shade(cv, top=0.2, bottom=0.18)


def p_copper(cv):
    _metal(cv, rgb("b0683a"), rgb("dc9864"), rgb("6a3418"), pits=0.04)


def _band(cv, base, light, dark, deep, rivets=False, vertical=False, rbase=None, rl=None, rd=None):
    """Bande metallique (sangle, galon) : arete claire, ombre, rivets au milieu tous les 8 px."""
    W, H = (cv.h, cv.w) if vertical else (cv.w, cv.h)
    t = Cv(W, H, int(cv.rng.integers(1 << 30)))
    _metal(t, base, light, dark, k=4.0, pits=0.04)
    t.a[0, :, :3] = mix(t.a[0, :, :3], light, 0.7)
    t.a[1, :, :3] = mix(t.a[1, :, :3], light, 0.25)
    t.a[H - 1, :, :3] = deep
    t.a[H - 2, :, :3] = mix(t.a[H - 2, :, :3], dark, 0.5)
    if rivets:
        y = H // 2 - 1
        for x in range(3, W, 8):
            t.rivet(x, y, rbase, rl, rd)
    a = t.a
    if vertical:
        a = a.transpose(1, 0, 2)
    cv.a[...] = a


def p_strap_h(cv):
    _band(cv, PAL["iron"], PAL["iron_l"], PAL["iron_d"], PAL["iron_dd"], rivets=True)


def p_strap_v(cv):
    _band(cv, PAL["iron"], PAL["iron_l"], PAL["iron_d"], PAL["iron_dd"], rivets=True, vertical=True)


def p_trim_h(cv):
    _band(cv, PAL["gold"], PAL["gold_ll"], PAL["gold_d"], PAL["gold_dd"])


def p_trim_v(cv):
    _band(cv, PAL["gold"], PAL["gold_ll"], PAL["gold_d"], PAL["gold_dd"], vertical=True)


def p_trimriv_h(cv):
    _band(cv, PAL["gold"], PAL["gold_ll"], PAL["gold_d"], PAL["gold_dd"], rivets=True,
          rbase=PAL["gold_l"], rl=PAL["gold_ll"], rd=PAL["gold_dd"])


def p_trimriv_v(cv):
    _band(cv, PAL["gold"], PAL["gold_ll"], PAL["gold_d"], PAL["gold_dd"], rivets=True, vertical=True,
          rbase=PAL["gold_l"], rl=PAL["gold_ll"], rd=PAL["gold_dd"])


def p_brass_h(cv):
    _band(cv, PAL["brass"], PAL["brass_l"], PAL["brass_d"], PAL["gold_dd"])


def p_brass_v(cv):
    _band(cv, PAL["brass"], PAL["brass_l"], PAL["brass_d"], PAL["gold_dd"], vertical=True)


def _dstrap(cv, vertical=False):
    """Sangle de bois sombre a clous d'or (arceaux de la bache) : bande, clou tous les 8 px."""
    W, H = (cv.h, cv.w) if vertical else (cv.w, cv.h)
    t = Cv(W, H, int(cv.rng.integers(1 << 30)))
    _beam(t, rgb("5a3a1e"), rgb("84582c"), rgb("3a2410"), rgb("24160a"))
    y = H // 2 - 1
    for x in range(3, W, 8):
        t.rivet(x, y, PAL["gold_l"], PAL["gold_ll"], PAL["gold_dd"])
    a = t.a
    if vertical:
        a = a.transpose(1, 0, 2)
    cv.a[...] = a


def p_dstrap_h(cv):
    _dstrap(cv)


def p_dstrap_v(cv):
    _dstrap(cv, vertical=True)


# 1.54.10 (V1i, photos) : rais et jantes en bois, bandage de fer sombre et fin. Deux tons de bois (base, clair, sombre,
# joint) : « brun », le bois de la caisse (ton par defaut des MATERIALS), et « dore », le chene dore des rayons des
# photos (plus jaune et plus franc). Chaque vehicule prend celui qui tient sa zone roues a moins de 30 % de la photo en
# saturation (tools/montures/teinte_jeu.py) : roues_bois(ton) en extra de l'Atlas.
BOIS_ROUE = {
    "brun": (PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"]),
    "dore": (rgb("b0701a"), rgb("e0a43e"), rgb("78480e"), rgb("482a08")),
}


def _jante_bois(cv, base, light, dark, deep, boulon=False):
    """Flanc d'un troncon de jante en bois, fil du bois le long du troncon ; bandage de fer sombre et fin sur l'arete
    exterieure (les deux rangs du haut : haut de la face = exterieur de la roue), arete claire du bois juste dessous,
    ombre sur l'arete interieure, joints sombres aux bouts ; boulon de fer au milieu en option."""
    w, h = cv.w, cv.h
    rng = cv.rng
    a = np.zeros((h, w, 3), float)
    a[:] = base
    for _ in range(w * h // 5):                     # fil du bois
        y = rng.integers(2, h)
        x = rng.integers(0, w)
        c = dark if rng.random() < 0.6 else light
        t = rng.uniform(0.15, 0.4)
        for k in range(rng.integers(3, 9)):
            a[y, (x + k) % w] = mix(a[y, (x + k) % w], c, t)
    a[2, :] = mix(a[2, :], light, 0.35)
    a[h - 1, :] = mix(a[h - 1, :], deep, 0.7)
    a[:, 0] = mix(a[:, 0], deep, 0.6)
    a[:, w - 1] = mix(a[:, w - 1], deep, 0.6)
    a += rng.normal(0, 2.5, a.shape)
    a[0, :] = mix(PAL["iron_d"], PAL["iron"], 0.35) + rng.normal(0, 3.0, (w, 3))   # bandage de fer
    a[1, :] = PAL["iron_dd"]
    cv.a[..., :3] = a
    if boulon:
        cv.rivet(w // 2 - 1, h // 2, PAL["iron_l"], PAL["iron_ll"], PAL["iron_dd"])


def _jante_dessous(cv, ton):
    base, light, dark, deep = BOIS_ROUE[ton]
    _beam(cv, mix(base, dark, 0.3), light, dark, deep)
    cv.a[0, :, :3] = mix(cv.a[0, :, :3], deep, 0.6)


def _crampon(cv, ton):
    base, light, dark, deep = BOIS_ROUE[ton]
    _jante_bois(cv, base, light, dark, deep, boulon=True)


def _retrait(cv, ton):
    base, light, dark, deep = BOIS_ROUE[ton]
    _jante_bois(cv, mix(base, dark, 0.45), base, deep, deep)


def _rayon_bois(cv, ton):
    base, light, dark, deep = BOIS_ROUE[ton]
    _beam(cv, base, light, dark, deep, vertical=True)


def p_rim(cv):
    """Jante (bande) : dessous et bouts des troncons. 1.54.10 (V1i, photos) : bois, fil le long de u, aretes sombres en
    haut et en bas (joints et aretes, dans les deux sens de pose)."""
    _jante_dessous(cv, "brun")


def p_rimseg(cv):
    """Flanc d'un crampon de jante. 1.54.10 (V1i, photos) : bois sous un bandage de fer sombre et fin, boulon de fer au
    milieu (avant : fer d'un bloc)."""
    _crampon(cv, "brun")


def p_rimseg2(cv):
    """Flanc d'un troncon de jante en retrait, entre deux crampons : meme bois, plus sombre, sans boulon."""
    _retrait(cv, "brun")


def roues_bois(ton):
    """Materiaux des roues au ton voulu (BOIS_ROUE), a passer en extra a l'Atlas : memes noms et memes tailles que dans
    MATERIALS, donc ni les graines ni le rangement de l'atlas ne bougent."""
    return {"rim": (16, 8, lambda cv: _jante_dessous(cv, ton)), "rimseg": (16, 8, lambda cv: _crampon(cv, ton)),
            "rimseg2": (16, 8, lambda cv: _retrait(cv, ton)), "spoke": (6, 32, lambda cv: _rayon_bois(cv, ton))}


def p_gspoke(cv):
    """Rayon de laiton dore (bande verticale) : reflet franc au milieu, aretes sombres."""
    w, h = cv.w, cv.h
    _metal(cv, PAL["gold"], PAL["gold_l"], PAL["gold_d"], k=3.0, pits=0.01)
    for j in range(h):
        for i in range(w):
            x = (i + 0.5) / w - 0.5
            if abs(x) > 0.36:
                cv.blend(i, j, PAL["gold_dd"], 0.6)
            elif -0.2 < x < 0.02:
                cv.blend(i, j, PAL["gold_ll"], 0.5)


def p_hubcap(cv):
    """Chapeau de moyeu. 1.54.10 (V1i, photos) : fer bombe (avant : laiton), reflet en haut a gauche, ecrou sombre au
    centre."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, (j + 0.5) / h - 0.5
            r = max(abs(x), abs(y))
            c = mix(PAL["iron_l"], PAL["iron_d"], min(1, max(0, x + y + 0.6)))
            if r > 0.44:
                c = PAL["iron_dd"]
            elif r > 0.38:
                c = PAL["iron_ll"] if x + y < 0 else PAL["iron_d"]
            if r < 0.2:
                c = PAL["iron_ll"] if x + y < -0.05 else PAL["iron"]
                if r < 0.07:
                    c = PAL["iron_dd"]
            cv.px(i, j, c)
    cv.jitter(2)


def p_hubface(cv):
    """Platine du moyeu (face exterieure) : laiton a dents d'engrenage peintes, boulons aux coins."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, (j + 0.5) / h - 0.5
            r = max(abs(x), abs(y))
            c = mix(PAL["gold"], PAL["gold_d"], 0.5 + (x + y) * 0.6)
            if r > 0.45:
                c = PAL["gold_dd"]
            elif r > 0.4:
                c = PAL["gold_l"] if x + y < 0 else PAL["gold_d"]
            cv.px(i, j, c)
    for (bx, by) in ((2, 2), (w - 4, 2), (2, h - 4), (w - 4, h - 4)):
        cv.rivet(bx, by, PAL["iron_l"], PAL["iron_ll"], PAL["iron_dd"])
    cv.jitter(2)


def p_hubface_fer(cv):
    """1.54.10 (V1i) : platine de moyeu en fer (charrette, photo 11), boulons aux coins. Pas dans MATERIALS : le
    vehicule la passe en extra a la place de hubface (meme nom, meme taille : ni graine ni rangement ne bougent)."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, (j + 0.5) / h - 0.5
            r = max(abs(x), abs(y))
            c = mix(PAL["iron"], PAL["iron_d"], 0.5 + (x + y) * 0.6)
            if r > 0.45:
                c = PAL["iron_dd"]
            elif r > 0.4:
                c = PAL["iron_l"] if x + y < 0 else PAL["iron_d"]
            cv.px(i, j, c)
    for (bx, by) in ((2, 2), (w - 4, 2), (2, h - 4), (w - 4, h - 4)):
        cv.rivet(bx, by, PAL["iron_l"], PAL["iron_ll"], PAL["iron_dd"])
    cv.jitter(2)


# ---------------------------------------------------------------- toile, tissus, cuir
def p_canvas(cv):
    """Toile de bache beige : laizes, plis, taches brunes d'usure, bas sali."""
    rng = cv.rng
    w, h = cv.w, cv.h
    a = np.zeros((h, w, 3), float)
    for i in range(w):
        f = 0.5 + 0.5 * math.sin(i * 0.21 + 0.6 * math.sin(i * 0.05))
        a[:, i] = mix(PAL["canvas_d"], PAL["canvas_l"], 0.35 + 0.5 * f)
    for x in range(0, w, 32):                       # coutures des laizes
        a[:, x] = mix(a[:, x], PAL["canvas_s"], 0.6)
        a[:, (x + 1) % w] = mix(a[:, (x + 1) % w], PAL["canvas_l"], 0.4)
    for _ in range(14):                             # taches
        cx, cy = rng.integers(0, w), rng.integers(0, h)
        rr = rng.uniform(2, 7)
        for j in range(int(cy - rr - 1), int(cy + rr * 2 + 1)):
            for i in range(int(cx - rr - 1), int(cx + rr + 1)):
                d = math.hypot((i - cx) / rr, (j - cy) / (rr * 2))
                if d < 1 and rng.random() < 0.85 - d * 0.5:
                    a[j % h, i % w] = mix(a[j % h, i % w], PAL["canvas_s"], 0.35 * (1 - d) + 0.1)
    a += rng.normal(0, 3.0, a.shape)
    for j in range(h):                              # 1.50.2 : ombre en bas de chaque laie
        a[j] *= 1.0 - 0.16 * max(0.0, (j / h - 0.55) / 0.45)
    cv.a[..., :3] = a


def p_canvas_in(cv):
    p_canvas(cv)
    cv.a[..., :3] *= 0.72


def p_cushion(cv):
    """Coussin de velours rouge capitonne (boutons d'or)."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            u, v = (i % 8) / 8.0, (j % 8) / 8.0
            d = math.hypot(u - 0.5, v - 0.5)
            c = mix(PAL["red_l"], PAL["red_d"], min(1, d * 1.6))
            cv.px(i, j, c)
    for y in range(3, h, 8):
        for x in range(3, w, 8):
            cv.px(x, y, PAL["gold_l"])
            cv.px(x + 1, y + 1, PAL["gold_d"])
    cv.jitter(3)


def p_redcloth(cv):
    cv.fill(PAL["red"])
    for i in range(cv.w):
        f = 0.5 + 0.5 * math.sin(i * 0.9)
        cv.a[:, i, :3] = mix(PAL["red_d"], PAL["red_l"], 0.25 + 0.5 * f)
    cv.jitter(3)


def p_curtain(cv):
    """Rideau rouge a plis verticaux, embrasse doree au tiers inferieur, ourlet d'or."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            f = 0.5 + 0.5 * math.sin(i * 1.3 + j * 0.03)
            c = mix(PAL["red_dd"], PAL["red_l"], 0.2 + 0.7 * f)
            cv.px(i, j, c)
    tie = int(h * 0.62)
    cv.rect(0, tie, w, tie + 2, PAL["gold"])
    cv.rect(0, tie + 1, w, tie + 2, PAL["gold_d"])
    cv.rect(0, h - 2, w, h, PAL["gold_d"])
    cv.rect(0, 0, w, 2, PAL["gold_d"])
    cv.jitter(3)


def p_leather(cv):
    _metal(cv, PAL["leather"], PAL["leather_l"], PAL["leather_d"], k=4.0, pits=0.05)


def p_rope(cv):
    """Corde (bande) : torons en diagonale."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            t = ((i + j * 1.5) % 4) / 4.0
            cv.px(i, j, mix(PAL["rope_l"], PAL["rope_d"], t))
    cv.jitter(3)


def p_burlap(cv):
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            c = PAL["burlap_l"] if (i + j) % 2 == 0 else PAL["burlap"]
            if j % 4 == 3:
                c = mix(c, PAL["burlap_d"], 0.4)
            cv.px(i, j, c)
    cv.jitter(5)


def p_shadow(cv):
    cv.fill(PAL["shadow"])
    cv.jitter(2)


def p_soot(cv):
    _metal(cv, PAL["soot"], rgb("4a4440"), rgb("161210"), pits=0.04)


# ---------------------------------------------------------------- lumieres
def p_glow_lantern(cv):
    """Vitre de lanterne allumee : flamme blanche au centre, ambre jusqu'aux bords.
    1.54.11 (V1k, revue A2j) : plus de cadre iron_dd ni de meneau (les montants de fer de vlib.lantern font le cadre), et
    le degrade s'arrete a glow au lieu de descendre a glow_d : toute la vitre passe la luma 140, elle brille de jour.
    1.54.15 (V1l, contre-revue A2k) : la vitre etait unie en jeu (aucun pixel au-dessus de 230). Coeur (255, 250, 230)
    sur l'ovale central, un degrade de 1,5 texel vers glow, le bord garde a glow : avec le plancher 0,95 des lueurs, le
    coeur sort vers 237 en jeu. L'ovale de 6 x 8 texels de la revue ne donnait que 6 a 9 % de la lanterne au-dessus de
    230 (hors jeu) : il passe a 7,4 x 9,9 texels sur 12 x 16 (10 a 13 %), et 44 % des texels restent a glow."""
    w, h = cv.w, cv.h
    coeur = (255.0, 250.0, 230.0)
    a, b = w * 0.31, h * 0.31                       # demi-axes de l'ovale : 3,7 x 5 texels sur 12 x 16
    cx, cy = w * 0.5, h * 0.55                      # un peu sous le milieu, comme une flamme
    for j in range(h):
        for i in range(w):
            dx, dy = (i + 0.5 - cx) / a, (j + 0.5 - cy) / b
            r = math.hypot(dx, dy)
            t = min(1.0, max(0.0, (r - 1.0) * (a + b) / 2.0 / 1.5))   # 1,5 texel du bord de l'ovale a glow
            t = t * t * (3.0 - 2.0 * t)
            cv.px(i, j, mix(coeur, PAL["glow"], t))


def p_glow_window(cv):
    """Petite fenetre eclairee de l'interieur (fourgon) : silhouettes de banquette et de lampe, barreaux."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            c = mix(rgb("ffd27a"), rgb("b8641e"), min(1, abs(x - 0.5) * 1.2 + y * 0.5))
            if y > 0.72:
                c = mix(rgb("7a4416"), rgb("5a3010"), (i % 4) / 4)       # dossier de banquette
            cv.px(i, j, c)
    for (lx, ly) in ((int(w * 0.3), int(h * 0.3)), (int(w * 0.72), int(h * 0.36))):
        cv.px(lx, ly, PAL["glow_w"])
        cv.px(lx + 1, ly, PAL["glow_l"])
        cv.px(lx, ly + 1, PAL["glow_l"])
    for j in range(h):                              # barreaux
        for bx in (w // 3, 2 * w // 3):
            cv.px(bx, j, PAL["iron_dd"])
    cv.jitter(2)


def p_window_dark(cv):
    """1.54.11 (V1k, revue A2j) : fenetre du fourgon vue de jour : verre sombre (luma ~40, interieur dans l'ombre),
    dossier de banquette devine en bas, reflet pale en biais, deux barreaux ; la petite lampe allumee est une boite a
    part (glow_lampe_fen), seule emissive.
    1.54.15 (V1l, contre-revue A2k) : le verre gris-bleu se lisait comme un ecran noir. Interieur chaud, brun-roux
    autour de (66, 40, 20) comme la photo (meme luma, saturation doublee), un peu plus clair autour de la lampe, reflet
    pale et chaud, plus faible."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            c = mix(rgb("4a2c16"), rgb("3a2311"), min(1.0, abs(y - 0.45) * 1.6))
            d = math.hypot((x - 0.5) * 1.2, y - 0.45)
            c = mix(c, rgb("6e4220"), 0.6 * max(0.0, 1.0 - d / 0.3))         # interieur eclaire par la lampe
            if y > 0.72:
                c = mix(rgb("2e1c0e"), rgb("26170b"), (i % 4) / 4)       # dossier de banquette dans l'ombre
            r = abs((x - 0.15) - (1.0 - y) * 0.55)                       # reflet du ciel en biais
            if r < 0.06 and y < 0.7:
                c = mix(c, rgb("8a7a66"), 0.3 * (1 - r / 0.06))
            cv.px(i, j, c)
    for j in range(h):                              # barreaux
        for bx in (w // 3, 2 * w // 3):
            cv.px(bx, j, PAL["iron_dd"])
    cv.jitter(2)


def p_window_stained(cv):
    """Vitrail de la diligence : paysage bleu et vert vu a travers, plombs, coin rouge et or."""
    w, h = cv.w, cv.h
    rng = cv.rng
    for j in range(h):
        for i in range(w):
            x, y = i / w, j / h
            if y < 0.45:
                c = mix(rgb("a8d0ee"), rgb("6a9cd0"), y / 0.45)
            elif y < 0.6:
                c = mix(rgb("7aa060"), rgb("5a8040"), (y - 0.45) / 0.15)
            else:
                c = mix(rgb("c88a40"), rgb("8a5424"), (y - 0.6) / 0.4)      # interieur chaud (banquette)
            cv.px(i, j, c)
    # silhouette d'un passager (tete et epaules)
    cx = int(w * 0.62)
    for j in range(int(h * 0.42), h):
        for i in range(w):
            dx = abs(i - cx)
            if (j < h * 0.58 and math.hypot(dx, j - h * 0.5) < w * 0.14) or (j >= h * 0.6 and dx < w * 0.26):
                cv.px(i, j, mix(rgb("3a2a1e"), rgb("6a3a22"), (j / h)))
    # plombs
    for j in range(h):
        for i in range(w):
            if (i + j) % 7 == 0 and rng.random() < 0.5:
                cv.blend(i, j, PAL["iron_dd"], 0.35)
    for j in range(h):
        cv.px(w // 2, j, mix(PAL["iron_dd"], PAL["gold_d"], 0.3))
    for i in range(w):
        cv.px(i, h // 3, mix(PAL["iron_dd"], PAL["gold_d"], 0.3))
    cv.jitter(2)


def p_window_lit(cv):
    """1.53.5 (revue en jeu) : vitrail de la diligence eclaire de l'interieur, pour une vitre lumineuse (os glow_*) qui
    se voit la nuit comme sur la photo : lampe chaude au plafond, passager en ombre, banquette, plombs et coin de
    verres de couleur. Plus sombre qu'une lanterne : c'est une piece eclairee, pas une flamme."""
    w, h = cv.w, cv.h
    rng = cv.rng
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            d = math.hypot((x - 0.38) * 1.3, y - 0.22)
            c = mix(rgb("f2c27a"), rgb("c47a34"), min(1, d * 1.5))       # lampe du plafond, a gauche
            if y > 0.66:
                c = mix(rgb("8a4a20"), rgb("5e3016"), (y - 0.66) / 0.34)  # dossier de banquette
            cv.px(i, j, c)
    cx = int(w * 0.64)                                                    # passager (tete et epaules) en ombre
    for j in range(int(h * 0.36), h):
        for i in range(w):
            dx = abs(i - cx)
            if (j < h * 0.54 and math.hypot(dx, j - h * 0.45) < w * 0.14) or (j >= h * 0.56 and dx < w * 0.26):
                cv.px(i, j, mix(rgb("4a2a18"), rgb("6e3c20"), j / h))
    for j in range(h):                                                    # plombs en losanges, legers
        for i in range(w):
            if (i + j) % 7 == 0 and rng.random() < 0.5:
                cv.blend(i, j, PAL["iron_dd"], 0.3)
    for i in range(w):                                                    # imposte de verres de couleur
        for j in range(0, max(2, h // 9)):
            cv.px(i, j, (rgb("b8322a"), rgb("e0a83a"), rgb("3c6a9a"))[(i // 3) % 3])
    for j in range(h):
        cv.px(w // 2, j, mix(PAL["iron_dd"], PAL["gold_d"], 0.3))
    for i in range(w):
        cv.px(i, h // 3, mix(PAL["iron_dd"], PAL["gold_d"], 0.3))
    cv.jitter(2)


# ---------------------------------------------------------------- lion heraldique
_LION_SHAPES = [
    # (forme, parametres) en coordonnees normalisees (x vers la droite, y vers le bas) ; lion rampant tourne a gauche
    ("c", 0.28, 0.14, 0.085),              # tete
    ("c", 0.37, 0.16, 0.10),               # criniere
    ("c", 0.41, 0.26, 0.09),
    ("c", 0.33, 0.27, 0.07),
    ("e", 0.17, 0.155, 0.07, 0.042),       # mufle
    ("e", 0.20, 0.235, 0.05, 0.026),       # machoire
    ("c", 0.31, 0.05, 0.032),              # oreille
    ("k", 0.44, 0.34, 0.58, 0.62, 0.085),  # corps
    ("k", 0.40, 0.33, 0.24, 0.30, 0.036),  # patte avant haute
    ("k", 0.24, 0.30, 0.12, 0.22, 0.03),
    ("c", 0.10, 0.20, 0.042),
    ("k", 0.43, 0.42, 0.28, 0.47, 0.036),  # patte avant basse
    ("k", 0.28, 0.47, 0.16, 0.43, 0.03),
    ("c", 0.13, 0.42, 0.042),
    ("c", 0.58, 0.66, 0.09),               # cuisse
    ("k", 0.58, 0.70, 0.50, 0.84, 0.045),  # patte arriere d'appui
    ("k", 0.50, 0.84, 0.44, 0.95, 0.035),
    ("e", 0.40, 0.965, 0.065, 0.03),
    ("k", 0.55, 0.72, 0.38, 0.74, 0.04),   # patte arriere levee
    ("k", 0.38, 0.74, 0.27, 0.84, 0.035),
    ("c", 0.24, 0.855, 0.04),
    ("k", 0.66, 0.66, 0.80, 0.62, 0.024),  # queue
    ("k", 0.80, 0.62, 0.86, 0.48, 0.024),
    ("k", 0.86, 0.48, 0.82, 0.32, 0.024),
    ("k", 0.82, 0.32, 0.74, 0.24, 0.024),
    ("c", 0.72, 0.20, 0.045),              # touffe
    ("c", 0.775, 0.175, 0.03),
]


def _seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy + 1e-9)))
    return math.hypot(px - ax - vx * t, py - ay - vy * t)


def lion_mask(W, H, ss=6):
    """Masque du lion rampant (W x H pixels) : 0 fond, 1 figure, 2 contour, 3 detail sombre (oeil, griffes)."""
    cov = np.zeros((H, W))
    for j in range(H * ss):
        y = (j + 0.5) / (H * ss)
        for i in range(W * ss):
            x = (i + 0.5) / (W * ss)
            inside = False
            for s in _LION_SHAPES:
                if s[0] == "c":
                    inside = math.hypot(x - s[1], y - s[2]) < s[3]
                elif s[0] == "e":
                    inside = ((x - s[1]) / s[3]) ** 2 + ((y - s[2]) / s[4]) ** 2 < 1
                else:
                    inside = _seg_dist(x, y, s[1], s[2], s[3], s[4]) < s[5]
                if inside:
                    break
            if inside:
                cov[j // ss, i // ss] += 1
    m = (cov / (ss * ss) > 0.42).astype(int)
    out = m.copy()
    for j in range(H):
        for i in range(W):
            if m[j, i] == 0:
                n = 0
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        jj, ii = j + dj, i + di
                        if 0 <= jj < H and 0 <= ii < W and m[jj, ii] == 1:
                            n += 1
                if n:
                    out[j, i] = 2
    # oeil et langue
    ex, ey = int(0.25 * W), int(0.12 * H)
    if 0 <= ex < W and 0 <= ey < H and out[ey, ex] == 1:
        out[ey, ex] = 3
    for mx in range(int(0.12 * W), int(0.22 * W) + 1):          # gueule ouverte
        my = int(0.205 * H)
        if 0 <= my < H and out[my, mx] == 1:
            out[my, mx] = 3
    return out


def paint_lion(cv, x0, y0, W, H, gold=None, gold_l=None, gold_d=None, outline=None):
    """Lion d'or (masque lion_mask) peint en (x0, y0), ombre a droite, reflets a gauche."""
    gold = PAL["gold"] if gold is None else gold
    gold_l = PAL["gold_l"] if gold_l is None else gold_l
    gold_d = PAL["gold_d"] if gold_d is None else gold_d
    m = lion_mask(W, H)
    for j in range(H):
        for i in range(W):
            v = m[j, i]
            if v == 1:
                right = i + 1 < W and m[j, i + 1] != 1
                below = j + 1 < H and m[j + 1, i] != 1
                left = i > 0 and m[j, i - 1] != 1
                c = gold_d if (right or below) else (gold_l if left else gold)
                cv.pxc(x0 + i, y0 + j, c)
            elif v == 2 and outline is not None:
                cv.pxc(x0 + i, y0 + j, outline)
            elif v == 3:
                cv.pxc(x0 + i, y0 + j, PAL["red_dd"])


def _pennant(cv, x0, y0, w, h, field=None, border=None):
    """Fanion peint (champ rouge, bordure d'or, bas en dents de scie) avec le lion d'or."""
    field = PAL["red"] if field is None else field
    border = PAL["gold"] if border is None else border
    tooth = max(3, h // 7)
    for j in range(h):
        for i in range(w):
            # bas en trois pointes
            k = (i * 3.0 / w) % 1.0
            edge = h - tooth * (1 - abs(k - 0.5) * 2)
            if j > edge:
                continue
            c = field
            f = 0.5 + 0.5 * math.sin(i * 0.8)
            c = mix(field, PAL["red_l"], 0.18 * f)
            if i < 2 or i >= w - 2 or j < 2 or j > edge - 2:
                c = border if (i + j) % 5 else PAL["gold_l"]
                if i == 0 or i == w - 1 or j == 0:
                    c = PAL["gold_d"]
            cv.pxc(x0 + i, y0 + j, c)
    lw = w - 6
    lh = int(lw * 1.25)
    lh = min(lh, h - tooth - 6)
    lw = int(lh / 1.25)
    paint_lion(cv, x0 + (w - lw) // 2, y0 + 3 + (h - tooth - 6 - lh) // 2, lw, lh, outline=PAL["red_dd"])


def p_emblem_wood(cv):
    """Plaque peinte sur bois (charrette, chariot de manutention) : fanion rouge au lion d'or."""
    _planks(cv, PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"], vertical=True, joints=False, knots=False)
    _pennant(cv, 2, 1, cv.w - 4, cv.h - 2)


def p_emblem_canvas(cv):
    """Embleme peint sur la bache (chariot bache)."""
    p_canvas(cv)
    _pennant(cv, 2, 2, cv.w - 4, cv.h - 3)


def p_emblem_steel(cv):
    """Embleme peint sur la tole (fourgon blinde)."""
    p_steel(cv)
    _pennant(cv, 2, 1, cv.w - 4, cv.h - 2)


def p_medallion(cv):
    """Medaillon ovale de la diligence : cadre d'or en volutes, champ brun rouge, lion d'or."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w * 2 - 1, (j + 0.5) / h * 2 - 1
            r = math.hypot(x, y)
            if r > 1.0:
                cv.px(i, j, PAL["gold_dd"])
                cv.clear(i, j)
                continue
            if r > 0.8:
                a = math.atan2(y, x)
                c = PAL["gold_l"] if math.sin(a * 9) > 0 else PAL["gold"]
                if r > 0.94:
                    c = PAL["gold_d"]
            elif r > 0.74:
                c = PAL["gold_dd"]
            else:
                c = mix(rgb("6a2412"), rgb("4a160a"), r)
            cv.px(i, j, c)
    lw = int(w * 0.56)
    lh = int(lw * 1.25)
    paint_lion(cv, (w - lw) // 2, (h - lh) // 2, lw, lh, outline=rgb("3a1008"))
    cv.a[..., :3] += cv.rng.normal(0, 2, (h, w, 1))


def p_lion_carved(cv):
    """Panneau de bois sculpte au lion (dossier de la charrette) : relief en bois clair et ombre."""
    _planks(cv, PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"], vertical=True, joints=False)
    w, h = cv.w, cv.h
    cv.rect(1, 1, w - 1, 2, PAL["wood_ll"])
    cv.rect(1, h - 2, w - 1, h - 1, PAL["wood_dd"])
    cv.rect(1, 1, 2, h - 1, PAL["wood_ll"])
    cv.rect(w - 2, 1, w - 1, h - 1, PAL["wood_dd"])
    lw = w - 8
    lh = int(lw * 1.2)
    paint_lion(cv, 4, (h - lh) // 2, lw, lh, gold=PAL["wood_l"], gold_l=PAL["wood_ll"], gold_d=PAL["wood_dd"],
               outline=PAL["wood_d"])


# ---------------------------------------------------------------- caisses, tonneaux, sacs
def p_crate(cv):
    """Face de caisse : planches, cadre de fer, coins de laiton, croix de renfort, marque au pochoir."""
    w, h = cv.w, cv.h
    _planks(cv, PAL["wood_l"], PAL["wood_ll"], PAL["wood"], PAL["wood_d"], ph=max(4, h // 6), joints=False)
    b = max(2, w // 10)
    cv.rect(0, 0, w, b, PAL["iron"])
    cv.rect(0, h - b, w, h, PAL["iron"])
    cv.rect(0, 0, b, h, PAL["iron"])
    cv.rect(w - b, 0, w, h, PAL["iron"])
    cv.rect(0, 0, w, 1, PAL["iron_l"])
    cv.rect(0, 0, 1, h, PAL["iron_l"])
    cv.rect(0, h - 1, w, h, PAL["iron_dd"])
    cv.rect(w - 1, 0, w, h, PAL["iron_dd"])
    for (x, y) in ((0, 0), (w - b - 1, 0), (0, h - b - 1), (w - b - 1, h - b - 1)):
        cv.rect(x, y, x + b + 1, y + b + 1, PAL["gold"])
        cv.pxc(x + 1, y + 1, PAL["gold_ll"])
    # croix de renfort
    for k in range(b, w - b):
        y = b + int((k - b) * (h - 2 * b) / (w - 2 * b))
        cv.pxc(k, y, PAL["wood_d"])
        cv.pxc(k, y + 1, PAL["wood"])
    # marque (petit engrenage au pochoir)
    cx, cy = w // 2, h // 2
    for a in range(16):
        ang = a * math.pi / 8
        r = 3 if a % 2 else 4
        cv.pxc(cx + int(round(r * math.cos(ang))), cy + int(round(r * math.sin(ang))), PAL["gold_d"])
    cv.pxc(cx, cy, PAL["gold_d"])
    cv.jitter(2)


def p_crate_top(cv):
    p_crate(cv)


def p_barrel(cv):
    """Douelles de tonneau (bande verticale) avec deux cercles de fer."""
    w, h = cv.w, cv.h
    _planks(cv, PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"], ph=4, vertical=True, joints=False,
            nails=False)
    for y0 in (int(h * 0.18), int(h * 0.74)):
        cv.rect(0, y0, w, y0 + 2, PAL["iron"])
        cv.rect(0, y0, w, y0 + 1, PAL["iron_l"])


def p_barrel_top(cv):
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            c = mix(PAL["wood"], PAL["wood_l"], 0.5 + 0.3 * math.sin(i * 1.4))
            if i % 4 == 3:
                c = PAL["wood_d"]
            cv.px(i, j, c)
    cv.rect(0, 0, w, 1, PAL["iron"])
    cv.rect(0, h - 1, w, h, PAL["iron"])
    cv.rect(0, 0, 1, h, PAL["iron"])
    cv.rect(w - 1, 0, w, h, PAL["iron"])
    cv.jitter(2)


def p_sack(cv):
    p_burlap(cv)
    w, h = cv.w, cv.h
    cv.rect(0, h // 2 - 1, w, h // 2 + 1, PAL["rope"])


def p_roll(cv):
    """Couverture roulee (bande) : rouge et beige en rayures."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            c = PAL["red"] if (j // 2) % 3 else PAL["canvas_d"]
            cv.px(i, j, mix(c, PAL["red_d"], 0.3 * ((i % 3) == 0)))
    cv.jitter(3)


def p_gearplate(cv):
    """Engrenage de laiton peint sur fond de bois (decor des flancs)."""
    _planks(cv, PAL["wood"], PAL["wood_l"], PAL["wood_d"], PAL["wood_dd"], joints=False)
    w, h = cv.w, cv.h
    cx, cy = w / 2, h / 2
    R = min(w, h) / 2 - 1
    for j in range(h):
        for i in range(w):
            x, y = i + 0.5 - cx, j + 0.5 - cy
            r = math.hypot(x, y)
            a = math.atan2(y, x)
            tooth = (a / (2 * math.pi / 10)) % 1.0 < 0.5
            if (r < R * 0.78 or (r < R and tooth)) and r > R * 0.18:
                spoke = r < R * 0.6 and abs(((a / (2 * math.pi / 5)) % 1.0) - 0.5) < 0.38
                if r < R * 0.6 and not spoke and r > R * 0.32:
                    continue
                c = PAL["gold_l"] if (x + y) < 0 else PAL["gold_d"]
                if R * 0.55 < r < R * 0.7:
                    c = PAL["gold"]
                cv.px(i, j, c)
            elif r <= R * 0.18:
                cv.px(i, j, PAL["iron_d"])


def p_grille(cv):
    """Calandre de fer (avant du chariot de manutention) : barreaux verticaux."""
    w, h = cv.w, cv.h
    cv.fill(PAL["iron_dd"])
    for i in range(w):
        if i % 3 != 2:
            for j in range(h):
                cv.px(i, j, PAL["iron_l"] if i % 3 == 0 else PAL["iron"])
    cv.rect(0, 0, w, 1, PAL["iron_ll"])
    cv.rect(0, h - 1, w, h, PAL["iron_dd"])
    cv.jitter(2)


def p_gauge(cv):
    """Manometre : cadran creme, aiguille rouge, bord de laiton."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            r = math.hypot(i + 0.5 - w / 2, j + 0.5 - h / 2) / (w / 2)
            c = PAL["canvas_l"] if r < 0.7 else (PAL["gold_l"] if r < 0.85 else PAL["gold_d"])
            if r > 1:
                c = PAL["gold_dd"]
            cv.px(i, j, c)
    for k in range(w // 3):
        cv.pxc(w // 2 + k, h // 2 - k // 2, PAL["red"])
    cv.pxc(w // 2, h // 2, PAL["iron_dd"])


def p_door(cv):
    """Porte de la diligence : panneaux de bois sombre encadres d'or, poignee de laiton."""
    w, h = cv.w, cv.h
    _planks(cv, rgb("7a4a22"), rgb("9a6230"), rgb("4e2c12"), rgb("2e1a0a"), vertical=True, joints=False)
    for (x0, y0, x1, y1) in ((2, 2, w - 2, h // 2 - 1), (2, h // 2 + 1, w - 2, h - 2)):
        cv.rect(x0, y0, x1, y0 + 1, PAL["gold_l"])
        cv.rect(x0, y1 - 1, x1, y1, PAL["gold_d"])
        cv.rect(x0, y0, x0 + 1, y1, PAL["gold_l"])
        cv.rect(x1 - 1, y0, x1, y1, PAL["gold_d"])
    cv.rect(0, 0, w, 1, PAL["gold"])
    cv.rect(0, h - 1, w, h, PAL["gold_dd"])
    cv.rect(w - 5, h // 2 - 1, w - 2, h // 2 + 2, PAL["gold_l"])
    cv.pxc(w - 3, h // 2 + 1, PAL["gold_dd"])


def p_panel_red(cv):
    """Panneau peint rouge sombre a filets d'or (flancs de la diligence)."""
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            cv.px(i, j, mix(rgb("6e1c10"), rgb("8e2a18"), 0.5 + 0.5 * math.sin(j * 0.4 + i * 0.1)))
    cv.rect(1, 1, w - 1, 2, PAL["gold_l"])
    cv.rect(1, h - 2, w - 1, h - 1, PAL["gold_d"])
    cv.rect(1, 1, 2, h - 1, PAL["gold_l"])
    cv.rect(w - 2, 1, w - 1, h - 1, PAL["gold_d"])
    cv.jitter(3)


def p_glow_flame(cv):
    w, h = cv.w, cv.h
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, (j + 0.5) / h - 0.6
            d = math.hypot(x * 1.8, y)
            cv.px(i, j, mix(PAL["glow_w"], PAL["glow_d"], min(1, d * 2)))


# ---------------------------------------------------------------- catalogue et atlas
# nom : (largeur, hauteur, peintre)
MATERIALS = {
    "planks": (128, 64, p_planks), "planks_v": (64, 128, p_planks_v),
    "dplanks": (128, 64, p_dplanks), "dplanks_v": (64, 128, p_dplanks_v),
    "floor": (128, 64, p_floor),
    "canvas": (128, 128, p_canvas), "canvas_in": (64, 64, p_canvas_in),
    "steel": (128, 64, p_steel), "steelriv": (64, 64, p_steelriv), "steelplate": (64, 48, p_steelplate),
    "brassplate": (128, 64, p_brassplate),
    "iron": (64, 64, p_iron), "ironriv": (64, 64, p_ironriv), "darkiron": (32, 32, p_darkiron),
    "gold": (32, 32, p_gold), "brass": (32, 32, p_brass), "copper": (32, 32, p_copper),
    "beam_h": (64, 8, p_beam_h), "beam_v": (8, 64, p_beam_v),
    "lbeam_h": (64, 8, p_lbeam_h), "lbeam_v": (8, 64, p_lbeam_v),
    "dbeam_h": (64, 8, p_dbeam_h), "dbeam_v": (8, 64, p_dbeam_v),
    "strap_h": (64, 8, p_strap_h), "strap_v": (8, 64, p_strap_v),
    "trim_h": (64, 6, p_trim_h), "trim_v": (6, 64, p_trim_v),
    "trimriv_h": (64, 8, p_trimriv_h), "trimriv_v": (8, 64, p_trimriv_v),
    "brass_h": (64, 6, p_brass_h), "brass_v": (6, 64, p_brass_v),
    "dstrap_h": (64, 8, p_dstrap_h), "dstrap_v": (8, 64, p_dstrap_v),
    "rim": (16, 8, p_rim), "rimseg": (16, 8, p_rimseg), "rimseg2": (16, 8, p_rimseg2), "spoke": (6, 32, p_spoke),
    "gspoke": (6, 32, p_gspoke),
    "end": (16, 16, p_end), "dend": (16, 16, p_dend),
    "hubcap": (16, 16, p_hubcap), "hubface": (24, 24, p_hubface),
    "cushion": (32, 32, p_cushion), "redcloth": (32, 32, p_redcloth), "curtain": (12, 32, p_curtain),
    "leather": (32, 32, p_leather), "rope": (32, 4, p_rope), "burlap": (32, 32, p_burlap),
    "shadow": (16, 16, p_shadow), "soot": (16, 16, p_soot),
    "glow_lantern": (12, 16, p_glow_lantern), "glow_window": (24, 16, p_glow_window),
    "glow_flame": (8, 8, p_glow_flame),
    "window": (20, 28, p_window_stained),
    "emblem_wood": (28, 40, p_emblem_wood), "emblem_canvas": (32, 44, p_emblem_canvas),
    "emblem_steel": (24, 34, p_emblem_steel),
    "medallion": (30, 38, p_medallion), "lion_carved": (24, 28, p_lion_carved),
    "crate": (24, 24, p_crate), "barrel": (16, 24, p_barrel), "barrel_top": (12, 12, p_barrel_top),
    "sack": (16, 16, p_sack), "roll": (32, 8, p_roll),
    "gearplate": (24, 24, p_gearplate), "grille": (24, 12, p_grille), "gauge": (10, 10, p_gauge),
    "door": (20, 36, p_door), "panel_red": (32, 32, p_panel_red),
    "mplanks": (128, 64, p_mplanks), "mplanks_v": (64, 128, p_mplanks_v), "mpanel": (32, 32, p_mpanel),
    "mbeam_h": (64, 8, p_mbeam_h), "mbeam_v": (8, 64, p_mbeam_v),
}

# materiaux a grain (poutres) : variante horizontale / verticale, bois de bout
GRAIN = {
    "beam": ("beam_h", "beam_v", "end"), "lbeam": ("lbeam_h", "lbeam_v", "end"),
    "dbeam": ("dbeam_h", "dbeam_v", "dend"), "strap": ("strap_h", "strap_v", "iron"),
    "trim": ("trim_h", "trim_v", "gold"), "trimriv": ("trimriv_h", "trimriv_v", "gold"),
    "brassb": ("brass_h", "brass_v", "brass"), "dstrap": ("dstrap_h", "dstrap_v", "dend"), "spokeb": ("spoke", "spoke", "end"),
    "mbeam": ("mbeam_h", "mbeam_v", "dend"), "planksb": ("planks", "planks_v", "end"), "dplanksb": ("dplanks", "dplanks_v", "dend"),
}


def gain_teinte(c, gl, gs, plafond=0.8):
    """1.54.8 (V1h) : gain de teinte d'une zone sur des texels RGB (flottants) : écart au gris × gain de saturation, puis
    × gain de luma (comme v2lib). Quand la saturation monte, un texel ne dépasse pas la saturation TSV plafond (un texel
    déjà au-dessus ne bouge pas) : les gris et les bois prennent tout le gain, les cuirs et laitons francs ne virent pas
    au criard. Un texel qui dépasserait 255 est ramené en entier (sa teinte ne vire pas)."""
    y = (c @ np.array([0.299, 0.587, 0.114]))[..., None]
    k = gs
    if gs > 1.0:
        mx, mn = c.max(-1, keepdims=True), c.min(-1, keepdims=True)
        den = (mx - mn) - plafond * (mx - y)   # saturation TSV de y + k (c - y) : k (mx - mn) / (y + k (mx - y))
        lim = np.where(den > 1e-6, plafond * y / np.maximum(den, 1e-6), gs)
        k = np.clip(lim, 1.0, gs)
    v = (y + (c - y) * k) * gl
    v = v * np.minimum(1.0, 255.0 / np.maximum(v.max(-1, keepdims=True), 1e-6))
    return np.clip(v, 0, 255)


class Atlas:
    """Atlas 512 x 512 d'un vehicule : rangement en etageres, chaque materiau peint avec une graine propre."""

    def __init__(self, seed=0, tint=None, extra=None):
        mats = dict(MATERIALS)
        if extra:
            mats.update(extra)
        self.materials = mats
        order = sorted(mats.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))
        self.regions = {}
        x = y = row = 0
        for name, (w, h, _p) in order:
            if x + w > TEX:
                x, y, row = 0, y + row, 0
            self.regions[name] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row > TEX:
            raise ValueError("atlas plein")
        self.arr = np.zeros((TEX, TEX, 4), np.uint8)
        self.arr[..., :3] = (40, 30, 22)
        self.arr[..., 3] = 255
        for i, (name, (w, h, painter)) in enumerate(sorted(mats.items())):
            cv = Cv(w, h, (seed * 7919 + i * 104729) % (1 << 31))
            painter(cv)
            a = cv.out()
            if tint is not None and not name.startswith("glow"):
                a[..., :3] = tint(name, a[..., :3])
            x0, y0 = self.regions[name][:2]
            self.arr[y0:y0 + h, x0:x0 + w] = np.clip(a, 0, 255).astype(np.uint8)

    def variantes(self, v, en_place=False):
        """1.54.8 (V1h) : copies de matériaux avec un gain de teinte (v = {nom: (matériau de base, (gain luma, gain
        saturation))}), comme les tuiles à part de v2lib (V2j) : même motif, passé par gain_teinte. Rangées en
        étagères sous l'atlas déjà peint : les autres régions et leurs graines ne bougent pas.
        en_place : le gain est appliqué sur la région du matériau lui-même ({nom: (nom, gains)})."""
        if not v:
            return
        x, y, row = 0, max(r[1] + r[3] for r in self.regions.values()), 0
        for nom in sorted(v, key=lambda n: (-self.regions[v[n][0]][3], -self.regions[v[n][0]][2], n)):
            base, (gl, gs) = v[nom]
            bx, by, w, h = self.regions[base]
            if en_place:
                x, y = bx, by
            else:
                if x + w > TEX:
                    x, y, row = 0, y + row, 0
                if y + h > TEX:
                    raise ValueError("atlas plein (variantes de teinte)")
                self.regions[nom] = (x, y, w, h)
                self.materials[nom] = self.materials[base]
            self.arr[y:y + h, x:x + w, :3] = np.round(gain_teinte(self.arr[by:by + h, bx:bx + w, :3].astype(float), gl, gs)
                                                      ).astype(np.uint8)
            self.arr[y:y + h, x:x + w, 3] = self.arr[by:by + h, bx:bx + w, 3]
            x += w
            row = max(row, h)

    def image(self):
        from PIL import Image
        return Image.fromarray(self.arr, "RGBA")
