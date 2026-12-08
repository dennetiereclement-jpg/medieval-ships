"""Les cœurs du lien avec le cheval (1.46.0, le cheval compagnon), dans le HUD du conducteur, à côté des éperons.

coeurs_caravane.png (28 x 7) : quatre cases de 7 x 7
   - case 0 : cœur vide (pas encore gagné), en creux sombre ;
   - case 1 : cœur plein (gagné), rouge et rose ;
   - case 2 : l'éclat d'un cœur qui vient de se remplir (posé par-dessus, en fondu) ;
   - case 3 : la molette dorée de l'éperon bonus d'un repas doré (comme celles de eperons_caravane.png, en or).

Le cœur suivant se remplit par le bas (la case 1 coupée à la hauteur du progrès). Pixel art fait main, sans aucune image
externe. Usage :

    python3 tools/hud/coeurs_caravane.py src/main/resources/assets/medievalships/textures/gui
"""
import os
import sys

from PIL import Image

PALETTE = {
    ".": (0, 0, 0, 0),
    # le cœur plein : rouge, reflet rose, ombre sombre
    "R": (0xE0, 0x30, 0x3C, 255),
    "r": (0x96, 0x16, 0x22, 255),
    "P": (0xFF, 0xB0, 0xB8, 255),
    # le cœur vide : en creux
    "V": (0x50, 0x46, 0x4C, 200),
    "v": (0x30, 0x2A, 0x2E, 170),
    # l'éclat
    "W": (0xFF, 0xFF, 0xFF, 255),
    "w": (0xFF, 0xE0, 0xE6, 140),
    # la molette dorée
    "G": (0xFF, 0xE0, 0x70, 255),
    "g": (0xC0, 0x8C, 0x24, 255),
    "O": (0xFF, 0xF6, 0xD0, 255),
}

PLEIN = [
    ".RR.RR.",
    "RPRRRRr",
    "RPRRRRr",
    "RRRRRrr",
    ".RRRrr.",
    "..Rrr..",
    "...r...",
]

VIDE = [
    ".vv.vv.",
    "vVVvVVv",
    "vV...Vv",
    "vV...Vv",
    ".vV.Vv.",
    "..vVv..",
    "...v...",
]

ECLAT = [
    ".wW.Ww.",
    "wW.w.Ww",
    "W.....W",
    "w.....w",
    ".w...w.",
    "..w.w..",
    "...W...",
]

DOREE = [
    "...G...",
    ".G.g.G.",
    "..gOg..",
    "GgOgOgG",
    "..gOg..",
    ".G.g.G.",
    "...G...",
]


def paint(img, cell, rows, size):
    assert len(rows) == size and all(len(r) == size for r in rows), rows
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            img.putpixel((cell * size + x, y), PALETTE[ch])


def main(out_dir):
    hearts = Image.new("RGBA", (28, 7), (0, 0, 0, 0))
    for cell, rows in enumerate((VIDE, PLEIN, ECLAT, DOREE)):
        paint(hearts, cell, rows, 7)
    hearts.save(os.path.join(out_dir, "coeurs_caravane.png"))


if __name__ == "__main__":
    main(sys.argv[1])
