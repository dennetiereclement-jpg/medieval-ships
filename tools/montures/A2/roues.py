"""(1.53) Engrenages des montures A2 (coureur, smilodon, chameau, tortue, tricératops).

`montlib.Model.gear` d'axe x tourne chaque segment de +angle autour de x, alors que le segment est posé à l'angle
+angle dans le plan (z, y) : son grand côté sort en rayon au lieu de rester tangent, et la jante devient un amas de
barres en étoile. Les axes y et z de `montlib.gear` sont justes ; `montlib` n'est pas modifié (ses réglages par défaut
restent ceux des autres équipes). Ici chaque segment d'axe x tourne de -angle : il reste tangent au cercle.

    roue(m, os, nom, centre, rayon, ..., axis="x")

Jante polygonale de n segments tangents (un sur deux un peu plus mince : pas de faces confondues là où deux segments se
recouvrent), dents carrées au milieu des segments ou entre eux, moyeu et croix (facultatifs), fond (facultatif).
Axe x : la roue est dans le plan (z, y), l'angle 0 vers +z. Axe z : plan (x, y), l'angle 0 vers +x.
"""
import numpy as np


def roue(m, bone, name, c, R, ring=0.9, thick=0.9, dent=(1.2, 1.0), mat="gold", croix="bronze", n=8, dents=None,
         entre=False, moyeu=1.1, rayon=0.8, hub=True, spokes=True, phase=0.0, retrait=0.1, fond=None, axis="x"):
    """Engrenage d'axe x (ou z) centré sur c, de rayon extérieur R (jante comprise, dents en plus).

    ring : largeur de la jante ; thick : épaisseur (le long de l'axe) ; dent : (largeur le long de la jante, hauteur) ;
    n : nombre de segments ; dents : nombre de dents (n par défaut) ; entre : dents entre deux segments plutôt qu'au
    milieu ; moyeu, rayon : côté du moyeu et largeur des rayons de la croix ; hub=False : jante et dents seules (roue
    évidée qui encadre un hublot) ; spokes=False : moyeu sans croix ; phase : rotation de toute la roue (degrés) ;
    retrait : pied des dents rentré dans la jante (0,15 dans montlib.gear) ; fond : matière d'un disque mince derrière
    la croix (le jour de la roue)."""
    cx, cy, cz = c
    a = R - ring / 2
    side = 2 * R * np.tan(np.pi / n) + 0.05
    nt = n if dents is None else dents
    rt = R + dent[1] / 2 - retrait

    def put(nm, r, ang, radial, tangent, ep, mt):
        t = np.radians(ang)
        if axis == "x":
            ctr = (cx, cy + r * np.sin(t), cz + r * np.cos(t))
            size = (ep, tangent, radial)
        else:
            ctr = (cx + r * np.cos(t), cy + r * np.sin(t), cz)
            size = (radial, tangent, ep)
        m.cbox(bone, nm, ctr, size, mt, rot=_rot(ang, axis), origin=ctr)

    for k in range(max(n, nt)):
        if k < n:
            put("%s_jante%d" % (name, k), a, phase + 360.0 * k / n, ring, side, thick - 0.08 * (k % 2), mat)
        if k < nt:
            put("%s_dent%d" % (name, k), rt, phase + 360.0 * (k + (0.5 if entre else 0.0)) / nt, dent[1], dent[0],
                thick * 0.88, mat)
    if not hub:
        return

    def flat(nm, su, sv, ep, mt):
        # boîte droite au centre : su le long de l'angle 0, sv le long de l'angle 90°
        m.cbox(bone, nm, c, (ep, sv, su) if axis == "x" else (su, sv, ep), mt)
    flat(name + "_moyeu", moyeu, moyeu, thick * 1.25, croix)
    if spokes:
        L = 2 * (R - ring) + 0.2
        flat(name + "_rayon_a", rayon, L, thick * 0.8, croix)
        flat(name + "_rayon_b", L, rayon, thick * 0.8, croix)
    if fond:
        d = 2 * (R - ring) + 0.1
        flat(name + "_fond", d, d, thick * 0.4, fond)


def _rot(ang, axis="x"):
    """Rotation d'un segment posé à l'angle ang : -ang autour de x (plan (z, y)), +ang autour de z (plan (x, y)) ;
    None si la boîte est droite."""
    a = ang % 180.0
    if abs(a) < 1e-6 or abs(a - 180.0) < 1e-6:
        return None
    return (-ang, 0, 0) if axis == "x" else (0, 0, ang)
