"""#10 tortue_mecanique : tortue mécanique, deux places, allure rampante (équipe A2, 1.50.0).

D'après la case 10 de la planche : tortue massive, large et basse ; carapace en dôme de huit gradins fins aux coins coupés,
écailles vert olive et brunes à joints sombres : une rangée d'écailles marginales fauves en saillie (relevée à l'avant au-dessus de la tête, basse sur
les flancs), un étage moyen vert, un étage supérieur au motif ocre, et dessus un tapis de cuir brun avec un coussin rouge
sombre et un coffre d'acier gris à moraillon doré ; sur le flanc une chaudière au hublot orange à trois fentes,
encadrée d'une roue dentée dorée (gear_x_1 / gear_x_2, qui tourne autour du hublot), et derrière elle un caisson
brun à nervures ; grosse tête carrée brun fauve, moussue sur le dessus, narines en fente, oeil de verre à reflet,
boulon d'acier à la charnière de la mâchoire ; pattes en colonnes, moussues en haut, quatre griffes pâles devant ;
queue minuscule. La carapace est cerclée d'une bande d'acier rivetée (brief : « carapace verte cerclée de métal »).

Deux places (seat_0 devant, seat_1 derrière, 13,6 px d'écart : les jambes du cavalier arrière passent au-dessus du
coussin avant). Deux évents de laiton au-dessus des chaudières (smoke_0, smoke_1) : la planche n'en montre pas, la
fumée de vapeur reste légère.

1.50.3 (équipe V2) : proportions calées sur la silhouette de la case (rond_v2.py, IoU au même angle) : carapace plus
courte, grand dôme rond en quatre gradins au plan octogonal, moussu, chaudière au milieu du flanc ; tête à bec ; pattes
plus épaisses aux coins, sous le bord d'écailles ; plastron qui remplit le dessous. Passe 2 : dôme en coupole (plaques
inclinées de plus en plus couchées vers le haut, profil en arc), écailles à joints sombres, mousse vert olive ; tête plus
petite et plus ronde, bec court ; pattes d'éléphant à écailles peintes et cinq ongles clairs ; couleurs de la case.

Passe 4 (1.50.3, V2) : grosse tête ronde beige clair, presque aussi haute que la patte avant, sur un cou court et épais,
collée sous le bord avant ; oeil dans une petite lunette de laiton, bouche fermée en léger sourire. Pattes en piliers
épais beige-brun clair, quatre griffes claires devant ; tout le bas du corps (plastron, bord, écailles, tête, queue)
descend de 1,5 px : les pattes paraissent plus courtes, les places ne bougent pas. Dôme plus haut et plus rond (cinq
étages depuis un bord plus bas), écaille marbrée sans quadrillage (peintre « marbre » de rond_v2.py), mousse vert-jaune ;
grosses écailles marginales beige clair, irrégulières, moussues dessus, qui cachent le bord ; cerclage d'acier aminci.
Passe 4b : tête moins carrée (même taille) : joues aux arêtes coupées et à l'avant arrondi, dessus du crâne bombé en
trois étages dont chacun part du biseau du précédent, museau et mâchoire arrondis vers l'avant, bouche creusée sous la
lèvre ; six grandes écailles hexagonales en léger relief à liseré clair sur le dôme (peintre « plaque_hex ») ; deux
griffes claires de plus sur le côté extérieur des pattes arrière, visibles de trois quarts.

1.51 (V2) : pattes trapues écailleuses (case 10) : haut olive-brun, pli du coude moussu centré sur le pivot de
leg_*_low, pied brun fauve à coins arrondis posé à plat, griffes beige clair ; plastron relevé d'un pixel au-dessus des
pattes. Peau, écailles du bord, griffes, laiton et acier peints à la main (peintre « peint » de rond_v2.py).

1.52 (V2) : d'après la case 10 : tête plus grosse qui sort davantage de la carapace, sur un cou plus long et incliné,
avec un bec corné clair, de gros yeux noirs à reflet sous une paupière, et une bouche ; pattes en colonnes épaisses
(haut écailleux olive-brun à coins arrondis, bande moussue au coude, pied à coins arrondis, quatre griffes devant et
trois derrière, plus deux sur le côté extérieur des pattes arrière) ; tambour du coude sur la face intérieure, centré
sur le pivot de leg_*_low, sans fente entre leg_* et leg_*_low au repos, genou ±45°, foulée et saut (rendu.fentes).
Carapace plus haute et plus bombée (le dessus monte de 1,5 px, les étages du haut restent larges) en plaques bien
marquées (peintre « plaque_dome » de rond_v2.py : liseré clair en bas, joints sombres) avec de la mousse ; les six
écailles hexagonales disparaissent. Le tapis et les deux places montent de 1,5 px (seat_0, seat_1).
"""
import montlib
from roues import roue
import rond_v2 as R

ID = "tortue_mecanique"

MATS = {
    # 1.50.3 (V2, passe 4) : peau beige-brun clair (case 10) ; tête beige clair, museau et mâchoire plus clairs
    "skin": ("shell", dict(base="8a6e4a", spots=[("7a6040", 0.20, 2, 3), ("96784e", 0.10, 2, 3)])),
    "skin_dark": ("shell", dict(base="3c2e1e", spots=[("32261a", 0.18, 2, 3)])),
    "skin_head": ("shell", dict(base="a88456", spots=[("96744a", 0.18, 2, 3), ("b89464", 0.12, 2, 3)])),
    "skin_head_light": ("shell", dict(base="b49262", spots=[("a28056", 0.16, 2, 3)])),
    "skin_head_top": ("marbre", dict(base="a28052", spots=[("8e8a3a", 0.30, 2, 3), ("a4a044", 0.14, 2, 3), ("9a7a50", 0.12, 2, 3)],
                                     mix=0.8)),
    # pattes : piliers beige-brun clair à écailles peintes à peine marquées ; griffes claires
    "skin_leg": ("shell", dict(base="9a7a52", spots=[("886a48", 0.20, 2, 3), ("aa8a60", 0.12, 2, 3)], joints=(4, 3), joint_k=0.88)),
    "claw": ("plain", dict(base="e6d8b6", noise=1.5, top=1.1, bottom=0.92)),
    # dôme : écaille marbrée olive et brune, mousse vert-jaune en taches, joints épars (pas de grille), plus clair en haut
    "dome_bas": ("marbre", dict(base="5e4824", spots=[("7a7430", 0.28, 2, 4), ("4a3a1e", 0.24, 2, 3), ("8e8638", 0.10, 2, 3)],
                                mix=0.75, joints=0.5, joint_k=0.82)),
    "dome": ("marbre", dict(base="664e26", spots=[("848030", 0.30, 2, 4), ("503e1e", 0.22, 2, 3), ("9a923c", 0.12, 2, 3)],
                            mix=0.75, joints=0.45, joint_k=0.82)),
    "dome_haut": ("marbre", dict(base="6e5428", spots=[("8e8836", 0.34, 2, 4), ("584420", 0.20, 2, 3), ("a49a42", 0.14, 2, 3)],
                                 mix=0.75, joints=0.4, joint_k=0.82)),
    "moss": ("marbre", dict(base="7a7630", spots=[("949038", 0.34, 2, 3), ("625e26", 0.20, 2, 3), ("aaa046", 0.10, 2, 2)], mix=0.7)),
    # écailles marginales beige clair, moussues sur le dessus
    "scute": ("marbre", dict(base="a4845a", spots=[("94764e", 0.22, 2, 3), ("b4966a", 0.14, 2, 3)], mix=0.7, joints=0.3,
                             joint_k=0.88)),
    "scute_moss": ("marbre", dict(base="a08458", spots=[("848032", 0.32, 2, 3), ("9a943e", 0.14, 2, 3)], mix=0.8)),
    "ochre": ("plain", dict(base="c49a34", noise=5)),
    "pad": ("leather", dict(base="745030", stitch_col="b89064")),
    "cushion": ("leather", dict(base="7a3220", stitch_col="b0704a")),
    "mech": ("leather", dict(base="5e3c22", stitch=False)),
    "mech_dark": ("leather", dict(base="45291a", stitch=False)),
    "box": ("metal", dict(base="6e675e", spots=[("615a52", 0.10, 2, 3)])),
    "box_dark": ("metal", dict(base="4a443e", rivets=False)),
    "nose_dark": ("plain", dict(base="2e2216", noise=2)),
    # 1.54 (mâchoires) : intérieur de la bouche (« flesh » : de la chair pour --verif, palais et gueule plient à la charnière)
    "flesh_mouth": ("plain", dict(base="4a1c18", noise=2)),
    "flesh_tongue": ("plain", dict(base="8a3c34", noise=3)),
}

# 1.51 (V2) : peint à la main (peintre « peint » de rond_v2.py, comme la tête de l'ours 1.50.9) : peau, pattes,
# griffes, écailles du bord, laiton et acier ; palettes de 5 tons autour des couleurs de la case 10. Pattes écailleuses
# (écailles en quinconce peintes), pli du coude moussu, griffes beige clair ; le dôme garde sa peinture « marbre »
MATS.update({
    "skin": R.peint(R.palette("7c6040"), ecailles=(3, 2), ecailles_k=0.5, poils=0, tache=0.45, cellule=6),
    "skin_dark": R.peint(R.palette("3a2c1e", chaud=0.0), poils=0, tache=0.3),
    "skin_head": R.peint(R.palette("9a784c"), poils=0, tache=0.45, cellule=6, arriere=0.6),
    "skin_head_light": R.peint(R.palette("ae8a5c"), poils=0, tache=0.4, cellule=5),
    # pattes : haut olive-brun, pli du coude moussu, bas brun fauve ; écailles en quinconce
    "skin_leg_haut": R.peint(R.palette("6c5e34"), ecailles=(3, 2), ecailles_k=0.9, poils=0, tache=0.6, cellule=4),
    "skin_leg": R.peint(R.palette("7c5c3a"), ecailles=(4, 3), ecailles_k=0.8, poils=0, tache=0.45, cellule=5),
    "skin_fold": R.peint(R.palette("6a5a30"), poils=0, tache=0.5, cellule=4, grad=0.6),
    "skin_moss": R.peint(R.palette("7c7832"), poils=1 / 30.0, tache=0.7, cellule=3, grad=0.3, biseau=0.4),
    "claw": R.peint(["f2e4c2", "dccaa2", "c4ae84", "a28a62", "7e6a4a"], R.LAITON, poils=0, tache=0.2, grad=0.8),
    "scute": R.peint(R.palette("94744c"), poils=0, tache=0.5, cellule=5),
    "nose_dark": R.peint(R.palette("2e2216", chaud=0.0), poils=0, tache=0.2),
    "brass": R.peint(["f0d27e", "d4aa50", "b48a36", "8c6828", "62481a"], R.LAITON, eclats=0.03, **R.METAL),
    "gold": R.peint(["f8dc84", "e2b452", "c08e30", "966c22", "6a4c16"], R.LAITON, eclats=0.03, **R.METAL),
    "bronze": R.peint(["c88e52", "a8703a", "8a5a2c", "6a4420", "4c3016"], R.LAITON, eclats=0.02, **R.METAL),
    "steel_plain": R.peint(R.palette("7c766e", chaud=0.0), **R.METAL),
    "steel_dark": R.peint(R.palette("4e4a45", chaud=0.0), **R.METAL),
    "box": R.peint(R.palette("6e675e", chaud=0.0), eclats=0.01, **R.METAL),
    "box_dark": R.peint(R.palette("4a443e", chaud=0.0), **R.METAL),
})
# 1.52 (V2) : dôme en plaques bien marquées (peintre « plaque_dome » de rond_v2.py) : intérieur marbré olive moussu,
# lèvre beige clair au bas de chaque plaque, joints sombres ; pied de patte plus clair (case 10), haut de patte olive
# moussu à grosses écailles ; bec plus clair
# (1.54, A2i) revue V2i : joints entre les plaques plus sombres (0,68 avant), les arêtes des écailles se marquent
_PL = dict(mix=0.75, joints=0.25, joint_k=0.84, joint=0.55)
MATS.update({
    # (1.53, A2) taches tirées de l'olive-citron vers l'ocre olive (photo : rouge/vert 1,4 au milieu, 1,55 en haut, contre
    # 1,05 pour les taches de la 1.52), étage du haut ocre comme le dit la case ; liserés moins clairs (ils dessinaient
    # un quadrillage plus marqué que sur la photo)
    "dome_bas": ("plaque_dome", dict(base="5e4624", spots=[("7e6c2e", 0.30, 2, 4), ("4a3a1e", 0.22, 2, 3), ("927c36", 0.12, 2, 3)],
                                     bord="9c8052", **_PL)),
    "dome": ("plaque_dome", dict(base="664c24", spots=[("8a742e", 0.34, 2, 4), ("503c1c", 0.20, 2, 3), ("a08838", 0.14, 2, 3)],
                                 bord="a08454", **_PL)),
    "dome_haut": ("plaque_dome", dict(base="6e4c24", spots=[("96722e", 0.36, 2, 4), ("543c1c", 0.20, 2, 3), ("aa843a", 0.14, 2, 3)],
                                      bord="a48656", **_PL)),
    # (1.53, A2) mousse vert olive au lieu de vert-jaune : la photo n'a presque pas de tons verts (rouge/vert 1,1 à 1,25
    # pour les plus verts), les plaques de mousse de la 1.52 faisaient des carrés citron
    "moss": ("marbre", dict(base="806a2c", spots=[("947a34", 0.34, 2, 3), ("625224", 0.20, 2, 3), ("a48a3c", 0.10, 2, 2)], mix=0.7)),
    "skin_leg_haut": R.peint(R.palette("666034"), ecailles=(4, 3), ecailles_k=1.0, poils=0, tache=0.8, cellule=3),
    "skin_leg": R.peint(R.palette("8e7050"), ecailles=(4, 3), ecailles_k=0.9, poils=0, tache=0.45, cellule=5),
    "beak": R.peint(R.palette("b89a6a"), poils=0, tache=0.3, cellule=5, biseau=0.6),
    "skin_band": R.peint(R.palette("8a7448"), poils=0, tache=0.6, cellule=3, grad=0.4),
    "eye_shine": ("plain", dict(base="f2ead8", noise=1.0)),
    # (1.54, A2f) reflet de l'oeil lumineux (la nuit, en jeu, l'oeil était éteint)
    "glow_shine": ("glow", dict(hot="f6f0e2", warm="dcd4c4")),
    "eye_black": ("plain", dict(base="1a1816", noise=1.0)),
})

# 1.50.3 (équipe V2, reprise de la tortue) : pattes aux coins de la carapace, sous le bord (case 10 : écart
# gauche-droite ~23 px, avant-arrière ~20 px, mesurés sur les pieds)
LEG_X = 11.0
LEG_Z = {"f": -9.2, "b": 11.0}
# 1.50.3 (V2, passe 4) : tout le bas du corps descend de DY (plastron, bord, écailles, cou, tête, queue, pivots des
# pattes) ; le haut du dôme, le tapis et les places restent où ils sont
# 1.54 (mâchoires) : pivot de jaw à la charnière, joues sur la charnière, intérieur de bouche (False : comme en 1.53)
MACHOIRES = True
# (1.54, A2f) reflet des yeux lumineux la nuit (False : comme en 1.53)
REFLETS = True
JOUE = (-23.0, -20.2)  # étendue en z des joues (devant, derrière)
DY = -1.5

# carapace : centre en z ; coupole : anneaux octogonaux (y, demi-largeur x, avant z, arrière z, coin coupé) reliés par
# des plaques inclinées. Passe 4 : cinq étages depuis le bord abaissé ; les deux premiers presque droits (le dôme se
# bombe), puis de plus en plus couchés : plus haut et plus rond
CZ = -1.6
# 1.52 (V2) : carapace plus haute et plus bombée (case 10) : le dessus monte de UP_DOME, les étages du haut restent
# larges (épaules du dôme pleines) ; le tapis et les places montent d'autant (seat_0 et seat_1 : +1,5 px)
UP_DOME = 1.5
# (1.53, A2c) carapace en gradins comme sur la photo : trois étages séparés par des paliers plats, chacun une coupole
# couverte (anneaux comme avant) : mur presque droit au-dessus du bord d'écailles, étage moyen droit puis couché en
# épaule, puis un dernier étage droit et étroit sous le tapis. Cinq bandes en tout, numérotées comme les cinq étages
# d'avant (mousse, motif, pans du tapis et sangles gardent leurs facettes). Un étage moyen plus mince, à pans plans,
# marque plus les gradins mais s'écarte de la silhouette de la photo
GRADINS = (((14.1, 13.4, -15.0, 13.0, 5.0), (18.6, 13.25, -15.0, 13.0, 4.9)),
           ((18.6, 12.2, -14.2, 12.2, 4.5), (20.8, 12.0, -14.1, 12.2, 4.4), (22.7, 11.2, -13.6, 11.9, 4.2),
            (24.0, 10.2, -13.0, 11.6, 3.9)),
           ((24.0, 8.6, -11.4, 11.0, 3.0), (26.9, 8.6, -11.4, 11.0, 3.0)))
# matériaux par bande, puis celui du couvercle (palier moussu comme le dessus plat des étages de la photo)
GRADINS_MATS = (("dome_bas", "moss"), ("dome", "dome", "dome_haut", "moss"), ("dome_haut", "dome_haut"))
# (1.54, A2i) revue V2i (carapace en ruche) : chaque étage nettement plus étroit que le précédent, en largeur 26,9 -> 22,9
# -> 19,4 -> 16,5 px (x 0,85 à chaque fois, du bas du premier étage au haut du dernier), avec un palier entre deux
# étages ; en longueur, x 0,9 puis x 0,86 seulement : le haut du dôme porte le tapis, les coussins, le coffre et les
# deux places, qui ne bougent pas (le premier étage ne change pas ; None : comme en 1.53)
GRADINS_154 = (((14.1, 13.4, -15.0, 13.0, 5.0), (18.6, 13.25, -15.0, 13.0, 4.9)),
               ((18.6, 11.45, -13.2, 12.0, 4.25), (20.8, 11.35, -13.1, 12.0, 4.2), (22.7, 11.0, -12.6, 11.8, 4.1),
                (24.0, 10.5, -12.0, 11.6, 3.95)),
               ((24.0, 9.7, -10.6, 11.0, 3.4), (26.9, 8.25, -10.2, 10.8, 2.9)))
if GRADINS_154:
    GRADINS = GRADINS_154
# (1.54, A2i) revue V2i (petite tête plate au ras du sol) : cubes de la tête agrandis de TETE_K autour du pivot de head,
# cubes du cou et de la tête relevés de COU_LEVE degrés autour du pivot du cou (pivots de neck et head inchangés, ceux de
# la mâchoire suivent ses cubes) ; reflet d'un texel en haut de l'oeil, vers l'avant (1 et 0 : comme avant)
TETE_K = 1.25
COU_LEVE = 12.0
# la voûte des écailles avant (av0 au milieu ... av3 sur le côté) monte d'autant au-dessus de la tête agrandie et relevée,
# pour qu'elle passe encore dessous en se relevant ou en tournant
VOUTE = (2.5, 2.5, 3.0, 1.0)
BEC_BAS, BEC_AR = 1.2, 0.4
# le bas du cou monte de COU_BAS px : cou relevé de COU_LEVE en plus, son arrière descendait sous la tête quand le cou
# est au bout de sa borne (tête relevée au-dessus d'une marche : 3,0 px du sol, 3,5 avant ; 0 : comme avant)
COU_BAS = 0.8

# 1.52 (V2) : pattes avant et arrière en colonnes épaisses (case 10) ; genou (pivot de leg_*_low) au milieu de la bande.
# Ce qui passe sous le bord d'écailles reste bas (le bord descend quand le corps roule, la patte monte quand elle
# balance) : colonne biseautée devant et derrière en haut, demi-tambour du pied sous le plastron seulement
YK = 4.0              # hauteur du genou (centre de la bande et du demi-tambour du pied)
COL = (4.3, 3.5)      # demi-largeurs (x, z) de la colonne ; en z, pas plus que le rayon du tambour
HAUT = 7.1            # haut de la colonne (le pivot de l'épaule est à 8,1)
PIED = (4.3, 3.6)     # demi-largeurs (x, z) du pied ; rayon du tambour = PIED[1]


def patte(m, s, sx, fb, z):
    """1.52 (V2) : patte de tortue en colonne épaisse (case 10). leg_* au centre de l'épaule ou de la hanche, sous la
    carapace ; leg_*_low au centre du genou.
    - haut (leg_*) : colonne olive moussue à grosses écailles, biseautée en haut devant et derrière ;
    - bas (leg_*_low) : bande plus large au genou, moussue dessus ; pied beige brun à écailles posé à plat ; dans le pied,
      côté plastron, un demi-tambour octogonal régulier centré sur le genou (rayon PIED[1], au moins la profondeur de
      la colonne) : avec le bas du pied il fait un octogone entier qui, tourné autour de x, garde la même forme et
      remonte toujours dans la colonne ; aucune fente au repos, genou plié, foulée ni saut, de profil comme de face
      (rendu.fentes) ;
    - griffes beige clair : quatre devant ; trois devant et deux sur le côté extérieur aux pattes arrière."""
    x = sx * LEG_X
    nm = fb + s
    L = "leg_" + nm
    m.bone(L, (x, 9.6 + DY, z), "root")
    cx, cz = COL
    m.rbox(L, "cuisse_" + nm, (x - cx, YK + 0.4, z - cz), (x + cx, HAUT, z + cz), "skin_leg_haut", c=1.8, axis="x",
           corners="top")
    Lo = L + "_low"
    m.bone(Lo, (x, YK, z), L)
    px, pz = PIED
    m.rbox(Lo, "bande_" + nm, (x - px - 0.45, YK - 0.9, z - pz - 0.4), (x + px + 0.45, YK + 0.6, z + pz + 0.4),
           {"up": "skin_moss", "all": "skin_band"}, c=1.9, axis="y")
    m.rbox(Lo, "pied_" + nm, (x - px, 0, z - pz), (x + px, YK + 1.4, z + pz), "skin_leg", c=1.0, axis="y")
    xi = (x - sx * px, x + sx * 1.4)
    m.rbox(Lo, "pied_tambour_" + nm, (min(xi), YK - 1.0, z - pz), (max(xi), YK + pz, z + pz), "skin_leg",
           c=pz * (2 - 2 ** 0.5), axis="x", corners="top")
    claws = (-2.85, -0.95, 0.95, 2.85) if fb == "f" else (-2.2, 0.0, 2.2)
    for i, dx in enumerate(claws):
        gx = x + dx
        m.box(Lo, "griffe_%s%d" % (nm, i), (gx - 0.65, 0, z - pz - 1.0), (gx + 0.65, 1.9, z - pz + 0.6), "claw")
    if fb == "b":
        # pattes arrière : deux griffes claires de plus sur le côté extérieur, visibles de trois quarts
        for i, dz in enumerate((-2.0, -0.2)):
            m.box(Lo, "griffe_%s_cote%d" % (nm, i), (min(x + sx * (px - 0.6), x + sx * (px + 0.9)), 0, z + dz - 0.6),
                  (max(x + sx * (px - 0.6), x + sx * (px + 0.9)), 1.7, z + dz + 0.6), "claw")


# (1.54, A2i) recalage des teintes en jeu (tools/montures/teinte_jeu.py, photo de référence, cap moyen) : règle de la V2j,
# la moitié de l'écart, seulement s'il dépasse 20 %, sur les zones stables qui couvrent au moins 5 % de l'animal ;
# {zone: (gain luma, gain saturation)}, vide : texture inchangée
# mesuré : tête S 1,24, pattes L 0,77 ; carapace (corps) S 1,20, pas au-delà du seuil ; selle instable
# (1.54, A2l) recalage sur les captures du jeu 1.54.14 (teinte_jeu.py --capture, revue V2m), même règle, cap moyen ;
# mesuré : corps S 1,22, pattes S 1,21 ;
# gains précédents multipliés par : corps S × 1,112, pattes S × 1,103
GAINS_JEU = {"corps": (1.0, 1.112), "tete": (1.0, 1.12), "pattes": (0.885, 1.103)}

def build():
    # 1.50.3 (équipe V2) : silhouette calée sur la case 10 (rond_v2.py) : carapace plus courte, grand dôme rond au plan
    # octogonal, bord d'écailles qui déborde sur les pattes, mousse ; grosse tête ronde ; pattes en piliers aux coins
    m = montlib.Model(ID, MATS, tex_size=256, tone=0.83)
    m.gains_jeu = GAINS_JEU  # (1.54, A2i)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 12, 0), "root")
    B = "body"
    with m.offset((0, DY, 0), pivots=True):
        # -------------------------------------------------------------- corps de chair sous la carapace (les pattes y entrent)
        # plastron sombre qui remplit le dessous entre les pattes : large entre avant et arrière, étroit vers les pattes
        # (plus étroit que le bord intérieur des pieds, pour qu'ils passent quand elles balancent)
        # 1.51 (V2) : plastron relevé d'un pixel au-dessus des pattes (le pli du coude passe dessous quand la patte plie)
        m.rbox(B, "ventre", (-12.6, 9.6, -12.6), (12.6, 12.2, 11.6), "skin_dark", c=3.6, axis="y")
        # 1.52 (V2) : plus étroit (les pieds plus larges passent à côté quand la tortue rame)
        m.rbox(B, "ventre_bas", (-5.8, 4.8, -11.6), (5.8, 9.7, 10.4), "skin_dark", c=2.2, axis="y")
        m.rbox(B, "ventre_flanc", (-11.0, 7.7, -3.0), (11.0, 9.7, 3.2), "skin_dark", c=1.4, axis="y")
        # -------------------------------------------------------------- bord de la carapace (plan octogonal), échancrure du cou
        m.rbox(B, "carapace", (-13.8, 12.0, -11.4), (13.8, 15.6, 13.4), "dome_bas", c=5.0, axis="y")
        for s, sx in (("l", -1), ("r", 1)):
            m.rbox(B, "carapace_avant_" + s, (min(sx * 7.4, sx * 13.8), 12.0, -15.6), (max(sx * 7.4, sx * 13.8), 15.6, -10.4),
                   "dome_bas", c=3.0, axis="y", corners=[(sx, -1)])
        # -------------------------------------------------------------- écailles marginales : grosses, beige clair, irrégulières
        # (hauteurs, largeurs, saillie et pente variées ; plus hautes au-dessus des pattes, qui passent dessous en
        # balançant), moussues sur le dessus ; elles couvrent tout le bord, jusqu'au pied du dôme
        FL = ((-11.8, -7.9, 11.0, 15.6, 16.0, 11), (-7.5, -3.9, 11.2, 14.9, 16.7, 18), (-3.5, 1.0, 10.1, 15.5, 16.2, 14),
              (1.4, 4.6, 10.6, 15.0, 16.9, 20), (5.0, 9.0, 11.1, 15.7, 15.7, 10), (9.4, 13.2, 11.3, 15.2, 16.4, 15))
        for s, sx in (("l", -1), ("r", 1)):
            for i, (z0, z1, y0, y1, xo, ang) in enumerate(FL):
                if sx < 0:
                    # côté gauche : hauts, saillies et pentes permutés, pour que les deux flancs ne soient pas en miroir
                    # (les écailles au-dessus des pattes restent hautes)
                    y1, xo, ang = FL[(i + 2) % 6][3], FL[(i + 3) % 6][4], FL[(i + 1) % 6][5]
                    y0 = (10.4, 10.1)[i - 2] if i in (2, 3) else max(11.0, FL[(i + 4) % 6][2])
                m.rbox(B, "ecaille_%s%d" % (s, i), (min(sx * 12.6, sx * xo), y0, z0), (max(sx * 12.6, sx * xo), y1, z1), "scute",
                       c=0.9, axis="z", corners="top", mat_top="scute_moss", rot=(0, ((i * 2 + (sx > 0)) % 3 - 1) * 5 * sx, -ang * sx),
                       origin=(sx * 12.6, (y0 + y1) / 2, (z0 + z1) / 2))
            # coins coupés : grosses écailles tournées à 45° (avant et arrière)
            for nm, (cx, cz), ang in (("ecaille_coin_av_", (sx * 12.6, -14.4), 45), ("ecaille_coin_ar_", (sx * 12.8, 13.8), -45)):
                m.rbox(B, nm + s, (cx - 2.0, 11.0, cz - 2.2), (cx + 2.0, 15.3, cz + 2.2), "scute", c=0.8, axis="z", corners="top",
                       mat_top="scute_moss", rot=(0, ang * sx, 0), origin=(cx, 13.0, cz))
            # avant : les écailles remontent en voûte au-dessus de la tête, sans la toucher quand elle se relève
            # 1.52 (V2) : voûte relevée de 2 px au-dessus de la tête, plus haute et plus grosse (case 10)
            for k, (nm, (xa, xb, y0, y1, za, zb)) in enumerate((("ecaille_av3_", (9.4, 12.8, 12.6, 16.6, -18.8, -14.0)),
                                                                ("ecaille_av2_", (6.8, 9.8, 14.6, 18.8, -19.8, -14.0)),
                                                                ("ecaille_av1_", (3.6, 7.0, 17.6, 20.8, -20.6, -13.6)),
                                                                ("ecaille_av0_", (0.1, 3.8, 18.4, 21.4, -21.0, -13.4)))):
                if VOUTE:
                    y0, y1 = y0 + VOUTE[3 - k], y1 + VOUTE[3 - k]
                m.rbox(B, nm + s, (min(sx * xa, sx * xb), y0, za), (max(sx * xa, sx * xb), y1, zb), "scute", c=0.7,
                       corners="top", mat_top="scute_moss", rot=(0 if xa < 5 else -8, 0, 0), origin=(sx * (xa + xb) / 2, (y0 + y1) / 2, zb))
        # nuque : le premier étage couvre l'échancrure du cou
        m.box(B, "carapace_nuque", (-7.4, 19.4, -15.6), (7.4, 20.6, -13.4), "dome_bas")
        # arrière : cinq grosses écailles le long du bord arrière, penchées vers l'arrière
        # (largeurs, hauteurs, saillies et pentes variées : pas de rangée régulière)
        for i, (x0, x1, y0, y1, zo, ax, ay) in enumerate(((-9.8, -6.0, 11.4, 15.4, 16.0, 10, 4), (-5.8, -2.4, 11.0, 14.8, 16.6, 16, -3),
                                                          (-2.2, 1.9, 11.6, 15.6, 15.8, 9, 2), (2.1, 5.5, 11.1, 15.0, 16.4, 15, -4),
                                                          (5.7, 9.8, 11.5, 15.4, 16.1, 12, 3))):
            m.rbox(B, "ecaille_ar%d" % i, (x0, y0, 12.8), (x1, y1, zo), "scute", c=0.8, axis="z", corners="top",
                   mat_top="scute_moss", rot=(ax, ay, 0), origin=((x0 + x1) / 2, (y0 + y1) / 2, 12.8))
        # cerclage d'acier riveté, mince, au pied du dôme (brief : « carapace cerclée de métal ») : les écailles du bord le
        # cachent en partie, il ne forme plus un anneau plat
        xs, zf, zb, ch = 13.8, -15.4, 13.4, 5.0
        m.box(B, "cercle_av_l", (-xs + ch, 15.5, zf), (-7.4, 16.0, zf + 0.4), "steel_plain")
        m.box(B, "cercle_av_r", (7.4, 15.5, zf), (xs - ch, 16.0, zf + 0.4), "steel_plain")
        m.box(B, "cercle_ar", (-xs + ch, 15.5, zb - 0.4), (xs - ch, 16.0, zb), "steel_plain")
        L45 = ch * 1.4142
        for s, sx in (("l", -1), ("r", 1)):
            m.box(B, "cercle_" + s, (min(sx * xs, sx * (xs - 0.4)), 15.5, zf + ch), (max(sx * xs, sx * (xs - 0.4)), 16.0, zb - ch), "steel_plain")
            for nm, zc, sz in (("cercle_coin_av_", zf + ch / 2, -1), ("cercle_coin_ar_", zb - ch / 2, 1)):
                xc = sx * (xs - ch / 2)
                m.box(B, nm + s, (xc - 0.2, 15.5, zc - L45 / 2), (xc + 0.2, 16.0, zc + L45 / 2), "steel_plain",
                      rot=(0, 45 * sx * sz * -1, 0), origin=(xc, 15.75, zc))
            for i, z in enumerate((-8.0, 2.6)):
                m.box(B, "cercle_rivet_%s%d" % (s, i), (min(sx * xs, sx * (xs + 0.3)), 15.55, z), (max(sx * xs, sx * (xs + 0.3)), 15.95, z + 0.5), "brass")
    # ------------------------------------------------------------------ grand dôme rond en coupole, moussu
    # 1.50.3 (V2, passe 4) : cinq étages depuis le bord abaissé, écaille marbrée sans quadrillage (pas de gradins)
    # 1.52 (V2) : plaques à deux texels par pixel (liseré clair et joints du peintre « plaque_dome »)
    # (1.53, A2c) en gradins : une coupole couverte par étage (le couvercle fait le palier)
    fac = []
    for g, (anneaux, mats) in enumerate(zip(GRADINS, GRADINS_MATS)):
        mat = lambda k, j, mats=mats: mats[min(k, len(mats) - 1)]  # bande k, puis le couvercle (k = nombre de bandes)
        fac += R.coupole(m, B, "dome" + "ABC"[g], anneaux, mat, t=1.0, dens=2.0)
    F = lambda k, j: fac[k * 8 + j]
    # mousse vert-jaune en plaques irrégulières sur les facettes (flancs, coins, devant), plus dense en haut
    for i, (k, j, u, v, w, h) in enumerate(((0, 0, -0.2, 0.1, 5.0, 2.2), (0, 4, 0.25, 0.0, 4.2, 2.4), (0, 7, 0.0, 0.1, 3.0, 2.0),
                                            (0, 5, 0.1, 0.0, 2.6, 2.2), (1, 0, 0.22, 0.0, 5.6, 2.0), (1, 4, -0.18, 0.05, 4.8, 2.2),
                                            (2, 0, -0.12, 0.0, 4.6, 1.8), (2, 4, 0.2, 0.0, 4.4, 1.6), (3, 0, 0.15, 0.0, 3.8, 1.2),
                                            (3, 4, -0.1, 0.0, 3.4, 1.2), (3, 6, 0.2, 0.0, 3.0, 1.2))):
        R.pastille(m, B, "mousse%d" % i, F(k, j), u, v, w, h, "moss")
    # 1.52 (V2) : les six écailles hexagonales en relief (1.50.3) laissent la place aux plaques marquées de la coupole ;
    # plus de mousse vert-jaune en plaques sur les étages moyens (case 10), décalée d'une plaque à l'autre
    for i, (k, j, u, v, w, h) in enumerate(((1, 1, -0.15, 0.05, 3.6, 1.8), (1, 3, 0.2, 0.0, 3.0, 1.6), (1, 5, -0.1, 0.1, 3.4, 2.0),
                                            (1, 6, 0.25, 0.0, 4.0, 1.6), (1, 7, -0.2, 0.05, 2.8, 1.8), (2, 1, 0.1, 0.0, 3.2, 1.4),
                                            (2, 3, -0.2, 0.05, 2.6, 1.6), (2, 5, 0.15, 0.0, 3.4, 1.4), (2, 6, -0.25, 0.0, 3.6, 1.6),
                                            (2, 7, 0.2, 0.05, 2.4, 1.4), (3, 2, -0.1, 0.0, 3.2, 1.2), (3, 5, -0.2, 0.0, 2.4, 1.0))):
        R.pastille(m, B, "mousse_b%d" % i, F(k, j), u, v, w, h, "moss")
    # motif ocre sur le haut du devant du dôme
    for i, (k, j, u, w, h) in enumerate(((3, 6, -0.2, 2.2, 1.0), (3, 5, 0.15, 1.4, 1.0))):
        R.pastille(m, B, "motif%d" % i, F(k, j), u, 0.05, w, h, "ochre", d=0.2, t=0.3)
    for s, sx in (("l", -1), ("r", 1)):
        # caisson brun à nervures derrière la chaudière (avancé avec elle)
        m.rbox(B, "caisson_" + s, (min(sx * 11.6, sx * 13.8), 13.6, 3.4), (max(sx * 11.6, sx * 13.8), 18.8, 8.0), "mech", c=0.6,
               axis="x", corners="top")
        for i, z in enumerate((4.1, 5.4, 6.7)):
            m.box(B, "caisson_nervure_%s%d" % (s, i), (min(sx * 13.8, sx * 14.2), 13.8, z), (max(sx * 13.8, sx * 14.2), 18.4, z + 0.6), "mech_dark")
        m.box(B, "caisson_chapeau_" + s, (min(sx * 11.4, sx * 14.3), 18.8, 3.2), (max(sx * 11.4, sx * 14.3), 19.4, 8.2), "bronze")
        m.box(B, "caisson_rivet_%s" % s, (min(sx * 14.2, sx * 14.5), 16.6, 4.75), (max(sx * 14.2, sx * 14.5), 17.2, 5.35), "brass")
        m.box(B, "caisson_rivet2_%s" % s, (min(sx * 14.2, sx * 14.5), 16.6, 6.05), (max(sx * 14.2, sx * 14.5), 17.2, 6.65), "brass")
        # chaudière arrondie au hublot orange (glow_1 / glow_2), au milieu du flanc comme sur la case
        zc = CZ
        gc = (sx * 14.45, 18.8, zc)
        xi = sx * 13.8
        m.rbox(B, "chaudiere_corps_" + s, (min(sx * 10.4, sx * 13.8), 15.6, zc - 3.6), (max(sx * 10.4, sx * 13.8), 22.8, zc + 3.6), "mech",
               c=1.2, axis="x")
        m.rbox(B, "chaudiere_chapeau_" + s, (min(sx * 10.2, sx * 13.9), 22.8, zc - 3.8), (max(sx * 10.2, sx * 13.9), 23.4, zc + 3.8), "bronze",
               c=1.2, axis="y")
        m.box(B, "hublot_fond_" + s, (min(xi, sx * 13.95), 15.8, zc - 3.0), (max(xi, sx * 13.95), 21.8, zc + 3.0), "mech_dark")
        gl = "glow_" + ("1" if s == "l" else "2")
        m.bone(gl, (sx * 13.9, 18.8, zc), B)
        m.box(gl, "chaudiere_feu_" + s, (min(sx * 13.5, sx * 14.0), 16.5, zc - 1.7), (max(sx * 13.5, sx * 14.0), 21.1, zc + 1.7), "glow")
        for i, dz in enumerate((-0.72, 0.42)):
            m.box(B, "chaudiere_barreau_%s%d" % (s, i), (min(sx * 14.0, sx * 14.25), 16.5, zc + dz), (max(sx * 14.0, sx * 14.25), 21.1, zc + dz + 0.3), "iron")
        g = "gear_x_" + ("1" if s == "l" else "2")
        m.bone(g, gc, B)
        # (1.53, A2) roues.roue : jante aux segments tangents (montlib.gear d'axe x les tournait en rayons), mêmes réglages
        roue(m, g, "roue_chaudiere_" + s, gc, 4.2, ring=0.95, thick=0.8, dent=(1.2, 1.0), mat="gold", n=12, dents=8, entre=True,
             hub=False, retrait=0.15)
        # évent de laiton au-dessus de la chaudière (smoke_0 à gauche, smoke_1 à droite)
        vx = sx * 11.8
        m.box(B, "event_pied_" + s, (vx - 0.9, 23.4, zc - 0.9), (vx + 0.9, 24.0, zc + 0.9), "bronze")
        R.troncon(m, B, "event_" + s, 24.0, 25.6, vx, zc, (0.55, 0.55), (0.5, 0.5), "brass", n=1)
        m.box(B, "event_bouche_" + s, (vx - 0.75, 25.6, zc - 0.65), (vx + 0.75, 26.1, zc + 0.65), "steel_dark")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (vx, 26.3, zc), B)
    # ------------------------------------------------------------------ tapis épais sur le dôme, deux coussins, coffre d'acier
    # 1.52 (V2) : le tapis, les coussins, le coffre et les places montent avec le dessus du dôme (UP_DOME)
    m.bone("saddle", (0, 24 + UP_DOME, 2), B)
    S = "saddle"
    with m.offset((0, UP_DOME, 0), pivots=True):
        m.rbox(S, "tapis", (-6.6, 25.4, -9.4), (6.6, 27.0, 10.2), "pad", c=0.6, axis="z", corners="top")
    # le tapis retombe sur les plaques du haut de la coupole, tout autour (pans inclinés comme elles)
    def uz(f, z):
        c, ex, ey, n, w, h = f
        return (z - c[2]) / (ex[2] * w)
    R.pastille(m, S, "tapis_pan_av", F(4, 6), 0.0, 0.05, 7.6, 2.3, "leather_dark", d=0.1, t=0.5)
    R.pastille(m, S, "tapis_pan_ar", F(4, 2), 0.0, 0.05, 7.2, 2.3, "leather_dark", d=0.1, t=0.5)
    for s, sx in (("l", -1), ("r", 1)):
        j = 0 if sx > 0 else 4
        R.pastille(m, S, "tapis_pan_" + s, F(4, j), uz(F(4, j), 0.4), 0.05, 12.6, 2.3, "leather_dark", d=0.1, t=0.5)
        # sangles de cuir qui tiennent le tapis, couchées sur les plaques de la coupole, boucle de laiton
        for i, z in enumerate((-6.4, 4.4)):
            R.pastille(m, S, "sangle_tapis_%s%d" % (s, i), F(4, j), uz(F(4, j), z + 0.6), 0.0, 1.2, 2.6, "strap", d=0.45, t=0.3)
            R.pastille(m, S, "sangle_gradin_%s%d" % (s, i), F(3, j), uz(F(3, j), z + 0.6), 0.1, 1.2, 3.2, "strap", d=0.15, t=0.3)
            R.pastille(m, S, "sangle_boucle_%s%d" % (s, i), F(3, j), uz(F(3, j), z + 0.6), 0.2, 1.6, 1.2, "brass", d=0.3, t=0.3)
    with m.offset((0, UP_DOME, 0), pivots=True):
        # coussin avant raccourci derrière : les jambes du cavalier arrière passent au-dessus
        m.rbox(S, "coussin_0", (-4.6, 27.0, -8.4), (4.6, 28.4, -3.2), "cushion", c=0.6, axis="z", corners="top")
        m.box(S, "coussin_0_creux", (-3.4, 28.4, -7.6), (3.4, 28.5, -4.0), "leather_dark")
        m.bone("seat_0", (0, 28.6, -5.0), S)
        m.rbox(S, "coussin_1", (-4.4, 27.0, 5.6), (4.4, 28.4, 10.2), "cushion", c=0.6, axis="z", corners="top")
        m.box(S, "coussin_1_creux", (-3.4, 28.4, 6.4), (3.4, 28.5, 9.4), "leather_dark")
        m.bone("seat_1", (0, 28.6, 8.6), S)
        # coffre d'acier à l'arrière droit, sur le tapis, moraillon doré
        m.rbox(S, "coffre", (4.8, 27.0, 6.4), (9.4, 28.4, 10.2), "box", c=0.4, axis="z", corners="top")
        m.box(S, "coffre_couvercle", (4.6, 28.4, 6.2), (9.6, 29.0, 10.4), "box_dark")
        m.box(S, "coffre_moraillon", (4.3, 27.4, 7.8), (4.8, 28.8, 9.0), "gold")
        m.box(S, "coffre_serrure", (4.1, 27.6, 8.0), (4.3, 28.2, 8.8), "brass")
        m.box(S, "coffre_ferrure", (6.8, 27.0, 6.1), (7.6, 28.4, 6.4), "gold")

    # ------------------------------------------------------------------ cou épais, grosse tête carrée qui sort de la carapace
    # 1.52 (V2) : d'après la case 10, la tête est plus grosse (1,2 fois plus longue et plus haute) et sort franchement de
    # sous le bord : crâne plat moussu, bec (la mâchoire du haut avance et retombe devant celle du bas, ligne de bouche
    # sombre), gros yeux sombres à reflet sous une paupière, boulon de laiton derrière l'oeil. Pivot du cou avancé au
    # bord de la carapace (la tête relevée passe sous la voûte des écailles avant), tête plus en avant
    with m.offset((0, DY, 0), pivots=True):
        m.bone("neck", (0, 12.6, -19.0), B)
        N = "neck"
        # cou épais qui sort de sous le bord avant, penché (17°) : haut contre la tête, bas vers le corps (relevée, la tête
        # ne pousse pas le bout du cou dans le dôme) ; plis plus sombres peints (écailles de « skin »)
        leve = m.tourne((COU_LEVE, 0, 0), (0, 12.6, -19.0), garde=("head",))
        leve.__enter__()
        m.rbox(N, "cou", (-4.3, 9.4 + COU_BAS, -23.2), (4.3, 14.4, -13.2), "skin", c=1.8, rot=(17, 0, 0), origin=(0, 11.9, -18.2))
        m.bone("head", (0, 12.6, -21.6), N)
        H = "head"
        grand = m.scaled(TETE_K, (0, 12.6, -21.6))
        grand.__enter__()
        # tête : bloc large aux arêtes coupées, crâne plat moussu par-dessus, mâchoire du haut (museau) qui avance
        m.rbox(H, "tete", (-5.5, 10.0, -29.8), (5.5, 15.8, -20.6), "skin_head", c=1.3)
        m.rbox(H, "crane", (-4.5, 15.6, -29.4), (4.5, 16.8, -21.4), "skin_head_top", c=0.9, corners="top")
        m.rbox(H, "museau", (-4.7, 10.6, -32.2), (4.7, 15.2, -29.6), "skin_head_light", c=1.4, axis="y", corners="front")
        # bec : le bout de la mâchoire du haut retombe devant la mâchoire du bas (en retrait de 1,6 px)
        # (1.54, A2i) tête relevée : le devant de la mâchoire penche vers l'arrière et, de profil, on voyait le fond entre lui
        # et le bec (sous le bec, et dans le jour de 0,1 px qui les séparait) ; le bec descend de BEC_BAS px devant le bout
        # de la mâchoire et recule de BEC_AR px dessus
        m.box(H, "bec", (-3.5, 9.1 - BEC_BAS, -32.3), (3.5, 10.7, -30.8 + BEC_AR), "beak")
        for s, sx in (("l", -1), ("r", 1)):
            m.box(H, "narine_" + s, (min(sx * 0.8, sx * 1.8), 13.4, -32.3), (max(sx * 0.8, sx * 1.8), 14.1, -32.15), "nose_dark")
            # gros oeil sombre à reflet (2,8 px), paupière sombre au-dessus, boulon de laiton derrière (case 10)
            m.box(H, "oeil_" + s, (min(sx * 5.5, sx * 5.68), 12.0, -27.0), (max(sx * 5.5, sx * 5.68), 14.8, -24.2), "eye_black")
            # (1.54, A2f) reflet lumineux (glow) : la nuit, l'oeil n'est plus éteint
            if TETE_K != 1:  # (1.54, A2i) un texel (1 px une fois la tête agrandie), en haut de l'oeil vers l'avant
                rk = 1.0 / TETE_K
                m.box(H, "reflet_" + s, (min(sx * 5.68, sx * 5.74), 14.6 - 0.25 - rk, -26.6), (max(sx * 5.68, sx * 5.74), 14.6 - 0.25, -26.6 + rk),
                      "glow_shine" if REFLETS else "eye_shine")
            else:
                m.box(H, "reflet_" + s, (min(sx * 5.68, sx * 5.74), 13.2, -25.2), (max(sx * 5.68, sx * 5.74), 14.6, -24.2),
                      "glow_shine" if REFLETS else "eye_shine")
            m.box(H, "paupiere_" + s, (min(sx * 5.45, sx * 5.75), 14.8, -27.3), (max(sx * 5.45, sx * 5.75), 15.5, -23.9), "skin_fold")
            m.box(H, "boulon_" + s, (min(sx * 5.45, sx * 5.85), 12.2, -22.6), (max(sx * 5.45, sx * 5.85), 13.6, -21.2), "brass")
            # ligne de bouche sous le museau, qui remonte en arrière
            if MACHOIRES:
                # (1.54) la ligne de bouche s'arrête devant la joue
                m.box(H, "bouche_" + s, (min(sx * 5.45, sx * 5.58), 10.0, -29.7), (max(sx * 5.45, sx * 5.58), 10.4, JOUE[0]),
                      "nose_dark")
            else:
                m.box(H, "bouche_" + s, (min(sx * 5.45, sx * 5.58), 10.0, -29.7), (max(sx * 5.45, sx * 5.58), 10.4, -23.0), "nose_dark")
                m.box(H, "bouche_coin_" + s, (min(sx * 5.45, sx * 5.58), 10.3, -23.1), (max(sx * 5.45, sx * 5.58), 10.9, -22.2),
                      "nose_dark")
        if MACHOIRES:
            # 1.54 (mâchoires) : pivot à la charnière, en haut à l'arrière de la mâchoire ; joue de chaque côté sur la
            # charnière (le coin arrière du bas de la mâchoire recule en s'ouvrant et reste dessous jusqu'à 25°) ; bouche
            # rouge sombre dedans (palais sous la tête, gueule et langue sur la mâchoire), cachée bouche fermée
            m.bone("jaw", m.pivot_cubes((0, 10.5, -21.6)), H)
            for s, sx in (("l", -1), ("r", 1)):
                m.rbox(H, "joue_" + s, (min(sx * 4.5, sx * 5.4), 7.8, JOUE[0]), (max(sx * 4.5, sx * 5.4), 10.8, JOUE[1]),
                       "skin_head_light", c=0.7, axis="x", corners=[(-1, 1), (-1, -1)])
            m.box(H, "palais", (-4.2, 9.8, -29.6), (4.2, 11.0, -22.0), "flesh_mouth")
        else:
            m.bone("jaw", (0, 10.4, -22.0), H)
        m.rbox("jaw", "machoire", (-5.0, 7.8, -30.7), (5.0, 10.5, -21.6), "skin_head_light", c=1.0, corners="bottom")
        if MACHOIRES:
            m.box("jaw", "gueule", (-4.0, 10.3, -29.8), (4.0, 10.6, -22.2), "flesh_mouth")
            m.box("jaw", "langue", (-2.2, 10.6, -28.4), (2.2, 10.85, -23.2), "flesh_tongue")
        grand.__exit__()
        leve.__exit__()
        # -------------------------------------------------------------- queue minuscule sous le bord arrière
        m.bone("tail", (0, 6.8, 12.6), B)
        m.rbox("tail", "queue1", (-1.4, 5.6, 11.6), (1.4, 8.0, 14.4), "skin", c=0.6)
        m.bone("tail_2", (0, 6.8, 14.8), "tail")
        m.rbox("tail_2", "queue2", (-1.0, 5.9, 14.2), (1.0, 7.7, 15.8), "skin", c=0.45)
        m.bone("tail_3", (0, 6.8, 16.2), "tail_2")
        m.box("tail_3", "queue3", (-0.6, 6.2, 15.6), (0.6, 7.4, 16.6), "skin_dark")
    # ------------------------------------------------------------------ pattes trapues écailleuses, griffes claires
    # 1.51 (V2) : pattes refaites (patte() plus bas) : haut écailleux, pli du coude moussu centré sur le pivot du bas de
    # patte, pied écailleux posé à plat, griffes beige clair
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z in LEG_Z.items():
            patte(m, s, sx, fb, z)
    return m


# cuirs serrés sur la peau, qui plient avec la jointure (rendu.flesh_names)
SKIN = ()

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=40, el=12, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.1, 1.7],
    "echelle": 1.0,
    "allure": "rampant",
    "vitesse": {"pas": 1.5, "course": 3.5, "acceleration": 1.0, "virage": 3.0, "recul": 1.0},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 8.5, "hauteur": 2.6},
    "sons": {"pas": "minecraft:entity.turtle.shamble", "cri": "minecraft:entity.turtle.ambient_land",
             "souffle": "minecraft:entity.turtle.shamble_baby", "meca": "minecraft:block.piston.extend"},
    "fumee": "vapeur",
}
