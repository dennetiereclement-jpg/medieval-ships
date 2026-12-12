"""Pièces communes des cinq animaux de l'équipe A1 (1.50.0) : pattes, selles, paquetages, yeux, sangles.

Toutes les coordonnées en pixels Blockbench (16 px = 1 bloc), avant vers −Z, gauche de l'animal vers −X. side = −1 pour
la gauche, +1 pour la droite.
"""
import math

import numpy as np

SIDES = ((-1, "l"), (1, "r"))


def _mirror(c, e, side):
    """Côté gauche (side < 0) par symétrie x -> −x : centre miroir, rotations autour de y et z inversées."""
    if side < 0:
        return np.array([-c[0], c[1], c[2]]), (e[0], -e[1], -e[2])
    return np.asarray(c, float), tuple(e)


def arc_band(m, bone, name, side, pa, pb, z0, z1, th, mat, wrap=(0.0, 0.0), end_len=2.4, ext=0.1, **kw):
    """Bande de plaque courbée : sa face extérieure suit le segment pa -> pb (x, y du côté droit, pa en haut), de z0 à z1,
    épaisseur th vers l'intérieur ; côté gauche par symétrie. wrap = (avant, arrière) : angle dont le bout de la bande se
    replie vers l'axe sur end_len, autour de l'arête extérieure (arêtes avant et arrière arrondies)."""
    from montlib import euler_zyx, rot_bb
    pa, pb = np.array([pa[0], pa[1], 0.0]), np.array([pb[0], pb[1], 0.0])
    v = pa - pb
    L = float(np.linalg.norm(v))
    v /= L
    Rb = rot_bb((0, 0, math.degrees(math.atan2(-v[0], v[1]))))
    n_out = Rb @ np.array([1.0, 0, 0])
    za = z0 + (end_len if wrap[0] else 0.0)
    zb = z1 - (end_len if wrap[1] else 0.0)
    base = (pa + pb) / 2 - n_out * th / 2
    parts = [(base + (0, 0, (za + zb) / 2), (th, L + ext, zb - za), Rb)]
    for ang, zend, sg in ((wrap[0], za, -1), (wrap[1], zb, 1)):
        if not ang:
            continue
        Ry = rot_bb((0, ang if sg < 0 else -ang, 0))
        hinge = np.array([th / 2, 0, 0])
        c_l = hinge + Ry @ (np.array([0, 0, sg * end_len / 2]) - hinge)
        parts.append((base + (0, 0, zend) + Rb @ c_l, (th, L + ext, end_len + 0.05), Rb @ Ry))
    out = []
    for c, size, R in parts:
        c, e = _mirror(c, euler_zyx(R), side)
        out.append(m.cbox(bone, name, c, size, mat, rot=e, **kw))
    return out


def arc_plates(m, bone, name, side, profile, z0, z1, th, mat, wrap=(0.0, 0.0), end_len=2.4, wrap_min=2.2, **kw):
    """Plaques courbées autour d'un tonneau : une bande arc_band par segment du profil (points x, y de la face extérieure,
    côté droit, du haut vers le bas). Les bandes plus courtes que wrap_min ne replient pas leurs bouts."""
    out = []
    for pa, pb in zip(profile[:-1], profile[1:]):
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        out += arc_band(m, bone, name, side, pa, pb, z0, z1, th, mat, wrap=wrap if L >= wrap_min else (0, 0),
                        end_len=end_len, **kw)
    return out


def band(m, bone, name, center, size, mat, gap=0.25):
    """Bande (sangle, frette) autour d'un volume de taille size centré en center : un cube un peu plus grand, court."""
    sx, sy, sz = size
    return m.cbox(bone, name, center, (sx + gap * 2, sy + gap * 2, sz), mat, **({"stitch": False} if mat.startswith("cuir") else {}))


def eye(m, head, name, center, side, size=(1.6, 1.6), glow="lueur", tone="orange", frame="fer"):
    """Œil lumineux sur un côté de la tête (normale ±X) : os glow_eye_<l|r>, cadre sombre autour."""
    c = np.asarray(center, float)
    g = m.bone(name, head, c)
    m.cbox(g, "glow_" + name, c + (side * 0.15, 0, 0), (0.3, size[1], size[0]), glow, glow=tone)
    if frame:
        fw = 0.45
        m.cbox(head, name + "_cadre_h", c + (side * 0.1, size[1] / 2 + fw / 2, 0), (0.3, fw, size[0] + 2 * fw), frame)
        m.cbox(head, name + "_cadre_b", c + (side * 0.1, -size[1] / 2 - fw / 2, 0), (0.3, fw, size[0] + 2 * fw), frame)
    return g


def saddle(m, parent, top_y, z0, z1, width, color="cuir", pommel_h=3.0, cantle_h=2.6, seat_dz=0.0, lift=1.0):
    """Selle : tapis, siège épais (lift), pommeau en corne étroite (il passe entre les jambes du cavalier, que Minecraft
    tend vers l'avant), troussequin. Rend (os, seat_y, z du milieu du siège)."""
    b = m.bone("saddle", parent, (0, top_y, (z0 + z1) / 2))
    w = width
    seat = top_y + 1.8 + lift
    # tapis aux coins arrondis (vu de dessus)
    m.rbox(b, "tapis", (-w / 2 - 0.6, top_y - 0.2, z0 - 0.8), (w / 2 + 0.6, top_y + 0.7, z1 + 0.8), "cuir_rouge", c=1.2, axis="y",
           diag=False, face_opts={"up": {"stitch": True}})
    # siège creusé : coussin plus bas que l'arcade avant et le troussequin
    m.rbox(b, "siege", (-w / 2 + 0.8, top_y + 0.7, z0 + 1.2), (w / 2 - 0.8, seat, z1 - 1.2), color, c=0.8, axis="z", diag=False)
    # pommeau : corne étroite à 8 pans, tête de laiton arrondie
    ph = top_y + pommel_h + lift * 0.5
    m.octo(b, "pommeau", (0, (top_y + 0.7 + ph) / 2, z0 + 0.9), "y", 0.85, ph - top_y - 0.7, color)
    m.octo(b, "pommeau_tete", (0, ph + 0.45, z0 + 0.8), "y", 0.95, 0.9, "laiton")
    # troussequin relevé, en arc : un panneau central et deux panneaux qui tournent vers l'avant, bord de laiton
    ch = top_y + cantle_h + lift
    half = w / 2 - 0.9
    for (x0, phi, dh) in ((-1.8, 0, 0.0), (1.7, 28, -0.5), (-1.7, -28, -0.5)):
        L = 3.6 if phi == 0 else half - 1.7
        R = rot_bb_y(phi)
        hinge = np.array([x0, 0, z1])
        c = hinge + R @ np.array([L / 2 if x0 > 0 or phi == 0 else -L / 2, 0, -1.0])
        m.cbox(b, "troussequin", (c[0], (top_y + 0.7 + ch + dh) / 2, c[2]), (L, ch + dh - top_y - 0.7, 2.0), color, rot=(0, phi, 0))
        m.cbox(b, "troussequin_bord", (c[0], ch + dh - 0.2, c[2]), (L + 0.3, 0.8, 2.4), "laiton", rot=(0, phi, 0))
    return b, seat, (z0 + z1) / 2 + seat_dz


def rot_bb_y(phi):
    c, s_ = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])


def stirrups(m, saddle_bone, x_out, top_y, z, low_y, mat_strap="cuir"):
    """Étrivières et étriers des deux côtés, à l'extérieur du flanc (x_out)."""
    for s, _ in SIDES:
        x = s * x_out
        m.box(saddle_bone, "etriviere", (x - 0.25, low_y + 1.6, z - 0.7), (x + 0.25, top_y, z + 0.7), mat_strap)
        m.box(saddle_bone, "etrier", (x - 0.4, low_y, z - 1.4), (x + 0.4, low_y + 0.5, z + 1.4), "fer")
        m.box(saddle_bone, "etrier", (x - 0.4, low_y + 0.5, z - 1.4), (x + 0.4, low_y + 1.8, z - 0.9), "fer")
        m.box(saddle_bone, "etrier", (x - 0.4, low_y + 0.5, z + 0.9), (x + 0.4, low_y + 1.8, z + 1.4), "fer")


def bedroll(m, bone, center, length, radius, mat="cuir", straps="laiton", axis="x", **kw):
    """Paquetage roulé (prisme octogonal) avec deux sangles."""
    kw.setdefault("stitch", False)
    m.octo(bone, "rouleau", center, axis, radius, length, mat, **kw)
    c = np.asarray(center, float)
    for k in (-1, 1):
        off = np.zeros(3)
        off["xyz".index(axis)] = k * length * 0.3
        m.octo(bone, "rouleau_sangle", c + off, axis, radius + 0.22, 0.7, straps, stitch=False)


def chest_box(m, bone, frm, to, body="acier", bands="laiton", clasp_side=-1):
    """Coffret cerclé de laiton (fait partie du modèle), fermoir en croix sur le côté clasp_side."""
    frm, to = np.asarray(frm, float), np.asarray(to, float)
    m.box(bone, "coffret", frm, to, body, rust=0.15)
    c = (frm + to) / 2
    size = to - frm
    # cerclages
    for k in (-0.32, 0.32):
        z = c[2] + k * size[2]
        m.box(bone, "coffret_cercle", (frm[0] - 0.2, frm[1] - 0.1, z - 0.4), (to[0] + 0.2, to[1] + 0.2, z + 0.4), bands)
    # couvercle
    m.box(bone, "coffret_couvercle", (frm[0] - 0.15, to[1] - 0.9, frm[2] - 0.15), (to[0] + 0.15, to[1] + 0.1, to[2] + 0.15),
          bands)
    # fermoir en croix
    x = (frm[0] if clasp_side < 0 else to[0]) + clasp_side * 0.25
    m.cbox(bone, "coffret_fermoir", (x, c[1], c[2]), (0.5, 0.8, 2.6), bands)
    m.cbox(bone, "coffret_fermoir", (x, c[1], c[2]), (0.5, 2.6, 0.8), bands)
    m.cbox(bone, "coffret_fermoir_c", (x + clasp_side * 0.2, c[1], c[2]), (0.4, 1.0, 1.0), "fer")


def bag(m, bone, center, size, side, mat="cuir", flap="cuir_rouge", buckle="laiton"):
    """Sacoche de flanc : corps, rabat, boucle."""
    c = np.asarray(center, float)
    sx, sy, sz = size
    m.cbox(bone, "sacoche", c, size, mat)
    m.cbox(bone, "sacoche_rabat", c + (side * 0.15, sy * 0.28, 0), (sx + 0.3, sy * 0.45, sz + 0.3), flap)
    m.cbox(bone, "sacoche_boucle", c + (side * (sx / 2 + 0.2), sy * 0.08, 0), (0.4, 1.0, 1.0), buckle)


def quad_leg(m, parent, name, top, upper, lower, foot, knee_y, mats, glow_name=None, glow_tone="orange", claws=0,
             claw_mat="ivoire", side=-1, front=True, slant=(0.0, 0.0)):
    """Patte de quadrupède : os <name> au pivot top (épaule ou hanche, dans le corps), os <name>_low au genou.
    upper / lower / foot : (largeur x, profondeur z) ; mats : (haut, genou, bas, pied)."""
    x, ty, z = top
    b = m.bone(name, parent, top)
    uw, ud = upper
    # cuisse / avant-bras pleins en haut, plus fins au-dessus du genou (jambe conique)
    mid_u = knee_y + 0.45 * (ty + 0.6 - knee_y)
    m.box(b, name + "_haut", (x - uw / 2, mid_u, z - ud / 2), (x + uw / 2, ty + 0.6, z + ud / 2), mats[0])
    m.box(b, name + "_haut_fin", (x - uw / 2 + 0.6, knee_y - 0.4, z - ud / 2 + 0.5), (x + uw / 2 - 0.6, mid_u + 0.1, z + ud / 2 - 0.5),
          mats[0])
    lo = m.bone(name + "_low", b, (x, knee_y, z))
    lw, ld = lower
    fw, fd, fh = foot
    m.box(lo, name + "_genou", (x - uw / 2 - 0.25, knee_y - 1.0, z - ud / 2 - 0.25), (x + uw / 2 + 0.25, knee_y + 0.9, z + ud / 2 + 0.25),
          mats[1])
    # canon : plein sous le genou, plus fin vers la cheville
    mid_l = (knee_y - 0.8) - 0.55 * ((knee_y - 0.8) - (fh - 0.2))
    m.box(lo, name + "_bas", (x - lw / 2, mid_l, z - ld / 2), (x + lw / 2, knee_y - 0.8, z + ld / 2), mats[2])
    m.box(lo, name + "_bas_canon", (x - lw / 2 + 0.6, fh - 0.2, z - ld / 2 + 0.5), (x + lw / 2 - 0.6, mid_l + 0.1, z + ld / 2 - 0.5),
          mats[2])
    m.box(lo, name + "_pied", (x - fw / 2, 0, z - fd / 2 - 0.4), (x + fw / 2, fh, z + fd / 2 - 0.4), mats[3])
    if glow_name:
        g = m.bone(glow_name, lo, (x, (knee_y + fh) / 2, z - ld / 2))
        gh = min(2.6, (knee_y - fh) * 0.45)
        m.cbox(g, "glow_" + glow_name, (x, knee_y - 2.6, z - ld / 2 - 0.12), (lw * 0.45, gh, 0.3), "lueur", glow=glow_tone)
        m.cbox(lo, name + "_hublot", (x, knee_y - 2.6, z - ld / 2 - 0.06), (lw * 0.45 + 0.9, gh + 0.9, 0.18), "laiton")
    if claws:
        cw = fw / claws
        for k in range(claws):
            cx = x - fw / 2 + cw * (k + 0.5)
            m.box(lo, name + "_griffe", (cx - cw * 0.3, 0, z - fd / 2 - 1.6), (cx + cw * 0.3, 0.9, z - fd / 2 - 0.3), claw_mat)
    if any(slant):
        # segments inclinés sans toucher aux pivots : le haut tourne autour de l'épaule (degrés, + = genou en avant), le bas
        # suit le genou déplacé puis tourne autour de lui ; le pied et les griffes restent à plat au sol, sous la cheville
        from montlib import rot_bb
        up = [e for e in b.children if not hasattr(e, "children")]
        low = []

        def walk(x):
            for ch in x.children:
                if hasattr(ch, "children"):
                    walk(ch)
                else:
                    low.append(ch)
        walk(lo)
        top_p, knee_p = np.array(top, float), np.array((x, knee_y, z), float)
        if slant[0]:
            m.rotate_elems(up, (slant[0], 0, 0), top_p)
        d = rot_bb((slant[0], 0, 0)) @ (knee_p - top_p) - (knee_p - top_p)
        foot_keys = (name + "_pied", name + "_griffe")
        flat = [e for e in low if e.name.startswith(foot_keys)]
        rest = [e for e in low if e not in flat]
        ankle = knee_p + d + rot_bb((slant[1], 0, 0)) @ np.array([0, fh - knee_y, 0])
        for e in rest:
            for a_ in ("frm", "to", "origin"):
                setattr(e, a_, list(np.asarray(getattr(e, a_)) + d))
        if slant[1]:
            m.rotate_elems(rest, (slant[1], 0, 0), knee_p + d)
        for e in flat:
            dz = ankle[2] - z
            for a_ in ("frm", "to", "origin"):
                v = np.asarray(getattr(e, a_), float)
                v[2] += dz
                setattr(e, a_, list(v))
    return b, lo
