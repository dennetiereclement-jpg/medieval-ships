"""#9 chameau_vapeur : chameau à vapeur, une place, porteur de lanternes (équipe A2, 1.50.0).

D'après la case 09 de la planche : chameau brun moyen au long cou recourbé en C ; tête carrée, licol de cuir sombre à
rivets de bronze, oeil sombre à reflet dans un cadre de cuir, petites oreilles ; une lanterne à quatre vitres
lumineuses pend sous le museau au bout d'une chaînette (lantern_1) ; grand caparaçon d'acier bruni gris-brun,
bordé de bronze, avec un engrenage doré sur chaque flanc et des sangles à boucles ; chaîne dorée drapée sur le
poitrail ; selle et pile de bagages (rouleaux, sacs) avec un tuyau gris à l'avant gauche (smoke_0) ; sacoches à
l'arrière ; hautes pattes fauves à bandes sombres, sabots larges ; petite queue. Il tire le chariot bâché : hitch_0
au poitrail. Une seconde lanterne (lantern_2) pend à une potence au flanc droit, hors de la silhouette de la case
(la planche n'en montre qu'une, le brief en demande plusieurs).

1.50.3 (équipe V2) : proportions calées sur la silhouette de la case (rond_v2.py, IoU au même angle) : pattes plus
longues, plus épaisses et écartées aux coins du caparaçon, cou épais en tube coudé, tête relevée, lanterne plus haute,
bagages avant relevés, croupe sans potence. Passe 2 : cou en U profond en cinq tronçons coniques (base vers l'avant et
vers le bas, creux sous la tête au niveau de la lanterne), tête plus petite au museau long qui descend, lèvre pendante,
arcade et licol ; bosse ronde visible entre les sacs ; flancs du caparaçon bombés en trois plaques inclinées.
Passe 3 : cou épais ancré sur toute la face avant du poitrail, qui monte en s'affinant jusqu'à la tête ; bord avant
convexe, bord arrière concave (parenthèse vue de profil), huit tronçons sur une ligne médiane lissée.

1.51 (V2) : pattes refaites, pivots au centre des articulations (leg_* : épaule ou hanche ; leg_*_low : centre du genou
devant, du jarret derrière) : haut de patte conique, rotule ronde et sombre sur le pivot, cal rêche en saillie, canon,
boulet, pied large à deux doigts (fente, ongles sombres) sur un coussinet plat. Peint à la main (peintre « peint » de
rond_v2.py) ; métal propre, laiton à reflet. Bas du cou reculé, haut du cou plus épais, tête plus haute et plus en
avant, museau moins tombant, lanterne plus basse, tuyau et sacoches plus courts (silhouette de la case 09).

1.52 (V2) : pattes un peu plus épaisses d'avant en arrière ; la rotule devient un tambour octogonal régulier centré sur
le pivot de leg_*_low (cal rêche peint sur sa face avant au genou, arrière au jarret), le haut de patte descend dedans
et le canon s'affine vers elle : plus aucune fente entre leg_* et leg_*_low au repos, genou ±45°, foulée et saut
(rendu.fentes). Bosse et lanterne gardées : elles suivent déjà la case.
"""
import math
import montlib
from roues import roue
import rond_v2 as R

ID = "chameau_vapeur"

MATS = {
    # pelage brun moyen, deux tons proches ; harnois d'acier bruni et de cuir (case 09)
    "fur": ("fur", dict(base="a87a4a", spots=[("966a3e", 0.22, 2, 4), ("b48654", 0.10, 2, 3)])),
    "fur_shade": ("fur", dict(base="8e6640", spots=[("7c5836", 0.20, 2, 3)])),
    "fur_dark": ("fur", dict(base="503622", spots=[("442e1c", 0.18, 2, 3)])),
    "fur_leg": ("fur", dict(base="8c663e", spots=[("7a5838", 0.20, 2, 4)])),
    "hoof": ("plain", dict(base="4c3a2c")),
    "nose_dark": ("plain", dict(base="3a2a1c", noise=2)),
    # 1.54 (mâchoires) : intérieur de la bouche (« flesh » : de la chair pour --verif, palais et gueule plient à la charnière)
    "flesh_mouth": ("plain", dict(base="4a1c18", noise=2)),
    "flesh_tongue": ("plain", dict(base="8a3c34", noise=3)),
    # (1.54, A2f) reflet de l'oeil lumineux
    "glow_shine": ("glow", dict(hot="f6f0e2", warm="dcd4c4")),
    "halter": ("leather", dict(base="4e301c", stitch=False)),
    "caparison": ("metal", dict(base="584c40", spots=[("4c4238", 0.14, 2, 3), ("64503c", 0.08, 2, 3)])),
    "caparison_dark": ("metal", dict(base="3c342c", rivets=False)),
    "saddle": ("leather", dict(base="7e3a20", stitch_col="c08a50")),
    "pack": ("leather", dict(base="6e4024", stitch_col="b08050")),
    "pack_dark": ("leather", dict(base="4e2e1a", stitch_col="9a7048")),
}
# 1.51 (V2) : peint à la main (peintre « peint » de rond_v2.py, comme la tête de l'ours 1.50.9) : palettes de 5 tons
# (9 demi-tons) autour des couleurs de la case 09, taches douces, traits de poil, liseré clair en haut des faces, plus
# sombre en bas et vers l'arrière ; métal propre, laiton à reflet
MATS.update({
    "fur": R.peint(R.palette("a27442"), arriere=0.9),
    "fur_shade": R.peint(R.palette("8a6038"), arriere=0.7),
    "fur_dark": R.peint(R.palette("543a24"), poils=1 / 60.0),
    # (1.53, A2) museau et lèvres fauve clair : sur la photo, le bout du museau est nettement plus clair que la tête
    "fur_muzzle": R.peint(R.palette("d2a068"), arriere=0.9),
    "fur_muzzle_shade": R.peint(R.palette("b08458"), arriere=0.7),
    # pattes : fauve plus gris que le cou ; genoux et jarrets calleux sombres et rêches ; pieds à deux doigts, coussinet
    "fur_leg": R.peint(R.palette("7c5c3a"), cellule=6, tache=0.4),
    "fur_knee": R.peint(R.palette("4a3626"), cellule=4, tache=0.6, grain=0.6, poils=1 / 30.0),
    "fur_callus": R.peint(R.palette("34261c"), cellule=3, tache=0.8, grain=0.9, poils=0, biseau=0.6),
    "fur_toe": R.peint(R.palette("745638"), cellule=5, tache=0.35, poils=0),
    "paw_sole": R.peint(R.palette("4c4036", chaud=0.0), cellule=4, tache=0.4, poils=0, grad=0.4),
    "hoof": R.peint(R.palette("3a2e26", chaud=0.0), poils=0, tache=0.2, grad=0.5),
    "nose_dark": R.peint(R.palette("3a2a1c"), poils=0, tache=0.3),
    "halter": R.peint(R.palette("54331e"), poils=0, tache=0.3, grain=0.4),
    # acier bruni propre (caparaçon) : gris chaud, liseré clair, sans rivets ni rayures
    "caparison": R.peint(R.palette("5e544a", chaud=0.01), eclats=0.004, **R.METAL),
    "caparison_dark": R.peint(R.palette("403830", chaud=0.0), **R.METAL),
    "steel": R.peint(R.palette("7c766e", chaud=0.0), eclats=0.01, **R.METAL),
    "steel_dark": R.peint(R.palette("4e4a45", chaud=0.0), **R.METAL),
    # laiton, or et bronze à reflet : arête haute au ton le plus clair, éclats
    "brass": R.peint(["f0d27e", "d4aa50", "b48a36", "8c6828", "62481a"], R.LAITON, eclats=0.03, **R.METAL),
    "gold": R.peint(["f8dc84", "e2b452", "c08e30", "966c22", "6a4c16"], R.LAITON, eclats=0.03, **R.METAL),
    "bronze": R.peint(["c88e52", "a8703a", "8a5a2c", "6a4420", "4c3016"], R.LAITON, eclats=0.02, **R.METAL),
})
# 1.50.3 (V2, passe 4) : cou lissé : un ton par tronçon, du pelage du poitrail (en bas) au ton plus sombre sous la tête
# (en haut), en huit pas réguliers, sans dégradé vertical ni arête sombre. 1.51 (V2) : peint (taches, traits de poil,
# devant plus clair, arrière plus sombre), toujours sans liseré ni dégradé vertical : les tronçons se raccordent
NC = 8
# (1.53, A2) matières du museau et de la mâchoire ; collier : demi-largeur, bas, avant et arrière
MUZ, MUZ_B = "fur_muzzle", "fur_muzzle_shade"
# 1.54 (mâchoires) : pivot de jaw à la charnière, bajoues sur la charnière, intérieur de bouche (False : comme en 1.53)
MACHOIRES = True
# (1.54, A2l) mâchoire au repos, en degrés sous l'horizontale (cubes seulement, pivot inchangé ; 20 en 1.54.14)
JR_REPOS = 10.0
# (1.54, A2f) point de reflet lumineux sur les yeux (False : comme en 1.53)
REFLETS = True
# (1.54, A2g) les deux lanternes se balancent : chacune dans un os swing_<n> (même numéro que la lanterne), pivot au
# crochet, un peu au-dessus du haut du premier maillon (docs/MONTURES.md : tous les cubes sous le pivot). Celle de la
# selle pend au bout d'une potence plus longue, au large de l'engrenage et du caparaçon (False : comme en 1.54)
BALANCE = True
PIV_DY = 0.25         # pivot au-dessus du haut de la chaînette (dans l'anneau du museau, dans le crochet de la potence)
LX2_B = 12.6          # bout de la potence de la selle (11 en 1.54 : la lanterne entrait dans l'engrenage dès 15°)
LY2_B = 22.8          # bas du crochet (22,4 en 1.54) : la lanterne pend 0,4 px plus haut, au-dessus du brancard du chariot bâché
LZ1_B = -30.5         # anneau du museau (-29,5 en 1.54) : 1 px plus en avant, au large de la mâchoire et du cou quand la tête bouge
CX, CY, CZ = 3.25, 34.0, (-20.3, -12.2)
# 1.54 (A2i, revue V2i des captures 1.54.2) :
# - en jeu, la vapeur du tuyau, au pied du cou, passait devant le cou et la tête : tuyau et smoke_0 reculés derrière la
#   selle, sur le haut du caparaçon, à gauche de la bosse (x, z ; None : à l'avant gauche, comme avant) ;
# - lanterne du museau trop grosse (60 % de la largeur de la tête) et noire le jour : son corps est réduit autour de son
#   haut (LANTERNE_K ; la chaînette et le pivot ne changent pas), croix des vitres plus fines (CROIX_W, px une fois
#   réduite ; 0,5 avant), cadre de bronze (CADRE ; "iron" : comme avant), pour les deux lanternes ;
# - pattes fines à genouillères : canon plus épais (PATTE_K, fûts 6,7 -> 8,5 px), rotule et boulet ramenés à la
#   largeur du fût plus 2 x GENOU_MARGE (None : tailles d'avant). Le haut de patte (CUISSE_K) est presque tout entier
#   sous le caparaçon et dans la rotule : plus épais, il entrait dans le tronc aux pattes ±35°. Pieds, pivots et
#   sabots inchangés.
FUMEE_AR = (-5.0, 13.0)
LANTERNE_K = 0.75
CROIX_W = 0.25
CADRE = "bronze"
# canon : largeur (x), profondeur (z), devant et derrière. La rotule plus large touchait le bas du caparaçon au roulis
# du corps de 6° (0,68 à 0,71 px avec le canon x 1,27 et la rotule 0,5 px plus large) : canon x 1,12 devant, x 1,2
# derrière, rotule à sa largeur. De profil, canon et rotule gardent leur profondeur : plus profond, le canon dépassait
# de la rotule au pli (fond visible au saut)
PATTE_K = {"f": (1.12, 1.0), "b": (1.2, 1.0)}
CUISSE_K = 1.0
GENOU_MARGE = {"f": 0.0, "b": 0.0}
MATS.update({"fur_cou%d" % i: R.peint(R.palette(R.degrade("a87a4a", "926a42", i / (NC - 1))), grad=0, biseau=0,
                                      tache=0.35, tons={"north": 1.7, "west": 2.0, "east": 2.0, "south": 2.4, "up": 2.0,
                                                        "down": 2.0})
             for i in range(NC)})


def lantern(m, bone, name, top, w, h, croix=0.5):
    """Lanterne : coeur lumineux, toit et fond de fer, montants aux coins et croix de fer sur chaque face (4 vitres).
    (1.54, A2i) cadre et croix en CADRE ; croix : largeur des barres de la croix (px)."""
    cx, cy, cz = top
    hw = w / 2
    cw = croix / 2
    m.box(bone, name + "_feu", (cx - hw + 0.25, cy - h + 0.2, cz - hw + 0.25), (cx + hw - 0.25, cy - 0.2, cz + hw - 0.25), "glow")
    m.box(bone, name + "_toit", (cx - hw - 0.3, cy, cz - hw - 0.3), (cx + hw + 0.3, cy + 0.8, cz + hw + 0.3), CADRE)
    m.box(bone, name + "_toit2", (cx - hw + 0.6, cy + 0.8, cz - hw + 0.6), (cx + hw - 0.6, cy + 1.3, cz + hw - 0.6), "bronze")
    m.box(bone, name + "_fond", (cx - hw - 0.2, cy - h - 0.6, cz - hw - 0.2), (cx + hw + 0.2, cy - h, cz + hw + 0.2), CADRE)
    for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x, z = cx + dx * hw, cz + dz * hw
        m.box(bone, "%s_montant%d" % (name, i), (x - 0.35, cy - h, z - 0.35), (x + 0.35, cy, z + 0.35), CADRE)
    for f, sz in (("av", -1), ("ar", 1)):
        z = cz + sz * hw
        m.box(bone, "%s_croix_v_%s" % (name, f), (cx - cw, cy - h, z - 0.12), (cx + cw, cy, z + 0.12), CADRE)
        m.box(bone, "%s_croix_h_%s" % (name, f), (cx - hw, cy - h / 2 - cw, z - 0.12), (cx + hw, cy - h / 2 + cw, z + 0.12), CADRE)
    for f, sx in (("g", -1), ("d", 1)):
        x = cx + sx * hw
        m.box(bone, "%s_croix_v_%s" % (name, f), (x - 0.12, cy - h, cz - cw), (x + 0.12, cy, cz + cw), CADRE)
        m.box(bone, "%s_croix_h_%s" % (name, f), (x - 0.12, cy - h / 2 - cw, cz - hw), (x + 0.12, cy - h / 2 + cw, cz + hw), CADRE)


# 1.51 (V2) : pattes de chameau lisibles (case 09 et anatomie) : pivots au centre des articulations (leg_* : épaule ou
# hanche, dans le corps ; leg_*_low : genou devant, jarret derrière, au centre de la rotule), pieds à plat au sol.
# Les pattes restent aux coins du caparaçon (écart des pieds mesuré sur la case, 1.50.3).
# 1.52 (V2) : pattes plus épaisses d'avant en arrière (case 09) ; rotule en tambour octogonal régulier centré sur le
# genou, de rayon TAMBOUR, au moins aussi large que le haut de patte près du genou et que le canon qui s'affine vers lui :
# aucune fente entre leg_* et leg_*_low au repos, genou ±45°, foulée et saut (rendu.fentes). Le haut de patte descend
# de SOUS_GENOU sous le pivot, caché dans le tambour : quand le bas de patte tourne, il n'y a pas de jour à l'arrière.
PATTES = {
    # fb : (x, z, épaule/hanche y, genou/jarret y, haut du membre y, rayons (x, z) du haut de patte en bas / en haut)
    "f": (4.6, -9.2, 15.0, 9.4, 16.6, (2.0, 2.45), (1.45, 2.8)),
    "b": (4.3, 12.2, 15.6, 9.9, 17.6, (2.05, 2.55), (2.15, 3.2)),
}
TAMBOUR = {"f": 2.65, "b": 2.75}
SOUS_GENOU = {"f": 1.3, "b": 1.3}


# (1.53, A2c) chaîne du poitrail : grosseur des maillons, pas (longueur d'un maillon / place qu'il occupe) et points de
# la guirlande (portée par le cou, devant hitch_0 = (0, 15, -15,2) qui reste dans le cou ; attaches assez en avant pour
# que le cou tourné à 25° ne les pousse pas dans le tronc)
CH_T, CH_PAS = 1.6, 1.0
CH_PTS = [(-4.5, 18.6, -15.6), (-4.6, 15.0, -16.9), (-2.6, 12.8, -17.2), (0.0, 12.4, -17.3), (2.6, 12.8, -17.2),
          (4.6, 15.0, -16.9), (4.5, 18.6, -15.6)]


def patte(m, s, sx, fb):
    """Patte de chameau : haut de patte (avant-bras devant, jambe derrière) en tronçon conique qui entre sous le
    caparaçon ; rotule ronde et sombre au genou (devant) ou au jarret (derrière) : un tambour octogonal régulier centré
    sur le pivot de leg_*_low, cal rêche peint sur sa face avant (genou) ou arrière (jarret) ; canon long, plus fin vers
    la rotule ; boulet sombre ; pied large à deux doigts (fente au milieu, ongles sombres au bout) posé sur un coussinet
    plat plus large, à plat au sol."""
    xa, z, yh, yk, top, r0, r1 = PATTES[fb]
    x = sx * xa
    # (1.54, A2i) fûts plus épais (PATTE_K) ; sections moyennes (un seul étage) du haut de patte et du canon
    r0, r1 = tuple(v * CUISSE_K for v in r0), tuple(v * CUISSE_K for v in r1)
    kx, kz = PATTE_K[fb]
    c0, c1 = (2.05 * kx, 2.2 * kz), (1.85 * kx, 1.6 * kz)
    fut = [((a + b) / 2) for a, b in zip(r0, r1)], [((a + b) / 2) for a, b in zip(c0, c1)]
    nm = "%s%s" % (fb, s)
    L = "leg_" + nm
    m.bone(L, (x, yh, z), "root")
    R.troncon(m, L, "cuisse_" + nm, yk - SOUS_GENOU[fb], top, x, z, r0, r1, "fur_leg", n=1)
    Lo = L + "_low"
    m.bone(Lo, (x, yk, z), L)
    # rotule en tambour (axe x) : tournée avec le bas de patte, elle garde sa forme et remonte dans le haut de patte
    a, gx = TAMBOUR[fb], 2.15
    if GENOU_MARGE is not None:  # (1.54, A2i) rotule à la largeur du canon plus la marge, de chaque côté (en x : de
        # profil, elle garde son rayon, qui couvre le haut de patte au pli : sans quoi on voit le fond au saut)
        gx = fut[1][0] + GENOU_MARGE[fb]
    m.rbox(Lo, "genou_" + nm, (x - gx, yk - a, z - a), (x + gx, yk + a, z + a),
           {("north" if fb == "f" else "south"): "fur_callus", "all": "fur_knee"}, c=a * (2 - 2 ** 0.5), axis="x")
    # canon, plus fin que la rotule et le pied, qui s'affine vers la rotule ; boulet
    R.troncon(m, Lo, "canon_" + nm, 3.0, yk + 0.3, x, z, c0, c1, "fur_leg", n=1)
    bx, bz = (2.2, 2.3) if GENOU_MARGE is None else (fut[1][0] + GENOU_MARGE[fb], max(2.3, fut[1][1] + GENOU_MARGE[fb]))
    m.box(Lo, "boulet_" + nm, (x - bx, 2.1, z - bz), (x + bx, 3.2, z + bz), "fur_knee")
    # pied large : deux doigts arrondis devant (fente entre eux), ongles sombres, coussinet plat qui déborde
    for i, (t0, t1) in enumerate(((x - 3.1, x - 0.12), (x + 0.12, x + 3.1))):
        m.rbox(Lo, "doigt_%s%d" % (nm, i), (t0, 0.7, z - 3.6), (t1, 2.4, z + 2.3), "fur_toe", c=1.0, axis="y", corners="front")
        tc = (t0 + t1) / 2
        m.box(Lo, "ongle_%s%d" % (nm, i), (tc - 0.8, 0.7, z - 3.85), (tc + 0.8, 1.6, z - 3.4), "hoof")
    m.box(Lo, "fente_" + nm, (x - 0.12, 0.9, z - 3.5), (x + 0.12, 2.2, z - 1.2), "hoof")
    m.rbox(Lo, "coussinet_" + nm, (x - 3.35, 0.0, z - 3.8), (x + 3.35, 0.75, z + 2.7), "paw_sole", c=1.4, axis="y")


# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : corps S 1,58, tête S 1,23, selle L 1,35 S 0,73 ; métal instable, pas appliqué
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : corps S 1,33 ;
# gains précédents multipliés par : corps S × 1,165
GAINS_JEU = {"corps": (1.0, 1.503), "tete": (1.0, 1.115), "selle": (1.175, 0.865)}

def build():
    # 1.50.3 (équipe V2, reprise du chameau) : silhouette calée sur la case 09 (rond_v2.py) ; dos relevé de 2 px et
    # pattes plus longues (le dos est à 59 % de la hauteur sur la case), cou en U profond qui porte la tête plus haut et
    # plus en avant, tête plus grosse, lanterne plus grande et plus basse ; masses en ellipse et caparaçon bombé
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.9)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 18, 0), "root")
    B = "body"
    UP = 2.0   # le corps monte de 2 px (pattes plus longues) ; la place suit (seat_0 + 2 px)
    # ------------------------------------------------------------------ tronc en ellipse, bosse, caparaçon bombé
    R.tranches(m, B, "tronc", "z", -13.0, 17.4, 0, 19.4, 6.3, 4.9, "fur", n=5, p=2.6, plancher=0.62, c=0.34)
    # 1.50.3 (V2, passe 2) : bosse ronde qui sort du caparaçon derrière la selle, entre les sacs (case 09)
    R.tranches(m, B, "bosse", "z", 1.0, 14.6, 0, 23.0, 4.7, 5.4, "fur", n=5, p=2.2, plancher=0.55, c=0.45, corners="top")
    m.bone("hitch_0", (0, 15, -15.2), B)
    m.rbox(B, "caparacon_dessus", (-6.6, 23.4, -7.4), (6.6, 24.4, 15.0), "caparison", c=0.45, axis="z", corners="top")
    for s, sx in (("l", -1), ("r", 1)):
        xo = sx * 6.85
        # flanc bombé : bande haute rentrée vers le dos, bande du milieu droite, jupe rentrée vers le ventre
        # 1.50.3 (V2, passe 2) : flanc bombé en trois plaques (0°, 10°, 28°) qui rentrent de plus en plus vers le dos
        xh = xo - sx * 3.2 * 0.1736
        m.box(B, "caparacon_haut_" + s, (xh - 0.4, 21.5, -10.4), (xh + 0.4, 24.1, 14.6), "caparison",
              rot=(0, 0, 28 * sx), origin=(xh, 21.5, 2.0))
        m.box(B, "caparacon_mi_" + s, (xo - 0.4, 18.4, -12.0), (xo + 0.4, 21.7, 15.2), "caparison",
              rot=(0, 0, 10 * sx), origin=(xo, 18.4, 2.0))
        m.box(B, "caparacon_" + s, (xo - 0.4, 14.4, -12.4), (xo + 0.4, 18.6, 15.4), "caparison")
        m.box(B, "caparacon_bas_" + s, (xo - 0.4, 12.6, -12.0), (xo + 0.4, 14.6, 15.0), "caparison",
              rot=(0, 0, 16 * sx), origin=(xo, 14.6, 2.0))
        xb = sx * (6.85 + 2.0 * 0.2756)
        m.box(B, "caparacon_bord_" + s, (xb - 0.35, 12.1, -12.4), (xb + 0.35, 12.9, 15.4), "bronze")
        # avant du caparaçon : pan tourné vers le poitrail, au-dessus des cuisses (elles passent dessous en marchant)
        m.box(B, "caparacon_coin_" + s, (sx * 5.6 - 0.4, 18.4, -13.4), (sx * 5.6 + 0.4, 23.0, -11.2), "caparison",
              rot=(0, -40 * sx, 0), origin=(sx * 5.6, 20.7, -12.3))
        for i, z in enumerate((2.0, 9.0)):
            m.box(B, "sangle_%s%d" % (s, i), (min(sx * 7.25, sx * 7.6), 14.2, z), (max(sx * 7.25, sx * 7.6), 19.6, z + 1.2), "halter")
            m.box(B, "sangle_boucle_%s%d" % (s, i), (min(sx * 7.6, sx * 7.9), 15.6, z - 0.2), (max(sx * 7.6, sx * 7.9), 17.2, z + 1.4), "brass")
        # engrenage doré sur le flanc (pivot inchangé)
        g = "gear_x_" + ("1" if s == "l" else "2")
        gx = sx * 7.7
        m.bone(g, (gx, 16.6, -3.0), B)
        # (1.53, A2) roues.roue : jante aux segments tangents (montlib.gear d'axe x les tournait en rayons), mêmes réglages ;
        # dents rentrées de 0,1 px de plus : bien tournées, leurs coins touchaient le bord du caparaçon (engrenage à 33°)
        roue(m, g, "engrenage_" + s, (gx, 16.6, -3.0), 3.2, ring=1.2, thick=0.8, dent=(1.2, 1.15), mat="gold", croix="wood_dark",
             n=16, dents=8, entre=True, moyeu=1.088, retrait=0.25)
        m.box(g, "engrenage_centre_" + s, (min(gx, gx + sx * 0.7), 16.1, -3.5), (max(gx, gx + sx * 0.7), 17.1, -2.5), "brass")
        # sacoches arrière arrondies, à rabat
        xi2, xo2 = sx * 7.2, sx * 9.0
        m.rbox(B, "sacoche_" + s, (min(xi2, xo2), 14.4, 8.6), (max(xi2, xo2), 21.4, 12.8), "pack", c=0.7, axis="x")
        m.box(B, "sacoche_rabat_" + s, (min(xo2, xo2 + sx * 0.4), 18.0, 9.0), (max(xo2, xo2 + sx * 0.4), 21.2, 12.4), "pack_dark")
        m.box(B, "sacoche_boucle_" + s, (min(xo2 + sx * 0.4, xo2 + sx * 0.7), 17.2, 10.4), (max(xo2 + sx * 0.4, xo2 + sx * 0.7), 18.6, 11.6), "brass")
    # (la chaîne dorée du poitrail est portée par le cou, plus bas : elle suit ses mouvements)
    # tuyau de vapeur gris à l'avant gauche (repère smoke_0 inchangé)
    px, pz, dy = -7.6, -12.6, 0.0
    if FUMEE_AR:  # (1.54, A2i) derrière la selle : pied posé dans le haut du caparaçon (y 23,4 à 24,4)
        (px, pz), dy = FUMEE_AR, 2.0
    m.box(B, "tuyau_pied", (px - 1.3, 21.4 + dy, pz - 1.3), (px + 1.3, 23.0 + dy, pz + 1.3), "bronze")
    # 1.51 (V2) : tuyau 1,2 px plus court (case 09)
    R.troncon(m, B, "tuyau", 23.0 + dy, 31.4 + dy, px, pz, (0.95, 0.95), (0.85, 0.85), "steel", n=2)
    m.box(B, "tuyau_bague", (px - 1.1, 27.4 + dy, pz - 1.1), (px + 1.1, 28.0 + dy, pz + 1.1), "brass")
    m.box(B, "tuyau_bouche", (px - 1.15, 31.4 + dy, pz - 1.15), (px + 1.15, 32.2 + dy, pz + 1.15), "steel_dark")
    # repère de fumée à la bouche du tuyau, rallongé comme sur la case (3,4 px plus haut)
    m.bone("smoke_0", (px, 32.2 + dy, pz), B)
    # bidon d'acier couché et sac de cuir à l'avant gauche des bagages, hors des jambes du cavalier (case 09)
    m.rbox(B, "sac_avant_l", (-9.6, 22.6, -9.8), (-7.3, 28.8, -4.4), "pack", c=0.8, axis="z", corners="top")
    m.box(B, "sac_avant_sangle_l", (-9.8, 22.6, -7.6), (-7.2, 29.0, -6.8), "halter")
    m.rbox(B, "coffre_avant_l", (-9.9, 28.8, -9.8), (-7.5, 31.4, -4.6), "steel", c=0.7, axis="x", corners="top")
    for i, z in enumerate((-9.2, -5.8)):
        m.box(B, "coffre_cercle_l%d" % i, (-10.05, 28.65, z), (-7.35, 31.2, z + 0.6), "brass")
    m.box(B, "coffre_serrure_l", (-10.15, 29.6, -7.6), (-9.9, 30.6, -6.8), "brass")
    m.rbox(B, "sac_avant_r", (7.3, 22.6, -9.6), (9.2, 27.0, -4.8), "pack_dark", c=0.8, axis="z", corners="top")
    # ------------------------------------------------------------------ selle, bagages arrondis, potence
    m.bone("saddle", (0, 22, 2), B)
    S = "saddle"
    with m.offset((0, UP, 0), pivots=False):
        m.rbox(S, "tapis", (-5.6, 22.0, -4.8), (5.6, 23.4, 4.8), "saddle", c=0.5, axis="z", corners="top")
        m.rbox(S, "siege", (-4.4, 23.4, -3.6), (4.4, 24.6, 3.0), "saddle", c=0.5, axis="z", corners="top")
        m.box(S, "siege_creux", (-3.4, 24.6, -2.8), (3.4, 24.75, 2.4), "leather_dark")
        R.troncon(m, S, "pommeau", 24.6, 26.8, 0, -4.4, (0.8, 0.7), (0.7, 0.6), "leather_dark", n=1)
        m.box(S, "pommeau_cap", (-1.0, 26.6, -5.2), (1.0, 27.1, -3.6), "brass")
        m.rbox(S, "troussequin", (-4.4, 24.6, 3.0), (4.4, 26.0, 4.2), "leather_dark", c=0.5, axis="z", corners="top")
        for s, sx in (("l", -1), ("r", 1)):
            m.box(S, "quartier_" + s, (min(sx * 7.3, sx * 7.8), 15.8, 4.4), (max(sx * 7.3, sx * 7.8), 22.4, 10.0), "saddle")
            m.box(S, "quartier_bord_" + s, (min(sx * 7.3, sx * 7.9), 15.4, 4.3), (max(sx * 7.3, sx * 7.9), 16.0, 10.1), "leather_dark")
            m.box(S, "quartier_clou_" + s, (min(sx * 7.8, sx * 8.1), 18.6, 6.7), (max(sx * 7.8, sx * 8.1), 19.6, 7.7), "brass")
    # 1.50.3 (V2, passe 2) : bagages de part et d'autre de la bosse, qui reste visible entre eux ; rouleau sur la croupe
    for s_, sx in (("l", -1), ("r", 1)):
        xi, xo3 = sx * 4.3, sx * 7.7
        m.rbox(S, "sac_" + s_, (min(xi, xo3), 23.6, 5.0), (max(xi, xo3), 27.0, 11.0), "pack" if sx < 0 else "pack_dark", c=1.0,
               axis="z", corners="top")
        m.box(S, "sac_sangle_" + s_, (min(xi, xo3) - 0.1, 23.6, 7.4), (max(xi, xo3) + 0.1, 27.1, 8.2), "halter")
        m.box(S, "sac_boucle_" + s_, (min(xo3, xo3 + sx * 0.3), 24.8, 7.2), (max(xo3, xo3 + sx * 0.3), 26.0, 8.4), "brass")
    m.roll(S, "rouleau_rouge", (-6.0, 28.2, 8.0), 6.0, 1.2, axis="z", mat="roll_red", straps=2)
    m.rbox(S, "coffret", (4.6, 27.0, 6.0), (7.4, 28.4, 9.6), "steel", c=0.5, axis="z", corners="top")
    m.bone("seat_0", (0, 24.8 + UP, 0.0), S)
    # 1.50.3 (V2) : la case n'a pas de lanterne arrière ; la seconde lanterne (lantern_2, exigée par le brief) pend
    # au flanc droit, sous une potence fixée au quartier de selle, derrière la jambe du cavalier : elle ne sort plus
    # de la silhouette de la case (pivot déplacé du haut de la croupe au flanc droit)
    LX2, LY2, LZ2 = LX2_B if BALANCE else 11.0, LY2_B if BALANCE else 22.4, 3.0
    m.box(S, "potence_pied", (7.2, 21.4, LZ2 - 0.6), (7.8, 24.4, LZ2 + 0.6), "iron")
    m.box(S, "potence", (7.8, 23.4, LZ2 - 0.3), (LX2 + 0.3, 24.0, LZ2 + 0.3), "iron")
    m.box(S, "potence_crochet", (LX2 - 0.3, LY2, LZ2 - 0.3), (LX2 + 0.3, 23.4, LZ2 + 0.3), "iron")
    if BALANCE:
        m.bone("swing_2", (LX2, LY2 + PIV_DY, LZ2), S)
        m.bone("lantern_2", (LX2, LY2 + PIV_DY, LZ2), "swing_2")
    else:
        m.bone("lantern_2", (LX2, LY2, LZ2), S)
    m.chain("lantern_2", "chainette_2", (LX2, LY2, LZ2), (LX2, LY2 - 0.7, LZ2), links=1, mat="iron", size=0.7)
    lantern(m, "lantern_2", "lanterne_2", (LX2, LY2 - 2.0, LZ2), 2.8, 3.2, croix=CROIX_W)
    # ------------------------------------------------------------------ long cou épais à la base, en parenthèse
    # 1.50.3 (V2, passe 3) : comme sur la case, le cou est épais à la base et s'ancre sur toute la face avant du
    # poitrail, du garrot au bas du poitrail ; il monte en s'affinant jusqu'à la tête. Bord avant convexe (il bombe
    # de la gorge au bas du poitrail), bord arrière concave (creux sombre devant les paquets) : une parenthèse vue de
    # profil, la tête en haut et en avant au-dessus d'une base large. Ligne médiane lissée en huit tronçons tournés peu
    # à peu, de plus en plus fins (base de 11 px d'avant en arrière, 6 px sous la tête), sans coude ni marche ; la base est basse et en avant, hors des
    # jambes du cavalier, et s'arrête net sous le poitrail. Pivot du cou au centre de la base.
    m.bone("neck", (0, 18.0, -14.2), B)
    N = "neck"
    # 1.51 (V2) : bas du cou un peu reculé, haut du cou plus épais vers l'arrière (silhouette de la case 09)
    cp, cs = R.courbe([(15.6, -13.4), (20.0, -14.7), (24.6, -15.3), (29.2, -15.7), (33.6, -16.3), (37.8, -16.2)],
                      [(8.2, 11.0), (7.9, 10.6), (7.4, 9.4), (6.8, 8.2), (6.2, 7.6), (5.6, 6.6)], 8)
    # 1.50.3 (V2, passe 4) : un ton par tronçon, du poitrail à la tête, sans strie (MATS « fur_cou* »)
    R.tube(m, N, "cou", cp, cs, "fur", mats=["fur_cou%d" % i for i in range(NC)], c=0.3, ext=0.12, ext_debut=0.0)
    # (1.53, A2) collier remonté du milieu du cou au haut du cou, juste sous la tête, comme la sangle sombre de la photo
    # (même jeu autour du cou qu'en 1.51)
    m.box(N, "collier", (-CX, CY, CZ[0]), (CX, CY + 1.4, CZ[1]), "halter")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_rivet_" + s, (min(sx * CX, sx * (CX + 0.4)), CY + 0.2, -17.3), (max(sx * CX, sx * (CX + 0.4)), CY + 1.2, -16.3),
              "bronze")
    # chaîne dorée en guirlande sous la base du cou, devant le poitrail (case 09), portée par le cou
    # (1.53, A2c) plus grosse, comme sur la photo : maillons de CH_T px (1 avant), guirlande plus basse (CH_PTS) ; le
    # nombre de maillons par segment suit sa longueur (maillons jointifs)
    for i in range(len(CH_PTS) - 1):
        p0, p1 = CH_PTS[i], CH_PTS[i + 1]
        lg = math.dist(p0, p1)
        m.chain(N, "chaine_poitrail%d" % i, p0, p1, links=max(2, round(lg / (CH_T * 1.4 * CH_PAS))), mat="gold", size=CH_T)
    # ------------------------------------------------------------------ tête plus petite (-15 %), museau long qui descend
    # 1.50.3 (V2, passe 2) : crâne arrondi, arcade au-dessus des yeux placés sur les côtés, museau allongé incliné vers
    # le bas, lèvre inférieure pendante, petites oreilles ; licol de cuir à rivets de bronze (case 09)
    # tête avancée au-dessus du haut du cou (décalage commun aux pivots de la tête, des oreilles, de la mâchoire et
    # de la lanterne)
    HD = (0.0, 0.0, 2.4)  # 1.51 (V2) : tête un peu plus haute et plus en avant (case 09)
    with m.offset(HD, pivots=True):
        m.bone("head", (0, 37.8, -19.6), N)
        H = "head"
        m.rbox(H, "crane", (-3.3, 38.6, -22.6), (3.3, 45.4, -16.0), "fur", c=1.4, corners="all", cb=0.9)
        m.rbox(H, "nuque", (-2.9, 39.2, -16.2), (2.9, 44.8, -15.0), "fur_shade", c=0.8, axis="x", corners=[(1, 1), (1, -1)])
        m.box(H, "arcade", (-3.5, 43.0, -22.3), (3.5, 43.8, -19.2), "fur_shade")
        MR = dict(rot=(-8, 0, 0), origin=(0, 40.9, -22.0))  # 1.51 (V2) : museau moins tombant (case 09)
        m.rbox(H, "museau", (-2.7, 38.8, -29.0), (2.7, 43.0, -21.8), MUZ, c=1.2, corners="top", cb=0.7, **MR)
        m.box(H, "muserolle", (-2.95, 38.6, -26.1), (2.95, 43.25, -25.0), "halter", **MR)
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "narine_" + s, (min(sx * 0.6, sx * 2.0), 41.0, -29.2), (max(sx * 0.6, sx * 2.0), 41.8, -28.95), "nose_dark", **MR)
            m.box(H, "oeil_cadre_" + s, (min(sx * 3.3, sx * 3.6), 40.6, -21.9), (max(sx * 3.3, sx * 3.6), 42.9, -18.9), "halter")
            m.box(H, "oeil_" + s, (min(sx * 3.6, sx * 3.75), 41.0, -21.3), (max(sx * 3.6, sx * 3.75), 42.4, -19.6), "eye_dark")
            if REFLETS:
                # (1.54, A2f) point de reflet lumineux en haut à l'avant de l'oeil : la nuit, en jeu, l'oeil était éteint
                m.box(H, "reflet_" + s, (min(sx * 3.75, sx * 3.81), 41.8, -21.3), (max(sx * 3.75, sx * 3.81), 42.4, -20.7), "glow_shine")
            m.box(H, "licol_joue_" + s, (min(sx * 3.3, sx * 3.55), 39.2, -24.4), (max(sx * 3.3, sx * 3.55), 40.2, -16.2), "halter")
            m.box(H, "licol_rivet_" + s, (min(sx * 3.55, sx * 3.95), 38.9, -17.8), (max(sx * 3.55, sx * 3.95), 40.5, -16.2), "bronze")
            m.box(H, "licol_rivet_av_" + s, (min(sx * 2.95, sx * 3.35), 38.6, -25.4), (max(sx * 2.95, sx * 3.35), 39.8, -24.2), "bronze")
        m.box(H, "frontal", (-3.55, 41.0, -17.4), (-3.3, 45.0, -16.4), "halter")
        m.box(H, "frontal_d", (3.3, 41.0, -17.4), (3.55, 45.0, -16.4), "halter")
        m.box(H, "frontal_dessus", (-3.55, 45.0, -17.4), (3.55, 45.6, -16.4), "halter")
        for s, sx in (("l", -1), ("r", 1)):
            e = "ear_" + s
            # petites oreilles au coin arrière du crâne
            m.bone(e, (sx * 2.6, 45.0, -15.8), H)
            m.box(e, "oreille_" + s, (min(sx * 1.9, sx * 3.5), 44.6, -16.4), (max(sx * 1.9, sx * 3.5), 46.0, -14.6), "fur_shade")
            m.box(e, "oreille_creux_" + s, (min(sx * 2.2, sx * 3.2), 44.9, -16.6), (max(sx * 2.2, sx * 3.2), 45.7, -16.4), "fur_dark")
        # (1.54, A2l) revue V2m : la mâchoire pendait de 20° sous un museau à 8° et ce coin montrait le palais (en jeu, une
        # bouche ouverte au repos) : cubes de la mâchoire à JR_REPOS degrés ; le pivot reste celui de la 1.54 (charnière
        # tournée de 20°, JR_PIVOT)
        JR_PIVOT = dict(rot=(-20, 0, 0), origin=(0, 39.2, -22.2))
        JR = dict(rot=(-JR_REPOS, 0, 0), origin=(0, 39.2, -22.2))
        if MACHOIRES:
            # 1.54 (mâchoires) : pivot à la charnière, en haut à l'arrière de la mâchoire (tournée de 20° comme ses cubes) ;
            # bajoue de chaque côté sur la charnière (le coin arrière du bas de la mâchoire recule en s'ouvrant et reste
            # dessous jusqu'à 25°) ; palais rouge sombre sous le museau, qui remplit le coin entre le museau (8°) et la
            # mâchoire pendante (20°) : bouche fermée, on voit l'intérieur et plus le fond ; gueule et langue sur la mâchoire
            m.bone("jaw", m.pivot_cubes((0, 39.4, -22.0), **JR_PIVOT), H)
            for s, sx in (("l", -1), ("r", 1)):
                m.box(H, "bajoue_" + s, (min(sx * 1.9, sx * 3.0), 37.6, -23.0), (max(sx * 1.9, sx * 3.0), 39.0, -20.2), MUZ_B)
            m.box(H, "palais", (-2.0, 38.0, -28.6), (2.0, 39.9, -22.2), "flesh_mouth", **MR)
        else:
            m.bone("jaw", (0, 39.2, -22.2), H)
        m.box("jaw", "machoire", (-2.3, 37.8, -28.4), (2.3, 39.4, -22.0), MUZ_B, **JR)
        m.box("jaw", "levre_pendante", (-2.0, 37.2, -27.2), (2.0, 37.9, -24.4), MUZ_B, **JR)
        if MACHOIRES:
            m.box("jaw", "gueule", (-1.8, 39.2, -27.8), (1.8, 39.5, -22.4), "flesh_mouth", **JR)
            m.box("jaw", "langue", (-1.1, 39.5, -26.8), (1.1, 39.75, -23.0), "flesh_tongue", **JR)
        # lanterne sous le bout du museau, au bout d'une chaînette de trois maillons (case 09)
        # petite potence de laiton sous le bout du museau, qui porte la lanterne un peu devant
        # 1.51 (V2) : lanterne plus basse, un peu plus près de la gorge, au bout d'une chaînette plus longue (case 09)
        LZ = LZ1_B if BALANCE else -29.5
        m.box(H, "anneau_tige", (-0.35, 37.0, LZ - 0.6), (0.35, 37.6, -28.0), "brass")
        m.box(H, "anneau", (-0.6, 36.2, LZ - 0.5), (0.6, 37.0, LZ + 0.5), "brass")
        if BALANCE:
            m.bone("swing_1", (0, 36.4 + PIV_DY, LZ), H)
            m.bone("lantern_1", (0, 36.4 + PIV_DY, LZ), "swing_1")
        else:
            m.bone("lantern_1", (0, 36.4, LZ), H)
        m.chain("lantern_1", "chainette_1", (0, 36.4, LZ), (0, 33.6, LZ), links=3, mat="brass", size=1.0)
        # (1.54, A2i) corps de la lanterne réduit autour de son haut (sous la chaînette, qui ne change pas)
        with m.scaled(LANTERNE_K, (0, 32.4 + 1.3, LZ)):
            lantern(m, "lantern_1", "lanterne_1", (0, 32.4, LZ), 4.2, 4.0, croix=CROIX_W / LANTERNE_K)
    # ------------------------------------------------------------------ petite queue (pivots inchangés)
    m.bone("tail", (0, 19.0, 18.0), B)
    m.rbox("tail", "queue1", (-1.2, 15.4, 17.4), (1.2, 19.4, 19.2), "fur", c=0.6, axis="y", rot=(-40, 0, 0), origin=(0, 19.0, 18.0))
    m.bone("tail_2", (0, 16.4, 20.6), "tail")
    m.rbox("tail_2", "queue2", (-1.0, 13.2, 19.8), (1.0, 16.8, 21.4), "fur_shade", c=0.5, axis="y", rot=(-22, 0, 0),
           origin=(0, 16.4, 20.6))
    m.bone("tail_3", (0, 13.6, 21.8), "tail_2")
    m.rbox("tail_3", "queue3", (-1.2, 10.8, 21.0), (1.2, 14.0, 22.6), "fur_dark", c=0.6, axis="y", rot=(-10, 0, 0),
           origin=(0, 13.6, 21.8))
    # ------------------------------------------------------------------ hautes pattes fines, genoux marqués, pieds larges
    # 1.51 (V2) : pattes refaites (patte() plus bas) : longues et fines, genoux calleux, pieds larges à deux doigts
    for s, sx in (("l", -1), ("r", 1)):
        for fb in ("f", "b"):
            patte(m, s, sx, fb)
    return m


# cuirs serrés sur la peau, qui plient avec la jointure (rendu.flesh_names)
SKIN = ("collier", "frontal", "muserolle", "licol_joue")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=36, el=9, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.3, 2.4],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 3.2, "course": 7.5, "acceleration": 2.6, "virage": 6.0, "recul": 1.6},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 7.0, "hauteur": 2.6},
    "sons": {"pas": "minecraft:entity.camel.step", "cri": "minecraft:entity.camel.ambient",
             "souffle": "minecraft:entity.camel.stand", "meca": "minecraft:block.piston.contract"},
    "fumee": "vapeur",
}
