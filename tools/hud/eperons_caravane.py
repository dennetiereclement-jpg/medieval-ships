"""Les éperons et le suivi de la route des caravanes (1.44.0), dans le HUD du conducteur.

1. eperons_caravane.png (21 x 7) : trois cases de 7 x 7, la molette d'un éperon
   - case 0 : vide (utilisée), en creux sombre ;
   - case 1 : pleine (prête), acier et laiton ;
   - case 2 : l'éclat blanc d'un éperon donné ou revenu (posé par-dessus, en fondu).
2. suivi_route_caravane.png (30 x 10) : trois images de 10 x 10, posées sur le signe « route » quand le cheval suit la
   route tout seul : deux chevrons clairs qui montent le long du pavé (l'animation avance d'une image toutes les 4 ticks).

Pixel art fait main, sans aucune image externe. Usage :

    python3 tools/hud/eperons_caravane.py src/main/resources/assets/medievalships/textures/gui
"""
import os
import sys

from PIL import Image

PALETTE = {
    ".": (0, 0, 0, 0),
    # la molette pleine : pointes d'acier clair, moyeu de laiton
    "A": (0xE6, 0xE8, 0xEE, 255),
    "a": (0x9C, 0xA0, 0xAC, 255),
    "B": (0xE8, 0xC0, 0x5C, 255),
    "b": (0x9A, 0x70, 0x2C, 255),
    # la molette vide : en creux
    "V": (0x50, 0x52, 0x5A, 200),
    "v": (0x30, 0x30, 0x36, 170),
    # l'éclat
    "W": (0xFF, 0xFF, 0xFF, 255),
    "w": (0xFF, 0xF4, 0xD0, 140),
    # les chevrons du suivi de la route
    "C": (0xFF, 0xF2, 0xB0, 255),
    "c": (0xC8, 0xA0, 0x40, 230),
}

PLEINE = [
    "...A...",
    ".A.a.A.",
    "..aBa..",
    "AaBbBaA",
    "..aBa..",
    ".A.a.A.",
    "...A...",
]

VIDE = [
    "...v...",
    ".v.V.v.",
    "..VvV..",
    "vVv.vVv",
    "..VvV..",
    ".v.V.v.",
    "...v...",
]

ECLAT = [
    "..wWw..",
    ".wWwWw.",
    "wWw.wWw",
    "Ww...wW",
    "wWw.wWw",
    ".wWwWw.",
    "..wWw..",
]

# trois images : deux chevrons « ^ » qui montent de deux rangées à chaque image (en boucle)
CHEVRON = ["..C..", ".CcC.", "Cc.cC"]


def chevrons(offset):
    rows = ["." * 10 for _ in range(10)]
    for k, top in enumerate((offset, offset + 5)):
        for i, line in enumerate(CHEVRON):
            y = (top + i) % 10
            motif = line[:5]
            row = list(rows[y])
            for x, ch in enumerate(motif):
                if ch != ".":
                    row[x + 2] = ch
            rows[y] = "".join(row)
    return rows


def paint(img, cell, rows, size):
    assert len(rows) == size and all(len(r) == size for r in rows), rows
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            img.putpixel((cell * size + x, y), PALETTE[ch])


def main(out_dir):
    spurs = Image.new("RGBA", (21, 7), (0, 0, 0, 0))
    for cell, rows in enumerate((VIDE, PLEINE, ECLAT)):
        paint(spurs, cell, rows, 7)
    spurs.save(os.path.join(out_dir, "eperons_caravane.png"))
    follow = Image.new("RGBA", (30, 10), (0, 0, 0, 0))
    for frame in range(3):
        # du bas vers le haut : le cheval avance le long de la route
        paint(follow, frame, chevrons(6 - frame * 2), 10)
    follow.save(os.path.join(out_dir, "suivi_route_caravane.png"))


if __name__ == "__main__":
    main(sys.argv[1])
