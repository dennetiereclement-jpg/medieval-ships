"""Le signe du terrain des caravanes (1.43.0), à côté des fers du HUD : deux cases de 10 x 10.

Case 0 : un pavé de route (la caravane va plus vite) ; case 1 : des ondulations de sable (plus lente).
Pixel art fait main, sans aucune image externe. Usage :

    python3 tools/hud/terrain_caravane.py src/main/resources/assets/medievalships/textures/gui/terrain_caravane.png
"""
import sys

from PIL import Image

PALETTE = {
    ".": (0, 0, 0, 0),
    "L": (0xDE, 0xE0, 0xE4, 255),  # le dessus clair d'un pavé (comme les fers)
    "M": (0x9A, 0x9C, 0xA4, 255),  # son flanc
    "D": (0x5C, 0x5C, 0x64, 255),  # son ombre
    "S": (0xEC, 0xD8, 0x9C, 255),  # la crête claire d'une ondulation de sable
    "s": (0xB8, 0x92, 0x52, 255),  # son creux
}

ROUTE = [
    "..........",
    ".LLD.LLLD.",
    ".MMD.MMMD.",
    "..........",
    "LLLD.LLD..",
    "MMMD.MMD..",
    "..........",
    ".LLD.LLLD.",
    ".MMD.MMMD.",
    "..........",
]

LENT = [
    "..........",
    "...SS.....",
    "..S..S..SS",
    ".S....SS..",
    "..........",
    "...ss.....",
    "..s..s..ss",
    ".s....ss..",
    "..........",
    "..........",
]


def main(out):
    img = Image.new("RGBA", (20, 10), (0, 0, 0, 0))
    for cell, rows in enumerate((ROUTE, LENT)):
        assert len(rows) == 10 and all(len(r) == 10 for r in rows)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                img.putpixel((cell * 10 + x, y), PALETTE[ch])
    img.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
