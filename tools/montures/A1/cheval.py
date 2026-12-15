"""Cheval mécanique impérial (cheval_mecanique, 1.50.0, équipe A1) : planche de référence, case 1.

Armure grise et dorée, chanfrein d'acier, museau de bois, yeux et lucarne frontale orange, crinière de plaques d'acier sombre en
gradins, encolure brune presque droite ; flanc avant à chaudière (trois fentes orange), flanc arrière à grand engrenage
doré ; selle de cuir, paquetage roulé, coffret cerclé de laiton sur la croupe ; jambes d'acier hautes, frettes et
genouillères brunes, hublots orange, sabots bruns.

Proportions relevées sur la case 1 (hauteur des plaques P = 12,2 px) : jambes 1,45 P, corps 2,9 P de long, dessus de la
tête 1,3 P au-dessus des plaques, tête 1,1 P de haut.

1.52 (photo) : cheval de trait plutôt que poulain : tête plus grosse et plus large avec une bride de laiton, encolure
et crinière plus épaisses, poitrail et corps plus larges, jambes plus fortes, genoux et jarrets en tambour sans fente.

1.53 (gros plans de la photo, équipe A2) : encolure dressée et tête plus petite, portée plus haut et plus en arrière ;
flancs du haut de l'encolure en acier clair ; genoux et jarrets d'acier à bande de bronze sombre ; col doré plus large ;
puis chaudière ronde et tête encore un peu plus petite (0,85). Par les cubes seuls : os et pivots inchangés.
"""
import math
import os
import sys

import numpy as np

import montlib
import teinte
from pieces import SIDES, arc_band, arc_plates, band, bedroll, chest_box, eye, saddle, stirrups
from membres import bloc, cone, sabot, seg, tambour

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "V1"))
import scintillement  # noqa: E402  (1.54, V1e : faces confondues, outil partagé de l'équipe V1)

ID = "cheval_mecanique"

# Proportions recalées sur la silhouette de la photo (1.50.3) : corps plus court (la croupe avance, le poitrail et le
# point d'attelage ne bougent pas), dos et ventre relevés de 1,6 px (jambes plus longues), encolure plus courte et
# plus épaisse, tête plus basse et plus en arrière, queue courte.
DY = 1.6                   # rehausse du corps
BELLY, BACK = 17.4 + DY, 28.8 + DY   # dessous et dessus du corps
HW = 7.8                   # demi-largeur du corps (poitrail et croupe pleins)
Z0, Z1 = -18.3, 15.0       # poitrail, croupe (corps 2 px plus court ; croupe 1,4 px plus courte en 1.51, photo)
PB, PT = 16.4 + DY, 29.6 + DY        # bas et haut des plaques de flanc
LEG_ZF, LEG_ZB = 15.0, 14.2  # 29 px entre sabots avant et arrière : pattes à ±35° sans contact
LEG_Y = 19.8 + DY          # pivot des jambes (épaule, hanche)
DY2 = 0.0                  # rehausse supplémentaire du corps (essayée en 1.51 : à 2 px, sabots en contact à ±35°)
HOOF = (8.4, 7.6)          # sabot : largeur, profondeur
FZ_AR = -0.4               # boulet arrière, par rapport au jarret (z)
KNEE = 11.6                # centre du genou (avant)
HOCK = 12.2                # centre du jarret (arrière)
LEG_X = 6.0
LEG_K = (1.15, 1.06)        # 1.52 : épaisseur des jambes (largeur x, profondeur z)
BODY_W = 1.1               # 1.52 : élargissement du corps (poitrail, barde, selle ; jambes, encolure et queue à part)
HEAD_S, HEAD_W = 1.2, 1.3  # échelle de la tête, élargissement des joues et du museau
NECK_K, MANE_K = 1.2, 1.2  # 1.52 : épaisseur de l'encolure, taille de la crinière
JM, CANON_K, ROT_D, ROT_DY, ROT_DZ = 0.45, 0.9, 0.12, 0.0, 0.2  # 1.52 : marge du tambour d'articulation, profondeur du haut du canon, retrait de la rotule
TH = 1.8                   # épaisseur des plaques de flanc
HEAD_UP, HEAD_DY, HEAD_DZ = 5.0, 1.2, 1.2   # 1.51 : tête un peu plus relevée (nez 26° sous l'horizontale), plus haute (photo)
ZA, ZB = -1.0, 4.4         # fin de la plaque avant, début de la plaque arrière (la jupe de cuir entre les deux)
# (1.53, A2d) port de tête de la photo, par les cubes seuls (os et pivots inchangés) : encolure pliée de COU_UP degrés
# vers l'arrière autour du pivot du cou (la tête suit), nez relevé de TETE_UP degrés autour du pivot de la tête (à la
# nuque), cubes de la tête ramenés à l'échelle TETE_K autour de ce même pivot (1.53.4 : 0,9 ; A2e : 0,85, tête encore
# un peu plus petite, comme sur la photo)
COU_UP, TETE_UP, TETE_K = 8.0, 0.0, 0.85
# 1.54 (A2h, captures 1.54.2 et revue V2i) : tête un peu plus petite (0,8 au lieu de 0,85) et relevée de 12° au repos
# (en jeu, avec le hochement d'attente, le nez tombait à 45-50° sous l'horizontale ; photo : environ 20°)
TETE_UP, TETE_K = 12.0, 0.8
TETE_CLAIR = 1.4      # acier de la tête éclairci de 40 % (en jeu : luma 48 contre 100 sur la photo ; None : calage par bandes)
MUSEAU_BRUN = True    # le brun du museau remonte sous la muserolle (museau_acier en brun ; False : acier comme avant)
OREILLE_POINTE = False  # étage de la pointe des oreilles (en jeu, pointes noires plus hautes que tout : corne de licorne)
OREILLE_BASCULE = 20.0  # oreilles basculées vers l'arrière autour de leur base (degrés ; 0 : comme avant)
COU_Y = (30.0, 40.0)   # l'encolure plie : 0 au garrot (centre des cubes à 30 px) à COU_UP en haut (40 px), la tête suit
CRIN_Y = (36.0, 44.0)  # même chose pour la crinière, plus haut : ses plaques basses restent à leur place (cavalier, pommeau)
CRIN_KX = 0.75         # plaques hautes de la crinière, derrière la nuque, plus étroites (tête tournée de 25°)
ENC_ACIER = (1, 2, 3)  # tronçons de l'encolure (0 en bas à 3 en haut) aux flancs d'acier clair, sous la crinière (photo)
COL_W = 1.8            # largeur de la bande du col doré (1.52 : 1)
# 1.54 (A2h) : col doré lisible de loin (photo : col en V large) : largeur et épaisseur de la bande, laiton éclairci
COL_W, COL_E, COL_CLAIR = 3.0, 0.8, 1.25
OREILLE_RECALE, OREILLE_DY = 0.7, 0.6  # oreilles ramenées vers leur pivot (part du chemin ; 0,6 avec la tête à 0,9) et levées (px) : voir plus bas
# 1.54 (A2h) : tête levée de 12° et basculées de 20°, elles touchaient de nouveau le liseré du chanfrein aux poses
# « oreilles ±20° » à 0,7 / 0,6 : ramenées tout le chemin et levées d'1 px (base posée dans la tête : 0,48 px)
OREILLE_RECALE, OREILLE_DY = 1.0, 1.0
GENOU_BANDE = True     # genoux et jarrets d'acier ceints d'une bande de bronze sombre (photo), au lieu d'un tambour tout sombre
# (1.53, A2e) chaudière ronde de la photo : rayon extérieur du cadre (px), nombre de segments du cadre ; None : cadre
# rectangulaire de montlib.boiler (7,6 × 9 px), comme avant
CHAUDIERE_R, CHAUDIERE_N = 4.5, 12


def yl(y):
    """Hauteur d'un point de jambe dessiné pour l'ancien gabarit (genou 10,4, épaule 19,8) : sabot inchangé, canon et
    avant-bras étirés."""
    if y <= 3.0:
        return y
    if y <= 10.4:
        return 3.0 + (y - 3.0) * (KNEE - 3.0) / 7.4
    return KNEE + (y - 10.4) * (LEG_Y - KNEE) / 9.4


def widen(m, bone, kx):
    """Élargit en x (autour de x = 0) tout ce que porte un os : centres et pivots écartés, largeur des cubes sans
    rotation autour de y ou de z multipliée (les autres gardent leur taille)."""
    def walk(b):
        for ch in b.children:
            if isinstance(ch, montlib.Bone):
                ch.pivot[0] *= kx
                walk(ch)
            else:
                cx = (ch.frm[0] + ch.to[0]) / 2
                hw = (ch.to[0] - ch.frm[0]) / 2 * (kx if abs(ch.rot[1]) < 1e-6 and abs(ch.rot[2]) < 1e-6 else 1.0)
                d = cx * (kx - 1)
                ch.frm[0], ch.to[0] = cx + d - hw, cx + d + hw
                ch.origin[0] += d
    walk(bone)


def cubes_de(bone):
    """Tous les cubes portés par un os et ses os enfants."""
    out = []
    for ch in bone.children:
        out += cubes_de(ch) if isinstance(ch, montlib.Bone) else [ch]
    return out


def bande(cubes):
    """(1.53) Tambour d'articulation (membres.tambour : noyau, tranche, quatre coins) d'acier comme la jambe, sauf la
    tranche, qui reste de bronze sombre : vu de face et de profil, une bande étroite au genou, comme sur la photo, au lieu
    d'un gros disque sombre. La tranche est élargie de 0,02 px de chaque côté pour passer devant les flancs du noyau
    (sinon faces confondues). Formes et taille inchangées : le contrôle des fentes reste valable."""
    for n_, e in enumerate(cubes):
        if n_ == 1:
            e.frm[0] -= 0.02
            e.to[0] += 0.02
        else:
            e.mat = "acier"
            e.opts.pop("pal", None)
            e.opts["rust"] = 0.0


def chaudiere_ronde(m, par, glow_name, center, s, R, depth=1.5, n=12, bars=2, frame="bronze"):
    """(1.53) Chaudière de flanc ronde (photo) : cadre en anneau de n segments, fond lumineux octogonal (os glow_<n>,
    même pivot que la chaudière rectangulaire de montlib.boiler), barreaux sombres devant. center : centre du fond, sur
    la surface ; s : −1 à gauche (−X), +1 à droite."""
    c = np.asarray(center, float)
    x0 = c[0]
    fw = max(0.9, 7.6 * 0.16)  # largeur du cadre, celle de l'ancien cadre
    # cadre : n segments tangents (comme montlib.ring), un sur deux un peu moins épais (pas de faces confondues là où
    # deux segments se recouvrent)
    rm_ = R - fw / 2
    L = 2 * R * np.tan(np.pi / n) + 0.05
    cc = np.array((x0 + s * depth / 2, c[1], c[2]))
    for k in range(n):
        ep = depth - 0.08 * (k % 2)
        m.box(par, "chaudiere_cadre", cc + (-ep / 2, rm_ - fw / 2, -L / 2), cc + (ep / 2, rm_ + fw / 2, L / 2), frame,
              rot=(180.0 / n + 360.0 * k / n, 0, 0), origin=cc)
    ri = R - fw + 0.05
    g = m.bone(glow_name, par, (x0, c[1], c[2]))
    # fond : quatre bandes croisées à 45° (un octogone), d'épaisseurs un peu différentes (pas de faces confondues)
    for k in range(4):
        m.cbox(g, "glow_" + glow_name, (x0 + s * 0.25, c[1], c[2]), (0.5 - 0.03 * k, 2 * ri, 2 * ri * 0.4142),
               "lueur", glow="orange", rot=(45.0 * k, 0, 0))
    inner = 2 * (R - fw)
    for k in range(bars):
        dz = -inner / 2 + inner * (k + 1) / (bars + 1)
        hh = 2 * np.sqrt(max(ri * ri - dz * dz, 0.0))
        m.cbox(par, "chaudiere_barreau", (x0 + s * depth * 0.55, c[1], c[2] + dz), (depth * 0.9, hh, 0.7), "fer")
    return g


def widen_sauf(m, bone, kx, sauf):
    """Élargit en x ce que porte un os, sauf les os enfants nommés dans sauf (et leur descendance)."""
    for ch in bone.children:
        if isinstance(ch, montlib.Bone):
            if ch.name in sauf:
                continue
            ch.pivot[0] *= kx
            widen(m, ch, kx)
        else:
            cx = (ch.frm[0] + ch.to[0]) / 2
            hw = (ch.to[0] - ch.frm[0]) / 2 * (kx if abs(ch.rot[1]) < 1e-6 and abs(ch.rot[2]) < 1e-6 else 1.0)
            d = cx * (kx - 1)
            ch.frm[0], ch.to[0] = cx + d - hw, cx + d + hw
            ch.origin[0] += d


def jambe(m, body, nm, s, z, front, glow_name):
    """Jambe de cheval de trait (1.51, épaissie en 1.52 d'après la photo) : os nm au centre de l'épaule ou de la hanche,
    os nm_low au centre du genou (avant) ou du jarret (arrière). Blocs d'acier aux arêtes abattues : haut gros et évasé
    (épaule puis avant-bras sous une plaque rivetée ; derrière, grosse cuisse puis gaskin) qui s'arrête au-dessus de
    l'articulation et se prolonge par un prisme droit jusque sous le pivot ; articulation en tambour de bronze sombre
    (1.52 : un tambour dans nm_low, centré sur le pivot, et une rotule un peu plus petite et reculée au bas de nm ; aucune
    fente à aucune pose, voir membres.tambour) qui dépasse devant et sur les côtés, hublot orange devant, anneau de
    laiton au-dessus ; canon né dans le tambour, plus étroit en haut, sous une plaque rivetée ; boulet saillant et fanon
    de crin derrière ; paturon incliné ; sabot brun évasé sur un fer."""
    x = s * LEG_X
    LY = LEG_Y + DY2                            # épaule / hanche (corps rehaussé de DY2)
    b = m.bone(nm, body, (x, LY, z))
    J = KNEE if front else HOCK
    jz = z - 0.4 if front else z + 1.6          # centre de l'articulation (le jarret est en arrière de la hanche)
    kw_, kd = LEG_K
    wu, du = (6.6 * kw_, 6.6 * kd) if front else (6.0 * kw_, 6.4 * kd)   # bas du haut de patte
    wc, dc = 6.0 * kw_, 6.2 * kd                                          # haut du canon
    A = max(du, dc) / 2 + JM                    # tambour : dépasse de JM px devant le haut et le bas
    ybas = J - 0.35 * A                         # le haut de patte descend sous le pivot
    if front:
        # (1.52) l'épaule s'évase vers le haut ; elle s'arrête sous l'anneau, au-dessus de la fenêtre de l'articulation,
        # et l'avant-bras, droit et pas plus profond que le tambour, descend sous le pivot
        cone(m, b, nm + "_epaule", (x, LY + 1.6, z + 0.5), (x, J + A + 1.3, jz), (7.6 * kw_, 8.6 * kd), (wu + 0.5, du + 0.5),
             1.8, "acier", n=2, rust=0.0)
        cone(m, b, nm + "_avant_bras", (x, J + A + 1.6, jz), (x, ybas, jz), (wu, du), (wu, du), 1.5, "acier", n=1, rust=0.0)
        # plaque rivetée devant l'avant-bras, qui suit sa pente (arrêtée au-dessus du tambour)
        m.cbox(b, nm + "_plaque", (x, J + 3.2 + 2.8, jz - 3.9 * kd), (5.0 * kw_, 5.6, 0.7), "acier_riv", rot=(-3, 0, 0),
               rust=0.0)
    else:
        # (la cuisse s'arrête au-dessus de la fenêtre de l'articulation ; le gaskin, pas plus profond que le tambour)
        cone(m, b, nm + "_cuisse", (x, LY + 1.8, z - 1.0), (x, J + A + 0.6, z + 0.5), (7.4 * kw_, 9.0 * kd), (7.0 * kw_, 8.2 * kd),
             2.2, "acier", n=2, rust=0.0)
        cone(m, b, nm + "_gaskin", (x, J + A + 1.0, jz - 0.2), (x, ybas, jz - 0.2), (wu, du), (wu, du), 1.5, "acier",
             n=1, rust=0.0)
    # anneau de laiton au-dessus de l'articulation (haut de patte : il ne tourne pas avec le genou ; assez haut pour
    # rester hors de la fenêtre du contrôle des fentes à la foulée)
    bloc(m, b, nm + "_anneau", (x, J + A + (1.4 if front else 2.1), jz + 0.05), (wu + 0.9, 0.8, du + 0.8), 1.5, "laiton")
    # second tambour, à peine plus petit, porté par le haut de patte : quand toute la jambe penche (foulée, saut), le bas
    # du haut de patte reste rond autour du pivot, sans encoche au pli
    rot_ = tambour(m, b, nm + "_rotule", (x, J - ROT_DY, jz + ROT_DZ), A - ROT_D, max(wu, wc) / 2 + 0.1, "bronze", pal="a1_bronze_sombre",
                   dens=0.5)
    lo = m.bone(nm + "_low", b, (x, J, jz))
    # articulation : tambour de bronze sombre centré sur le pivot, hublot orange devant
    gen_ = tambour(m, lo, nm + ("_genou" if front else "_jarret"), (x, J, jz), A, max(wu, wc) / 2 + 0.22, "bronze",
                   pal="a1_bronze_sombre")
    if GENOU_BANDE:
        bande(rot_)
        bande(gen_)
    g = m.bone(glow_name, lo, (x, J, jz - A - 0.05))
    m.cbox(g, "glow_" + glow_name, (x, J, jz - A - 0.17), (1.5, 1.5, 0.3), "lueur", glow="orange")
    m.cbox(lo, nm + "_hublot", (x, J, jz - A - 0.1), (2.6, 2.6, 0.25), "laiton")
    # canon effilé, né dans le tambour (plus étroit que lui : au pli, il reste dans l'ombre du tambour) ; plaque rivetée
    fz = jz + (0.4 if front else FZ_AR)                      # boulet
    cone(m, lo, nm + "_canon", (x, J, jz), (x, 4.6, fz), (wc, dc * CANON_K), (5.0 * kw_, 5.4 * kd), 1.2, "acier", n=1,
         rust=0.0)
    m.cbox(lo, nm + "_canon_plaque", (x, (J - A + 4.6) / 2, (jz + fz) / 2 - 2.65 * kd - 0.4), (3.8 * kw_, 3.6, 0.6),
           "acier_riv", rust=0.0)
    # boulet saillant, fanon de crin derrière, paturon incliné vers l'avant
    bloc(m, lo, nm + "_boulet", (x, 4.0, fz + 0.2), (6.2 * kw_, 2.6, 6.8 * kd), 1.4, "acier", rust=0.0)
    m.cbox(lo, nm + "_fanon", (x, 3.3, fz + 3.2 * kd), (3.6, 2.4, 1.3), "fur", rot=(-28, 0, 0), pal="crin_gris")
    m.cbox(lo, nm + "_fanon_bout", (x, 2.3, fz + 3.45 * kd), (2.6, 1.2, 0.9), "fur", rot=(-28, 0, 0), pal="crin_gris")
    hz = fz - 1.1
    seg(m, lo, nm + "_paturon", (x, 3.6, fz), (x, 2.7, hz + 0.3), 4.8 * kw_, 4.4 * kd, 1.0, "acier", rust=0.0)
    # sabot brun évasé (plus large en bas), couronne plus sombre, fer d'acier dessous
    sabot(m, lo, nm + "_sabot", x, hz, HOOF[0], HOOF[1], evase=1.0)
    return b, lo


# teinte (1.50.3) : gains de luminance par hauteur (px, gain), calés par bandes sur la photo ; palettes propres à l'animal
GAINS = ((8.5, 0.329), (25.5, 0.37), (42.5, 0.572))
# teintes de la photo (1.51) : (teinte en degrés, saturation) mesurées par zones sur la photo, appliquées aux palettes
PHOTO = {
    "a1_acier": (29, 0.17), "a1_acier_clair": (29, 0.14), "a1_acier_sombre": (29, 0.18), "a1_fer": (28, 0.16),
    "a1_laiton": (31, 0.67), "a1_bronze": (30, 0.62), "a1_bronze_sombre": (26, 0.58),
    "a1_cuir": (23, 0.63), "a1_cuir_rouge": (21, 0.66), "a1_bois": (27, 0.45), "a1_museau_bois": (28, 0.59),
    "a1_cheval_cou": (29, 0.40), "a1_cheval_encolure": (29, 0.40), "a1_cheval_gorge": (29, 0.38), "a1_crin": (25, 0.15),
}
TEINTES = {}

# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : tête S 1,62, selle L 1,37, métal S 1,57
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : tête S 1,43, selle L 1,38 (6 % de la bête) ; corps sous 5 % ;
# gains précédents multipliés par : tête S × 1,215, selle L × 1,192
GAINS_JEU = {"tete": (1.0, 1.592), "selle": (1.413, 1.0), "metal": (1.0, 1.285)}

def build():
    m = teinte.Modele(ID, gains=GAINS, remap=TEINTES, peint=True, photo=PHOTO)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    root = m.root
    body = m.bone("body", root, (0, 24.0, 0))
    # ------------------------------------------------------------------ corps (sous l'armure)
    m.rbox(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", c=1.6, axis="z", diag=False, pal="cheval_cou",
           face_opts={"north": {"pal": "cheval_gorge"}}, dens=0.55)  # poitrine plus claire ; caché par la barde : moins de texels
    # croupe arrondie : un gradin plus étroit et plus court derrière le corps
    m.rbox(body, "croupe_arrondi", (-HW + 1.0, 23.6 + DY, Z1 - 0.4), (HW - 1.0, 28.2 + DY, Z1 + 0.8), "fur", c=1.2, axis="z",
           diag=False, pal="cheval_cou")
    m.box(body, "corps_garrot", (-HW + 0.6, BACK - 0.2, -16.0), (HW - 0.6, BACK + 0.6, -10.0), "fur", pal="cheval_cou")
    # ------------------------------------------------------------------ barde : plaques courbées autour du tonneau
    # profil de la face extérieure (côté droit, du haut vers le bas) : haut rentré, flanc droit (chaudière, engrenage),
    # bas rentré vers le ventre (la jupe de cuir y ajoute une quatrième bande) ; bouts avant et arrière repliés vers l'axe
    BARDE = tuple((x, y + DY) for x, y in ((8.0, 30.2), (9.6, 27.9), (9.6, 18.7), (8.3, 16.0)))
    JUPE = tuple((x, y + DY) for x, y in ((9.0, 29.0), (9.0, 18.9), (8.0, 16.9), (6.4, 15.9)))
    for s, k in SIDES:
        xin = s * HW
        arc_plates(m, body, "plaque_av_" + k, s, BARDE, Z0 - 0.6, ZA, TH, "acier_riv", wrap=(42, 0), end_len=2.6,
                   border=("acier_sombre", 1), rivet_step=6)
        arc_plates(m, body, "plaque_ar_" + k, s, BARDE, ZB, Z1 + 0.6, TH, "acier_riv", wrap=(0, 42), end_len=2.6,
                   border=("acier_sombre", 1), rivet_step=6)
        # liseré doré au bas du flanc droit
        arc_band(m, body, "plaque_bord_" + k, s, (9.75, 19.4 + DY), (9.75, 18.6 + DY), Z0 + 2.0, Z1 - 2.0, 0.4, "laiton")
        # jupe de cuir entre les plaques, sangle et boucle
        arc_plates(m, body, "jupe_" + k, s, JUPE, ZA - 0.4, ZB + 0.4, 1.2, "cuir", stitch=True)
        zs = (ZA + ZB) / 2
        m.box(body, "jupe_sangle_" + k, (min(s * 9.0, s * 9.3), PB + 1.6, zs - 0.6), (max(s * 9.0, s * 9.3), PT + 0.2, zs + 0.6),
              "cuir_rouge", stitch=False)
        m.cbox(body, "jupe_boucle_" + k, (s * 9.4, PB + 5.0, zs), (0.3, 1.8, 2.0), "laiton")
        # chaudière du flanc avant, engrenage du flanc arrière (plus petits : le corps a raccourci)
        if CHAUDIERE_R:  # (1.53) ronde, comme sur la photo
            chaudiere_ronde(m, body, "glow_%d" % (1 if s < 0 else 2), (xin + s * TH, 23.0 + DY, -9.4), s, CHAUDIERE_R,
                            n=CHAUDIERE_N)
        else:
            m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin + s * TH, 23.0 + DY, -9.4), s, w=7.6, h=9.0, depth=1.5,
                     bars=2, frame="bronze", rivets=False)
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * TH, 23.0 + DY, 10.6), "x", s, r=4.6, teeth=8, depth=1.1)
        # col doré en V autour de l'encolure (poitrail -> dessus de l'épaule)
        m.beam(body, "col_dore_" + k, (s * (HW + 2.0), 25.4 + DY, Z0 - 0.9), (s * (HW + 1.0), PT + 0.6, -11.4), (COL_E, COL_W), "laiton")
        m.beam(body, "col_dore_haut_" + k, (s * (HW + 0.2), PT + 0.9, -11.4), (s * 3.6, PT + 1.1, -11.2), (1.0, 0.9), "laiton")
    # poitrail en arc : un panneau central et deux panneaux qui tournent vers les flancs, bords dorés
    ZP = Z0 + 0.8
    for (x0, x1, phi) in ((-3.8, 3.8, 0), (3.6, 9.2, -34), (-3.6, -9.2, 34)):
        R = montlib.rot_bb((0, phi, 0))
        h = np.array([x0, 0, ZP - 1.6])
        def at(lx, ly, lz, sx, sy, sz, mat, nm, **kw):
            c = h + R @ np.array([lx, 0, lz]) + (0, ly, 0)
            m.cbox(body, nm, c, (sx, sy, sz), mat, rot=(0, phi, 0), **kw)
        L = x1 - x0
        at(L / 2, 22.5 + DY, 0.6, abs(L), 3.4, 1.2, "acier", "poitrail", pal="acier_clair", rust=0.08, hl=1.1)
        at(L / 2, 23.95 + DY, 0.42, abs(L) - 0.2, 0.5, 1.3, "acier", "poitrail_reflet", pal="acier_clair", rust=0.0, hl=1.3)
        at(L / 2, 24.45 + DY, 0.45, abs(L) + 0.2, 0.7, 1.5, "laiton", "poitrail_bord")
        at(L / 2, 20.75 + DY, 0.5, abs(L) + 0.1, 0.6, 1.4, "laiton", "poitrail_bas")
    m.cbox(body, "poitrail_blason", (0, 22.3 + DY, ZP - 1.75), (3.0, 3.0, 0.3), "bronze")
    m.cbox(body, "poitrail_blason_c", (0, 22.3 + DY, ZP - 1.95), (1.3, 1.3, 0.3), "laiton")
    # poitrail bombé en deux étages entre la plaque et le devant de l'encolure (au-dessus du point d'attelage)
    m.rbox(body, "poitrail_dome", (-7.0, 25.2 + DY, -20.1), (7.0, 28.8 + DY, -17.6), "fur", c=1.0, axis="y", diag=False,
           pal="cheval_gorge")
    # garrot : raccord progressif de l'encolure au dos
    m.cbox(body, "garrot_raccord", (0, BACK + 0.4, -11.4), (6.0, 2.6, 2.6), "fur", rot=(45, 0, 0), pal="cheval_encolure")
    # croupière d'acier drapée sur la croupe : dessus, deux pans qui tombent sur les flancs, pan arrière
    ZC = Z1 - 5.2
    m.box(body, "croupiere", (-4.4, BACK - 0.1, ZC), (4.4, BACK + 0.8, Z1 - 0.6), "acier_riv")
    for s, k in SIDES:
        arc_band(m, body, "croupiere_pan_" + k, s, (4.3, BACK + 0.8), (7.9, BACK - 1.4), ZC, Z1 - 0.6, 0.9, "acier_riv")
    m.cbox(body, "croupiere_arriere", (0, BACK - 0.6, Z1 - 0.1), (8.6, 0.9, 2.4), "acier_riv", rot=(-38, 0, 0))
    # ------------------------------------------------------------------ selle, paquetage, coffret
    # pommeau et troussequin plus bas, siège moins épais, paquetage et coffret plus petits (dos de la photo)
    SZ = 0.0
    sb, seat_y, seat_z = saddle(m, body, PT, -4.4 + SZ, 7.4 + SZ, 11.4, pommel_h=3.4, cantle_h=2.8, lift=1.0)
    for s, k in SIDES:
        x0 = s * (HW + 1.85)
        m.rbox(sb, "selle_quartier_" + k, (min(x0, x0 + s * 0.7), PT - 4.6, -3.6 + SZ), (max(x0, x0 + s * 0.7), PT + 0.8, 6.0 + SZ),
               "cuir", c=1.3, axis="x", diag=False)
        m.box(sb, "selle_fonte_" + k, (min(x0 + s * 0.7, x0 + s * 2.2), PT - 3.2, -3.0 + SZ),
              (max(x0 + s * 0.7, x0 + s * 2.2), PT + 0.2, 0.6 + SZ), "cuir_rouge")
        m.cbox(sb, "selle_fonte_boucle_" + k, (x0 + s * 2.3, PT - 1.6, -1.2 + SZ), (0.3, 1.0, 1.0), "laiton")
    bedroll(m, sb, (0, PT + 2.0, 9.4), 11.6, 1.8, mat="cuir_rouge", straps="cuir")
    chest_box(m, sb, (-3.4, PT + 0.8, 11.0), (3.4, PT + 3.4, 15.4))
    stirrups(m, sb, HW + 2.9, PT - 4.4, 1.2 + SZ, PB + 1.2)
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 25.0, ZP - 2.0))
    # ------------------------------------------------------------------ encolure (l'os ; ses volumes sont posés après la tête)
    neck = m.bone("neck", body, (0, 27.0 + DY, -15.6))
    # ------------------------------------------------------------------ tête (dessinée à l'horizontale, puis inclinée)
    # Profil : front un peu bombé, chanfrein droit qui s'affine, bout du nez arrondi (coins coupés, lèvre inférieure en
    # retrait), ganache ronde. Section en trapèze : arête centrale du nez, flancs 1 px plus bas, joues plus larges que le nez.
    head = m.bone("head", neck, (0, 45.4, -20.6))
    BR = dict(pal="cheval_cou")
    MU = dict(pal="museau_bois", cell=2)
    # volumes arrondis : arêtes longues abattues en gradins (noyau, tranche, coins à 45°)
    m.rbox(head, "crane", (-3.8, 41.4, -25.0), (3.8, 46.4, -20.4), "fur", c=1.1, axis="z", **BR)
    m.rbox(head, "joue", (-4.4, 38.4, -26.6), (4.4, 42.6, -21.4), "fur", c=1.2, axis="z", **BR)
    m.rbox(head, "joue_avant", (-3.9, 38.0, -28.4), (3.9, 41.8, -26.4), "fur", c=1.0, axis="z", **BR)
    m.box(head, "joue_etage", (-3.9, 36.8, -25.8), (3.9, 38.6, -22.2), "fur", **BR)
    m.cbox(head, "ganache_coin", (0, 38.0, -22.3), (7.4, 3.0, 3.0), "fur", rot=(45, 0, 0), **BR)
    m.cbox(head, "nuque_coin", (0, 45.6, -20.9), (7.0, 2.2, 2.2), "fur", rot=(45, 0, 0), **BR)
    m.rbox(head, "machoire", (-2.7, 35.8, -34.2), (2.7, 37.2, -24.2), "fur", c=0.5, axis="z", diag=False, **BR)
    # nez : arête centrale et flancs plus bas, le long du chanfrein (du front à 46,4 au bout du nez à 44,8)
    m.beam(head, "nez", (0, 43.4, -25.6), (0, 41.8, -35.4), (4.0, 6.0), "fur", **MU)
    for s, k in SIDES:
        m.beam(head, "nez_flanc_" + k, (s * 2.55, 42.3, -26.0), (s * 2.35, 40.8, -34.8), (1.3, 5.2), "fur", **MU)
    # (tête d'acier gris sous le licol de cuir ; seul le bout du museau, devant la muserolle, reste brun)
    m.rbox(head, "museau", (-3.0, 36.8, -35.0), (3.0, 41.0, -31.8), "fur", c=1.0, axis="z", **MU)
    if MUSEAU_BRUN:
        m.rbox(head, "museau_acier", (-3.0, 36.8, -31.9), (3.0, 41.0, -27.0), "fur", c=1.0, axis="z", **MU)
    else:
        m.rbox(head, "museau_acier", (-3.0, 36.8, -31.9), (3.0, 41.0, -27.0), "acier", c=1.0, axis="z", rust=0.0)
    # bout du nez arrondi : coins coupés à 45°, lèvre inférieure 1 px en retrait, naseaux évasés
    m.rbox(head, "museau_bout", (-2.6, 36.8, -37.0), (2.6, 41.0, -34.6), "fur", c=0.9, axis="x", **MU)
    for s, k in SIDES:
        m.box(head, "naseau_" + k, (min(s * 1.1, s * 2.1), 38.7, -37.12), (max(s * 1.1, s * 2.1), 39.8, -36.96), "noir")
        m.box(head, "naseau_aile_" + k, (min(s * 2.5, s * 3.0), 38.9, -36.8), (max(s * 2.5, s * 3.0), 40.8, -35.6), "fur", **MU)
    m.box(head, "levre_inf", (-2.2, 35.6, -36.2), (2.2, 36.8, -30.0), "fur", **MU)
    for s, k in SIDES:  # commissure : fine ligne sombre sur les côtés seulement (bouche fermée)
        m.box(head, "bouche_" + k, (min(s * 2.45, s * 2.7), 36.75, -36.4), (max(s * 2.45, s * 2.7), 37.05, -32.0), "noir")
    # arcades au-dessus des yeux, petit œil lumineux dans un fin cercle de laiton
    for s, k in SIDES:
        m.box(head, "arcade_" + k, (min(s * 3.8, s * 4.85), 44.3, -26.8), (max(s * 3.8, s * 4.85), 45.3, -23.0), "fur", **BR)
        eye(m, head, "glow_eye_" + k, (s * 4.45, 43.1, -24.9), s, size=(1.85, 1.85), frame=None)
        m.ring(head, "oeil_cercle_" + k, (s * 4.58, 43.1, -24.9), "x", 1.12, 0.4, 0.3, "laiton", n=8)
    # chanfrein d'acier : trois segments qui épousent le front puis le nez, de plus en plus étroits, pointe en losange,
    # liseré de laiton un peu plus bas le long des bords (biseau)
    segs = (((0, 46.85, -20.8), (0, 47.35, -24.4), 6.0), ((0, 47.35, -24.2), (0, 46.75, -28.0), 5.2),
            ((0, 46.75, -27.8), (0, 45.9, -31.4), 4.2))
    for n_, (a, b, w) in enumerate(segs):
        a, b = np.array(a), np.array(b)
        m.beam(head, "chanfrein", a, b, (w, 0.8), "acier", rust=0.05)
        for s, k in SIDES:  # arête biseautée : baguette de laiton tournée à 45° sur le bord
            e = m.beam(head, "chanfrein_liseret", a + (s * w / 2, -0.05, 0), b + (s * w / 2, -0.05, 0), (0.6, 0.6), "laiton")
            e.rot = montlib.euler_zyx(montlib.rot_bb(e.rot) @ montlib.rot_bb((0, 0, 45)))  # roulée sur son axe
    m.cbox(head, "chanfrein_pointe", (0, 45.72, -31.3), (2.3, 0.8, 2.3), "acier", rot=(0, 45, 0), rust=0.05)
    # lucarne frontale : petit verre orange sur le front, cadre doré fin
    g0 = m.bone("glow_0", head, (0, 47.7, -24.4))
    m.box(g0, "glow_front", (-1.2, 47.6, -24.9), (1.2, 47.85, -23.5), "lueur")
    for (a, b) in (((-1.55, 47.5, -25.25), (1.55, 47.95, -24.9)), ((-1.55, 47.5, -23.5), (1.55, 47.95, -23.15)),
                   ((-1.55, 47.5, -24.9), (-1.2, 47.95, -23.5)), ((1.2, 47.5, -24.9), (1.55, 47.95, -23.5))):
        m.box(head, "lucarne_cadre", a, b, "laiton")
    # oreilles effilées en trois étages, un peu tournées vers l'avant et l'extérieur
    for s, k in SIDES:
        o = (s * 2.6, 46.8, -22.0)
        ear = m.bone("ear_" + k, head, o)
        r = (-8, 0, -s * 10)
        m.box(ear, "oreille_" + k, (s * 1.7, 46.6, -22.8), (s * 3.5, 48.6, -21.2), "fur", rot=r, origin=o, **BR)
        m.box(ear, "oreille_mi_" + k, (s * 2.0, 48.5, -22.6), (s * 3.2, 50.0, -21.4), "fur", rot=r, origin=o, **BR)
        if OREILLE_POINTE:
            m.box(ear, "oreille_pointe_" + k, (s * 2.3, 49.9, -22.4), (s * 2.9, 51.2, -21.6), "fur", rot=r, origin=o, **BR)
        m.box(ear, "oreille_creux_" + k, (s * 2.1, 47.0, -22.95), (s * 3.1, 49.4, -22.75), "noir", rot=r, origin=o)
    # têtière et mors en lanières d'1 px, petits anneaux
    # (1.52) licol en plaques de laiton comme sur la photo : muserolle, frontal et montants larges, gros anneaux
    m.box(head, "muserolle", (-3.15, 36.6, -32.8), (3.15, 41.3, -31.4), "laiton")
    m.box(head, "frontal", (-4.0, 42.4, -22.3), (4.0, 47.3, -21.2), "laiton")
    for s, k in SIDES:
        m.beam(head, "montant_" + k, (s * 4.5, 42.6, -21.75), (s * 3.25, 37.6, -32.1), (0.5, 1.4), "laiton")
        m.ring(head, "anneau_" + k, (s * 4.6, 42.8, -21.75), "x", 1.05, 0.55, 0.4, "laiton", n=8)
        m.ring(head, "mors_" + k, (s * 3.25, 36.9, -33.4), "x", 1.05, 0.5, 0.4, "laiton", n=8)
        m.beam(head, "rene_" + k, (s * 3.2, 36.1, -33.4), (s * 3.0, 35.6, -29.6), 0.4, "laiton")
        m.beam(head, "rene_" + k, (s * 3.0, 35.6, -29.6), (s * 2.95, 36.4, -26.4), 0.4, "laiton")
    # tête massive (photo) : plus large aux joues et au museau, un peu plus grande
    widen(m, head, HEAD_W)
    m.scale_bone(head, HEAD_S)
    # port de tête classique : nez 31° sous l'horizontale une fois l'encolure redressée (−44 + 13)
    m.rotate_bone(head, (-44, 0, 0))
    m.rotate_bone(neck, (13, 0, 0), about=(0, 34.0, -11.5))
    m.translate_bone(head, (0, 2.6, -2.4))
    # ------------------------------------------------------------------ encolure arquée (repère monde)
    # quatre tronçons de plus en plus penchés vers l'avant et de plus en plus fins (attache tête-encolure fine),
    # crinière en plaques d'acier sombre qui suit la courbe
    # (plus courte et plus épaisse que la première version : la photo montre une encolure trapue sous une crinière
    # haute)
    pts, leans, ths = [np.array([0, 25.3 + DY, -16.0])], (0, 10, 22, 36), ((9.2, 10.6), (8.2, 9.6), (7.0, 8.2), (5.8, 6.8))
    for lean, L in zip(leans, (5.4, 4.65, 3.75, 3.0)):
        a_ = math.radians(lean)
        pts.append(pts[-1] + np.array([0, L * math.cos(a_), -L * math.sin(a_)]))
    for n_ in range(4):  # section octogonale : un tronçon étroit et profond + un large et plat (coins coupés d'1 px)
        a, b = pts[n_], pts[n_ + 1] + (pts[n_ + 1] - pts[n_]) * 0.12
        w, dd = ths[n_][0] * NECK_K, ths[n_][1] * NECK_K
        c = (1.6, 1.5, 1.2, 1.0)[n_] * NECK_K
        NB = dict(pal="cheval_encolure") if n_ < 2 else BR  # bas de l'encolure plus clair
        m.beam(neck, "encolure", a, b, (w - 2 * c, dd), "fur", **NB)
        if n_ in ENC_ACIER:  # (1.53) flancs du haut de l'encolure en plaques d'acier clair, sous la crinière (photo)
            m.beam(neck, "encolure_flanc", a, b, (w, dd - 2 * c), "acier", pal="acier_clair", rust=0.05, border=("fer", 1))
        else:
            m.beam(neck, "encolure_flanc", a, b, (w, dd - 2 * c), "fur", **NB)
    # gorge : creux sous l'attache, ligne concave
    for n_ in range(3):  # devant de la gorge plus clair, en retrait de la ligne du cou (ligne concave)
        a_ = math.radians(leans[n_])
        fwd = np.array([0, -math.sin(a_), -math.cos(a_)])
        off = ths[n_][1] * NECK_K / 2 - 0.5
        a, b = pts[n_] + fwd * off, pts[n_ + 1] + fwd * (ths[n_ + 1][1] * NECK_K / 2 - 0.5 if n_ < 3 else off)
        m.beam(neck, "gorge", a, b, ((ths[n_][0] - 2 * (1.6, 1.5, 1.2)[n_]) * NECK_K - 0.4, 1.4), "fur", pal="cheval_gorge")
    for n_ in range(4):
        lean = leans[n_]
        a_ = math.radians(lean)
        back = np.array([0, math.sin(a_), math.cos(a_)])  # normale arrière du tronçon
        for t in (0.25, 0.75):
            c = pts[n_] + (pts[n_ + 1] - pts[n_]) * t + back * (ths[n_][1] * NECK_K / 2 + 1.3 * MANE_K)
            if c[1] < 33.0 + DY:
                continue  # le bas de la crinière gênerait les jambes du cavalier
            w = (4.0 + 0.4 * (3 - n_)) * MANE_K
            m.cbox(neck, "criniere", c, (w, 4.4 * MANE_K, 3.6 * MANE_K), "acier_sombre", rot=(-(lean + 16), 0, 0), border=("fer", 1))
            m.cbox(neck, "criniere_meche", c + back * 0.9 * MANE_K + (0, -0.8, 0), (w - 1.2, 1.6, 1.2), "fer", rot=(-(lean + 14), 0, 0))
    # encolure penchée de 10° de plus vers l'avant : la tête passe devant le poitrail ; la tête garde ses 31° nez bas
    m.rotate_bone(neck, (-10, 0, 0), about=(0, 27.0 + DY, -15.6))
    m.rotate_bone(head, (10 + HEAD_UP, 0, 0))
    # tête plus basse et plus en arrière (silhouette de la photo), posée au bout de l'encolure raccourcie
    m.translate_bone(head, (0, -2.4 + HEAD_DY, 1.3 + HEAD_DZ))
    # ------------------------------------------------------------------ queue : touffe en tronçons qui s'affinent, en courbe
    ZT = Z1 + 1.8
    CR = dict(pal="crin_gris")
    YT = 1.6  # (rehausse du corps)
    t1 = m.bone("tail", body, (0, 27.6 + YT, ZT + 0.4))
    m.beam(t1, "queue_attache", (0, 28.0 + YT, ZT + 0.2), (0, 26.6 + YT, ZT + 1.8), (2.0, 2.2), "fur", **CR)
    m.beam(t1, "queue_1", (0, 26.8 + YT, ZT + 1.6), (0, 23.8 + YT, ZT + 3.2), (2.8, 3.2), "fur", extra=0.4, **CR)
    t2 = m.bone("tail_2", t1, (0, 24.0 + YT, ZT + 3.1))
    m.beam(t2, "queue_2", (0, 24.1 + YT, ZT + 3.1), (0, 20.0 + YT, ZT + 4.2), (3.2, 3.6), "fur", extra=0.6, **CR)
    for s, k in SIDES:  # mèches qui s'écartent un peu
        m.beam(t2, "queue_meche_" + k, (s * 0.5, 22.9 + YT, ZT + 3.8), (s * 0.7, 20.6 + YT, ZT + 4.7), (1.1, 1.6), "fur", **CR)
    t3 = m.bone("tail_3", t2, (0, 20.2 + YT, ZT + 4.2))
    m.beam(t3, "queue_3", (0, 20.3 + YT, ZT + 4.2), (0, 17.6 + YT, ZT + 4.4), (2.6, 3.0), "fur", extra=0.4, **CR)
    m.beam(t3, "queue_4", (0, 17.8 + YT, ZT + 4.4), (0, 16.0 + YT, ZT + 4.0), (1.8, 2.2), "fur", extra=0.3, **CR)
    m.beam(t3, "queue_pointe", (0, 16.2 + YT, ZT + 4.0), (0, 15.0 + YT, ZT + 3.5), (1.1, 1.3), "fur", **CR)
    # (1.52) cheval de trait : corps, barde, poitrail et selle élargis (l'encolure et la queue gardent leur axe)
    if BODY_W != 1.0:
        widen_sauf(m, body, BODY_W, {"neck", "tail"})
    # corps rehaussé de DY2 (jambes plus longues, comme sur la photo) ; seat_0 monte d'autant (≤ 2 px), le point
    # d'attelage ne bouge pas
    if DY2:
        m.translate_bone(body, (0, DY2, 0))
        m.bones["hitch_0"].pivot[1] -= DY2
    # ------------------------------------------------------------------ jambes (ligne de cheval, os et pivots inchangés)
    n = 3
    for s, k in SIDES:
        for front, nm, z in ((True, "leg_f" + k, -LEG_ZF), (False, "leg_b" + k, LEG_ZB)):
            jambe(m, body, nm, s, z, front, "glow_%d" % n)
            n += 1
    if COU_UP or TETE_UP or TETE_K != 1.0:
        hd, nk = m.bones["head"], m.bones["neck"]
        if TETE_K != 1.0:
            c = np.asarray(hd.pivot, float)
            for e in cubes_de(hd):
                e.frm, e.to, e.origin = (list(c + (np.asarray(p, float) - c) * TETE_K) for p in (e.frm, e.to, e.origin))
        if TETE_UP:
            m.rotate_elems(cubes_de(hd), (TETE_UP, 0, 0), hd.pivot)
        if COU_UP:
            # l'encolure plie au lieu de tourner d'un bloc : l'angle de chaque cube croît de 0 à COU_UP avec la hauteur de
            # son centre, entre COU_Y[0] et COU_Y[1] (le bas, au garrot, ne bouge pas : il n'entre pas plus dans le corps
            # cou levé), entre CRIN_Y[0] et CRIN_Y[1] pour la crinière (ses plaques basses restent devant les jambes du
            # cavalier et le pommeau) ; la tête tourne de COU_UP
            tete = set(map(id, cubes_de(hd)))
            for e in cubes_de(nk):
                f = 1.0
                yc = (montlib.rot_bb(e.rot) @ ((np.asarray(e.frm, float) + np.asarray(e.to, float)) / 2 - e.origin) + e.origin)[1]
                if id(e) not in tete and COU_Y:  # le bas de l'encolure, au garrot, plie moins que le haut
                    f = min(1.0, max(0.0, (yc - COU_Y[0]) / (COU_Y[1] - COU_Y[0])))
                if e.name.startswith("criniere"):
                    f = min(1.0, max(0.0, (yc - CRIN_Y[0]) / (CRIN_Y[1] - CRIN_Y[0])))
                    if yc > CRIN_Y[1] and CRIN_KX != 1.0:  # plaques hautes, derrière la nuque, plus étroites
                        cx = (e.frm[0] + e.to[0]) / 2
                        e.frm[0], e.to[0] = cx + (e.frm[0] - cx) * CRIN_KX, cx + (e.to[0] - cx) * CRIN_KX
                if f > 0:
                    m.rotate_elems([e], (COU_UP * f, 0, 0), nk.pivot)
        if OREILLE_RECALE:
            # les oreilles ont suivi la tête, loin de leur pivot (resté en place) : elles reviennent d'une part
            # OREILLE_RECALE du chemin vers lui, pour tourner encore autour de leur base sans plonger dans le crâne
            for k_ in ("ear_l", "ear_r"):
                ear = m.bones[k_]
                p0 = np.asarray(ear.pivot, float)
                p1 = p0.copy()
                if TETE_K != 1.0:
                    c = np.asarray(hd.pivot, float)
                    p1 = c + (p1 - c) * TETE_K
                if TETE_UP:
                    p1 = montlib.rot_bb((TETE_UP, 0, 0)) @ (p1 - hd.pivot) + hd.pivot
                if COU_UP:
                    p1 = montlib.rot_bb((COU_UP, 0, 0)) @ (p1 - nk.pivot) + nk.pivot
                d = (p0 - p1) * OREILLE_RECALE + (0, OREILLE_DY, 0)
                for e in cubes_de(ear):
                    e.frm, e.to, e.origin = (list(np.asarray(q, float) + d) for q in (e.frm, e.to, e.origin))
                if OREILLE_BASCULE:  # 1.54 (A2h) : bascule vers l'arrière autour de la base (origine commune des cubes)
                    base = np.asarray(cubes_de(ear)[0].origin, float)
                    m.rotate_elems(cubes_de(ear), (OREILLE_BASCULE, 0, 0), base)
    for e in m.elements:  # tête d'acier gris (chanfrein, crâne, joues, oreilles), bout du museau brun
        if e.mat == "fur" and e.name.startswith(("crane", "joue", "ganache", "nuque", "nez", "machoire", "oreille", "arcade")):
            e.mat = "acier"
            for k_ in ("pal", "cell", "bias"):
                e.opts.pop(k_, None)
            e.opts["rust"] = 0.0
    hs, gs = [g[0] for g in GAINS], [g[1] for g in GAINS]
    for e in cubes_de(m.bones["head"]):  # 1.54 (A2h) : acier de la tête plus clair (gain fixe : l'acier peint à gain ** 0,5)
        if TETE_CLAIR and e.mat == "acier":
            y = montlib.rot_bb(e.rot) @ ((np.asarray(e.frm, float) + np.asarray(e.to, float)) / 2 - e.origin) + e.origin
            e.opts["gain_fixe"] = float(np.interp(y[1], hs, gs)) * TETE_CLAIR ** 2
    for e in m.elements:  # 1.54 (A2h) : laiton du col plus clair
        if COL_CLAIR and e.name.startswith("col_dore"):
            y = (e.frm[1] + e.to[1]) / 2
            e.opts["gain_fixe"] = float(np.interp(y, hs, gs)) * COL_CLAIR ** 2
    # 1.54 (V1e) : faces confondues (pattes, plaques, chaudière, harnais) reculées par crans de 0,06 px, comme l'ours et
    # le loup ; huit passes, après la peinture (l'atlas ne change pas). net : une face déjà devant, même de 0,02 px, le
    # reste (la tranche de bronze des tambours devant le noyau, les coins derrière : bande() et membres.tambour)
    scintillement.corriger_montlib_apres_peinture(m, passes=8, net=0.005)
    return m


SPEC = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.6, 2.3],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 3.6, "course": 9.0, "acceleration": 3.2, "virage": 6.5, "recul": 1.8},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 7.0, "hauteur": 2.8},
    "sons": {"pas": "minecraft:entity.horse.step", "cri": "minecraft:entity.horse.ambient",
             "souffle": "minecraft:entity.horse.breathe", "meca": "medievalships:vehicle.steam.clank"},
}
