"""Variante « blocs » : créatures en volumes pixelisés (vers la droite, pieds à y=150)."""
import math
import random

from PySide6.QtCore import QPointF as P, QRectF as R, Qt
from PySide6.QtGui import QColor, QPainter, QPolygonF

import dessin

PIXEL = 6


def bloc(p, x, y, l, h, couleur, prof=8, grain=14):
    """Un pavé avec face avant pixelisée, dessus clair et côté sombre."""
    base = QColor(couleur)
    dx, dy = -prof, -prof * .7
    p.setPen(Qt.NoPen)
    p.setBrush(base.lighter(128))                                  # dessus
    p.drawPolygon(QPolygonF([P(x, y), P(x + l, y), P(x + l + dx, y + dy), P(x + dx, y + dy)]))
    p.setBrush(base.darker(145))                                   # côté
    p.drawPolygon(QPolygonF([P(x, y), P(x, y + h), P(x + dx, y + h + dy), P(x + dx, y + dy)]))
    hasard = random.Random(f"{l}-{h}-{couleur}")                   # texture stable
    for i in range(math.ceil(l / PIXEL)):
        for j in range(math.ceil(h / PIXEL)):
            teinte = base.darker(100 + hasard.randint(-grain, grain))
            p.fillRect(R(x + i * PIXEL, y + j * PIXEL,
                         min(PIXEL, l - i * PIXEL), min(PIXEL, h - j * PIXEL)), teinte)


def uni(p, x, y, l, h, couleur):
    p.fillRect(R(x, y, l, h), QColor(couleur))


def oeil(p, x, y, iris, ferme):
    if ferme:
        uni(p, x, y + 5, 14, 4, "#1b1426")
        return
    uni(p, x, y, 14, 12, "#ffffff")
    uni(p, x + 6, y, 8, 12, iris)
    uni(p, x + 9, y + 3, 5, 6, "#1b1426")
    uni(p, x + 7, y + 1, 3, 3, "#ffffff")


def pattes(p, couleur, bout, phase, allure):
    for x, decalage, fond in ((48, 0, True), (90, math.pi, True), (62, math.pi, False), (104, 0, False)):
        a = phase + decalage
        avance = -math.cos(a) * 8 * allure
        leve = max(0, math.sin(a)) * 8 * allure
        teinte = QColor(couleur).darker(135 if fond else 100).name()
        bloc(p, x + avance, 118 - leve, 14, 24, teinte, 5)
        bloc(p, x + avance, 140 - leve, 18, 10, bout, 5)


def dessiner_style(p, g):
    """Choisit le dessin selon le style de la créature."""
    (dessiner if getattr(g, "style", "dessin") == "blocs" else dessin.dessiner)(p, g)


def effets(p, g):
    """Animations en petits cubes : sommeil, colère, morsure, coups de langue."""
    t = g.t
    for i in range(4):
        a = (t * .7 + i / 4) % 1
        k = 8 * (1 - a) + 2
        if g.etat == "colere":                                  # fumée
            gris = QColor(235, 235, 235, int(230 * (1 - a)))
            uni(p, 84 + i * 14 + math.sin(t * 6 + i) * 4, 30 - a * 26, k, k, gris)
        elif g.etat == "video" and g.animal == "monstre":       # morceaux d'écran
            uni(p, 134 + a * 22, 96 + a * a * 45 - i * 6, k, k, "#7fc4ee")
        elif g.etat == "video" and g.animal == "chien":         # gouttes
            uni(p, 146 + math.sin(i * 2) * 8, 80 + a * 50, k * .7, k, "#a9dcff")
        elif g.etat == "video" and g.animal == "chat":          # griffures
            uni(p, 112 + i * 9, 140 + a * 8, 3, 12, "#ffffff")


def pouf(p, age):
    """Nuage de cubes à l'apparition. age va de 0 à 1."""
    if age >= 1:
        return
    for i in range(14):
        angle = i * math.tau / 14
        d = 15 + 60 * age * (1 if i % 2 else .7)
        k = 18 * (1 - age) + 2
        gris = 235 - (i % 3) * 25
        uni(p, 80 + math.cos(angle) * d - k / 2, 105 + math.sin(angle) * d * .7 - k / 2,
            k, k, QColor(gris, gris, gris, int(255 * (1 - age))))


def coeur(p, x, y, alpha):
    """Cœur en pixels."""
    for j, ligne in enumerate(("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")):
        for i, plein in enumerate(ligne):
            if plein == "1":
                uni(p, x - 10 + i * 3, y - 9 + j * 3, 3, 3, QColor(255, 60, 120, alpha))


def dessiner(p, g):
    t, etat = g.t, g.etat
    colere, dodo, video = etat == "colere", etat == "dodo", etat == "video"
    allure = getattr(g, "allure", 0.0 if dodo or video else 1.0)
    phase = getattr(g, "phase", t * 9)
    miam = getattr(g, "miam", 0.0)
    ferme = dodo or t % 4 < .12
    saut = -abs(math.sin(phase)) * 3 * allure
    souffle = math.sin(t * (2 if dodo else 3)) * 1.5
    mache = abs(math.sin(t * 14)) if miam > .85 else 0
    gueule = abs(math.sin(t * 12)) * 16 if video or colere else mache * 12
    bat = math.sin(t * (3 if dodo else 7)) * 4

    p.save()
    p.setRenderHint(QPainter.Antialiasing, False)
    uni(p, 36, 146, 100, 8, QColor(0, 0, 0, 60))

    if g.animal == "monstre":
        c, ventre, pique = ("#d9483f" if colere else "#27a894"), "#c4ecc4", "#e8455a"
        for i in range(4):                                         # queue
            bloc(p, 34 - i * 11, 108 - i * 7 + bat * i / 3 + saut, 15 - i, 15 - i, c, 5)
    elif g.animal == "chat":
        c, ventre, pique = ("#d9623c" if colere else "#94ad34"), "#e8f0c4", "#5d7020"
        for i in range(5):
            bloc(p, 30 - i * 4 + bat * i / 3, 98 - i * 11 + saut, 12, 14, pique if i % 2 else c, 5)
    else:
        c, ventre, pique = ("#c4463a" if colere else "#c4813a"), "#f2d6a6", "#57321f"
        for i in range(4):
            bloc(p, 32 - i * 7 + bat * i / 2, 96 - i * 9 + saut, 13, 13, pique, 5)

    bout = ventre if g.animal != "monstre" else pique
    if dodo:                                   # couché : pattes repliées
        for x in (48, 96):
            bloc(p, x, 138, 30, 12, bout, 5)
        p.translate(0, 14)
    else:
        pattes(p, c, bout, t * 14 if video and g.animal == "chat" else phase,
               1 if video and g.animal == "chat" else allure)
    p.translate(0, saut)
    bloc(p, 42, 86 + souffle, 76, 40 - souffle, c, 14)             # corps
    bloc(p, 60, 112, 40, 14, ventre, 0, 7)

    if g.animal == "monstre":
        for i, x in enumerate((40, 58, 76)):                       # crête en escalier
            v = math.sin(t * 5 - i) * 2
            bloc(p, x, 74 + v + souffle, 14, 9, pique, 5)
            bloc(p, x + 3, 65 + v + souffle, 8, 9, pique, 4)
    elif g.animal == "chat":
        for x in (50, 68):
            uni(p, x, 86 + souffle, 7, 16, pique)

    p.translate(miam * 6, miam * 30 + math.sin(phase * 2) * 1.5 * allure)
    haut = 44 + souffle
    if g.animal == "chien":
        bloc(p, 132, haut + 30, 24, 16, ventre, 6)                 # museau (arrière)
    bloc(p, 82, haut, 54, 50, c, 14)                               # tête

    if g.animal == "monstre":
        for x in (86, 120):                                        # cornes
            bloc(p, x, haut - 12, 10, 12, "#f4e6b8", 5)
            bloc(p, x + 4, haut - 20, 6, 8, "#f4e6b8", 3)
        oeil(p, 108, haut + 12, "#35c6e8", ferme)
        uni(p, 108, haut + 8, 18, 4, QColor(c).darker(170))
        uni(p, 100, haut + 34, 36, 4 + gueule, "#4a1028")
        for x in (104, 116, 128):
            uni(p, x, haut + 34, 6, 7, "#fff8e0")
        bloc(p, 100, haut + 38 + gueule, 40, 10, c, 6)             # mâchoire
    elif g.animal == "chat":
        for x in (84, 116):                                        # oreilles en escalier
            bloc(p, x, haut - 9, 18, 9, c, 6)
            bloc(p, x + 4, haut - 18, 10, 9, c, 5)
            uni(p, x + 6, haut - 10, 6, 10, "#e89aa4")
        for x in (93, 118):
            oeil(p, x, haut + 16, "#f2c230", ferme)
            uni(p, x, haut + 14, 14, 5, QColor(c).darker(115))
        bloc(p, 103, haut + 32, 30, 14, ventre, 3, 6)
        uni(p, 114, haut + 32, 9, 6, "#d96b7c")
        uni(p, 112, haut + 40, 12, 2 + mache * 6, "#4a1028")
        for dy in (35, 41):
            uni(p, 132, haut + dy, 20, 2, "#20182b")
    else:
        oeil(p, 108, haut + 12, "#8a5325", ferme)
        bloc(p, 118, haut + 28 - mache * 2, 34, 18, ventre, 6)     # museau
        bloc(p, 142, haut + 27 - mache * 2, 12, 10, "#2a1a18", 3, 5)
        if video or not (dodo or miam):
            bloc(p, 134, haut + 46, 10, 8 + abs(math.sin(t * 8)) * (16 if video else 4), "#ff7a93", 3, 5)
        bloc(p, 86, haut + 2 + bat / 2, 15, 36, pique, 6)          # oreille
        uni(p, 86, haut + 46, 48, 7, "#d62f2f")
        uni(p, 122, haut + 52, 9, 9, "#f4c84a")
    p.restore()
    effets(p, g)
