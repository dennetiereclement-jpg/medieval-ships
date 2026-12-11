#!/usr/bin/env python3
"""Les 10 bardes des chevaux de caravane (1.42.0, refaites en 1.48.0 puis en 1.49.2) : un .bbmodel + une texture par
caravane.

    python3 tools/caravanes_chevaux/armures.py [id ...]

Écrit src/main/resources/assets/medievalships/models/entity/caravane_armure_<id>.bbmodel, sa copie
blockbench/caravane_armure_<id>.bbmodel et textures/entity/caravane_armure_<id>.png.

Contrat (docs/CARAVANES_CHEVAUX.md) : repère brut du cheval (pixels, le cheval regarde -X, sa gauche en -Z), au repos ;
chaque groupe de premier niveau porte le nom exact de l'os qu'il suit ; éléments en coordonnées absolues ; éléments
« glow* » émissifs ; éléments « pan_* » : pans de tissu qui flottent, chacun pivote autour de son origine (le milieu de
son bord accroché). Les cotes ci-dessous sont nos choix de forme : chaque pièce est placée hors de l'espace que le corps
balaie, dans le repère de l'os qui la porte, pendant tout ce que le moteur joue (allures, réactions mêlées aux allures,
regard, bivouac ; mesuré en local sur le cheval externe et sur le cheval de secours, pans compris à leurs angles
extrêmes) ; aucune géométrie du cheval externe n'est recopiée.

Troisième passe (1.49.2) : une vraie barde de tournoi qui habille tout le cheval.
  * Caparaçon en deux parties coupées à la selle : devant, le poitrail (ouvert entre les antérieurs, glands aux coins)
    et les épaules ; derrière, un dôme en marches douces sur la croupe, sa fente bordée pour la queue. Les flancs
    tombent en 20 pans par côté (pan_*), qui font aussi la jupe de devant, bas découpé sous une bordure du thème.
  * Encolure : couvre-crinière profond des deux côtés (drap, lames d'acier ou écailles) avec sa crête.
  * Tête : testière de drap (trous pour les yeux, joues, nez) ou chanfrein (acier, cuir, os) avec garde-joues.
  * Selle de guerre : arçon haut, troussequin enveloppant, quartiers, étrivières, étriers, sangle, sur un tapis
    visible qui cache la coupe.
  * Textures : plis, semis de petits motifs, champs partis, hermine, bordures brodées, métal à reflets et rivets,
    écailles, lamelles, usure ; une forme et un ornement par thème.
"""
import math
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chevlib as cl  # noqa: E402
import bardes as bd  # noqa: E402
import motifs as mo  # noqa: E402
import squelette as sq  # noqa: E402

v3, hexc, mix = cl.v3, cl.hexc, cl.mix
WARM = bd.WARM

# ---------------------------------------------------------------- repères locaux (cotes de forme, repère brut)
# visage : incliné de 43,5 deg ; a = distance depuis le haut du front vers le bout du nez, b = hauteur au-dessus de la
# surface du chanfrein, z = côté (gauche négatif)
FACE_O, FACE_A = v3(-24.5, 39.87, 0.0), 43.5
# encolure : a = le long du dessus de l'encolure (de la nuque vers le garrot), b = au-dessus du bord supérieur
NECK_O, NECK_A = v3(-22.33, 40.45, 0.0), -30.0


class Frame:
    def __init__(self, origin, deg, flip_a=False):
        self.o = np.asarray(origin, float)
        self.R = cl.rz_axes(deg)
        self.deg = deg
        self.fa = -1.0 if flip_a else 1.0

    def p(self, a, b, z):
        return self.o + self.R @ v3(self.fa * a, b, z)

    def vec(self, a, b, z):
        return self.R @ v3(self.fa * a, b, z)

    def box(self, m, bone, name, lo, hi, mats, spin=0.0, normal_spin=0.0):
        """Boîte du repère (a, b, z) ; spin tourne autour de z, normal_spin autour de la normale b."""
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        c = (lo + hi) / 2
        R = self.R @ cl.rz_axes(spin) @ cl.rot_bb([0, normal_spin, 0])
        center = self.o + self.R @ v3(self.fa * c[0], c[1], c[2])
        return m.oriented(bone, name, center, R, hi - lo, mats)

    def strap(self, m, bone, name, p0, p1, width, z0, z1, mats, extend=0.0):
        """Bande droite de p0 à p1 (coordonnées (a, b) du repère), largeur width, épaisseur de z0 à z1."""
        p0, p1 = v3(self.fa * p0[0], p0[1], 0), v3(self.fa * p1[0], p1[1], 0)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        ang = math.degrees(math.atan2(d[1], d[0]))
        R = self.R @ cl.rz_axes(ang)
        c = (p0 + p1) / 2
        center = self.o + self.R @ v3(c[0], c[1], (z0 + z1) / 2)
        return m.oriented(bone, name, center, R, (L + 2 * extend, width, abs(z1 - z0)), mats)


FACE = Frame(FACE_O, FACE_A, flip_a=True)        # a = s (vers le nez)
NECK = Frame(NECK_O, NECK_A)
FLAT = Frame((0, 0, 0), 0.0)                    # plan de profil (x, y) du repère brut : a = x, b = y

# ---------------------------------------------------------------- cotes (repère brut, px ; |z| = côté)
# Flancs (Middle) : drap fixe de l'épaule à la croupe (le corps balaie jusqu'à |z| 9,0 devant x 15,2 ; la queue fouette
# derrière) ; ses 20 pans par côté pendent du pivot Y_PIV, sur deux sous-couches alternées.
X_CAP = (-17.6, 15.2)
Y_CAP = (20.2, 29.9)
Z_CAP = (9.03, 9.27)
X_CAP_AR, Y_CAP_AR = 3.2, 28.6   # derrière la selle, le haut du flanc passe sous le dôme (Base bouge : x -2,4 / +1,6,
                                 # y -0,85 / +2,2, |z| +-0,3 sur le cheval externe)
Y_PIV = 21.0
Z_PAN = ((9.33, 9.45), (9.47, 9.59))
N_PAN, PAN_OVER = 20, 0.08
X_COUPE = -0.4                  # coupe du caparaçon (sous le tapis de selle)
X_EPAULE_FIN = -5.2             # fin des pièces d'épaule (l'épaule recule de 1,04 au galop), avant le tapis
# tapis de selle (Middle) : dessus, biseau, côté ; profil (|z|, y) du milieu du dos vers le bas
X_TAPIS = (-4.0, 3.2)
TAPIS = [(0.0, 32.3), (7.9, 32.3), (9.52, 30.1), (9.52, 23.8)]   # 1.49.4 : plus bas, il déborde sous la jupe
T_TAPIS = 0.18
# selle de guerre (Middle) : jupe posée sur le tapis (dessus, biseau, quartier), siège, arçon, troussequin
X_SELLE = (-2.9, 2.7)          # 1.49.4 : la selle plus courte, le tapis déborde devant et derrière
JUPE = [(2.9, 32.45), (8.02, 32.45), (9.64, 30.19), (9.64, 26.9)]
T_JUPE = 0.12
Y_SIEGE = 32.45
# dôme de croupe (Base) : marches douces du dessus vers le côté ; fente pour la queue derrière X_QUEUE. Derrière
# X_DOME_AR, le dessus descend en deux marches vers le panneau arrière (fendu pour la queue) ; les biseaux continuent
# jusqu'au bout. Le corps finit en x 17,25 (y 23 à 30), sa croupe s'arrondit (y 31,25 en x 15,25..16,25 ; 30,25 au-delà) ;
# les jambes arrière ne passent derrière lui que sous y 23 et à |z| < 7,5 ; la queue ne touche l'arrière qu'en chassant
# les mouches (TailSwish : les crins ; le tronçon de 10 px du cheval externe, presque en travers, traverserait le panneau
# arrière jusqu'à 1,25 px : bardé, ce cheval ne joue plus TailSwish, voir HorseGait.tailSwish1492).
X_DOME = (5.8, 17.65)
X_DOME_AR = 15.25
DOME = [(0.0, 32.95), (3.8, 32.95), (6.6, 32.55), (8.75, 31.15), (9.9, 29.6), (9.9, 26.6)]
T_DOME = 0.25
X_QUEUE, Z_QUEUE = 14.2, 2.0
# en haut, la fente s'évase : l'attache de la queue du cheval de secours (Bone11) fouette jusqu'à |z| 2,7 (TailSwish)
Z_QUEUE_H, Y_QUEUE_H = 2.85, 29.4
MARCHES = ((15.25, 16.35, 31.5, 32.2), (16.35, 17.7, 30.6, 31.35))     # (x0, x1, y bas, y haut), |z| Z_QUEUE..6,6
X_AR = (17.4, 17.65)
# colonnes du panneau arrière (|z| min, |z| max, y bas, y haut) : le milieu s'arrête au-dessus des jarrets, les coins
# (hors des jambes) tombent plus bas ; côté de la croupe au-dessus des pans (Base avance de 2,1 et s'écarte de 0,45 par
# rapport à Middle sur le cheval externe)
AR_COLS = ((Z_QUEUE, 6.6, 23.5, 30.9), (6.6, 7.5, 23.5, 31.55), (7.5, 8.75, 17.0, 30.85), (8.75, 9.2, 17.0, 30.1),
           (9.2, 9.85, 22.5, 29.4))     # les coins bas restent en dedans des pans (|z| >= 9,33)
AR_TOP, AR_BOT = 31.55, 17.0
Z_AR_FLANC, Y_AR_FLANC = (9.85, 10.1), (22.5, 29.6)
X_AR_FLANC = 16.6              # la queue fouette le coin (TailSwish) : le côté s'arrête avant
AR_W = (AR_COLS[-1][1] - Z_QUEUE) + (X_DOME[1] - X_DOME_AR)   # u : du bord de la fente au coin, puis le côté
# poitrail (FrontLeft / FrontRight) : colonnes devant la poitrine (|z| min, |z| max, y bas, y haut) ; les antérieurs
# avancent jusqu'en x -16..-18 sous y 25 à |z| < 6,4, et le couvre-crinière balaie le devant de la poitrine quand la tête
# baisse (bivouac, regard) : plein sur les côtés (|z| > 6,4), bricole en travers au-dessus des antérieurs, gorge ouverte ;
# bande de côté sous le flanc, biseau, dessus (le dessus recule devant x -13 : l'encolure y descend)
X_PT = (-15.3, -15.05)
PT_COLS = ((5.05, 6.4, 24.0, 25.5), (6.4, 7.0, 20.7, 29.0), (7.0, 8.0, 20.7, 31.65))   # |z| 8 : l'épaule s'écarte
# de 1 vers le flanc (9,03) dans les virages
EP_BIS = ((7.55, 31.4), (8.47, 29.6))
EP_TOP = ((6.6, 31.65), (7.8, 31.65))
X_EP_TOP, Z_EP_COIN = -13.0, 7.0
# couvre-crinière (MainNeck1, repère NECK) : tranches (a0, a1, b du bas), côtés à |z| Z_COU ; crête au-dessus des crins
# (le bas remonte vers le garrot : l'épaule du corps, puis le poitrail quand la tête baisse)
COU = ((3.35, 4.0, -4.4), (4.0, 5.0, -5.2), (5.0, 6.0, -6.0), (6.0, 7.0, -6.6), (7.0, 8.0, -6.8), (8.0, 8.5, -6.6),
       (8.5, 9.0, -6.4), (9.0, 9.25, -5.4), (9.25, 10.0, -4.8), (10.0, 10.5, -3.2), (10.5, 11.0, -2.0),
       (11.0, 11.5, -0.8), (11.5, 12.25, -0.4))
Z_COU = (4.95, 5.25)
B_COU_TOP = 0.4
A_CRETE = 5.0
CRETE = [(0.0, 1.1), (4.4, 1.1), (5.25, 0.4)]
# tête (Skull, repère FACE) : plaque du dessus, biseau du front, joues, côtés du nez
A_TETE = (1.0, 7.25, 10.3)      # haut du front, fin des joues, bout de la plaque
B_TOP = (0.3, 0.55)
Z_FRONT, Z_NEZ = 3.35, 3.75
BIS_TETE = ((3.35, 0.55), (4.85, -1.85))
Z_JOUE, B_JOUE = (4.6, 4.85), (-4.5, -1.85)
Z_NEZC, B_NEZ = (3.5, 3.75), -4.2
OEIL = ((2.3, 3.2), (-2.7, -1.5))

# ---------------------------------------------------------------- thèmes
# cloth / cloth2 (champ parti : devant / derrière) ; trim : galons ; hem : fond de bordure ; lining : doublure ;
# leather, selle, tapis ; metal / finish / edge : pièces de métal ; bas / chute : bas des pans (et descente devant,
# derrière) ; dag : découpe ; bord : bordure du bas ; semis : (motif, couleur, pas) ; blason : (motif, couleur, contour) ;
# cou / tete / poitrail / croupe / epaule : forme des pièces ; frontal : ornement de la tête
# 1.49.4 : bas = bas des pans sous le ventre, chute = (devant, derrière) : la cloche descend au genou et au jarret ;
# cimier = (forme, couleur, couleur 2) dressé sur la testière ; bride = cuir de la bride (et des rênes : ArmorTrim.java) ;
# frange = franges au bas des pans ; hanche = armes peintes sur les hanches (sinon le blason ou le semis)
THEMES = {
    "royale": dict(nom="Royale", cloth="1d3b8c", trim="e2b23e", hem="ece2c8", lining="142a66", leather="4a2a16",
                   metal="c8d0dc", finish="acier", edge="e2b23e", selle="8e1c22", tapis="8e1c22", gemme="d8283a",
                   bas=13.6, chute=(1.7, 1.4), dag="round", bord="hermine", semis=(mo.LYS, "e8bc44", (13, 11)),
                   cou="drap", tete="testiere", poitrail="drap", croupe="drap", epaule="drap", frontal="fleuron",
                   glands="e8c050",
                   cimier=("plumes", "f4f0e4", "1d3b8c"), bride="7e1c22", frange="e8c050", hanche=mo.FLEUR_LYS),
    "guerrier": dict(nom="Guerrier", cloth="9a1c1c", trim="c8a040", hem="2a1012", lining="2a1012", leather="241612",
                     metal="a9b1bb", finish="acier", edge="4c525c", selle="1e1e24", tapis="1e1e24", gemme="ff8a3a",
                     bas=16.2, chute=(1.4, 1.0), dag="point", bord="galon", blason=(mo.CROIX_PATTEE, "ece6d6", "3a0c0c"),
                     cou="lames", tete="chanfrein", poitrail="acier", croupe="acier", epaule="acier", flancois=True,
                     frontal="pointe", rivets="d8b050",
                     cimier=("crins", "b01818", "3a0c0c"), bride="2c1814"),
    "druide": dict(nom="Druide", cloth="3c6a2a", trim="c9a440", hem="22381a", lining="22381a", leather="5a3c22",
                   metal="6e4e2c", finish="bois", edge="3e2a16", selle="6a4a2a", tapis="7a5a32", gemme="f0c040",
                   bas=14.2, chute=(2.0, 1.5), dag="leaf", bord="lierre", semis=(mo.FEUILLE_CHENE, "78a440", (11, 10)),
                   blason=(mo.ARBRE, "d8b84a", "1e3010"), cou="drap", tete="testiere", poitrail="ecorce",
                   croupe="drap", epaule="drap", frontal="bois", glands="c9a440",
                   cimier=("feuilles", "78a440", "2e5020"), bride="56602a"),
    "arcanique": dict(nom="Arcanique", cloth="4a2a80", trim="c4ccdc", hem="1e1238", lining="1e1238", leather="2a1a30",
                      metal="4a3a7c", finish="email", edge="c4ccdc", selle="22163c", tapis="22163c", gemme="d090ff",
                      glow="c070ff", bas=13.4, chute=(2.0, 1.6), dag="point", bord="runes",
                      semis=(mo.ETINCELLE, "9a74dc", (12, 11)), blason=(mo.ROUE, "b878ff", "1e1238"), blason_glow=True,
                      cou="drap", tete="testiere", poitrail="drap", croupe="drap", epaule="drap", frontal="cristal",
                      yeux=0.8, runes_glow=True,
                      cimier=("cristal", "c070ff", "4a2a80"), bride="462a70"),
    "ingenieur": dict(nom="Ingénieur", cloth="7a4e2c", cloth2="2c5c5a", trim="c8963c", hem="4a2e18", lining="3a2414",
                      leather="3a2416", metal="c08a3e", finish="laiton", edge="8a5a2a", selle="5a3a22", tapis="2c5c5a",
                      gemme="ffb040", bas=14.8, chute=(1.6, 1.2), dag="square", bord="clous",
                      blason=(mo.ENGRENAGE, "d0a048", "3a2414"), cou="drap", tete="cuir", poitrail="drap",
                      croupe="drap", epaule="drap", frontal="lunettes", sangles=True, rivets="d8a850",
                      cimier=("engrenage", "d0a048", "5a3a22"), bride="7a4e28", frange="8a5a30"),
    "industrielle": dict(nom="Industrielle", cloth="34343c", trim="e07a1e", hem="1c1c20", lining="1c1c20",
                         leather="1a1614", metal="44444c", finish="noir", edge="e07a1e", selle="1c1c20", tapis="2a2a30",
                         gemme="ff8a20", glow="ff8a20", bas=15.2, chute=(1.4, 1.0), dag="flat", bord="lames",
                         pans="lamelles", blason=(mo.FLAMME_ROUE, "ff9a30", "1c1c20"), cou="lames",
                         tete="chanfrein", poitrail="acier", croupe="lamelles", epaule="acier",
                         frontal="event", events=True, rivets="9a9aa4",
                         cimier=("cheminee", "44444c", "ff8a20"), bride="3a3632"),
    "ruines": dict(nom="Ruines", cloth="b4945c", cloth2="2e8a80", trim="3cc4b4", hem="5c4a32", lining="5c4a32",
                   leather="5a3e24", metal="8a7a4a", finish="bronze", edge="c8b890", selle="2e8a80", tapis="2e8a80",
                   gemme="40e0d0", glow="40f0e0", bas=13.2, chute=(1.8, 1.4), dag="torn", bord="bande",
                   blason=(None, "48e0d0", "4a3a22"), blason_glow=True, usure=1.0, cou="drap", tete="testiere",
                   poitrail="drap", croupe="drap", epaule="drap", frontal="plumes", medaillons=True,
                   cimier=("plumes", "ece4cc", "2fb8a8"), bride="2e7e76"),
    "corsaire": dict(nom="Corsaire", cloth="1c1a1e", cloth2="8c1619", parti=True, trim="d6a640", hem="8c1619",
                     lining="120e10", leather="1e1414", metal="3a3a40", finish="noir", edge="d6a640", selle="8c1619",
                     tapis="1c1a1e", gemme="d02030", bas=14.0, chute=(2.0, 1.5), dag="point", bord="clous",
                     dag_col="b81c20", blason=("rose", "dcae48", "5a1010"), cou="drap", tete="testiere",
                     poitrail="drap", croupe="drap", epaule="drap", frontal="boussole", glands="d6a640",
                     cimier=("plumes", "1c1a1e", "b81c20"), bride="8a161a", frange="d6a640"),
    "archimage": dict(nom="Archimage", cloth="2e1a66", trim="ecc250", hem="1a0e40", lining="1a0e40", leather="2a1640",
                      metal="dcae44", finish="or", edge="7a48b8", selle="1a0e40", tapis="5a2a8a", gemme="d090ff",
                      glow="c890ff", bas=13.4, chute=(2.0, 1.6), dag="wave", bord="vagues",
                      semis=(mo.ETOILE5, "f0c858", (12, 11)), semis2=(mo.CROISSANT, "e8d8a0"), cou="drap",
                      tete="testiere", poitrail="drap", croupe="drap", epaule="drap", frontal="cristal", sabots=True,
                      glands="ecc250",
                      cimier=("etoile", "f0d070", "c890ff"), bride="4e2c90", hanche=bd.epx(mo.ETOILE5)),
    "chasseur_dragons": dict(nom="Chasseur de dragons", cloth="6e1c14", trim="e2d4b2", hem="2a1a12", lining="3a120c",
                             leather="2a1a12", metal="e2d4b2", finish="os", edge="6a3a20", selle="2a1a12",
                             tapis="2a1a12", gemme="ff5a1a", bas=14.2, chute=(1.8, 1.4), dag="fang", bord="crocs",
                             blason=(mo.DRAGON, "e8dab8", "2a0e08"), cou="ecailles", tete="chanfrein",
                             poitrail="ecailles", croupe="ecailles", epaule="ecailles", frontal="cornes", yeux=0.7,
                             ecaille="8a2a18", ecaille_bord="2a0e08",
                             cimier=("crete_os", "e2d4b2", "6e1c14"), bride="5e1c14"),
}

# ---------------------------------------------------------------- outils de pose


def sides(fn):
    """Appelle fn(sg, suffix) pour la gauche (sg = -1, z négatif) puis la droite (sg = +1)."""
    for sg, suf in ((-1, "_g"), (1, "_d")):
        fn(sg, suf)


def zr(sg, z0, z1):
    """Intervalle |z| [z0, z1] -> côté sg."""
    a, b = abs(z0), abs(z1)
    lo, hi = min(a, b), max(a, b)
    return (-hi, -lo) if sg < 0 else (lo, hi)


def out_face(sg):
    return "north" if sg < 0 else "south"


def in_face(sg):
    return "south" if sg < 0 else "north"


def boxz(m, bone, name, x0, x1, y0, y1, sg, z0, z1, mats, **kw):
    a, b = zr(sg, z0, z1)
    return m.cube(bone, name, (x0, y0, a), (x1, y1, b), mats, **kw)


def uv(region, u0, v0, u1, v1, flip_u=False, flip_v=False):
    """Portion (fractions) d'une région de l'atlas ; flip : texture retournée sur la face."""
    if flip_u:
        u0, u1 = u1, u0
    if flip_v:
        v0, v1 = v1, v0
    return (region, u0, v0, u1, v1)


def fslab(m, fr, bone, name, sg, A, B, a0, a1, t, reg, ua=(0.0, 1.0), vab=(0.0, 1.0), inner="lining", edge="trim"):
    """Plaque mince du repère fr dont la face extérieure passe par A et B (points (|z|, b) du côté sg), d'épaisseur t
    vers l'intérieur, étendue le long de a de a0 à a1. La face extérieure reçoit la région reg : u selon a (ua = u en a0,
    u en a1), v de A vers B (vab). Les deux côtés tirent donc la même texture, en miroir (courtoisie)."""
    am = (a0 + a1) / 2
    PA, PB = fr.p(am, A[1], sg * A[0]), fr.p(am, B[1], sg * B[0])
    d = PB - PA
    L = float(np.linalg.norm(d))
    lz = d / L
    ax = fr.vec(1, 0, 0)
    ax = ax / np.linalg.norm(ax)
    outw = fr.vec(0, B[0] - A[0], -sg * (B[1] - A[1]))
    lx = ax
    n = np.cross(lz, lx)
    if n @ outw < 0:
        lx, n = -ax, -n
    flip = lx @ ax < 0
    c = (PA + PB) / 2 - n * t / 2
    R = np.column_stack([lx, n, lz])
    u0, u1 = (ua[1], ua[0]) if flip else (ua[0], ua[1])
    mats = {"all": edge, "up": (reg, u0, vab[0], u1, vab[1]) if reg else None, "down": inner}
    return m.oriented(bone, name, c, R, (abs(a1 - a0), t, L), mats)


def fbox(m, fr, bone, name, sg, a0, a1, b0, b1, za, zb, reg, ua=(0.0, 1.0), vtb=(0.0, 1.0), inner="lining",
         edge="trim", **faces):
    """Boîte du repère fr (a0..a1, b0..b1, |z| za..zb du côté sg) ; la face extérieure prend reg, u selon a, v du haut
    (b1) vers le bas (b0)."""
    z0, z1 = zr(sg, za, zb)
    flip = (sg < 0) != (fr.fa < 0)
    u0, u1 = (ua[1], ua[0]) if flip else ua
    mats = {"all": edge, out_face(sg): (reg, u0, vtb[0], u1, vtb[1]) if reg else None, in_face(sg): inner}
    mats.update(faces)
    return fr.box(m, bone, name, (a0, b0, z0), (a1, b1, z1), mats)


def baton(m, bone, name, P, Q, w, mats):
    """Bâton de section carrée w, de P à Q (repère brut, orientation quelconque)."""
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    lz = Q - P
    L = float(np.linalg.norm(lz))
    lz /= L
    ref = np.array([0.0, 0.0, 1.0]) if abs(lz[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    lx = np.cross(ref, lz)
    lx /= np.linalg.norm(lx)
    n = np.cross(lz, lx)
    return m.oriented(bone, name, (P + Q) / 2, np.column_stack([lx, n, lz]), (w, w, L), mats)


class Profil:
    """Ligne brisée (|z|, b) du sommet vers le bas : longueurs cumulées, hauteur en un point de la ligne."""

    def __init__(self, pts):
        self.pts = [tuple(map(float, p)) for p in pts]
        self.cum = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        self.L = self.cum[-1]

    def at(self, s):
        s = min(max(s, 0.0), self.L)
        for k in range(len(self.pts) - 1):
            if s <= self.cum[k + 1] + 1e-9:
                t = (s - self.cum[k]) / max(1e-9, self.cum[k + 1] - self.cum[k])
                p, q = self.pts[k], self.pts[k + 1]
                return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        return self.pts[-1]

    def slabs(self, m, fr, bone, name, sg, a0, a1, t, reg, ua=(0.0, 1.0), L=None, s0=0.0, inner="lining", edge="trim",
              first=0, ts=None):
        """Une plaque par segment ; v = longueur cumulée / L (L : longueur de la région, par défaut la ligne)."""
        L = self.L if L is None else L
        out = []
        for k in range(first, len(self.pts) - 1):
            tk = t if ts is None else ts[k]
            out.append(fslab(m, fr, bone, "%s%d%s" % (name, k, {-1: "_g", 1: "_d"}[sg]), sg, self.pts[k],
                             self.pts[k + 1], a0, a1, tk, reg, ua, ((s0 + self.cum[k]) / L, (s0 + self.cum[k + 1]) / L),
                             inner, edge))
        return out


class Atlas2(cl.Atlas):
    """Atlas dont une face peut prendre une portion de région : (nom, u0, v0, u1, v1) en fractions."""

    def region_uv(self, name, fw, fh, key):
        if isinstance(name, tuple):
            reg, u0, v0, u1, v1 = name
            x, y, w, h = self.regions[reg][:4]
            return (x + u0 * w, y + v0 * h, x + u1 * w, y + v1 * h)
        return super().region_uv(name, fw, fh, key)


# ---------------------------------------------------------------- formes dérivées


def pan_xs():
    """Les bandes du bas d'un flanc : [(x0, x1)] (recouvrements compris)."""
    x0, x1 = X_CAP
    w = (x1 - x0) / N_PAN
    out = []
    for k in range(N_PAN):
        a = x0 + k * w - (PAN_OVER / 2 if k else 0)
        b = x0 + (k + 1) * w + (PAN_OVER / 2 if k < N_PAN - 1 else 0)
        out.append((a, b))
    return out


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


FRANGE_L = 0.7                  # 1.49.4 : franges sous les pans (thèmes à frange), px
A_CIMIER, LEAN_CIMIER = 1.05, 12.0   # 1.49.4 : pied du cimier (a du repère FACE) ; penché en arrière (plus penché, son
#                                      plan de face touche les oreilles quand la tête se cabre ou se jette en arrière)
CIMIER = {"plumes": (2.0, 4.0), "crins": (2.4, 3.2), "feuilles": (2.2, 3.0), "cristal": (1.3, 3.0),
          "engrenage": (2.0, 3.4), "etoile": (2.0, 3.4), "crete_os": (2.6, 2.6)}   # forme : (largeur, hauteur) des plans
X_CROUPIERE = (5.75, 14.05)     # 1.49.4 : croupière le long de l'épine, sur le dôme (Base) ; la fente de queue à 14,2
W_CIMIER_FACE = 1.2             # 1.49.4 : largeur du plan de face du cimier (en travers de la tête ; 1,4 touche les
#                                 oreilles de 0,1 px en Rear à pleine amplitude)
B_CIMIER = 0.4                  # 1.49.4 : aucun coin des plans du cimier sous cette hauteur au-dessus du chanfrein
MAGIE = ("arcanique", "archimage", "ruines", "industrielle")   # 1.49.4 : pièces qui luisent la nuit


def frange(th):
    return FRANGE_L if th.get("frange") else 0.0


def pan_bottom(th, x):
    """Bas des pans (1.49.4, en cloche) : le plus haut sous le ventre (bas du thème), plus bas devant (au genou) et
    derrière (au jarret)."""
    cf, cb = th["chute"]
    return th["bas"] - cf * smooth((-9.0 - x) / 7.5) - cb * smooth((x - 6.0) / 8.0)


def pan_tilt(x):
    """Évasement de la cloche (1.49.4, degrés, vers l'extérieur autour de X) : 11 sous le ventre, jusqu'à 17 devant et
    16 derrière, où le drap s'ouvre sur les jambes. Les pans sont écrits ainsi (rotation de l'élément) ; ArmorCloth les
    fait encore flotter par-dessus."""
    return 11.0 + 6.0 * smooth((-9.0 - x) / 7.0) + 5.0 * smooth((x - 7.0) / 7.0)


def cou_edge(a):
    """Bas dessiné du couvre-crinière en a : interpolation douce des tranches, jamais sous le bas de sa tranche."""
    cs = [(s0 + s1) / 2 for s0, s1, _ in COU]
    bs = [b for _, _, b in COU]
    v = float(np.interp(a, cs, bs))
    for s0, s1, b in COU:
        if s0 - 1e-6 <= a <= s1 + 1e-6:
            return max(v, b)
    return v


# ---------------------------------------------------------------- peinture

D_DRAP = 4.5                    # texels par pixel des draps
D_TETE = 6.0                    # texels par pixel de la tête
Y_LO, Y_HI = 11.0, 33.5


def lum(y):
    """Éclairage d'en haut : 0,80 en bas des pans, 1,06 sur le dessus de la croupe."""
    t = (np.asarray(y, float) - Y_LO) / (Y_HI - Y_LO)
    return 0.80 + 0.26 * np.clip(t, 0, 1)


ROSE = None


def blason_mask(th):
    mk = th["blason"][0]
    if mk is None:
        return bd.spirale_mask()
    if mk == "rose":
        return bd.rose_mask()
    return bd.epx(mk)


def hanche_mask(th):
    """1.49.4 : les armes peintes sur les hanches (vues de dessus) : le motif du thème, ou rien (lamelles)."""
    if th["croupe"] == "lamelles":
        return None
    if th.get("hanche"):
        return th["hanche"]
    if th.get("blason"):
        mk = th["blason"][0]
        if mk == "rose":
            return mo.ROSE_VENTS
        return mk if mk is not None else bd.spirale_mask(16, 2.0, 1.0)
    return bd.epx(th["semis"][0]) if th.get("semis") else None


def hanche_cols(th):
    if th.get("blason"):
        return hexc(th["blason"][1]), hexc(th["blason"][2])
    return hexc(th["trim"]), hexc(th["lining"]) * 0.7


class Peintre:
    """Les régions peintes d'une barde (palette du thème)."""

    def __init__(self, aid, th):
        self.aid, self.th = aid, th
        self.C, self.HM, self.T = hexc(th["cloth"]), hexc(th["hem"]), hexc(th["trim"])
        self.C2 = hexc(th.get("cloth2", th["cloth"]))
        self.L, self.LE = hexc(th["lining"]), hexc(th["leather"])
        self.M, self.E = hexc(th["metal"]), hexc(th["edge"])
        self.S, self.TA = hexc(th["selle"]), hexc(th["tapis"])
        self.G = hexc(th.get("glow") or th["trim"])
        self.RV = hexc(th.get("rivets") or th["trim"])
        self.ybot = min(pan_bottom(th, (p + q) / 2) for p, q in pan_xs()) - 0.05 - frange(th)

    # -------------------------------------------------------- briques
    def drap(self, w, h, ys, col=None, var=0.03):
        col = self.C if col is None else np.asarray(col, float)
        a = bd._rgba(w, h, col)
        ys = np.broadcast_to(np.asarray(ys, float), (h,))
        a[..., :3] *= lum(ys)[:, None, None]
        if var:
            r = cl._rng("drap", self.aid, w, h)
            lf = bd.lowfreq(w, h, r, max(6, min(w, h) // 2))
            a[..., :3] *= (1 + var * lf)[..., None]
        # trame fine (un texel sur deux, très léger) : le drap se lit comme un tissu
        yy, xx = np.mgrid[0:h, 0:w]
        a[..., :3] *= (1 + 0.025 * (((xx + yy) % 2) - 0.5))[..., None]
        return a

    def semis(self, a, region=None, offset=(0, 0), scale_step=1.0):
        th = self.th
        if not th.get("semis"):
            return a
        mk, col, step = th["semis"]
        step = (int(round(step[0] * scale_step)), int(round(step[1] * scale_step)))
        out = mix(self.C, [0, 0, 0], 0.45)
        bd.semis(a, mk, hexc(col), step, outline=out, offset=offset, region=region, key=self.aid)
        if th.get("semis2"):
            mk2, col2 = th["semis2"]
            bd.semis(a, mk2, hexc(col2), step, outline=out, offset=(offset[0] + step[0] // 2, offset[1] + step[1] // 2),
                     region=region, key=self.aid + "2")
        return a

    def metal_plate(self, w, h, rims="tblr", rivets=True, ridge=None, key="mp"):
        th = self.th
        if th["finish"] == "os":
            a = bd.plaque(w, h, self.M, self.E, "os", rims=rims, key=self.aid + key)
        else:
            a = bd.plate(w, h, self.M, self.E, self.aid + key, th["finish"], b=2,
                         rivets=self.RV if rivets else None, rivet_step=6, ridge=ridge, wear=0.6)
        return a

    def ecailles(self, w, h, key="ec", sx=6, sy=4):
        th = self.th
        col = hexc(th.get("ecaille", th["cloth"]))
        edge = hexc(th.get("ecaille_bord", "2a0e08"))
        return bd.ecailles(w, h, col, edge, self.aid + key, sx=sx, sy=sy)

    # bordures du bas : bande de hauteur fixe peinte sur toute la largeur (motif continu d'une pièce à l'autre)
    BORD_H = {"hermine": 10, "galon": 6, "runes": 8, "lierre": 8, "clous": 7, "vagues": 7, "crocs": 7, "bande": 9,
              "lames": 6}

    def bord_h(self):
        return self.BORD_H[self.th["bord"]]

    def band(self, W):
        """Bande de bordure (hauteur bord_h, largeur W) : un motif continu, filet clair au-dessus."""
        th, k = self.th, self.th["bord"]
        h = self.bord_h()
        T, HM = self.T, self.HM
        a = bd._rgba(W, h, HM)
        a[..., :3] *= np.linspace(1.04, 0.86, h)[:, None, None]
        if k == "hermine":
            bd.hermine(a, 2, h, 0, W, key=self.aid)
            bd.galon_h(a, 0, 2, 0, W, T, dots=False)
        elif k == "galon":
            bd.galon_h(a, 0, 4, 0, W, T, dots=False)
            a[4:, :, :3] = HM * 1.1
            a[h - 1, :, :3] = T * 0.7
        elif k == "runes":
            a[..., :3] = HM
            bd.galon_h(a, 0, 2, 0, W, T, dots=False)
            bd.galon_h(a, h - 2, h, 0, W, T, dots=False)
            x = 1
            for i in range(W):
                if x + 3 > W:
                    break
                bd.stamp_mask(a, mo.RUNES[i % len(mo.RUNES)], x, 2, self.G, alpha_only=False)
                x += 5
        elif k == "lierre":
            a[..., :3] = HM * np.linspace(1.1, 0.9, h)[:, None, None]
            xs = np.arange(W)
            vy = (h / 2 + 1.6 * np.sin(xs / 3.2)).astype(int)
            a[vy, xs, :3] = hexc("8ab04a")
            for x in range(1, W - 4, 6):
                bd.stamp_mask(a, mo.FEUILLE, x, 1 if (x // 6) % 2 else h - 5, hexc("6e9a3a"), outline=HM * 0.6,
                              alpha_only=False)
            bd.galon_h(a, 0, 1, 0, W, T, dots=False)
        elif k == "clous":
            a[..., :3] = self.LE * 1.25 * np.linspace(1.08, 0.86, h)[:, None, None]
            if th.get("dag_col"):
                a[..., :3] = hexc(th["dag_col"]) * np.linspace(1.08, 0.86, h)[:, None, None]
            bd.galon_h(a, 0, 2, 0, W, T, dots=False)
            bd.clous(a, 3, T, 0, W, step=5)
        elif k == "vagues":
            a[..., :3] = T * np.linspace(1.05, 0.8, h)[:, None, None]
            xs = np.arange(W)
            wy = (h / 2 + 1.4 * np.sin(xs / 2.0)).astype(int)
            for dy in (0, 1):
                a[np.clip(wy + dy, 0, h - 1), xs, :3] = HM
            a[0, :, :3] = T * 0.55
        elif k == "crocs":
            a[..., :3] = HM
            for x in range(0, W, 5):
                bd.stamp_mask(a, [r[::-1] for r in mo.TRIANGLE[::-1]], x, 2, T, outline=T * 0.45, alpha_only=False)
            a[0:2, :, :3] = T * 0.75
        elif k == "bande":
            a[..., :3] = self.C2 * np.linspace(1.05, 0.85, h)[:, None, None]
            bd.galon_h(a, 0, 2, 0, W, hexc("c8b890"), dots=False)
            bd.galon_h(a, h - 2, h, 0, W, hexc("c8b890"), dots=False)
            for x in range(1, W - 4, 7):
                bd.stamp_mask(a, mo.SPIRALE if (x // 7) % 2 else mo.LOSANGE[:4], x, 3, hexc("e8dcb0"),
                              alpha_only=False)
        elif k == "lames":
            a[..., :3] = hexc("2a2a30")
            a[0:2, :, :3] = T
            a[0, :, :3] = T * 0.6
            for x in range(1, W - 2, 6):
                bd.rivet(a, x, 3, self.RV)
        return a

    def cut(self, a, cols, top_rows, dag=None):
        """Découpe du bas (canal alpha) de chaque bande de colonnes à sa ligne de bas (top_rows)."""
        th = self.th
        dag = dag or th["dag"]
        h, w = a.shape[:2]
        dep = int(round((1.25 if dag in ("fang", "point", "leaf") else 0.95) * D_DRAP))
        rim = (hexc(th["dag_col"]) if th.get("dag_col") else self.HM) * 0.55
        r = cl._rng("dechire", self.aid)
        for (c0, c1), rb in zip(cols, top_rows):
            x0, x1 = max(0, int(math.floor(c0 + 0.01))), min(w, int(math.ceil(c1 - 0.01)))
            a[rb:, x0:x1, 3] = 0
            if dag == "torn":
                for x in range(x0, x1):
                    d = int(r.integers(0, 6)) if r.uniform() < 0.7 else int(r.integers(0, 2))
                    if d:
                        a[rb - d:rb, x, 3] = 0
                    if rb - d - 1 >= 0:
                        a[rb - d - 1, x, :3] *= 0.6
            elif dag != "flat":
                bd.hem_cut(a, [(c0, c1)], dep, dag, rim=rim, top=rb)
            else:
                a[rb - 1, x0:x1, :3] *= 0.6
        return a

    # -------------------------------------------------------- flancs et pans (une seule texture : un seul tissu)
    def flanc(self, W, H):
        th = self.th
        x0, x1 = X_CAP
        yt, yb = Y_CAP[1], self.ybot
        ys = yt - (np.arange(H) + 0.5) / H * (yt - yb)
        X = lambda x: (x - x0) / (x1 - x0) * W  # noqa: E731
        Y = lambda y: (yt - y) / (yt - yb) * H  # noqa: E731
        a = self.drap(W, H, ys)
        xc = X(X_COUPE)
        if th.get("parti"):
            back = self.drap(W, H, ys, self.C2)
            a[:, int(round(xc)):] = back[:, int(round(xc)):]
        xs = x0 + (np.arange(W) + 0.5) / W * (x1 - x0)
        a[..., :3] *= (1 - 0.10 * ((xs - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)[None, :, None]
        pans = pan_xs()
        cols = [(X(p), X(q)) for p, q in pans]
        bottoms = [pan_bottom(th, (p + q) / 2) for p, q in pans]
        rbs = [int(round(Y(b))) for b in bottoms]
        hb = self.bord_h()
        piv = int(round(Y(Y_PIV)))
        # pans de lamelles (industrielle) : plaques imbriquées rivetées sous le pivot
        if th.get("pans") == "lamelles":
            lm = bd.lamelles(W, H - piv, self.M, self.HM, self.aid + "pl", n=5, finish=th["finish"], rivets=self.RV,
                             trim=self.T)
            a[piv:, :, :3] = lm[..., :3]
        # plis : chaque pan plus clair au milieu, plus sombre sur ses bords ; plis doux au-dessus. 1.49.4 : plus
        # marqués (creux sombres aux jointures, crête claire), et le haut du caparaçon plissé lui aussi
        bd.pleats(a, cols, piv - 2, fade=6, k=0.15)
        if th.get("pans") != "lamelles":
            bd.creases(a, cols, piv - 1, fade=8, y1=max(rbs))
        bd.plis(a[:piv], period=W / 9.0, k=0.08, y0=0, fade=1)
        # semis (hors bordure)
        reg = np.zeros((H, W), bool)
        reg[int(round(Y(29.4))):, :] = True
        for (c0, c1), rb in zip(cols, rbs):
            reg[rb - hb - 1:, int(c0):int(math.ceil(c1))] = False
        if th.get("pans") != "lamelles":
            self.semis(a, reg)
        else:
            reg[piv - 1:, :] = False
            self.semis(a, reg)
        # blason à l'épaule
        if th.get("blason"):
            mk = blason_mask(th)
            col, out = hexc(th["blason"][1]), hexc(th["blason"][2])
            bd.big_motif(a, mk, X(-10.6), Y(25.4), col, outline=out)
        # liserés : bord de devant, coupe (sous le tapis), haut de l'épaule (le haut derrière la selle passe sous le dôme)
        bd.galon_v(a, 0, 3, 0, H, self.T, dots=False)
        bd.galon_v(a, W - 3, W, 0, H, self.T, dots=False)
        bd.galon_h(a, 0, 3, 0, int(X(X_EPAULE_FIN)) + 1, self.T, dots=False)
        # 1.49.4 : la coupe (sous le tapis) en galon brodé deux tons
        bd.galon2_v(a, int(xc) - 3, int(xc) + 3, 0, piv, self.T, self.HM)
        if th.get("sangles"):
            self.sangles(a, X, Y)
        # bordure et découpe du bas de chaque pan
        B = self.band(W)
        for (c0, c1), rb in zip(cols, rbs):
            xa, xb = max(0, int(math.floor(c0 + 0.01))), min(W, int(math.ceil(c1 - 0.01)))
            a[rb - hb:rb, xa:xb] = B[:, xa:xb]
            if th.get("parti") and th["bord"] != "clous":
                pass
        self.cut(a, cols, rbs)
        if th.get("frange"):
            self.franges(a, cols, rbs, int(round(FRANGE_L * D_DRAP)))
        if th.get("usure"):
            bd.usure(a, self.aid + "fl", th["usure"], holes=True)
        return a

    def franges(self, a, cols, rbs, fl):
        """1.49.4 : franges sous la découpe de chaque pan (un fil sur deux, nœud au départ, plus sombres au bout) ; le
        pan est allongé de FRANGE_L pour les porter."""
        h, w = a.shape[:2]
        F = hexc(self.th["frange"])
        for (c0, c1), rb in zip(cols, rbs):
            for x in range(max(0, int(math.floor(c0 + 0.01))), min(w, int(math.ceil(c1 - 0.01)))):
                col = a[:min(h, rb), x, 3]
                op = np.nonzero(col > 0)[0]
                if not len(op):
                    continue
                top = int(op.max()) + 1
                for k in range(fl + 1):
                    y = top + k
                    if y >= h:
                        break
                    if k == 0:
                        a[y, x, :3] = F * 0.7
                        a[y, x, 3] = 255
                    elif x % 2 == 0:
                        a[y, x, :3] = F * (1.05 - 0.4 * k / fl)
                        a[y, x, 3] = 255

    def sangles(self, a, X, Y):
        """Sangles de cuir à boucles de laiton en travers du flanc (ingénieur)."""
        for xc in (-13.0, 8.0):
            c0, c1 = int(X(xc)), int(X(xc)) + 4
            a[int(Y(29.6)):int(Y(Y_PIV)) + 2, c0:c1, :3] = self.LE * np.linspace(1.15, 0.9, c1 - c0)[None, :, None]
            for y in range(int(Y(29.6)) + 2, int(Y(Y_PIV)), 3):
                a[y, c0, :3] = mix(self.T, self.LE, 0.4)
            yb = int(Y(24.0))
            a[yb:yb + 5, c0 - 1:c1 + 1, :3] = self.T
            a[yb + 1:yb + 4, c0:c1, :3] = self.LE * 0.7
            bd.rivet(a, c0 + 1, int(Y(28.0)), self.RV)

    def pan_in(self):
        a = bd._rgba(16, 32, self.L * 0.85)
        a[..., :3] *= np.linspace(1.0, 0.75, 32)[:, None, None]
        return a

    # -------------------------------------------------------- dôme de croupe (u = x, v = profil du dessus vers le bas)
    def dome(self, W, H, prof):
        th = self.th
        kind = th["croupe"]
        ss = (np.arange(H) + 0.5) / H * prof.L
        ys = np.array([prof.at(s)[1] for s in ss])
        col = self.C2 if th.get("parti") else self.C
        if kind == "acier":
            a = bd.surface(W, H, self.M, self.aid + "dome", th["finish"], 0.5)
            a[..., :3] *= (0.92 + 0.22 * (ys - ys.min()) / (ys.max() - ys.min()))[:, None, None]
            # arêtes des marches : filet clair au-dessus, ombre dessous ; rivets le long
            for s in prof.cum[1:-1]:
                r = int(round(s / prof.L * H))
                a[max(0, r - 1), :, :3] = mix(a[max(0, r - 1), :, :3], WARM, 0.45)
                a[min(H - 1, r + 1), :, :3] *= 0.7
                for x in range(3, W - 3, 6):
                    bd.rivet(a, x, min(H - 3, r + 2), self.RV)
            # arête du dos (au sommet), bords roulés
            a[0:2, :, :3] = mix(a[0:2, :, :3], WARM, 0.35)
            bd.border(a, 2, self.E)
            for x in range(3, W - 3, 6):
                bd.rivet(a, x, H - 4, self.RV)
            if th.get("blason"):
                bd.big_motif(a, bd.epx(mo.CROIX_PATTEE) if th["blason"][0] is mo.CROIX_PATTEE else blason_mask(th),
                             W * 0.5, H * 0.66, hexc(th["blason"][1]), outline=hexc(th["blason"][2]))
            self.croupe_dessus(a, W, H, prof)
            return a
        if kind == "lamelles":
            a = bd.lamelles(W, H, self.M, self.HM, self.aid + "dl", n=7, finish=th["finish"], rivets=self.RV,
                            trim=self.T)
            bd.galon_v(a, 0, 2, 0, H, self.T, dots=False)
            bd.galon_v(a, W - 2, W, 0, H, self.T, dots=False)
            return a
        if kind == "ecailles":
            a = self.ecailles(W, H, "dome")
            a[..., :3] *= lum(ys)[:, None, None] * 1.1
        else:
            a = self.drap(W, H, ys, col)
            a[..., :3] *= (1 + 0.05 * np.cos(np.linspace(0, math.pi, H)))[:, None, None]
            reg = np.ones((H, W), bool)
            reg[H - self.bord_h() - 2:] = False
            self.semis(a, reg, offset=(2, 1))
        # liserés devant, derrière, le long de la fente (haut, derrière X_QUEUE), au bout du dessus et du côté
        bd.galon_v(a, 0, 3, 0, H, self.T, dots=False)
        bd.galon_v(a, W - 3, W, 0, H, self.T, dots=False)
        uar = int(round((X_DOME_AR - X_DOME[0]) / (X_DOME[1] - X_DOME[0]) * W))
        r2, r4 = int(round(prof.cum[2] / prof.L * H)), int(round(prof.cum[4] / prof.L * H))
        bd.galon_v(a, uar - 3, uar, 0, r2, self.T, dots=False)
        bd.galon_v(a, uar - 3, uar, r4, H, self.T, dots=False)
        uq = int(round((X_QUEUE - X_DOME[0]) / (X_DOME[1] - X_DOME[0]) * W))
        vq = int(round(Z_QUEUE / prof.L * H))
        bd.galon_v(a, uq - 2, uq, 0, vq + 2, self.T, dots=False)
        bd.galon_h(a, vq, vq + 2, uq, W, self.T, dots=False)
        if th.get("blason") and kind != "ecailles" and th["blason"][0] not in (mo.CROIX_PATTEE,):
            mk = th["blason"][0]
            small = (mo.ROSE_VENTS if mk == "rose" else mk) if mk is not None else bd.spirale_mask(18, 2.0, 1.0)
            bd.big_motif(a, small, W * 0.55, H * 0.70, hexc(th["blason"][1]), outline=hexc(th["blason"][2]))
        if kind != "ecailles":
            # 1.49.4 : plis qui tombent sur le côté de la croupe
            bd.plis(a[int(H * 0.42):], period=W / 7.0, k=0.07, y0=0, fade=max(2, H // 6))
        self.croupe_dessus(a, W, H, prof)
        hb = self.bord_h()
        B = self.band(W)
        a[H - hb:H] = B
        self.cut(a, [(k * W / 7, (k + 1) * W / 7) for k in range(7)], [H] * 7)
        if th.get("usure"):
            bd.usure(a, self.aid + "dm", th["usure"], holes=False)
        return a

    def croupe_dessus(self, a, W, H, prof):
        """1.49.4 : ce qu'on voit de la croupe depuis la place du pilote : les armes du thème sur chaque hanche (le haut
        du motif vers la tête) entre les deux branches de la croupière (cuir de la bride, piqûre, anneau au bout)."""
        th = self.th
        X = lambda x: (x - X_DOME[0]) / (X_DOME[1] - X_DOME[0]) * W  # noqa: E731
        Vs = lambda s_: s_ / prof.L * H  # noqa: E731
        BR = hexc(th["bride"])
        vb = int(round(Vs(prof.cum[3])))
        for xb in (7.7, 13.1):
            c0 = int(round(X(xb))) - 1
            for c in range(c0, c0 + 3):
                if 0 <= c < W:
                    a[0:vb, c, :3] = BR * (1.25 if c == c0 + 1 else 0.85)
                    a[0:vb, c, 3] = 255
            for y in range(1, vb, 3):
                a[y, c0 + 1, :3] = mix(BR, self.T, 0.55)
            bd.rivet(a, c0, max(0, vb - 3), self.T)
        mk = hanche_mask(th)
        if mk is not None:
            col, out = hanche_cols(th)
            bd.big_motif(a, bd.rot_left(mk), X(10.4), Vs(5.0), col, outline=out)

    # -------------------------------------------------------- panneau arrière (u = |z| depuis la fente puis le côté)
    def arriere(self, W, H):
        th = self.th
        kind = th["croupe"]
        ys = AR_TOP - (np.arange(H) + 0.5) / H * (AR_TOP - AR_BOT)
        U = lambda px: px / AR_W * W  # noqa: E731
        V = lambda y: (AR_TOP - y) / (AR_TOP - AR_BOT) * H  # noqa: E731
        col = self.C2 if th.get("parti") else self.C
        uc = U(AR_COLS[-1][1] - Z_QUEUE)              # le coin : panneau arrière | côté de la croupe
        # bas : le milieu (au-dessus des jarrets), les coins, le côté
        cols, bots = [], []
        for za, zb, y0, _ in list(AR_COLS) + [(AR_COLS[-1][1], AR_COLS[-1][1] + X_DOME[1] - X_DOME_AR,
                                                 Y_AR_FLANC[0], 0)]:
            c0, c1 = U(za - Z_QUEUE), U(zb - Z_QUEUE)
            if bots and bots[-1] == y0:
                cols[-1] = (cols[-1][0], c1)
            else:
                cols.append((c0, c1))
                bots.append(y0)
        rbs = [int(round(V(b))) for b in bots]
        if kind == "acier":
            a = bd.surface(W, H, self.M, self.aid + "arr", th["finish"], 0.5)
            a[..., :3] *= np.linspace(1.08, 0.86, H)[:, None, None]
            bd.border(a, 2, self.E)
            for x in range(4, W - 3, 6):
                for y in range(3, H - 3, 7):
                    bd.rivet(a, x, y, self.RV)
        elif kind == "lamelles":
            a = bd.lamelles(W, H, self.M, self.HM, self.aid + "arl", n=8, finish=th["finish"], rivets=self.RV,
                            trim=self.T)
        elif kind == "ecailles":
            a = self.ecailles(W, H, "arr")
            a[..., :3] *= lum(ys)[:, None, None] * 1.1
        else:
            a = self.drap(W, H, ys, col)
            # plis qui tombent de la croupe
            bd.plis(a, period=W / 7.0, k=0.07, y0=0, fade=4)
            reg = np.ones((H, W), bool)
            for (c0, c1), rb in zip(cols, rbs):
                reg[rb - self.bord_h() - 2:, int(c0):int(math.ceil(c1))] = False
            self.semis(a, reg, offset=(3, 2))
        # galons : le long de la fente, au coin, en haut
        un, rn = int(round(U(Z_QUEUE_H - Z_QUEUE))), int(round(V(Y_QUEUE_H)))
        bd.galon_v(a, 0, 3, rn - 2, H, self.T, dots=False)
        bd.galon_v(a, un, un + 3, 0, rn + 1, self.T, dots=False)
        bd.galon_v(a, int(uc) - 1, int(uc) + 2, 0, H, self.T, dots=False)
        bd.galon_h(a, 0, 2, 0, W, self.T, dots=False)
        if kind not in ("acier", "lamelles"):
            hb = self.bord_h()
            B = self.band(W)
            for (c0, c1), rb in zip(cols, rbs):
                xa, xb = max(0, int(math.floor(c0 + 0.01))), min(W, int(math.ceil(c1 - 0.01)))
                a[rb - hb:rb, xa:xb] = B[:, xa:xb]
        self.cut(a, cols, rbs)
        if th.get("usure"):
            bd.usure(a, self.aid + "ar", th["usure"], holes=True)
        return a

    # -------------------------------------------------------- poitrail (u = |z| du milieu vers le dehors, v = y)
    def poitrail(self, W, H):
        th = self.th
        z0, z1 = PT_COLS[0][0], PT_COLS[-1][1]
        yt, yb = PT_COLS[-1][3], PT_COLS[-1][2]
        ys = yt - (np.arange(H) + 0.5) / H * (yt - yb)
        U = lambda z: (z - z0) / (z1 - z0) * W  # noqa: E731
        V = lambda y: (yt - y) / (yt - yb) * H  # noqa: E731
        kind = th["poitrail"]
        if kind == "acier":
            a = bd.surface(W, H, self.M, self.aid + "pt", th["finish"], 0.5)
            bd.dome(a, cx=0.35, cy=0.4, k=0.3)
        elif kind == "ecorce":
            a = bd.surface(W, H, self.M, self.aid + "pt", "bois", 1.0)
            for x in range(2, W, 5):
                a[:, x, :3] *= 0.7
        elif kind == "ecailles":
            a = self.ecailles(W, H, "pt", sx=5, sy=4)
        else:
            a = self.drap(W, H, ys)
            reg = np.ones((H, W), bool)
            reg[H - self.bord_h() - 2:] = False
            self.semis(a, reg, offset=(1, 2))
        cols, rbs = [], []
        for (za, zb, ya, yb2) in PT_COLS:
            c0, c1 = U(za), U(zb)
            cols.append((c0, c1))
            rbs.append(int(round(V(ya))))
            a[:int(round(V(yb2))), int(math.floor(c0)):int(math.ceil(c1)), 3] = 0
            r = int(round(V(yb2)))
            bd.galon_h(a, r, r + 2, int(math.floor(c0)), int(math.ceil(c1)), self.T, dots=False)
        bd.galon_v(a, 0, 2, 0, H, self.T, dots=False)
        bd.galon_v(a, W - 2, W, 0, H, self.T, dots=False)
        if kind == "acier":
            for y in range(int(V(31.0)), H - 3, 6):
                bd.rivet(a, W - 5, y, self.RV)
        hb = self.bord_h()
        B = self.band(W)
        # colonnes basses (bricole) : courroie galonnée ; les autres : bordure et découpe (colonnes voisines de même
        # bas découpées d'un seul tenant)
        strap = [k for k, (za, zb, ya, yb2) in enumerate(PT_COLS) if yb2 - ya < 3.0]
        spans = []
        for k, ((c0, c1), rb) in enumerate(zip(cols, rbs)):
            if k in strap:
                continue
            if spans and spans[-1][2] == rb and abs(spans[-1][1] - c0) < 1e-6:
                spans[-1] = (spans[-1][0], c1, rb)
            else:
                spans.append((c0, c1, rb))
        for c0, c1, rb in spans:
            xa, xb = max(0, int(math.floor(c0 + 0.01))), min(W, int(math.ceil(c1 - 0.01)))
            a[rb - hb:rb, xa:xb] = B[:, xa:xb]
        self.cut(a, [(c0, c1) for c0, c1, _ in spans], [rb for _, _, rb in spans])
        for k in strap:
            (c0, c1), rb = cols[k], rbs[k]
            rt = int(round(V(PT_COLS[k][3])))
            xa, xb = int(math.floor(c0)), int(math.ceil(c1))
            # la bordure du thème (lisible sur toutes les robes), galonnée dessus et dessous
            h = rb - rt
            a[rt:rb, xa:xb] = B[:h, xa:xb]
            bd.galon_h(a, rt, rt + 2, xa, xb, self.T, dots=False)
            bd.galon_h(a, rb - 2, rb, xa, xb, self.T, dots=False)
            a[rt:rb, xa:xb, 3] = 255
        if th.get("usure"):
            bd.usure(a, self.aid + "pt", th["usure"], holes=False)
        return a

    # -------------------------------------------------------- épaules (u = x, v = profil : dessus puis biseau)
    def epaule(self, W, H, v_bis):
        th = self.th
        kind = th["epaule"]
        if kind == "acier":
            a = bd.surface(W, H, self.M, self.aid + "ep", th["finish"], 0.5)
            r = int(round(v_bis * H))
            a[r, :, :3] = mix(a[r, :, :3], WARM, 0.4)
            for x in range(3, W - 3, 6):
                bd.rivet(a, x, min(H - 3, r + 2), self.RV)
            bd.border(a, 2, self.E)
            return a
        if kind == "ecailles":
            a = self.ecailles(W, H, "ep")
        else:
            a = self.drap(W, H, np.linspace(31.6, 29.8, H))
            self.semis(a, None, offset=(3, 2))
        bd.galon_h(a, 0, 3, 0, W, self.T, dots=False)
        bd.galon_v(a, W - 3, W, 0, H, self.T, dots=False)
        return a

    # -------------------------------------------------------- tapis de selle (u = x, v = profil)
    def tapis(self, W, H, prof):
        ss = (np.arange(H) + 0.5) / H * prof.L
        ys = np.array([prof.at(s)[1] for s in ss])
        a = self.drap(W, H, ys, self.TA, var=0.02)
        # piqûres en losange (feutre matelassé) et galon double le long des bords
        yy, xx = np.mgrid[0:H, 0:W]
        q = ((xx + yy) % 8 == 0) | ((xx - yy) % 8 == 0)
        a[q, :3] *= 0.86
        bd.galon_v(a, 0, 3, 0, H, self.T, dots=False)
        bd.galon_v(a, W - 3, W, 0, H, self.T, dots=False)
        hb = 6
        a[H - hb:H, :, :3] = self.T * np.linspace(1.05, 0.8, hb)[:, None, None]
        a[H - hb, :, :3] = self.T * 0.55
        # franges sous le galon
        bd.fringe_cut(a, 3, self.T, period=2, top=H)
        # petit blason sur le côté (ou un semis)
        sc = int(round(prof.cum[2] / prof.L * H))
        if self.th.get("semis"):
            mk, col, _ = self.th["semis"]
            bd.stamp_mask(a, mk, W // 2 - len(mk[0]) // 2, (sc + H - hb) // 2 - len(mk) // 2, hexc(col),
                          outline=self.TA * 0.5)
        return a

    # -------------------------------------------------------- couvre-crinière (u = a, v = b du haut vers le bas)
    def cou(self, W, H):
        th = self.th
        a0, a1 = COU[0][0], COU[-1][1]
        bt, bb = B_COU_TOP, min(b for _, _, b in COU)
        bs = bt - (np.arange(H) + 0.5) / H * (bt - bb)
        if th["cou"] == "ecailles":
            a = self.ecailles(W, H, "cou", sx=5, sy=4)
        else:
            a = bd._rgba(W, H, self.C)
            a[..., :3] *= np.linspace(1.06, 0.88, H)[:, None, None]
            self.semis(a, None, offset=(2, 3), scale_step=0.9)
        bd.galon_v(a, 0, 3, 0, H, self.T, dots=False)
        bd.galon_h(a, 0, 2, 0, W, self.T, dots=False)
        hb = min(self.bord_h(), 7)
        B = self.band(W)[:hb]
        cols, rbs = [], []
        for x in range(W):
            aa = a0 + (x + 0.5) / W * (a1 - a0)
            e = cou_edge(aa)
            rb = int(round((bt - e) / (bt - bb) * H))
            cols.append((x, x + 1))
            rbs.append(rb)
            r0 = max(2, rb - hb)
            a[r0:rb, x] = B[hb - (rb - r0):, x]
        self.cut(a, cols, rbs, dag="flat")
        # festons réguliers le long du bas (indépendants des tranches)
        dep = 3
        for x in range(W):
            p = (x % 6 + 0.5) / 6
            d = int(round(dep * (1 - math.sqrt(max(0.0, 1 - (2 * p - 1) ** 2)))))
            if d and th["dag"] not in ("flat",):
                a[rbs[x] - d:rbs[x], x, 3] = 0
        return a

    def crete(self, W, H, prof):
        th = self.th
        if th["cou"] == "ecailles":
            a = self.ecailles(W, H, "cr", sx=5, sy=4)
        else:
            a = bd._rgba(W, H, self.C)
            a[..., :3] *= np.linspace(1.1, 0.96, H)[:, None, None]
        # 1.49.4 : l'arête (vue de la place du pilote) en galon brodé deux tons, semée du petit motif du thème
        bd.galon2(a, 0, 6, 0, W, self.T, self.HM)
        r = int(round(prof.cum[1] / prof.L * H))
        bd.galon_h(a, r - 1, r + 1, 0, W, self.T, dots=False)
        bd.galon_h(a, H - 2, H, 0, W, self.T, dots=False)
        if th.get("semis") and th["cou"] != "ecailles":
            mk, col, _ = th["semis"]
            for x in range(4, W - len(mk[0]), 9):
                bd.stamp_mask(a, mk, x, 7, hexc(col), outline=self.C * 0.5)
        return a

    # -------------------------------------------------------- tête (u = a, v = travers / profil)
    def tete_top(self, W, H):
        th = self.th
        if th["tete"] == "testiere":
            a = self.drap(W, H, 37.0, var=0.02)
            a[..., :3] *= (1.06 - 0.12 * np.abs(np.linspace(-1, 1, H)))[:, None, None]
            self.semis(a, None, offset=(2, 2))
            bd.galon_h(a, 0, 2, 0, W, self.T, dots=False)
            bd.galon_h(a, H - 2, H, 0, W, self.T, dots=False)
            # arête de couture au milieu
            a[H // 2, :, :3] = mix(a[H // 2, :, :3], self.T, 0.6)
            return a
        fin = "cuir" if th["tete"] == "cuir" else th["finish"]
        col = self.LE * 1.6 if th["tete"] == "cuir" else self.M
        a = bd.plaque(W, H, col, self.E, fin, rims="tblr", ridge="h", key=self.aid + "tt")
        if th.get("rivets") or th["tete"] == "cuir":
            for x in range(3, W - 3, 5):
                bd.rivet(a, x, 2, self.RV)
                bd.rivet(a, x, H - 4, self.RV)
        return a

    def tete_cote(self, W, H, kind):
        """Biseau du front, joue ou côté du nez (u = a, v = du haut vers le bas)."""
        th = self.th
        if th["tete"] == "testiere":
            a = self.drap(W, H, 36.0, var=0.02)
            a[..., :3] *= np.linspace(1.0, 0.86, H)[:, None, None]
            if kind == "joue":
                bd.galon_h(a, H - 3, H, 0, W, self.T, dots=False)
            bd.galon_v(a, W - 2, W, 0, H, self.T, dots=False)
            bd.galon_v(a, 0, 2, 0, H, self.T, dots=False)
        else:
            fin = "cuir" if th["tete"] == "cuir" else th["finish"]
            col = self.LE * 1.6 if th["tete"] == "cuir" else self.M
            a = bd.plaque(W, H, col, self.E, fin, rims="tblr", key=self.aid + kind)
        return a

    def oeil(self, a, amap, bmap, rim=True):
        """Trou pour l'oeil (alpha) avec un liseré : amap(x), bmap(y) donnent (a, b) d'un texel."""
        h, w = a.shape[:2]
        (oa0, oa1), (ob0, ob1) = OEIL
        ca, cb = (oa0 + oa1) / 2, (ob0 + ob1) / 2
        ra, rb = (oa1 - oa0) / 2, (ob1 - ob0) / 2
        for y in range(h):
            for x in range(w):
                d = ((amap(x) - ca) / ra) ** 2 + ((bmap(y) - cb) / rb) ** 2
                if d <= 1.0:
                    a[y, x, 3] = 0
                elif rim and d <= 1.55:
                    a[y, x, :3] = self.T if self.th["tete"] == "testiere" else self.E
        return a

    # -------------------------------------------------------- selle
    def siege(self, w, h):
        a = bd._rgba(w, h, self.S)
        a[..., :3] *= np.linspace(1.1, 0.86, h)[:, None, None]
        yy, xx = np.mgrid[0:h, 0:w]
        q = ((xx + yy) % 6 == 0) | ((xx - yy) % 6 == 0)
        a[q, :3] *= 0.78
        bd.galon_h(a, 0, 2, 0, w, self.T, dots=False)
        bd.galon_h(a, h - 2, h, 0, w, self.T, dots=False)
        bd.galon_v(a, 0, 2, 0, h, self.T, dots=False)
        bd.galon_v(a, w - 2, w, 0, h, self.T, dots=False)
        return a

    def jupe(self, W, H, prof):
        a = bd.surface(W, H, self.LE * 1.35, self.aid + "jp", "cuir", 0.5)
        r = int(round(prof.cum[1] / prof.L * H))
        a[..., :3] *= np.linspace(1.08, 0.9, H)[:, None, None]
        bd.galon_v(a, 0, 2, 0, H, self.T, dots=False)
        bd.galon_v(a, W - 2, W, 0, H, self.T, dots=False)
        bd.galon_h(a, H - 2, H, 0, W, self.T, dots=False)
        a[r, :, :3] *= 0.75
        # repoussé du quartier : un losange et des piqûres
        for y in range(r + 3, H - 3, 3):
            a[y, 3, :3] = mix(a[y, 3, :3], self.T, 0.6)
            a[y, W - 4, :3] = mix(a[y, W - 4, :3], self.T, 0.6)
        cy = (r + H) // 2
        bd.stamp_mask(a, mo.LOSANGE, W // 2 - 2, cy - 2, self.T, alpha_only=False)
        return a

    def arcon(self, w, h):
        a = bd.surface(w, h, self.LE * 1.5, self.aid + "ar", "cuir", 0.5)
        a[..., :3] *= np.linspace(1.12, 0.88, h)[:, None, None]
        bd.galon_h(a, 0, 2, 0, w, self.T, dots=False)
        bd.galon_v(a, 0, 2, 0, h, self.T, dots=False)
        bd.galon_v(a, w - 2, w, 0, h, self.T, dots=False)
        bd.rivet(a, w // 2 - 1, 4, self.T, big=True)
        return a


def ring_tex(T):
    a = np.zeros((8, 8, 4))
    yy, xx = np.mgrid[0:8, 0:8]
    d = np.hypot(xx - 3.5, yy - 3.5)
    ring = (d > 1.6) & (d < 3.9)
    a[ring, :3] = T
    a[ring & (xx + yy < 7), :3] = mix(T, [255, 250, 225], 0.45)
    a[ring & (xx + yy > 8), :3] = T * 0.6
    a[ring, 3] = 255
    return a


def symbol_tex(mask, col, bg=None, n=16):
    """Petit symbole (fleuron du front...) sur fond transparent ou uni."""
    a = np.zeros((n, n, 4)) if bg is None else bd._rgba(n, n, bg)
    bd.big_motif(a, mask, n / 2, n / 2, col, outline=np.asarray(col, float) * 0.45)
    return a


def etrier_tex(T, M):
    """Étrier vu de côté : arceau de métal (alpha au centre), marche en bas."""
    a = np.zeros((12, 12, 4))
    yy, xx = np.mgrid[0:12, 0:12]
    cx = 5.5
    half = 1.6 + (yy / 11.0) * 3.4
    outer = np.abs(xx - cx) <= half
    inner = np.abs(xx - cx) <= half - 1.6
    ring = outer & ~(inner & (yy > 1) & (yy < 10))
    a[ring, :3] = M
    a[ring & (xx < cx), :3] = mix(M, WARM, 0.35)
    a[10:, :, :3] = M * 0.8
    a[0:2, 4:8, :3] = T
    a[ring | (yy >= 10), 3] = 255
    a[(yy >= 10) & ~outer, 3] = 0
    return a


def regions(aid, th, prof):
    """Les régions de l'atlas : (nom, w, h, mode, densité, peintre)."""
    P = Peintre(aid, th)
    T, LE, G = P.T, P.LE, P.G
    GEM = hexc(th["gemme"])
    d = D_DRAP
    FW = int(round((X_CAP[1] - X_CAP[0]) * d))
    FH = int(round((Y_CAP[1] - P.ybot) * d))
    DW = int(round((X_DOME[1] - X_DOME[0]) * d))
    DH = int(round(prof["dome"].L * d))
    AW = int(round(AR_W * d))
    AH = int(round((AR_TOP - AR_BOT) * d))
    PW = int(round((PT_COLS[-1][1] - PT_COLS[0][0]) * d))
    PH = int(round((PT_COLS[-1][3] - PT_COLS[-1][2]) * d))
    EW = int(round((X_EPAULE_FIN - X_PT[0]) * d))
    ep_top = EP_TOP[1][0] - EP_TOP[0][0]
    ep_bis = math.hypot(EP_BIS[1][0] - EP_BIS[0][0], EP_BIS[1][1] - EP_BIS[0][1])
    EH = int(round((ep_top + ep_bis) * d))
    TW = int(round((X_TAPIS[1] - X_TAPIS[0]) * d))
    TH = int(round(prof["tapis"].L * d))
    CW = int(round((COU[-1][1] - COU[0][0]) * d))
    CH = int(round((B_COU_TOP - min(b for _, _, b in COU)) * d))
    RW = int(round((COU[-1][1] - A_CRETE) * d))
    RH = int(round(prof["crete"].L * d))
    dt = D_TETE
    HW = int(round((A_TETE[2] - A_TETE[0]) * dt))
    HH = int(round(2 * Z_NEZ * dt))
    BW = int(round((A_TETE[1] - A_TETE[0]) * dt))
    BH = int(round(Profil(BIS_TETE).L * dt))
    JH = int(round((B_JOUE[1] - B_JOUE[0]) * dt))
    NW = int(round((A_TETE[2] - A_TETE[1]) * dt))
    NH = int(round((B_TOP[0] - B_NEZ) * dt))
    JW = int(round((X_SELLE[1] - X_SELLE[0]) * 4))
    JPH = int(round(Profil(JUPE).L * 4))

    def joue():
        a = P.tete_cote(BW, JH, "joue")
        if True:
            P.oeil(a, lambda x: A_TETE[0] + (x + 0.5) / BW * (A_TETE[1] - A_TETE[0]),
                   lambda y: B_JOUE[1] - (y + 0.5) / JH * (B_JOUE[1] - B_JOUE[0]))
        return a

    def biseau():
        a = P.tete_cote(BW, BH, "bis")
        pr = Profil(BIS_TETE)
        P.oeil(a, lambda x: A_TETE[0] + (x + 0.5) / BW * (A_TETE[1] - A_TETE[0]),
               lambda y: pr.at((y + 0.5) / BH * pr.L)[1])
        return a

    regs = [
        ("flanc", FW, FH, "full", d, lambda: P.flanc(FW, FH)),
        ("dome", DW, DH, "full", d, lambda: P.dome(DW, DH, prof["dome"])),
        ("arriere", AW, AH, "full", d, lambda: P.arriere(AW, AH)),
        ("tapis", TW, TH, "full", d, lambda: P.tapis(TW, TH, prof["tapis"])),
        ("poitrail", PW, PH, "full", d, lambda: P.poitrail(PW, PH)),
        ("epaule", EW, EH, "full", d, lambda: P.epaule(EW, EH, ep_top / (ep_top + ep_bis))),
        ("cou", CW, CH, "full", d, lambda: P.cou(CW, CH)),
        ("crete", RW, RH, "full", d, lambda: P.crete(RW, RH, prof["crete"])),
        ("tete_top", HW, HH, "full", dt, lambda: P.tete_top(HW, HH)),
        ("tete_bis", BW, BH, "full", dt, biseau),
        ("tete_joue", BW, JH, "full", dt, joue),
        ("tete_nez", NW, NH, "full", dt, lambda: P.tete_cote(NW, NH, "nez")),
        ("jupe", JW, JPH, "full", 4, lambda: P.jupe(JW, JPH, Profil(JUPE))),
        ("siege", 24, 16, "full", 4, lambda: P.siege(24, 16)),
        ("arcon", 16, 20, "full", 4, lambda: P.arcon(16, 20)),
        ("pan_in", 16, 32, "full", 4, P.pan_in),
        ("lame", 14, 26, "full", 8, lambda: bd.lame(14, 26, P.M, P.E, P.aid + "la", th["finish"], rivets=P.RV)),
        ("metal", 32, 16, "tile", 4, lambda: bd.plaque(32, 16, P.M, P.E, th["finish"], rims="", key=aid + "m")),
        ("edge", 32, 16, "tile", 4, lambda: bd.plaque(32, 16, P.E, P.E, "or", rims="", key=aid + "e")),
        ("gold", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, T, T, "or", rims="", key=aid + "g")),
        ("leather", 64, 8, "tile", 4, lambda: bd.leather_strap(64, 8, LE * 1.3, aid + "l", stitch=mix(T, LE, 0.45))),
        ("lining", 32, 32, "tile", 2, lambda: P.drap(32, 32, 16.0, mix(P.L, P.C, 0.4) * 0.6, var=0)),
        ("trim", 32, 8, "tile", 4, lambda: bd.galon_h(bd._rgba(32, 8, T), 0, 8, 0, 32, T, dots=False)),
        ("glow", 16, 16, "tile", 4, lambda: cl.glow(16, 16, G, aid + "w")),
        ("gemme", 8, 8, "full", 4, lambda: cl.gem(8, 8, GEM, aid + "gm")),
        ("anneau", 8, 8, "full", 4, lambda: ring_tex(T)),
        ("etrier", 12, 12, "full", 8, lambda: etrier_tex(T, hexc("b8c0c8"))),
        ("boucle", 8, 8, "full", 4, lambda: bd.buckle(8, 8, T, aid + "bc")),
    ]
    # 1.49.4 : bride, croupière, médaillons, clochette, cimier
    BR = hexc(th["bride"])
    regs += [
        ("bride", 32, 6, "tile", 4, lambda: bd.leather_strap(32, 6, BR * 1.3, aid + "br", stitch=mix(T, BR, 0.4))),
        ("croupiere", 40, 6, "full", 4, lambda: bd.leather_strap(40, 6, BR * 1.3, aid + "cr", stitch=mix(T, BR, 0.4),
                                                                 studs=T, stud_step=5)),
        ("medaillon_cr", 12, 12, "full", 4, lambda: medaillon_tex(th, 12)),
        ("medaillon_pt", 12, 16, "full", 4, lambda: medaillon_tex(th, 12, 16)),
        ("cloche", 8, 8, "tile", 4, lambda: cloche_tex(T)),
        ("cimier", 16, 32, "full", 4, lambda: cimier_tex(th["cimier"], aid)),
    ]
    if th.get("flancois"):
        regs.append(("flancois", 40, 18, "full", d, lambda: bd.plate(40, 18, P.M, P.E, aid + "fc", th["finish"], b=2,
                                                                    rivets=P.RV, rivet_step=6, flutes=3, wear=0.6)))
    if th.get("glands"):
        regs.append(("gland", 6, 16, "full", 6, lambda: bd.gland(6, 16, hexc(th["glands"]), T, aid + "gl")))
    if th.get("blason_glow"):
        regs.append(("blason_glow", 34, 34, "full", d, lambda: glow_decal(blason_mask(th), G, 34)))
    if th.get("runes_glow"):
        regs.append(("runes_glow", 48, 8, "full", d, lambda: runes_decal(G, 48, 8)))
    if th.get("events"):
        regs.append(("grille", 16, 16, "full", 4, lambda: grille_tex(G)))
    extra = ATLAS_EXTRA.get(th["frontal"])
    if extra:
        regs += extra(aid, th)
    return regs


def medaillon_tex(th, w, h=None):
    """1.49.4 : médaillon d'or (bord perlé, reflet) frappé du motif du thème sur un champ de son drap."""
    h = h or w
    T, C = hexc(th["trim"]), hexc(th.get("cloth2", th["cloth"]) if th.get("parti") else th["cloth"])
    a = np.zeros((h, w, 4))
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    a[d <= 1.0, :3] = T
    a[d <= 1.0, 3] = 255
    a[(d <= 1.0) & (xx + yy < (w + h) / 2.6), :3] = mix(T, WARM, 0.5)
    a[(d > 0.78) & (d <= 1.0) & ((xx.astype(int) + yy.astype(int)) % 2 == 0), :3] = T * 0.62
    a[d <= 0.74, :3] = C * 0.9
    mk = hanche_mask(th) or mo.LOSANGE
    col = hexc(th["blason"][1]) if th.get("blason") else T
    mk = mk if len(mk) <= 10 else [r[::2] for r in mk[::2]]
    bd.big_motif(a, mk, w / 2, h / 2, col, outline=col * 0.45)
    return a


def cloche_tex(T):
    """1.49.4 : clochette de laiton : flancs ombrés, reflet, bord clair."""
    a = bd._rgba(8, 8, T)
    a[..., :3] *= np.linspace(1.15, 0.7, 8)[None, :, None]
    a[:, 2, :3] = mix(T, WARM, 0.6)
    a[-1, :, :3] = T * 0.5
    a[0, :, :3] = T * 0.75
    return a


def cimier_tex(cim, aid):
    """1.49.4 : le cimier (16 x 32, fond transparent, le pied en bas) : forme, couleur, couleur 2."""
    kind, c1, c2 = cim[0], hexc(cim[1]), hexc(cim[2])
    W, H = 16, 32
    a = np.zeros((H, W, 4))
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    r = cl._rng("cimier", aid)

    def put(mask, col):
        a[mask, :3] = col[mask] if np.ndim(col) == 3 else col
        a[mask, 3] = 255

    if kind == "plumes":
        # trois plumes en éventail depuis le pied : barbes, rachis sombre, pointe de la couleur 2
        for ang, ln, wd, sh in ((-0.33, 0.78, 3.0, 0.82), (0.33, 0.78, 3.0, 0.82), (0.0, 0.97, 3.6, 1.0)):
            bx, by = W / 2, H - 0.5
            dx, dy = math.sin(ang), -math.cos(ang)
            s_ = (xx - bx) * dx + (yy - by) * dy
            q = (xx - bx) * (-dy) + (yy - by) * dx
            L = ln * H
            t = np.clip(s_ / L, 0, 1)
            hw = wd * np.sin(math.pi * np.clip(t * 0.92 + 0.05, 0, 1)) ** 0.7
            inside = (s_ > 0) & (s_ < L) & (np.abs(q) < hw)
            col = np.zeros((H, W, 3)) + c1 * sh
            col *= (1.0 - 0.22 * (np.abs(q) / np.maximum(hw, 0.5)))[..., None]
            col *= (1.0 - 0.08 * (((s_ + np.abs(q) * 1.2) % 3) < 1))[..., None]
            tip = t > 0.72
            col[tip] = c2 * sh * 1.05
            col[np.abs(q) < 0.55] = mix(c1, [0, 0, 0], 0.45) * sh
            put(inside, col)
    elif kind == "crins":
        # touffe de crin : s'évase vers le haut, mèches claires et sombres, bord du haut effiloché, ligature d'or
        t = 1 - yy / H
        hw = 1.2 + 6.2 * np.clip(t, 0, 1) ** 0.65
        rag = r.integers(0, 4, W)
        inside = (np.abs(xx - W / 2) < hw) & (yy > rag[xx.astype(int)])
        streak = r.uniform(0.75, 1.15, W)
        col = np.zeros((H, W, 3)) + c1
        col *= streak[xx.astype(int)][..., None]
        col[(xx.astype(int) % 3) == 0] = mix(c1, c2, 0.6)[None, :] * 1.0
        col *= np.linspace(1.12, 0.8, H)[:, None, None]
        put(inside, col)
        band = (yy > H - 5) & (yy < H - 2.5) & (np.abs(xx - W / 2) < 2.4)
        put(band, np.zeros((H, W, 3)) + hexc("e2b23e"))
    elif kind == "feuilles":
        # rameau : tige, feuilles alternées (nervure), un gland
        stem = (np.abs(xx - W / 2 - 0.8 * np.sin(yy / 6)) < 0.75) & (yy > 6)
        put(stem, np.zeros((H, W, 3)) + hexc("5a3a1e"))
        for k, (cy, sd) in enumerate(((7, -1), (12, 1), (17, -1), (22, 1), (4, 0))):
            cx = W / 2 + sd * 3.4
            ang = -sd * 0.7
            u_ = (xx - cx) * math.cos(ang) + (yy - cy) * math.sin(ang)
            v_ = -(xx - cx) * math.sin(ang) + (yy - cy) * math.cos(ang)
            leaf = (u_ / 4.2) ** 2 + (v_ / 2.2) ** 2 <= 1.0 if sd else (u_ / 2.4) ** 2 + (v_ / 4.0) ** 2 <= 1.0
            col = np.zeros((H, W, 3)) + c1 * (1.0 if k % 2 else 0.85)
            col[np.abs(v_ if sd else u_) < 0.5] = c2
            col *= (1.05 - 0.15 * (yy / H))[..., None]
            put(leaf, col)
    elif kind == "cristal":
        # aiguille de cristal : facettes claire et sombre, cœur blanc (élément lumineux)
        t = yy / H
        hw = 6.2 * np.clip(np.where(t < 0.35, t / 0.35, 1 - (t - 0.35) / 0.65 * 0.55), 0, 1)
        inside = np.abs(xx - W / 2) < hw
        col = np.zeros((H, W, 3)) + c1
        col[xx < W / 2] = mix(c1, [255, 255, 255], 0.35)
        col[np.abs(xx - W / 2) < 1.0] = mix(c1, [255, 255, 255], 0.7)
        col[np.abs(xx - W / 2) > hw - 1.0] = c2
        put(inside, col)
    elif kind == "engrenage":
        # roue dentée de laiton sur une tige, moyeu percé
        cx, cy, R0 = W / 2, 7.5, 5.2
        ang = np.arctan2(yy - cy, xx - cx)
        rr = np.hypot(xx - cx, yy - cy)
        teeth = R0 + 1.3 * (np.cos(8 * ang) > 0.2)
        gear = (rr < teeth) & (rr > 1.6)
        col = np.zeros((H, W, 3)) + c1
        col[(xx - cx) + (yy - cy) < -2] = mix(c1, WARM, 0.4)
        col[rr < 3.0] = c1 * 0.75
        col[(rr > R0 - 0.6) & (rr < R0 + 0.2)] = c2
        put(gear, col)
        stem = (np.abs(xx - W / 2) < 1.1) & (yy > cy + 4)
        put(stem, np.zeros((H, W, 3)) + c2 * 1.2)
    elif kind == "etoile":
        # étoile à cinq branches sur une hampe (élément lumineux)
        cx, cy = W / 2, 7.5
        ang = np.arctan2(xx - cx, -(yy - cy))
        rr = np.hypot(xx - cx, yy - cy)
        k = np.cos(5 * ang)
        rad = 3.0 + 4.2 * np.clip(k, 0, 1) ** 2
        star = rr < rad
        col = np.zeros((H, W, 3)) + c1
        col[rr < 2.2] = mix(c1, [255, 255, 255], 0.6)
        col[rr > rad - 1.0] = c2
        put(star, col)
        stem = (np.abs(xx - W / 2) < 0.9) & (yy > cy + 3)
        put(stem, np.zeros((H, W, 3)) + c2)
    elif kind == "crete_os":
        # crête de trois pointes d'os recourbées, base de peau
        for k, (cx, ht) in enumerate(((4.5, 18), (8.5, 26), (12.0, 15))):
            t = (H - yy) / ht
            hw = 2.6 * (1 - np.clip(t, 0, 1))
            bend = 1.8 * np.clip(t, 0, 1) ** 2
            spike = (t >= 0) & (t <= 1) & (np.abs(xx - cx - bend) < hw)
            col = np.zeros((H, W, 3)) + c1 * (0.9 + 0.1 * k)
            col[xx - cx - bend > hw * 0.3] = c1 * 0.72
            put(spike, col)
        base = yy > H - 4
        put(base, np.zeros((H, W, 3)) + c2)
    return a


def glow_decal(mask, col, n):
    a = np.zeros((n, n, 4))
    bd.big_motif(a, mask, n / 2, n / 2, col, outline=mix(col, [255, 255, 255], 0.0) * 0.45)
    return a


def runes_decal(col, w, h):
    a = np.zeros((h, w, 4))
    x = 1
    k = 0
    while x + 3 <= w:
        bd.stamp_mask(a, mo.RUNES[k % len(mo.RUNES)], x, 2, col, alpha_only=False)
        for j, row in enumerate(mo.RUNES[k % len(mo.RUNES)]):
            for i, ch in enumerate(row):
                if ch in "#+-":
                    a[2 + j, x + i, 3] = 255
        x += 6
        k += 1
    return a


def grille_tex(G):
    g = cl.glow(16, 16, G, "gr")
    g[::3, :, :3] = hexc("2a1a10")
    g[:, 0, :3] = hexc("2a1a10")
    g[:, -1, :3] = hexc("2a1a10")
    return g


def _ex_fleuron(aid, th):
    return [("fleuron", 16, 16, "full", 4, lambda: symbol_tex(mo.FLEUR_LYS, hexc(th["trim"])))]


def _ex_bois(aid, th):
    return [("bois_cerf", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("d8c8a0"), hexc("8a7458"), "os", rims="",
                                                               key="bc")),
            ("feuilles", 16, 16, "tile", 4, lambda: cl.leaves(16, 16, "fd"))]


def _ex_cristal(aid, th):
    return [("cristal", 16, 16, "tile", 4, lambda: cl.glow(16, 16, hexc(th["glow"]), "cr"))]


def _ex_lunettes(aid, th):
    return [("verre", 16, 16, "full", 4, lambda: cl.lens(16, 16, "lv")),
            ("laiton", 32, 16, "tile", 4, lambda: bd.plaque(32, 16, hexc("c8963c"), hexc("c8963c"), "laiton", rims="",
                                                            key="la")),
            ("engrenage", 16, 16, "full", 4, lambda: symbol_tex(mo.ENGRENAGE, hexc("d0a048"), bg=None))]


def _ex_event(aid, th):
    return [("grille", 16, 16, "full", 4, lambda: grille_tex(hexc(th["glow"])))] if not th.get("events") else []


def _ex_plumes(aid, th):
    def plume():
        pl = bd._rgba(16, 16, hexc("ece4cc"))
        pl[..., :3] *= np.linspace(1.05, 0.85, 16)[:, None, None]
        pl[:, 7:9, :3] = hexc("5a4a3a")
        pl[11:, :, :3] = hexc("2fb8a8")
        yy, xx = np.mgrid[0:16, 0:16]
        pl[np.abs(xx - 7.5) > 7.5 - np.abs(yy - 8) * 0.45, 3] = 0
        return pl
    return [("plume", 16, 16, "full", 4, plume),
            ("pierre", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("8a8f84"), hexc("6a6658"), "pierre",
                                                            rims="", key="pi")),
            ("medaillon", 16, 16, "full", 4, lambda: symbol_tex(bd.spirale_mask(16, 1.6, 0.9), hexc("48e0d0"),
                                                                bg=hexc("8a7a4a")))]


def _ex_boussole(aid, th):
    return [("boussole", 16, 16, "full", 4, lambda: symbol_tex(mo.ROSE_VENTS, hexc(th["trim"]), bg=hexc("1c1a1e")))]


def _ex_cornes(aid, th):
    return [("os", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("e2d4b2"), hexc("e2d4b2"), "os", rims="",
                                                        key="os"))]


def _ex_pointe(aid, th):
    return [("acier", 16, 16, "tile", 4, lambda: bd.plaque(16, 16, hexc("c8d0d8"), hexc("c8d0d8"), "acier", rims="",
                                                           key="pt"))]


ATLAS_EXTRA = {"fleuron": _ex_fleuron, "bois": _ex_bois, "cristal": _ex_cristal, "lunettes": _ex_lunettes,
               "event": _ex_event, "plumes": _ex_plumes, "boussole": _ex_boussole, "cornes": _ex_cornes,
               "pointe": _ex_pointe}

ATLAS_SIZES = ((256, 256), (512, 256), (512, 512))


def build_atlas(aid, th, prof):
    regs = sorted(regions(aid, th, prof), key=lambda r: (-r[2], -r[1]))
    for w, h in ATLAS_SIZES:
        A = Atlas2(w, h, density=4)
        try:
            for name, rw, rh, mode, dens, _ in regs:
                A.alloc(name, rw, rh, mode=mode, density=dens)
        except ValueError:
            continue
        for name, rw, rh, mode, dens, paint in regs:
            A.paint(name, paint())
        return A
    raise ValueError("atlas trop petit pour %s" % aid)


# ---------------------------------------------------------------- la barde


class Armure:
    def __init__(self, aid):
        self.aid = aid
        self.th = THEMES[aid]
        th = self.th
        dome = list(DOME)
        if th.get("dome_bas"):
            dome[-1] = (dome[-1][0], th["dome_bas"])
        self.prof = {"dome": Profil(dome), "tapis": Profil(TAPIS), "crete": Profil(CRETE)}
        self.atlas = build_atlas(aid, th, self.prof)
        self.m = cl.Model("caravane_armure_" + aid, self.atlas, "caravane_armure_%s.png" % aid,
                          "../src/main/resources/assets/medievalships/textures/entity/caravane_armure_%s.png" % aid)
        self.m.rest = sq.rest_matrices()
        for bone in ("Skull", "MainNeck1", "FrontLeft", "FrontRight", "Middle", "Base"):
            self.m.group(bone, sq.BY[bone][2])

    def groupe(self, bone):
        if bone not in self.m.groups:
            self.m.group(bone, sq.BY[bone][2])

    def oct_face(self, name, a, b0, b1, r, mats, zc=0.0):
        """Octogone posé sur le chanfrein (normale b)."""
        for k, ang in enumerate((0.0, 45.0)):
            FACE.box(self.m, "Skull", "%s%d" % (name, k), (a - r * 0.93, b0, zc - r * 0.93),
                     (a + r * 0.93, b1, zc + r * 0.93), mats, normal_spin=ang)

    # ------------------------------------------------------------ flancs et pans (Middle)
    def flancs(self):
        m, th = self.m, self.th
        x0, x1 = X_CAP
        yt, yb = Y_CAP[1], Peintre(self.aid, th).ybot
        U = lambda x: (x - x0) / (x1 - x0)  # noqa: E731
        V = lambda y: (yt - y) / (yt - yb)  # noqa: E731

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            fl = sg < 0
            boxz(m, "Middle", "caparacon" + suf, x0, X_CAP_AR, Y_CAP[0], Y_CAP[1], sg, *Z_CAP,
                 {"all": "trim", o: uv("flanc", 0, 0, U(X_CAP_AR), V(Y_CAP[0]), flip_u=fl), i: "lining",
                  "down": "lining", "up": None})
            boxz(m, "Middle", "caparacon_arriere" + suf, X_CAP_AR, x1, Y_CAP[0], Y_CAP_AR, sg, *Z_CAP,
                 {"all": "trim", o: uv("flanc", U(X_CAP_AR), V(Y_CAP_AR), 1, V(Y_CAP[0]), flip_u=fl), i: "lining",
                  "down": "lining", "west": None})
            if th.get("flancois"):
                boxz(m, "Middle", "flancois" + suf, 6.0, 14.8, 21.3, 25.4, sg, 9.62, 9.85,
                     {"all": "edge", o: uv("flancois", 0, 0, 1, 1, flip_u=fl), i: None})
            for k, (px0, px1) in enumerate(pan_xs()):
                za, zb = zr(sg, *Z_PAN[k % 2])
                xm = (px0 + px1) / 2
                ybk = pan_bottom(th, xm) - 0.05 - frange(th)
                # 1.49.4 : la cloche. Le pan pend de son pivot évasé de pan_tilt (rotation de l'élément autour de X,
                # vers le dehors), allongé pour que son bas reste à ybk ; ArmorCloth le fait encore flotter par-dessus
                tilt = pan_tilt(xm)
                ln = (Y_PIV - ybk) / math.cos(math.radians(tilt))
                mats = {"all": None, o: uv("flanc", U(px0), V(Y_PIV), U(px1), V(ybk), flip_u=fl), i: "pan_in"}
                m.cube("Middle", "pan%s%d" % (suf, k), (px0, Y_PIV - ln, za), (px1, Y_PIV, zb), mats,
                       origin=(xm, Y_PIV, (za + zb) / 2), rotation=(-sg * tilt, 0, 0))
            if th.get("blason_glow"):
                r = 17 / D_DRAP
                cx, cy = -10.6, 25.4
                z = Z_CAP[1]
                boxz(m, "Middle", "glow_blason" + suf, cx - r, cx + r, cy - r, cy + r, sg, z + 0.004, z + 0.012,
                     {"all": None, o: uv("blason_glow", 0, 0, 1, 1, flip_u=fl)})

        sides(cote)

    # ------------------------------------------------------------ tapis et selle de guerre (Middle)
    def tapis(self):
        m, pr = self.m, self.prof["tapis"]
        xa, xb = X_TAPIS
        ts = [T_TAPIS] * 3
        sides(lambda sg, suf: pr.slabs(m, FLAT, "Middle", "tapis", sg, xa, xb, 0.0, "tapis", ts=ts,
                                       inner="lining", edge="trim"))

    def selle(self):
        m, th = self.m, self.th
        xa, xb = X_SELLE
        pr = Profil(JUPE)
        sides(lambda sg, suf: pr.slabs(m, FLAT, "Middle", "selle_jupe", sg, xa, xb, T_JUPE, "jupe", inner=None,
                                       edge="leather"))
        y = Y_SIEGE
        m.cube("Middle", "selle_siege", (-2.9, y, -3.4), (1.9, y + 0.4, 3.4), {"all": "leather", "up": "siege"})
        # arçon : haut et cintré, pommeau ; troussequin enveloppant penché vers l'arrière, ses ailes
        m.cube("Middle", "selle_arcon", (-3.8, y, -3.0), (-2.9, y + 2.15, 3.0), {"all": "leather", "west": "arcon",
                                                                                  "east": "arcon"},
               rotation=(0, 0, 10), origin=(-3.35, y, 0))
        m.cube("Middle", "selle_pommeau", (-4.05, y + 1.9, -1.1), (-3.25, y + 2.6, 1.1), {"all": "gold"},
               rotation=(0, 0, 10), origin=(-3.35, y, 0))
        sides(lambda sg, suf: boxz(m, "Middle", "selle_arcon_aile" + suf, -3.75, -2.85, y, y + 1.5, sg, 3.0, 3.7,
                                   {"all": "leather", out_face(sg): "arcon"}, rotation=(0, 0, 10),
                                   origin=(-3.35, y, 0)))
        m.cube("Middle", "selle_troussequin", (1.9, y, -3.6), (2.8, y + 2.0, 3.6), {"all": "leather", "east": "arcon",
                                                                                     "west": "arcon"},
               rotation=(0, 0, -10), origin=(2.35, y, 0))
        sides(lambda sg, suf: boxz(m, "Middle", "selle_trousse_aile" + suf, 0.5, 2.7, y, y + 1.25, sg, 3.5, 4.15,
                                   {"all": "leather", out_face(sg): "arcon"}))
        # étrivières, étriers, sangle (au-dessus du pivot des pans)

        def harnais(sg, suf):
            boxz(m, "Middle", "etriviere" + suf, -0.95, -0.45, 23.4, 30.6, sg, 9.66, 9.78, "leather")
            boxz(m, "Middle", "etrier" + suf, -1.6, 0.2, 21.6, 23.4, sg, 9.7, 9.96,
                 {"all": None, out_face(sg): "etrier", in_face(sg): "etrier"})
            boxz(m, "Middle", "sangle" + suf, 0.7, 1.4, 21.4, JUPE[-1][1] - 0.05, sg, 9.53, 9.64, "leather")
            boxz(m, "Middle", "sangle_boucle" + suf, 0.55, 1.55, 24.2, 25.1, sg, 9.64, 9.7,
                 {"all": "gold", out_face(sg): "boucle"})
        sides(harnais)

    # ------------------------------------------------------------ dôme de croupe (Base)
    def croupe(self):
        m, th, pr = self.m, self.th, self.prof["dome"]
        xa, xb = X_DOME
        U = lambda x: (x - xa) / (xb - xa)  # noqa: E731
        uq, uar = U(X_QUEUE), U(X_DOME_AR)
        V = lambda s: s / pr.L  # noqa: E731
        Ua = lambda zz: (zz - Z_QUEUE) / AR_W  # noqa: E731
        Ux = lambda x: (AR_COLS[-1][1] - Z_QUEUE + xb - x) / AR_W  # noqa: E731
        Va = lambda y: (AR_TOP - y) / (AR_TOP - AR_BOT)  # noqa: E731

        def seg(sg, k, a0, a1):
            P, Q = pr.pts[k], pr.pts[k + 1]
            fslab(m, FLAT, "Base", "dome%d%s" % (k, {-1: "_g", 1: "_d"}[sg]), sg, P, Q, a0, a1, T_DOME, "dome",
                  (U(a0), U(a1)), (V(pr.cum[k]), V(pr.cum[k + 1])), "lining", "trim")

        def cote(sg, suf):
            # dessus : jusqu'à la fente devant X_QUEUE, puis de part et d'autre de la fente
            A, B = pr.pts[0], pr.pts[1]
            fslab(m, FLAT, "Base", "dome_dessus" + suf, sg, A, B, xa, X_QUEUE, T_DOME, "dome", (0.0, uq),
                  (0.0, V(pr.cum[1])), "lining", "trim")
            fslab(m, FLAT, "Base", "dome_fente" + suf, sg, (Z_QUEUE, A[1]), B, X_QUEUE, X_DOME_AR, T_DOME, "dome",
                  (uq, uar), (V(Z_QUEUE), V(pr.cum[1])), "lining", "trim")
            # les biseaux vont jusqu'au bout ; le haut du côté et le côté s'arrêtent à X_DOME_AR
            seg(sg, 1, xa, X_DOME_AR)
            seg(sg, 2, xa, xb)
            seg(sg, 3, xa, xb)
            seg(sg, 4, xa, X_DOME_AR)
            # marches du dessus vers l'arrière (fendues pour la queue), contremarches galonnées
            z6 = pr.pts[2][0]
            for k, (x0, x1, y0, y1) in enumerate(MARCHES):
                zq = Z_QUEUE if k == 0 else Z_QUEUE_H
                boxz(m, "Base", "dome_marche%d%s" % (k, suf), x0, x1, y0, y1, sg, zq, z6,
                     {"all": "lining", "up": uv("dome", U(x0), V(zq), U(min(x1, xb)), V(pr.cum[2]),
                                                flip_v=sg < 0), "east": "trim", "west": None})
            # panneau arrière : colonnes (u = |z| depuis la fente, v = y) ; côté de la croupe à la suite
            for k, (za, zb, y0, y1) in enumerate(AR_COLS):
                if k == 0:
                    # le haut du milieu, évasé (Z_QUEUE_H)
                    boxz(m, "Base", "croupe_ar0h" + suf, X_AR[0], X_AR[1], Y_QUEUE_H, y1, sg, Z_QUEUE_H, zb,
                         {"all": "trim", "east": uv("arriere", Ua(Z_QUEUE_H), Va(y1), Ua(zb), Va(Y_QUEUE_H),
                                                    flip_u=sg > 0), "west": "lining"})
                    y1 = Y_QUEUE_H
                boxz(m, "Base", "croupe_ar%d%s" % (k, suf), X_AR[0], X_AR[1], y0, y1, sg, za, zb,
                     {"all": "trim", "east": uv("arriere", Ua(za), Va(y1), Ua(zb), Va(y0), flip_u=sg > 0),
                      "west": "lining"})
            boxz(m, "Base", "croupe_flanc" + suf, X_DOME_AR, X_AR_FLANC, Y_AR_FLANC[0], Y_AR_FLANC[1], sg, *Z_AR_FLANC,
                 {"all": "trim", out_face(sg): uv("arriere", Ux(X_AR_FLANC), Va(Y_AR_FLANC[1]), Ux(X_DOME_AR),
                                                  Va(Y_AR_FLANC[0]), flip_u=sg > 0), in_face(sg): "lining"})

        sides(cote)
        if th.get("runes_glow"):
            def runes(sg, suf):
                z = pr.pts[-1][0]
                yb = pr.pts[-1][1] + 0.4
                boxz(m, "Base", "glow_runes" + suf, xa + 0.8, X_DOME_AR - 0.8, yb, yb + 1.6, sg, z + 0.004,
                     z + 0.012, {"all": None, out_face(sg): uv("runes_glow", 0, 0, 1, 1, flip_u=sg < 0)})
            sides(runes)
        if th.get("events"):
            def events(sg, suf):
                z = pr.pts[-1][0]
                for k, xc in enumerate((7.0, 11.0)):
                    boxz(m, "Base", "glow_event%d%s" % (k, suf), xc - 0.9, xc + 0.9, 27.0, 28.6, sg, z, z + 0.08,
                         {"all": "edge", out_face(sg): "grille", in_face(sg): None})
            sides(events)
        # 1.49.4 : la croupière le long de l'épine (vue de la place du pilote), médaillon, boucle avant la fente de
        # queue ; ses branches sont peintes sur le dôme. Les thèmes magiques y sertissent une gemme qui luit
        y = DOME[0][1]
        x0, x1 = X_CROUPIERE
        m.cube("Base", "croupiere", (x0, y, -0.55), (x1, y + 0.15, 0.55),
               {"all": "bride", "up": "croupiere", "down": None})
        m.cube("Base", "croupiere_medaillon", (9.6, y + 0.15, -0.68), (10.9, y + 0.25, 0.68),
               {"all": "gold", "up": "medaillon_cr", "down": None})
        m.cube("Base", "croupiere_boucle", (13.45, y + 0.15, -0.62), (14.0, y + 0.22, 0.62),
               {"all": "gold", "up": "boucle", "down": None})
        if self.aid in MAGIE:
            m.cube("Base", "glow_croupiere_gemme", (10.0, y + 0.25, -0.26), (10.5, y + 0.37, 0.26),
                   {"all": "gemme", "down": None})
        if th.get("glands"):
            def gl(sg, suf):
                # aux coins du panneau arrière, sous le drap (hors des jambes : |z| > 7,5)
                boxz(m, "Base", "gland_croupe" + suf, X_AR[0] - 0.05, X_AR[1] + 0.25, AR_COLS[2][2] - 1.75,
                     AR_COLS[2][2] + 0.05, sg, 8.3, 8.75, {"all": "gland", "up": "gold", "down": None})
            sides(gl)

    # ------------------------------------------------------------ poitrail, épaules (FrontLeft / FrontRight)
    def epaules(self):
        m, th = self.m, self.th
        z0, z1 = PT_COLS[0][0], PT_COLS[-1][1]
        yt, yb = PT_COLS[-1][3], PT_COLS[-1][2]
        U = lambda z: (z - z0) / (z1 - z0)  # noqa: E731
        V = lambda y: (yt - y) / (yt - yb)  # noqa: E731
        ep_top = EP_TOP[1][0] - EP_TOP[0][0]
        ep_bis = math.hypot(EP_BIS[1][0] - EP_BIS[0][0], EP_BIS[1][1] - EP_BIS[0][1])
        L = ep_top + ep_bis
        xe = X_EPAULE_FIN

        def cote(sg, suf):
            B = "FrontLeft" if sg < 0 else "FrontRight"
            for k, (za, zb, ya, yb2) in enumerate(PT_COLS):
                # face de devant (ouest) : u = |z| du milieu vers le dehors
                mats = {"all": "trim", "west": uv("poitrail", U(za), V(yb2), U(zb), V(ya), flip_u=sg < 0),
                        "east": "lining"}
                boxz(m, B, "poitrail%d%s" % (k, suf), X_PT[0], X_PT[1], ya, yb2, sg, za, zb, mats)
            # dessus : en arrière de X_EP_TOP sur toute sa largeur, devant seulement côté dehors (|z| > Z_EP_COIN)
            ut = (X_EP_TOP - X_PT[0]) / (xe - X_PT[0])
            fslab(m, FLAT, B, "epaule_dessus" + suf, sg, EP_TOP[0], EP_TOP[1], X_EP_TOP, xe, 0.25, "epaule",
                  (ut, 1.0), (0.0, ep_top / L))
            fslab(m, FLAT, B, "epaule_coin" + suf, sg, (Z_EP_COIN, EP_TOP[0][1]), EP_TOP[1], X_PT[0], X_EP_TOP, 0.25,
                  "epaule", (0.0, ut), ((Z_EP_COIN - EP_TOP[0][0]) / L, ep_top / L))
            fslab(m, FLAT, B, "epaule_biseau" + suf, sg, EP_BIS[0], EP_BIS[1], X_PT[0], xe, 0.2, "epaule",
                  (0.0, 1.0), (ep_top / L, 1.0))
            if th.get("glands"):
                boxz(m, B, "gland_poitrail" + suf, X_PT[0] - 0.3, X_PT[0], 19.0, 20.75, sg, 7.75, 8.2,
                     {"all": "gland", "up": "gold", "down": None})
            if th["poitrail"] != "acier":
                # 1.49.4 : médaillon du poitrail et sa clochette (|z| >= 6,55 : les antérieurs avancent sous y 25 à
                # |z| < 6,4 ; au-dessus des grelots de la parure, y < 21,8)
                x = X_PT[0]
                boxz(m, B, "medaillon_pt" + suf, x - 0.22, x, 25.5, 27.5, sg, 6.55, 7.85,
                     {"all": "gold", "west": uv("medaillon_pt", 0, 0, 1, 1, flip_u=sg < 0), "east": None})
                boxz(m, B, "clochette_attache" + suf, x - 0.12, x, 24.85, 25.55, sg, 7.12, 7.28, "bride")
                boxz(m, B, "clochette" + suf, x - 0.5, x - 0.02, 23.75, 24.9, sg, 6.95, 7.45,
                     {"all": "cloche", "up": "gold"})
                if self.aid in MAGIE:
                    boxz(m, B, "glow_medaillon_pt" + suf, x - 0.3, x - 0.22, 26.2, 26.8, sg, 6.9, 7.5,
                         {"all": None, "west": "gemme"})
            if th["poitrail"] == "acier":
                # bossettes du poitrail
                # (|z| 7,35 : l'antérieur s'écarte de près d'un pixel en virage, sous le caparaçon)
                for j, (yc, zc) in enumerate(((27.6, 7.35), (23.8, 7.35))):
                    zc0, zc1 = zr(sg, zc - 0.55, zc + 0.55)
                    m.cube(B, "bossette%d%s" % (j, suf), (X_PT[0] - 0.35, yc - 0.55, zc0), (X_PT[0], yc + 0.55, zc1),
                           {"all": "metal", "west": "edge"})
                    m.cube(B, "bossette_pointe%d%s" % (j, suf), (X_PT[0] - 0.6, yc - 0.22, (zc0 + zc1) / 2 - 0.22),
                           (X_PT[0] - 0.35, yc + 0.22, (zc0 + zc1) / 2 + 0.22), "acier" if "acier" in
                           self.atlas.regions else "edge")
        sides(cote)

    # ------------------------------------------------------------ couvre-crinière (MainNeck1)
    def cou(self):
        m, th = self.m, self.th
        a0, a1 = COU[0][0], COU[-1][1]
        bt, bb = B_COU_TOP, min(b for _, _, b in COU)
        lames = th["cou"] == "lames"

        def cote(sg, suf):
            for k, (s0, s1, b) in enumerate(COU):
                if lames:
                    dz = 0.05 * (k % 2)
                    fbox(m, NECK, "MainNeck1", "cou%s%d" % (suf, k), sg, s0 - (0.2 if k else 0.0), s1 + 0.04, b,
                         bt, Z_COU[0] + dz, Z_COU[1] - 0.05 + dz, "lame", (0.0, 1.0), (0.0, 1.0), inner=None,
                         edge="edge")
                    continue
                fbox(m, NECK, "MainNeck1", "cou%s%d" % (suf, k), sg, s0, s1, b, bt, Z_COU[0], Z_COU[1], "cou",
                     ((s0 - a0) / (a1 - a0), (s1 - a0) / (a1 - a0)), (0.0, (bt - b) / (bt - bb)), inner="lining",
                     edge="lining", up="trim")
        sides(cote)
        pr = self.prof["crete"]
        ua = (0.0, 1.0)
        reg = "crete" if not lames else "metal"
        sides(lambda sg, suf: pr.slabs(m, NECK, "MainNeck1", "cou_crete", sg, A_CRETE, a1, 0.25, reg, ua,
                                       inner="lining", edge="trim"))

    # ------------------------------------------------------------ tête (Skull)
    def tete(self):
        m, th, B = self.m, self.th, "Skull"
        a0, a1, a2 = A_TETE
        b0, b1 = B_TOP
        HW = a2 - a0
        U = lambda a: (a - a0) / HW  # noqa: E731
        Vz = lambda z: (z + Z_NEZ) / (2 * Z_NEZ)  # noqa: E731
        testiere = th["tete"] == "testiere"
        # plaque du dessus : front (jusqu'à la fin des joues) puis nez
        def top_uv(aa, ab, z0, z1):
            # face « up » du repère FACE : u vers -a (le front), v vers +z
            return ("tete_top", U(ab), Vz(z0), U(aa), Vz(z1))
        if testiere:
            FACE.box(m, B, "chanfrein_front", (a0, b0, -Z_FRONT), (a1, b1, Z_FRONT),
                     {"all": "trim", "up": top_uv(a0, a1, -Z_FRONT, Z_FRONT)})
            FACE.box(m, B, "chanfrein_nez", (a1, b0, -Z_NEZ), (a2, b1, Z_NEZ),
                     {"all": "trim", "up": top_uv(a1, a2, -Z_NEZ, Z_NEZ)})
        else:
            # chanfrein : plaque du front, nez qui s'affine, ailes
            zn = 1.8
            FACE.box(m, B, "chanfrein_front", (a0, b0, -Z_FRONT), (4.6, b1, Z_FRONT),
                     {"all": "edge", "up": top_uv(a0, 4.6, -Z_FRONT, Z_FRONT)})
            FACE.box(m, B, "chanfrein_nez", (4.6, b0, -zn), (a2, b1, zn), {"all": "edge", "up": top_uv(4.6, a2, -zn, zn)})
            ang = math.degrees(math.atan2(Z_FRONT - zn, a2 - 4.6))
            L = math.hypot(a2 - 4.6, Z_FRONT - zn)
            wid = 1.5

            def aile(sg, suf):
                pa, pz = (4.6 + a2) / 2, sg * (Z_FRONT + zn) / 2
                na, nz = -(Z_FRONT - zn) / L, -sg * (a2 - 4.6) / L
                ca, cz = pa + na * wid / 2, pz + nz * wid / 2
                FACE.box(m, B, "chanfrein_aile" + suf, (ca - L / 2, b0 - 0.01, cz - wid / 2),
                         (ca + L / 2, b1 - 0.05, cz + wid / 2),
                         {"all": "edge", "up": ("tete_top", 0.45, 0.05, 1.0, 0.3)}, normal_spin=-sg * ang)
            sides(aile)
        pb = Profil(BIS_TETE)

        def cote(sg, suf):
            # biseau du front et joue (trous pour les yeux) ; côtés du nez pour la testière
            a_end = a1 if testiere else 5.6
            fslab(m, FACE, B, "tete_biseau" + suf, sg, BIS_TETE[0], BIS_TETE[1], a0, a_end, 0.2, "tete_bis",
                  (0.0, (a_end - a0) / (a1 - a0)), (0.0, 1.0), "lining", "trim" if testiere else "edge")
            fbox(m, FACE, B, "tete_joue" + suf, sg, a0, a_end, B_JOUE[0], B_JOUE[1], *Z_JOUE, "tete_joue",
                 (0.0, (a_end - a0) / (a1 - a0)), (0.0, 1.0), inner="lining", edge="trim" if testiere else "edge")
            if testiere:
                fbox(m, FACE, B, "tete_nez" + suf, sg, a1, a2, B_NEZ, b0, *Z_NEZC, "tete_nez", (0.0, 1.0),
                     (0.0, 1.0), inner="lining", edge="trim")
            # garde-oreille : plaque dressée derrière le haut du front
            z0, z1 = zr(sg, 0.9, 2.9)
            FACE.box(m, B, "garde_oreille" + suf, (0.55, b1 - 0.1, z0), (0.95, 1.5, z1),
                     {"all": "trim" if testiere else "edge", "east": "gold" if testiere else "metal",
                      "west": "gold" if testiere else "metal"})
            # bride : montant et anneau de mors (par-dessus les joues)
            z0, z1 = zr(sg, 3.32, 3.5) if not testiere else zr(sg, Z_NEZC[1] + 0.02, Z_NEZC[1] + 0.2)
            FACE.box(m, B, "mors" + suf, (8.9, -3.55, z0), (10.0, -2.45, z1), {"all": "gold", out_face(sg): "anneau",
                                                                              in_face(sg): "anneau"})
        sides(cote)
        self.bride(testiere)
        getattr(self, "frontal_" + th["frontal"])()
        self.cimier()

    def bride(self, testiere):
        """1.49.4 : la bride aux couleurs du thème (comme les rênes, ArmorTrim.java) : montant sur la joue, sous l'oeil,
        puis le long du nez jusqu'à l'anneau du mors ; muserolle sur le nez de la testière."""
        m, B = self.m, "Skull"
        a_end = A_TETE[1] if testiere else 5.6
        zn = (Z_NEZC[1] + 0.02, Z_NEZC[1] + 0.12) if testiere else (3.86, 3.96)   # le nez nu s'élargit à 3,8

        def montant(sg, suf):
            z0, z1 = zr(sg, Z_JOUE[1] + 0.01, Z_JOUE[1] + 0.11)
            FACE.strap(m, B, "bride_joue" + suf, (1.3, -3.25), (a_end - 0.15, -3.6), 0.45, z0, z1, "bride")
            z0, z1 = zr(sg, *zn)
            FACE.strap(m, B, "bride_nez" + suf, (a_end + 0.1, -3.55), (8.95, -3.05), 0.4, z0, z1, "bride")
            if testiere:
                z0, z1 = zr(sg, zn[1] + 0.01, zn[1] + 0.09)
                FACE.box(m, B, "muserolle" + suf, (7.7, -3.0, z0), (8.25, B_TOP[1], z1), "bride")
        sides(montant)
        if testiere:
            FACE.box(m, B, "muserolle_dessus", (7.7, B_TOP[1], -(Z_NEZ + 0.1)), (8.25, B_TOP[1] + 0.08, Z_NEZ + 0.1),
                     {"all": "bride", "down": None})

    def cimier(self):
        """1.49.4 : le cimier du thème dressé sur la testière (deux plans croisés, une face peinte chacun, vue des deux
        côtés ; le cristal et l'étoile luisent), ou la cheminée de la caravane industrielle. Au milieu de la tête
        (|z| <= 1,3) : les oreilles balaient |z| >= 1 derrière le front."""
        th = self.th
        if not th.get("cimier"):
            return
        kind = th["cimier"][0]
        m, B = self.m, "Skull"
        a0 = 0.7 if th["frontal"] == "lunettes" else A_CIMIER
        b = B_TOP[1]
        P0 = FACE.p(a0, b + 0.3, 0)
        if kind != "cheminee":
            # les plans penchés : le coin arrière du bas plonge vers le front qui monte ; tout le cimier s'écarte du
            # chanfrein (sa douille s'allonge) jusqu'à ce qu'aucun coin ne descende sous B_CIMIER
            w, h = CIMIER[kind]
            R0 = cl.rot_bb([0, 0, -LEAN_CIMIER])
            c = P0 + R0[:, 1] * (h / 2 - 0.15)
            nb = FACE.R[:, 1]
            low = min(float((c + cl.rot_bb([0, yaw, -LEAN_CIMIER]) @ v3(sx * ww / 2, sy * h / 2, 0) - FACE.o) @ nb)
                      for yaw, ww in ((0.0, w), (90.0, min(w, W_CIMIER_FACE))) for sx in (-1, 1) for sy in (-1, 1))
            P0 = P0 + nb * max(0.0, B_CIMIER - low)
        top = float((P0 - FACE.o) @ FACE.R[:, 1])
        if th["frontal"] != "bois":
            FACE.box(m, B, "cimier_douille", (a0 - 0.32, b - 0.05, -0.32), (a0 + 0.32, top, 0.32), "gold")
        if kind == "cheminee":
            R = cl.rot_bb([0, 0, -10.0])
            up = R[:, 1]
            m.oriented(B, "cimier_cheminee", P0 + up * 0.85, R, (0.8, 1.7, 0.8), {"all": "metal", "up": None})
            m.oriented(B, "cimier_cheminee_col", P0 + up * 1.78, R, (1.05, 0.26, 1.05), {"all": "edge", "up": None})
            m.oriented(B, "glow_cimier_feu", P0 + up * 1.6, R, (0.64, 0.04, 0.64), {"all": None, "up": "glow"})
            return
        w, h = CIMIER[kind]
        R0 = cl.rot_bb([0, 0, -LEAN_CIMIER])
        c = P0 + R0[:, 1] * (h / 2 - 0.15)
        nom = "glow_cimier" if kind in ("cristal", "etoile") else "cimier"
        # le plan de face (travers la tête) pas plus large que W_CIMIER_FACE : les oreilles balaient |z| > 1
        for k, (yaw, ww) in enumerate(((0.0, w), (90.0, min(w, W_CIMIER_FACE)))):
            m.oriented(B, "%s%d" % (nom, k), c, cl.rot_bb([0, yaw, -LEAN_CIMIER]), (ww, h, 0.0),
                       {"all": None, "south": uv("cimier", 0.5 - 0.5 * ww / w, 0, 0.5 + 0.5 * ww / w, 1)})

    # ornements du front (un par thème, posés sur la plaque : b >= B_TOP[1])
    def frontal_fleuron(self):
        m, B, b = self.m, "Skull", B_TOP[1]
        # cimier : fleur de lys d'or dressée au haut du front, gemme au pied
        # 1.49.4 : avancé sur le chanfrein, le cimier de plumes prend le haut du front
        FACE.box(m, B, "fleuron", (1.95, b + 0.3, -0.05), (3.55, b + 1.9, 0.05), {"all": None, "south": "fleuron",
                                                                                 "north": "fleuron"})
        FACE.box(m, B, "fleuron_pied", (2.5, b, -0.45), (3.0, b + 0.35, 0.45), "gold")
        FACE.box(m, B, "fleuron_gemme", (3.85, b, -0.35), (4.55, b + 0.25, 0.35), {"all": "gold", "up": "gemme"})

    def frontal_pointe(self):
        m, B, b = self.m, "Skull", B_TOP[1]
        self.oct_face("pointe_base", 2.8, b, b + 0.2, 0.75, "edge")
        FACE.box(m, B, "pointe", (2.5, b + 0.2, -0.32), (3.1, b + 1.0, 0.32), "acier")
        FACE.box(m, B, "pointe_bout", (2.67, b + 1.0, -0.13), (2.93, b + 1.9, 0.13), "acier")

    def frontal_bois(self):
        """Petits bois de cerf partant des tempes vers le haut et le dehors, un bandeau de feuilles (druide). Les
        oreilles du cheval balaient tout le dessus de la tête jusqu'à |z| 4,25 : les bois partent du biseau de la
        testière au-delà de |z| 4,5."""
        m, B, b = self.m, "Skull", B_TOP[1]

        def bois(sg, suf):
            P = np.array(FACE.p(1.4, -1.0, sg * 4.55), float)
            for k, (d, ln, w) in enumerate((((0.2, 1.0, 0.8), 1.6, 0.42), ((0.4, 1.0, 0.3), 1.3, 0.34),
                                            ((0.3, 0.8, -0.1), 0.9, 0.26))):
                v = np.array([d[0], d[1], sg * d[2]], float)
                v /= np.linalg.norm(v)
                Q = P + v * ln
                baton(m, B, "bois%d%s" % (k, suf), P - v * 0.1, Q, w, "bois_cerf")
                if k == 0:
                    t = np.array([-0.6, 0.6, sg * 0.3], float)
                    t /= np.linalg.norm(t)
                    M0 = P + v * ln * 0.6
                    baton(m, B, "bois_andouiller" + suf, M0, M0 + t * 0.85, 0.24, "bois_cerf")
                P = Q
        sides(bois)
        FACE.box(m, B, "bandeau_feuilles", (0.95, b, -2.9), (1.55, b + 0.3, 2.9), "feuilles")

    def frontal_cristal(self):
        b = B_TOP[1]
        self.oct_face("cristal_serti", 2.9, b, b + 0.2, 0.7, "edge")
        FACE.box(self.m, "Skull", "glow_cristal_front", (2.58, b + 0.15, -0.32), (3.22, b + 1.4, 0.32), "cristal",
                 normal_spin=45.0)

    def frontal_lunettes(self):
        """Lunettes de laiton relevées sur le front, reliées par une bride (ingénieur)."""
        m, B, b = self.m, "Skull", B_TOP[1]

        def lun(sg, suf):
            z0, z1 = zr(sg, 0.35, 2.15)
            FACE.box(m, B, "lunette" + suf, (1.3, b, z0), (3.1, b + 0.45, z1), {"all": "laiton", "up": "verre"})
        sides(lun)
        FACE.box(m, B, "lunettes_bride", (1.9, b, -3.3), (2.5, b + 0.15, 3.3), "leather")
        FACE.box(m, B, "engrenage_front", (5.0, b, -0.8), (6.6, b + 0.1, 0.8), {"all": None, "up": "engrenage"})

    def frontal_event(self):
        m, B, b = self.m, "Skull", B_TOP[1]
        FACE.box(m, B, "frontal_plaque", (1.8, b, -1.25), (3.9, b + 0.15, 1.25), "edge")
        FACE.box(m, B, "glow_event_front", (2.1, b + 0.15, -0.9), (3.6, b + 0.2, 0.9), {"all": None, "up": "grille"})

    def frontal_plumes(self):
        m, B, b = self.m, "Skull", B_TOP[1]

        def plume(sg, suf):
            z0, z1 = zr(sg, Z_JOUE[1] + 0.02, Z_JOUE[1] + 0.12)
            FACE.box(m, B, "plume" + suf, (1.0, -1.2, z0), (2.4, 1.6, z1), {"all": None, out_face(sg): "plume",
                                                                           in_face(sg): "plume"}, spin=-25.0)
        sides(plume)
        self.oct_face("pierre_front", 2.9, b, b + 0.2, 0.85, "pierre")
        FACE.box(m, B, "medaillon_front", (2.15, b + 0.2, -0.75), (3.65, b + 0.25, 0.75),
                 {"all": None, "up": "medaillon"})

    def frontal_boussole(self):
        b = B_TOP[1]
        self.oct_face("boussole_cercle", 2.9, b, b + 0.15, 1.0, "gold")
        FACE.box(self.m, "Skull", "boussole", (2.0, b + 0.15, -0.9), (3.8, b + 0.2, 0.9),
                 {"all": None, "up": "boussole"})

    def frontal_cornes(self):
        """Cornes d'os vers l'arrière depuis les tempes (chasseur de dragons)."""
        m, B = self.m, "Skull"

        def corne(sg, suf):
            start = FACE.p(0.6, -0.9, 4.6 * sg)        # hors du balayage des oreilles (|z| <= 4,25)
            for k, (deg, ln, w) in enumerate(((60.0, 1.7, 0.8), (35.0, 1.4, 0.6), (15.0, 1.1, 0.4))):
                fr = Frame(start, deg)
                fr.box(m, B, "corne%d%s" % (k, suf), (-0.15, -w / 2, -w / 2), (ln, w / 2, w / 2), "os")
                start = fr.p(ln - 0.15, 0.0, 0.0)
        sides(corne)

    # ------------------------------------------------------------ assemblage
    def build(self):
        self.tete()
        self.cou()
        self.epaules()
        self.flancs()
        self.tapis()
        self.selle()
        self.croupe()
        if self.th.get("yeux"):
            self.yeux_glow(self.th["yeux"])
        if self.th.get("sabots"):
            self.sabots_glow()
        return self

    def save(self):
        aid = self.aid
        png = os.path.join(cl.ASSETS, "textures/entity/caravane_armure_%s.png" % aid)
        self.atlas.save(png)
        path = os.path.join(cl.ASSETS, "models/entity/caravane_armure_%s.bbmodel" % aid)
        self.m.save(path)
        bb = os.path.join(cl.ROOT, "blockbench/caravane_armure_%s.bbmodel" % aid)
        shutil.copyfile(path, bb)
        return self.m.count()

    def quads(self):
        return sum(1 for e in self.m.elements for f in e["faces"].values() if f["texture"] is not None)

    # ------------------------------------------------------------ lueurs de thème
    SABOTS = {"HoofFrontLeft": (-11.25, -7.75, -5.5, -2.0), "HoofFrontRight": (-11.25, -7.75, 2.0, 5.5),
              "HoofBackLeft": (11.25, 14.75, -5.25, -1.75), "HooftBackRight": (11.25, 14.75, 1.75, 5.25)}
    NOM_JAMBE = {"HoofFrontLeft": "av_g", "HoofFrontRight": "av_d", "HoofBackLeft": "ar_g", "HooftBackRight": "ar_d"}

    def sabots_glow(self, y=(0.05, 0.6), c=0.08, t=0.2):
        """Cerclage lumineux des sabots (devant et côtés : l'arrière du sabot frôle le canon quand il se plie)."""
        m = self.m
        for bone, (x0, x1, z0, z1) in self.SABOTS.items():
            self.groupe(bone)
            n = self.NOM_JAMBE[bone]
            X0, X1, Z0, Z1 = x0 - c, x1 + c, z0 - c, z1 + c
            m.cube(bone, "glow_sabot_devant_" + n, (X0 - t, y[0], Z0 - t), (X0, y[1], Z1 + t), "glow")
            m.cube(bone, "glow_sabot_gauche_" + n, (X0, y[0], Z0 - t), (X1 - 0.6, y[1], Z0), "glow")
            m.cube(bone, "glow_sabot_droite_" + n, (X0, y[0], Z1), (X1 - 0.6, y[1], Z1 + t), "glow")

    def yeux_glow(self, taille=1.0):
        """Yeux lumineux : décalques émissifs dans les trous de la testière ou du chanfrein (os Skull)."""
        m = self.m
        d = (1.0 - taille) / 2

        def oeil(sg, suf):
            z0, z1 = zr(sg, 4.52, 4.57)                 # juste sous la joue (4,6) : le visage va jusqu'à 4,5
            FACE.box(m, "Skull", "glow_oeil" + suf, (2.35 + d, -2.6 + d, z0), (3.15 - d, -1.6 - d, z1),
                     {"all": None, out_face(sg): "glow"})
        sides(oeil)


def main():
    ids = sys.argv[1:] or list(THEMES)
    for aid in ids:
        a = Armure(aid).build()
        n = a.save()
        print("caravane_armure_%s : %d cubes, %d quads, texture %dx%d" % (aid, n, a.quads(), a.atlas.w, a.atlas.h))


if __name__ == "__main__":
    main()
