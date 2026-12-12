"""Pièces communes des cinq animaux de l'équipe A1 (1.50.0) : pattes, selles, paquetages, yeux, sangles.

Toutes les coordonnées en pixels Blockbench (16 px = 1 bloc), avant vers −Z, gauche de l'animal vers −X. side = −1 pour
la gauche, +1 pour la droite.
"""
import math

import numpy as np

SIDES = ((-1, "l"), (1, "r"))


def band(m, bone, name, center, size, mat, gap=0.25):
    """Bande (sangle, frette) autour d'un volume de taille size centré en center : un cube un peu plus grand, court."""
    sx, sy, sz = size
    return m.cbox(bone, name, center, (sx + gap * 2, sy + gap * 2, sz), mat)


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
    m.box(b, "tapis", (-w / 2 - 0.6, top_y - 0.2, z0 - 0.8), (w / 2 + 0.6, top_y + 0.7, z1 + 0.8), "cuir_rouge",
          face_opts={"up": {"stitch": True}})
    m.box(b, "siege", (-w / 2 + 0.8, top_y + 0.7, z0 + 1.2), (w / 2 - 0.8, seat, z1 - 1.2), color)
    ph = top_y + pommel_h + lift * 0.5
    m.box(b, "pommeau", (-1.1, top_y + 0.7, z0 + 0.2), (1.1, ph, z0 + 1.6), color)
    m.box(b, "pommeau_tete", (-1.1, ph, z0 + 0.1), (1.1, ph + 1.0, z0 + 1.7), "laiton")
    ch = top_y + cantle_h + lift
    m.box(b, "troussequin", (-w / 2 + 0.9, top_y + 0.7, z1 - 2.0), (w / 2 - 0.9, ch, z1), color)
    m.box(b, "troussequin_bord", (-w / 2 + 0.7, ch - 0.6, z1 - 2.2), (w / 2 - 0.7, ch + 0.2, z1 + 0.2), "laiton")
    return b, seat, (z0 + z1) / 2 + seat_dz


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
             claw_mat="ivoire", side=-1, front=True):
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
    return b, lo
