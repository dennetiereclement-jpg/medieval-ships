"""Squelette du cheval de caravane (repère brut : pixels, le cheval regarde -X, sa gauche en -Z ; sémantique Blockbench).

C'est le squelette du cheval de secours (cheval_secours.py). Les os qui portent une armure ont le NOM EXACT des os du
cheval externe et des pivots proches ; les os tournés au repos (NeckJoint1, MainNeck1) ont la même inclinaison de
repos, pour qu'une armure exprimée comme les cubes d'un geo (coordonnées absolues avant les rotations des os) aille
aux deux chevaux. Le reste (proportions, cubes, texture, animations) est à nous.

Chaque os : (nom, parent, pivot, rotation de repos en degrés (Blockbench : Rz.Ry.Rx, angles directs)).
"""
import numpy as np

import chevlib as cl

BONES = [
    ("Main", None, (0, 0, 0), (0, -90, 0)),
    ("Body", "Main", (0, 12, 0), (0, 0, 0)),
    ("Front", "Body", (-8, 25, 0), (0, 0, 0)),
    ("BaseFront", "Front", (-8, 25, 0), (0, 0, 0)),
    ("FrontLeft", "Front", (-9, 30, -4), (0, 0, 0)),
    ("FrontLeftLeg", "FrontLeft", (-8.5, 19.5, -4), (0, 0, 0)),
    ("FrontLeftKnee", "FrontLeftLeg", (-9, 11.5, -4), (0, 0, 0)),
    ("FrontLeftShin", "FrontLeftKnee", (-9.5, 10, -3.75), (0, 0, 0)),
    ("HoofFrontLeft", "FrontLeftShin", (-9.5, 2.5, -3.75), (0, 0, 0)),
    ("FrontRight", "Front", (-9, 30, 4), (0, 0, 0)),
    ("FrontRightLeg", "FrontRight", (-8.5, 19.5, 4), (0, 0, 0)),
    ("FrontRightKnee", "FrontRightLeg", (-9, 11.5, 4), (0, 0, 0)),
    ("FrontRightShin", "FrontRightKnee", (-9.5, 10, 3.75), (0, 0, 0)),
    ("HoofFrontRight", "FrontRightShin", (-9.5, 2.5, 3.75), (0, 0, 0)),
    ("Neck", "Front", (-12, 26, 0), (0, 0, 0)),
    ("NeckJoint1", "Neck", (-12, 26, 0), (0, 0, 15)),
    ("MainNeck1", "NeckJoint1", (-16.5, 26.5, 0), (0, 0, -45)),
    ("Mane", "MainNeck1", (-16.5, 40, 0), (0, 0, 0)),
    ("ThickNeck1", "NeckJoint1", (-14, 27.5, 0), (0, 0, 0)),
    ("Head", "NeckJoint1", (-19, 38, 0), (0, 0, 0)),
    ("Skull", "Head", (-24, 35, 0), (0, 0, 0)),
    ("Ears", "Head", (-20, 42, 0), (0, 0, 0)),
    ("Mouth", "Head", (-22, 35, 0), (0, 0, 0)),
    ("Middle", "Body", (0, 26, 0), (0, 0, 0)),
    ("Back", "Body", (7, 26, 0), (0, 0, 0)),
    ("Base", "Back", (7, 26, 0), (0, 0, 0)),
    ("Tail", "Back", (16, 31, 0), (0, 0, 0)),
    ("Bone11", "Tail", (16, 31, 0), (0, 0, 0)),
    ("BackLeft", "Back", (9.5, 24, -4), (0, 0, 0)),
    ("Bone4", "BackLeft", (10, 17, -4), (0, 0, 0)),
    ("KneeLeft", "Bone4", (14, 12, -4), (0, 0, 0)),
    ("Bone6", "KneeLeft", (14.5, 10.5, -3.5), (0, 0, 0)),
    ("HoofBackLeft", "Bone6", (14.5, 2.5, -3.5), (0, 0, 0)),
    ("BackRight", "Back", (9.5, 24, 4), (0, 0, 0)),
    ("Bone7", "BackRight", (10, 17, 4), (0, 0, 0)),
    ("KneeRight", "Bone7", (14, 12, 4), (0, 0, 0)),
    ("Bone13", "KneeRight", (14.5, 10.5, 3.5), (0, 0, 0)),
    ("HooftBackRight", "Bone13", (14.5, 2.5, 3.5), (0, 0, 0)),
]
BY = {b[0]: b for b in BONES}

# os qui peuvent porter une pièce d'armure (groupes de premier niveau autorisés)
PORTEURS = ["Skull", "MainNeck1", "Mane", "BaseFront", "FrontLeft", "FrontRight", "Middle", "Base", "Bone11",
            "FrontLeftLeg", "FrontRightLeg", "FrontLeftShin", "FrontRightShin", "Bone6", "Bone13",
            "HoofFrontLeft", "HoofFrontRight", "HoofBackLeft", "HooftBackRight"]


def chain(name):
    out = []
    while name is not None:
        out.append(BY[name])
        name = BY[name][1]
    return list(reversed(out))


def rest_matrix(name):
    """Matrice de repos de l'os (sans l'os Main, dont le lacet de -90 deg est commun à tout)."""
    ch = [(b[2], b[3]) for b in chain(name) if b[0] != "Main"]
    return cl.rest_matrix(ch)


def rest_matrices():
    out = {}
    for b in BONES:
        M = rest_matrix(b[0])
        if np.abs(M - np.eye(4)).max() > 1e-9:
            out[b[0]] = M
    return out
