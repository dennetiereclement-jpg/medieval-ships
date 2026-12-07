"""Mobilier des habitacles des caravanes 1 a 5 (1.43.0, equipe M1) : briques communes (commode, armoire,
bibliotheque, chandelier, torchere, rateliers, armure, bouquets d'herbes sechees, bureau...) et un amenagement par
theme, appele par la fonction decor de chaque generateur (royale, guerrier, druide, arcanique, ingenieur).

Zones libres de l'habitacle (repere de construction ; cote s = +1 : flanc +x, s = -1 : flanc -x) :
  - sous la grande fenetre : |x| 0.535 .. 0.88, z 0.20 .. 0.90, dessus <= 1.60 (appui interieur de la fenetre a 1.66) ;
  - coin avant : |x| 0.56 .. 0.88, z 1.06 .. 1.33 (entre le montant d'arceau avant, z 1.0, et la paroi avant), haut
    <= 2.62 (corniche interieure a 2.66) ;
  - etagere du fond (dessus 2.51, z -1.95 .. -1.79), table (dessus 1.47 ; |x| <= 0.13 : les jambes des passagers
    passent au-dessus de ses bords) ;
  - montants d'arceau z = -0.85 au-dessus de y = 2.13 (entre les tetes des passagers), faite et arceaux.
Les volumes des passagers assis (planches_143.seat_check) et le debattement de la porte arriere restent vides. Les
pieces rapportees sont des blocs vanilla (ou de mods avec un repli vanilla) : sans elles le mobilier du modele suffit.

Regle de conception (audit a zero defaut) : deux faces paralleles qui se recouvrent sont a 0.02 au moins l'une de
l'autre, ou l'une est enfoncee dans une boite du meme repere qui la depasse (face cachee, retiree).
"""
import numpy as np

import caravane_base as B
import caravane_decor as D

cl = B.cl
YF = B.Y_FLOOR
TABLE_Y = 1.47
SHELF_Y = 2.51
SIDE_Z = (0.22, 0.88)
CORNER_Z = (1.06, 1.33)


def X(s, a, b):
    """Intervalle x (repere de construction) des distances a..b vers la paroi du cote s."""
    return (s * a, s * b) if s > 0 else (s * b, s * a)


def aisle(s):
    """Face tournee vers l'allee pour un meuble adosse a la paroi du cote s."""
    return "-x" if s > 0 else "+x"


# ---------------------------------------------------------------- meubles
def commode(m, cs, name, s, z0=SIDE_Z[0], z1=SIDE_Z[1], top=1.56, body="planks", front="paint_h", top_mat="planks",
            knob="trim", n=3):
    """Commode adossee a la paroi : caisse, plateau debordant, n tiroirs en facade et leurs boutons. Renvoie le y du
    dessus du plateau."""
    xa, xb = X(s, 0.56, 0.86)
    m.box(cs, name, xa, YF - 0.02, z0, xb, top - 0.035, z1, body)  # enfonce de 0.005 dans le plateau
    xa, xb = X(s, 0.535, 0.88)
    m.box(cs, name + "_plateau", xa, top - 0.04, z0 - 0.02, xb, top, z1 + 0.02,
          {"all": top_mat, "+z": "beam_h", "-z": "beam_h", aisle(s): "beam_h"})
    h0, h1 = YF + 0.06, top - 0.08
    dh = (h1 - h0) / n
    zc = (z0 + z1) / 2
    for k in range(n):
        ya, yb = h0 + k * dh + 0.015, h0 + (k + 1) * dh - 0.015
        xa, xb = X(s, 0.54, 0.57)
        m.box(cs, "%s_tiroir%d" % (name, k), xa, ya, z0 + 0.04, xb, yb, z1 - 0.04, front)
        xa, xb = X(s, 0.515, 0.55)
        yc = (ya + yb) / 2
        m.box(cs, "%s_bouton%d" % (name, k), xa, yc - 0.02, zc - 0.035, xb, yc + 0.02, zc + 0.035, knob)
    return top


def console(m, cs, name, s, z0=SIDE_Z[0], z1=SIDE_Z[1], top=1.44, wood="planks", leg="dbeam_v", apron="beam_h",
            shelf=YF + 0.08):
    """Console sur quatre pieds adossee a la paroi (1.44.0 : a la place des coffres et du bahut) : plateau debordant,
    ceinture cote allee, tablette basse. Renvoie le y du dessus du plateau."""
    xa, xb = X(s, 0.535, 0.88)
    m.box(cs, name + "_plateau", xa, top - 0.05, z0 - 0.02, xb, top, z1 + 0.02,
          {"all": wood, "+z": "beam_h", "-z": "beam_h", aisle(s): "beam_h"})
    for i, (a, b) in enumerate(((0.56, 0.62), (0.80, 0.86))):
        for k, (za, zb) in enumerate(((z0, z0 + 0.06), (z1 - 0.06, z1))):
            xa, xb = X(s, a, b)
            m.box(cs, "%s_pied%d%d" % (name, i, k), xa, YF - 0.02, za, xb, top - 0.045, zb,
                  {"all": leg, "+y": "end", "-y": "end"})
    # ceinture : faces a 0.02 des faces des pieds, dessus contre le plateau (face cachee retiree)
    xa, xb = X(s, 0.54, 0.58)
    m.box(cs, name + "_ceinture", xa, top - 0.13, z0 + 0.02, xb, top - 0.05, z1 - 0.02, apron)
    xa, xb = X(s, 0.58, 0.84)
    m.box(cs, name + "_tablette", xa, shelf - 0.03, z0 + 0.03, xb, shelf, z1 - 0.03,
          {"all": wood, aisle(s): "beam_h"})
    return top


def armoire(m, cs, name, s, h=2.56, body="paint_v", crown="beam_h", knob="trim", panels=("panel_low", "panel_up")):
    """Armoire haute dans le coin avant : caisse, corniche, deux panneaux de porte encadres, bouton."""
    z0, z1 = CORNER_Z
    xa, xb = X(s, 0.58, 0.87)
    m.box(cs, name, xa, YF - 0.02, z0 + 0.02, xb, h - 0.06, z1 - 0.02, body)
    xa, xb = X(s, 0.56, 0.88)
    m.box(cs, name + "_corniche", xa, h - 0.06, z0, xb, h, z1, {"all": crown, "+y": "planks"})
    xa, xb = X(s, 0.56, 0.59)
    for k, (ya, yb) in enumerate(((YF + 0.08, YF + 0.62), (YF + 0.68, h - 0.12))):
        m.box(cs, "%s_panneau%d" % (name, k), xa, ya, z0 + 0.05, xb, yb, z1 - 0.05, {"all": body, aisle(s): panels[k]})
    xa, xb = X(s, 0.535, 0.57)
    m.box(cs, name + "_bouton", xa, 1.80, z0 + 0.075, xb, 1.88, z0 + 0.11, knob)


def bibliotheque(m, cs, name, s, levels=(1.14, 1.56, 1.98), h=2.45, books=(0.24, 0.24, 0.22), wood="planks"):
    """Bibliotheque ouverte dans le coin avant : joues, fond, dessus, tablettes garnies de rangees de livres."""
    z0, z1 = CORNER_Z
    for k, (za, zb) in enumerate(((z0, z0 + 0.04), (z1 - 0.04, z1))):
        xa, xb = X(s, 0.58, 0.87)
        m.box(cs, "%s_joue%d" % (name, k), xa, YF - 0.02, za, xb, h, zb, {"all": wood, "+y": "end"})
    # fond enfonce dans la paroi (ses faces restent a 0.02 au moins de la cimaise, des joues et du dessus)
    xa, xb = X(s, 0.83, 0.93)
    m.box(cs, name + "_fond", xa, YF, z0 + 0.02, xb, h + 0.02, z1 - 0.02, wood)
    xa, xb = X(s, 0.56, 0.88)
    m.box(cs, name + "_dessus", xa, h, z0, xb, h + 0.04, z1, {"all": "beam_h", "+y": wood})
    for k, y in enumerate(levels):
        xa, xb = X(s, 0.60, 0.84)
        m.box(cs, "%s_tablette%d" % (name, k), xa, y - 0.045, z0 + 0.04, xb, y, z1 - 0.04,
              {"all": wood, aisle(s): "beam_h"})
        if k < len(books) and books[k]:
            xa, xb = X(s, 0.63, 0.835)
            m.box(cs, "%s_livres%d" % (name, k), xa, y - 0.01, z0 + 0.06, xb, y + books[k], z1 - 0.06,
                  {"all": "leather", aisle(s): "books"})


def candelabre(m, cs, name, c, metal="gold", light="chaude", halo=0.55):
    """Chandelier a trois branches (dans le plan x = c[0], branches le long de z) : pied, tige, bras, coupelles,
    bougies, flammes lumineuses ; halo (piece rapportee sans objet) au-dessus."""
    x, y, z = c
    m.cbox(cs, name + "_pied", (x, y + 0.01, z), (0.12, 0.04, 0.12), metal)
    m.box(cs, name + "_tige", x - 0.016, y + 0.02, z - 0.016, x + 0.016, y + 0.30, z + 0.016, metal)
    m.box(cs, name + "_bras", x - 0.035, y + 0.22, z - 0.12, x + 0.035, y + 0.26, z + 0.12, metal)
    top = 0.0
    for k, (dz, y0) in enumerate(((-0.10, y + 0.24), (0.0, y + 0.30), (0.10, y + 0.24))):
        # coupelle a cheval sur le bras : dessous et dessus a 0.02 des faces du bras
        m.box(cs, "%s_coupelle%d" % (name, k), x - 0.056, y0, z + dz - 0.04, x + 0.056, y0 + 0.04, z + dz + 0.04, metal)
        m.box(cs, "%s_bougie%d" % (name, k), x - 0.02, y0 + 0.02, z + dz - 0.02, x + 0.02, y0 + 0.13, z + dz + 0.02,
              "candle")
        m.box(cs, "glow_%s_flamme%d" % (name, k), x - 0.012, y0 + 0.13, z + dz - 0.012, x + 0.012, y0 + 0.18,
              z + dz + 0.012, "glow_flame")
        top = max(top, y0 + 0.18)
    cl.attach(m, "caisse", None, (x, top - 0.03, z), halo, light=light)
    m.info.setdefault("lights", []).append((x, top - 0.03, z))
    return top


def torchere(m, cs, name, s, z=1.195, metal="gold", light="chaude", top=1.92):
    """Torchere (grand bougeoir sur pied) dans le coin avant."""
    x = s * 0.72
    m.cbox(cs, name + "_pied", (x, YF + 0.01, z), (0.20, 0.06, 0.20), metal)
    m.box(cs, name + "_fut", x - 0.02, YF + 0.04, z - 0.02, x + 0.02, top - 0.02, z + 0.02, metal)
    m.cbox(cs, name + "_coupelle", (x, top - 0.005, z), (0.14, 0.03, 0.14), metal)
    m.box(cs, name + "_bougie", x - 0.03, top, z - 0.03, x + 0.03, top + 0.16, z + 0.03, "candle")
    m.box(cs, "glow_%s_flamme" % name, x - 0.016, top + 0.16, z - 0.016, x + 0.016, top + 0.22, z + 0.016, "glow_flame")
    cl.attach(m, "caisse", None, (x, top + 0.19, z), 0.6, light=light)
    m.info.setdefault("lights", []).append((x, top + 0.19, z))


def lambrequins(m, cs, s, z0=-1.75, z1=1.00, n=3, y0=2.50, y1=2.66):
    """Lambrequin de velours festonne sous la corniche interieure (n troncons : festons a l'echelle)."""
    for k in range(n):
        za = z0 + (z1 - z0) * k / n
        zb = z0 + (z1 - z0) * (k + 1) / n
        m.plane_zy(cs, "draperie_%d%d" % (s > 0, k), za, y0, zb, y1, s * 0.78, "cut_valance", flip=(s < 0))


def livres(m, cs, name, x0, x1, y, z0=-1.92, z1=-1.80, mat="leather"):
    """Rangee de livres debout sur l'etagere du fond (dos vers l'interieur, +z)."""
    m.box(cs, name, x0, y - 0.01, z0, x1, y + 0.20, z1, {"all": mat, "+z": "books"})


def gobelet(m, cs, name, x, z, y=SHELF_Y, metal="gold"):
    m.box(cs, name + "_pied", x - 0.035, y - 0.01, z - 0.035, x + 0.035, y + 0.03, z + 0.035, metal)
    m.box(cs, name, x - 0.05, y + 0.03, z - 0.05, x + 0.05, y + 0.13, z + 0.05, metal)


def bocal(m, cs, name, x, z, y, h=0.12, r=0.045):
    """Bocal de verre bouche de liege."""
    m.box(cs, name, x - r, y - 0.01, z - r, x + r, y + h, z + r, "glass")
    m.box(cs, name + "_bouchon", x - r + 0.02, y + h - 0.01, z - r + 0.02, x + r - 0.02, y + h + 0.04, z + r - 0.02,
          "cork")


def epee(m, cs, name, x, z, y0, L=0.40, blade="steel", guard="iron", grip="leather", pommel="trim"):
    """Epee debout, pointe en bas (lame dans le plan x = cte, garde le long de z)."""
    m.box(cs, name + "_lame", x - 0.016, y0, z - 0.025, x + 0.016, y0 + L, z + 0.025, blade)
    m.box(cs, name + "_garde", x - 0.025, y0 + L, z - 0.08, x + 0.025, y0 + L + 0.035, z + 0.08, guard)
    m.box(cs, name + "_fusee", x - 0.016, y0 + L + 0.035, z - 0.016, x + 0.016, y0 + L + 0.15, z + 0.016, grip)
    m.box(cs, name + "_pommeau", x - 0.028, y0 + L + 0.15, z - 0.028, x + 0.028, y0 + L + 0.20, z + 0.028, pommel)


def hache(m, cs, name, x, z, y0, L=0.58, sgn=1):
    """Hache debout, fer en haut (manche dans le plan x = cte, fer vers z + sgn)."""
    m.box(cs, name + "_manche", x - 0.016, y0, z - 0.02, x + 0.016, y0 + L, z + 0.02, "dbeam_v")
    za, zb = sorted((z, z + sgn * 0.13))
    m.box(cs, name + "_fer", x - 0.035, y0 + L - 0.14, za, x + 0.035, y0 + L - 0.02, zb, "steel")


def bouquet(m, cs, name, x, z, ytop, h=0.27, w=0.15):
    """Bouquet d'herbes sechees pendu tete en bas : deux plans decoupes croises."""
    m.plane_zy(cs, name + "_a", z - w / 2, ytop - h, z + w / 2, ytop, x, "cut_herbs")
    m.plane_xy(cs, name + "_b", x - w / 2, ytop - h, x + w / 2, ytop, z, "cut_herbs", flip=True)


def octo_v(m, cs, name, x, z, y0, y1, r, side, ends):
    """Prisme octogonal debout pose en y0 : carre aligne (dessous au contact du support : face cachee retiree) et
    carre a 45 deg raccourci de 0.02 aux deux bouts (aucune face parallele a moins de 0.02)."""
    a = 2 * r * np.cos(np.pi / 8)
    m.box(cs, name + "_0", x - a / 2, y0, z - a / 2, x + a / 2, y1, z + a / 2, {"all": side, "+y": ends, "-y": ends})
    m.rbox(cs, name + "_1", (x, (y0 + y1) / 2, z), (a, y1 - y0 - 0.04, a), {"all": side, "+y": ends, "-y": ends},
           cl._ry(45))


def pot_fleuri(m, item, pos, size=0.42, bone="caisse"):
    """Plante en pot vanilla (piece rapportee) posee en pos (centre du dessous, enfonce de 0.005)."""
    x, y, z = pos
    cl.attach(m, bone, item, (x, y - 0.005, z), size)




# ---------------------------------------------------------------- amenagements par theme
def royale(m, cs, opts):
    """Velours (lambrequins festonnes), console peinte a ceinture d'or garnie d'un coussin et d'un globe (tapis
    roule dessous), commode laquee, livres couches et pot decore, chandelier d'or sur la table, armoire peinte et
    torchere aux coins avant, gobelets et livres sur l'etagere. 1.44.0 : ni coffre ni coffret."""
    # console sous la fenetre +x : coussin de velours et globe d'or dessus, tapis de velours roule sur la tablette
    yt = console(m, cs, "console", 1, top=1.44, leg="paint_v", apron="trim")
    m.box(cs, "console_coussin", 0.59, yt - 0.02, 0.36, 0.77, yt + 0.06, 0.74, {"all": "cloth", "+y": "cushion"})
    m.rbox(cs, "globe_or_0", (0.68, yt + 0.09, 0.55), (0.10, 0.10, 0.10), "gold", cl._ry(45))
    m.rbox(cs, "globe_or_1", (0.68, yt + 0.09, 0.55), (0.10, 0.13, 0.07), "gold", cl._rx(45))
    tapis_roule(m, cs, "console_tapis", 1, "cloth")
    # commode laquee sous la fenetre -x : deux livres couches et pot decore (vanilla)
    top = commode(m, cs, "commode", -1, front="chest_paint", knob="gold")
    livres_couches(m, cs, "livres_commode", -0.71, 0.39, top)
    pot_fleuri(m, "minecraft:decorated_pot", (-0.70, top, 0.72), 0.30)
    # table : chandelier d'or
    candelabre(m, cs, "chandelier", (0.0, TABLE_Y - 0.01, -0.85))
    # coins avant : armoire peinte (+x), torchere (-x)
    armoire(m, cs, "armoire", 1, body="paint_v", crown="trim", knob="gold")
    torchere(m, cs, "torchere", -1)
    for s in (1, -1):
        lambrequins(m, cs, s)
    # etagere du fond : livres et gobelets d'or
    livres(m, cs, "livres_etagere_0", 0.50, 0.78, SHELF_Y, mat="leather")
    livres(m, cs, "livres_etagere_1", -0.78, -0.56, SHELF_Y, mat="cloth")
    for k, x in enumerate((-0.12, 0.12)):
        gobelet(m, cs, "gobelet_%d" % k, x, -1.86)


def tapis_roule(m, cs, name, s, mat, r=0.055):
    """Tapis roule couche dans le long sur la tablette basse d'une console (entre ses pieds)."""
    yc = YF + 0.08 - 0.01 + r * np.cos(np.pi / 8)
    x = s * 0.71
    cl.roll(m, cs, name, (x, yc, SIDE_Z[0] + 0.12), (x, yc, SIDE_Z[1] - 0.12), r, mat=mat, straps=(0.3, 0.7))


def livres_couches(m, cs, name, x, z, y):
    """Deux livres couches l'un sur l'autre (le second tourne de 12 degres), poses en y."""
    m.box(cs, name + "_0", x - 0.09, y - 0.01, z - 0.11, x + 0.09, y + 0.05, z + 0.11,
          {"all": "page", "+y": "leather", "-y": "leather", "-x": "leather"})
    m.rbox(cs, name + "_1", (x + 0.01, y + 0.055, z), (0.15, 0.05, 0.19),
           {"all": "page", "+y": "cloth", "-y": "cloth", "-x": "cloth"}, cl._ry(12.0))


def panoplie(m, cs, s, z=-0.85, yc=2.37):
    """Bouclier peint sur le montant d'arceau, deux lances croisees derriere (legerement inclinees : aucune face
    parallele a la paroi ni au montant)."""
    m.plane_zy(cs, "panoplie_bouclier_%d" % (s > 0), z - 0.17, yc - 0.21, z + 0.17, yc + 0.21, s * 0.79, "cut_shield",
               flip=(s < 0))
    for k, sg in enumerate((1, -1)):
        a = np.array((s * (0.838 + 0.014 * k), yc - 0.23, z - sg * 0.20))
        b = np.array((s * (0.852 - 0.014 * k), yc + 0.23, z + sg * 0.20))
        m.seg(cs, "panoplie_lance_%d%d" % (s > 0, k), tuple(a), tuple(b), 0.032, 0.035, "dbeam", up=(1, 0, 0))
        d = (b - a) / np.linalg.norm(b - a)
        m.seg(cs, "panoplie_fer_%d%d" % (s > 0, k), tuple(b - d * 0.03), tuple(b + d * 0.09), 0.04, 0.06, "steel",
              up=(1, 0, 0))


def guerrier(m, cs, opts):
    """Ratelier d'armes sous la fenetre +x (epees et hache), mannequin en armure au coin avant -x (tabard aux armes),
    panoplies (bouclier et lances) sur les montants d'arceau, table d'armes (casque, masse d'armes, cape roulee) sous
    la fenetre -x (1.44.0 : a la place du coffre ferre), faisceau de lances au
    coin avant +x, carte et dague sur la table, rouleaux et pierre a aiguiser sur l'etagere."""
    # ratelier : socle, deux montants, lisse haute ; armes debout appuyees a la lisse
    m.box(cs, "ratelier_socle", 0.58, YF - 0.02, 0.24, 0.88, YF + 0.08, 0.86, {"all": "dbeam_h", "+y": "planks"})
    for k, (za, zb) in enumerate(((0.26, 0.32), (0.78, 0.84))):
        m.box(cs, "ratelier_montant_%d" % k, 0.80, YF + 0.06, za, 0.86, 1.58, zb, {"all": "dbeam_v", "+y": "end"})
    m.box(cs, "ratelier_lisse", 0.78, 1.46, 0.30, 0.84, 1.54, 0.80, {"all": "dbeam_h", "+z": "end", "-z": "end"})
    epee(m, cs, "ratelier_epee_0", 0.735, 0.40, YF + 0.06)
    hache(m, cs, "ratelier_hache", 0.735, 0.55, YF + 0.06, sgn=1)
    epee(m, cs, "ratelier_epee_1", 0.735, 0.74, YF + 0.06, L=0.36)
    # mannequin en armure (coin avant -x, face aux places)
    x0, z0 = -0.64, 1.20
    m.cbox(cs, "mannequin_socle", (x0, YF + 0.01, z0), (0.24, 0.06, 0.22), "dbeam_h")
    m.box(cs, "mannequin_poteau", x0 - 0.02, YF + 0.04, z0 - 0.02, x0 + 0.02, 1.64, z0 + 0.02, "dbeam_v")
    m.box(cs, "mannequin_cuirasse", x0 - 0.14, 1.62, z0 - 0.08, x0 + 0.14, 2.02, z0 + 0.08, "iron")
    # tabard de drap (1.44.0 : plus de plan a la texture de banniere, qui passait pour un drapeau)
    m.box(cs, "mannequin_tabard", x0 - 0.12, 1.44, z0 - 0.135, x0 + 0.12, 1.90, z0 - 0.10, "cloth")
    for k, (xa, xb) in enumerate(((x0 - 0.18, x0 - 0.10), (x0 + 0.10, x0 + 0.18))):
        m.box(cs, "mannequin_epauliere_%d" % k, xa, 1.92, z0 - 0.10, xb, 2.04, z0 + 0.10, "iron")
    m.box(cs, "mannequin_casque", x0 - 0.07, 2.02, z0 - 0.07, x0 + 0.07, 2.20, z0 + 0.07, "iron")
    m.box(cs, "mannequin_visiere", x0 - 0.05, 2.10, z0 - 0.09, x0 + 0.05, 2.13, z0 - 0.05, "soot")
    m.box(cs, "mannequin_cimier", x0 - 0.015, 2.20, z0 - 0.06, x0 + 0.015, 2.29, z0 + 0.06, "trim")
    for s in (1, -1):
        panoplie(m, cs, s)
    # table d'armes sous la fenetre -x : casque a visiere et cimier, masse d'armes couchee, cape roulee dessous
    yt = console(m, cs, "table_armes", -1, top=1.44, wood="dplanks", leg="dbeam_v", apron="dbeam_h")
    xc, zc = -0.72, 0.40
    m.box(cs, "table_casque", xc - 0.07, yt - 0.01, zc - 0.07, xc + 0.07, yt + 0.16, zc + 0.07, "iron")
    m.box(cs, "table_casque_visiere", xc + 0.06, yt + 0.07, zc - 0.04, xc + 0.09, yt + 0.10, zc + 0.04, "soot")
    m.box(cs, "table_casque_cimier", xc - 0.015, yt + 0.14, zc - 0.05, xc + 0.015, yt + 0.23, zc + 0.05, "trim")
    m.box(cs, "table_masse_manche", -0.725, yt - 0.005, 0.56, -0.695, yt + 0.025, 0.84, "dbeam_h")
    m.box(cs, "table_masse_tete", -0.75, yt - 0.005, 0.78, -0.67, yt + 0.075, 0.86, "iron")
    tapis_roule(m, cs, "table_cape", -1, "cloth")
    # faisceau de lances au coin avant +x : socle, collier, trois lances
    zc = 1.195
    m.cbox(cs, "faisceau_socle", (0.72, YF + 0.02, zc), (0.24, 0.08, 0.20), "dbeam_h")
    for k, dz in enumerate((-0.06, 0.0, 0.06)):
        xx = 0.72 + (0.04 if k == 1 else -0.02)
        yt = 2.30 + (0.06 if k == 1 else 0.0)
        m.box(cs, "faisceau_hampe_%d" % k, xx - 0.016, YF + 0.04, zc + dz - 0.016, xx + 0.016, yt, zc + dz + 0.016,
              "dbeam_v")
        m.rbox(cs, "faisceau_fer_%d" % k, (xx, yt + 0.04, zc + dz), (0.035, 0.14, 0.05), "steel", cl._ry(45))
    m.box(cs, "faisceau_collier", 0.64, 1.86, zc - 0.095, 0.82, 1.90, zc + 0.095, "iron")
    # table : carte et dague
    m.box(cs, "carte_table", -0.12, TABLE_Y - 0.01, -1.12, 0.12, TABLE_Y + 0.022, -0.72,
          {"all": "planks", "+y": "carte"})
    m.box(cs, "dague_lame", -0.06, TABLE_Y - 0.005, -0.60, 0.06, TABLE_Y + 0.027, -0.565, "steel")
    m.box(cs, "dague_garde", 0.06, TABLE_Y - 0.005, -0.625, 0.08, TABLE_Y + 0.05, -0.54, "iron")
    # etagere : rouleaux, pierre a aiguiser, gobelet d'etain
    for k, xa in enumerate((-0.70, 0.40)):
        cl.roll(m, cs, "rouleau_etagere_%d" % k, (xa, SHELF_Y + 0.035, -1.86), (xa + 0.26, SHELF_Y + 0.035, -1.86),
                0.045,
                straps=())
    m.box(cs, "pierre_aiguiser", -0.12, SHELF_Y - 0.01, -1.90, 0.08, SHELF_Y + 0.05, -1.83, "iron")
    gobelet(m, cs, "gobelet_etain", 0.20, -1.86, metal="iron")


def druide(m, cs, opts):
    """Herbes sechees pendues a deux perches sous les arceaux, racines pendues au faite (pieces rapportees),
    armoire a simples (tiroirs) garnie d'un mortier et de bocaux, marmite (Farmer's Delight, repli chaudron) et
    fougere sur une desserte (1.44.0 : a la place du bahut), etagere a plantes et azalee en pot aux coins avant,
    pots fleuris et bocaux sur l'etagere du fond, planche a decouper (repli : plaque de chene) et botte d'herbes sur
    la table."""
    for s in (1, -1):
        xa, xb = X(s, 0.64, 0.68)
        m.box(cs, "perche_herbes_%d" % (s > 0), xa, 2.84, -1.75, xb, 2.88, 0.95,
              {"all": "beam_h", "+z": "end", "-z": "end"})
        for k, z in enumerate((-1.45, -1.05, -0.40, 0.05, 0.55)):
            bouquet(m, cs, "herbes_%d%d" % (s > 0, k), s * 0.66, z, 2.85, h=0.27 if k % 2 else 0.24)
    for z in (-0.30, 0.55):
        cl.attach(m, "caisse", "minecraft:hanging_roots", (0.0, B.RIDGE_Y - 0.40, z), 0.40, support=False)
    # armoire a simples sous la fenetre +x : mortier et pilon, bocaux
    top = commode(m, cs, "armoire_simples", 1, front="chest", knob="iron", n=3)
    octo_v(m, cs, "mortier", 0.72, 0.34, top, top + 0.09, 0.06, "iron", "soot")
    m.rbox(cs, "pilon", (0.70, top + 0.12, 0.36), (0.03, 0.16, 0.03), "planks_v", cl._rz(25.0))
    for k, (z, h) in enumerate(((0.52, 0.12), (0.64, 0.09), (0.76, 0.14))):
        bocal(m, cs, "bocal_%d" % k, 0.72, z, top, h=h)
    # desserte sous la fenetre -x : marmite (repli chaudron) et fougere en pot, bocaux sur la tablette basse
    top = console(m, cs, "desserte", -1, top=1.34, leg="beam_v")
    for k, (z, h) in enumerate(((0.40, 0.08), (0.55, 0.09), (0.70, 0.07))):
        bocal(m, cs, "desserte_bocal_%d" % k, -0.71, z, YF + 0.08, h=h)
    cl.attach(m, "caisse", "farmersdelight:cooking_pot", (-0.70, top - 0.005, 0.40), 0.34,
              fallback="minecraft:cauldron")
    pot_fleuri(m, "minecraft:potted_fern", (-0.71, top, 0.74), 0.40)
    # coin avant +x : etagere a plantes ; coin avant -x : azalee en pot sur un tabouret
    bibliotheque(m, cs, "etagere_plantes", 1, levels=(1.25, 1.65, 2.05), h=2.40, books=())
    for y, it in ((1.25, "minecraft:potted_azure_bluet"), (1.65, "minecraft:potted_red_tulip"),
                  (2.05, "minecraft:potted_blue_orchid")):
        pot_fleuri(m, it, (0.72, y, 1.195), 0.36)
    m.box(cs, "tabouret", -0.84, YF - 0.02, 1.08, -0.58, 1.40, 1.31, {"all": "planks_v", "+y": "planks"})
    pot_fleuri(m, "minecraft:potted_flowering_azalea_bush", (-0.71, 1.40, 1.195), 0.42)
    # etagere du fond : pots fleuris et bocaux
    for x, it in ((-0.62, "minecraft:potted_oxeye_daisy"), (0.62, "minecraft:potted_allium")):
        pot_fleuri(m, it, (x, SHELF_Y, -1.86), 0.34)
    for k, x in enumerate((-0.25, 0.0, 0.25)):
        bocal(m, cs, "bocal_etagere_%d" % k, x, -1.86, SHELF_Y, h=0.10 + 0.03 * (k % 2))
    # table : planche a decouper et botte d'herbes
    cl.attach(m, "caisse", "farmersdelight:cutting_board", (0.0, TABLE_Y, -1.05), 0.40,
              fallback="minecraft:oak_pressure_plate")
    m.box(cs, "botte_herbes", -0.10, TABLE_Y - 0.01, -0.62, 0.10, TABLE_Y + 0.04, -0.56, "moss")


def arcanique(m, cs, opts):
    """Boule de cristal lumineuse sur pied d'or (table), pupitre au grimoire ouvert et chandelles (-x), table
    d'alchimie aux fioles lumineuses et grimoires (+x), bibliotheque (coin avant +x), grand cristal lumineux sur
    piedestal (coin avant -x), grappes d'amethyste (pieces rapportees), grimoires et fioles sur l'etagere du fond."""
    # boule de cristal
    y, zo = TABLE_Y - 0.01, -0.85
    m.cbox(cs, "orbe_pied", (0.0, y + 0.015, zo), (0.13, 0.05, 0.13), "gold")
    m.box(cs, "orbe_tige", -0.02, y + 0.03, zo - 0.02, 0.02, y + 0.10, zo + 0.02, "gold")
    m.cbox(cs, "orbe_coupe", (0.0, y + 0.11, zo), (0.10, 0.05, 0.10), "gold")
    m.rbox(cs, "glow_orbe_0", (0.0, y + 0.19, zo), (0.15, 0.15, 0.15), "glow_orb", cl._ry(45))
    m.cbox(cs, "glow_orbe_1", (0.0, y + 0.19, zo), (0.17, 0.07, 0.10), "glow_orb")
    cl.attach(m, "caisse", None, (0.0, y + 0.19, zo), 0.6, light="violette")
    m.info.setdefault("lights", []).append((0.0, y + 0.19, zo))
    # pupitre (-x) : bas de commode, pupitre incline (et sa cale), grimoire ouvert, deux chandelles
    top = commode(m, cs, "pupitre", -1, top=1.40, front="chest_paint", knob="gold", n=1)
    fr = cl.Frame((-0.70, top + 0.06, 0.55), cl._rz(-18.0))
    m.fbox(cs, "pupitre_plan", fr, (-0.70, top + 0.06, 0.55), (0.30, 0.04, 0.50), "planks")
    m.fbox(cs, "grimoire_ouvert", fr, (-0.70, top + 0.095, 0.55), (0.22, 0.03, 0.30), {"all": "leather", "+y": "page"})
    m.box(cs, "pupitre_cale", -0.84, top - 0.01, 0.32, -0.78, top + 0.07, 0.78, "planks")
    for k, z in enumerate((0.25, 0.85)):
        m.box(cs, "chandelle_%d" % k, -0.62, top - 0.01, z - 0.025, -0.57, top + 0.14, z + 0.025, "candle")
        m.box(cs, "glow_chandelle_flamme_%d" % k, -0.6106, top + 0.14, z - 0.0156, -0.5794, top + 0.19, z + 0.0156,
              "glow_flame")
    # table d'alchimie (+x) : fioles lumineuses, grimoires empiles
    top = commode(m, cs, "alchimie", 1, front="chest_paint", knob="gold", n=3)
    D.fioles(m, cs, top, ((0.70, 0.30, "v", 0.13), (0.66, 0.42, "b", 0.10), (0.71, 0.54, "g", 0.12)))
    m.box(cs, "grimoires_0", 0.60, top - 0.01, 0.62, 0.82, top + 0.07, 0.84, {"all": "leather", "-x": "books"})
    m.rbox(cs, "grimoires_1", (0.69, top + 0.08, 0.73), (0.18, 0.06, 0.16), {"all": "cloth", "-x": "books"},
           cl._ry(12.0))
    # coin avant +x : bibliotheque ; coin avant -x : cristal lumineux sur piedestal
    bibliotheque(m, cs, "bibliotheque", 1)
    m.box(cs, "piedestal", -0.84, YF - 0.02, 1.08, -0.58, 1.50, 1.31, {"all": "chest_paint", "+y": "trim"})
    for k, (dx, dz, h, r, ax, az) in enumerate(((0.0, 0.0, 0.62, 0.11, 0.0, 0.0), (0.06, 0.05, 0.36, 0.07, 14.0, -12.0),
                                                (-0.06, -0.04, 0.40, 0.07, -12.0, 14.0))):
        c = (-0.71 + dx, 1.48 + h / 2, 1.195 + dz)
        m.rbox(cs, "glow_cristal_int_%d" % k, c, (r, h, r), "glow_crystal", cl._rz(az) @ cl._rx(ax) @ cl._ry(45))
    cl.attach(m, "caisse", None, (-0.71, 1.85, 1.195), 0.7, light="violette")
    m.info.setdefault("lights", []).append((-0.71, 1.85, 1.195))
    # etagere du fond : grappes d'amethyste (vanilla), grimoires, fioles
    for x, it, sz in ((-0.70, "minecraft:amethyst_cluster", 0.34), (0.70, "minecraft:amethyst_cluster", 0.30),
                      (0.30, "minecraft:large_amethyst_bud", 0.26)):
        cl.attach(m, "caisse", it, (x, SHELF_Y - 0.005, -1.86), sz)
    livres(m, cs, "grimoires_etagere", -0.48, -0.20, SHELF_Y, mat="cloth")
    D.fioles(m, cs, SHELF_Y, ((-0.06, -1.86, "r", 0.10), (0.08, -1.86, "v", 0.12)))


def engrenage_plat(m, cs, name, x, y, z, r=0.07, mat="brass"):
    """Petit engrenage couche (deux boites a 45 deg : disque et dents)."""
    m.rbox(cs, name + "_0", (x, y + 0.025, z), (2 * r, 0.05, 2 * r), mat, cl._ry(22.5))
    m.rbox(cs, name + "_1", (x, y + 0.025, z), (2 * r + 0.04, 0.09, 0.05), mat, cl._ry(-22.5))


def ingenieur(m, cs, opts):
    """Etabli (+x) a etau, plan, marteau, engrenages et lampe de cuivre (piece rapportee) ; table a dessin (-x) au
    plan epingle ; panneau a outils sur la paroi avant, armoire de toles au coin avant -x, tonnelet de pieces (piece
    rapportee) au coin avant +x ; engrenage tournant (os engrenage_x_2) sur le montant d'arceau -x et plan epingle sur
    celui de +x ; plans sur la table ; engrenages, burette et bocal de boulons sur l'etagere du fond."""
    # etabli
    m.box(cs, "etabli_plateau", 0.54, 1.50, 0.22, 0.88, 1.57, 0.88,
          {"all": "dplanks", "-x": "dbeam_h", "+z": "end", "-z": "end"})
    for k, (za, zb) in enumerate(((0.25, 0.31), (0.79, 0.85))):
        m.box(cs, "etabli_pied_%d" % k, 0.58, YF - 0.02, za, 0.84, 1.50, zb, {"all": "dbeam_v", "-y": "end"})
    m.box(cs, "etabli_tablette", 0.60, 1.18, 0.30, 0.82, 1.22, 0.80, "dplanks")
    m.box(cs, "etau_mors", 0.50, 1.48, 0.70, 0.56, 1.64, 0.82, "iron")
    m.box(cs, "etau_vis", 0.46, 1.54, 0.745, 0.50, 1.58, 0.775, "steel")
    m.box(cs, "plan_etabli", 0.60, 1.56, 0.26, 0.84, 1.59, 0.58, {"all": "planks", "+y": "plan"})
    m.box(cs, "marteau_manche", 0.645, 1.58, 0.30, 0.685, 1.61, 0.52, "dbeam_h")
    m.box(cs, "marteau_tete", 0.62, 1.58, 0.50, 0.72, 1.64, 0.56, "iron")
    engrenage_plat(m, cs, "engrenage_etabli", 0.70, 1.56, 0.66)
    cl.attach(m, "caisse", "minecraft:copper_lantern", (0.72, 1.565, 0.80), 0.30, fallback="minecraft:lantern",
              light="cuivre")
    m.info.setdefault("lights", []).append((0.72, 1.65, 0.80))
    # table a dessin (-x) : treteaux, traverse, cale, plan incline au plan epingle
    for k, (za, zb) in enumerate(((0.25, 0.31), (0.79, 0.85))):
        m.box(cs, "table_dessin_pied_%d" % k, -0.84, YF - 0.02, za, -0.58, 1.48, zb, {"all": "dbeam_v", "-y": "end"})
    m.box(cs, "table_dessin_traverse", -0.82, 1.10, 0.31, -0.60, 1.16, 0.79, "dbeam_h")
    m.box(cs, "table_dessin_cale", -0.82, 1.46, 0.27, -0.76, 1.55, 0.83, "dbeam_h")
    m.rbox(cs, "table_dessin_plan", (-0.70, 1.53, 0.55), (0.34, 0.04, 0.64), {"all": "planks", "+y": "plan"},
           cl._rz(-16.0))
    # panneau a outils sur la paroi avant (+x)
    zf = B.Z_FRONT - B.WT
    m.box(cs, "panneau_outils", 0.40, 1.70, zf - 0.03, 0.83, 2.26, zf + 0.01, {"all": "dplanks", "-z": "tools"})
    # coin avant +x : tonnelet de pieces (vanilla) ; coin avant -x : armoire de toles
    cl.attach(m, "caisse", "minecraft:barrel", (0.72, YF - 0.005, 1.195), 0.28)
    armoire(m, cs, "armoire_toles", -1, body="metal_in", crown="iron", knob="brass", panels=("metal", "metal"))
    # engrenage tournant sur le montant -x (axe dans le montant), plan epingle sur le montant +x
    m.box(cs, "engrenage_int_axe", -0.86, 2.344, -0.866, -0.68, 2.376, -0.834, "iron")
    D.engrenage(m, cs, "engrenage_x_2", (-0.70, 2.36, -0.85), "x", 0.13, 0.12, teeth=6, phase=7.5)
    m.plane_zy(cs, "plan_epingle", -1.04, 2.15, -0.66, 2.55, 0.79, "plan")
    # table : plans
    m.box(cs, "plans_table", -0.12, TABLE_Y - 0.01, -1.15, 0.12, TABLE_Y + 0.022, -0.70,
          {"all": "planks", "+y": "plan"})
    # etagere du fond : engrenages couches, burette, bocal de boulons
    for k, x in enumerate((-0.62, -0.38)):
        engrenage_plat(m, cs, "engrenage_etagere_%d" % k, x, SHELF_Y - 0.01, -1.86)
    octo_v(m, cs, "burette", 0.40, -1.86, SHELF_Y, SHELF_Y + 0.11, 0.05, "copper", "copper")
    m.seg(cs, "burette_bec", (0.40, SHELF_Y + 0.09, -1.86), (0.52, SHELF_Y + 0.17, -1.86), 0.032, 0.032, "brass")
    bocal(m, cs, "bocal_boulons", 0.66, -1.86, SHELF_Y)
