"""La friandise de chaque créature : donut (monstre), poisson (chat), croquettes (chien)."""
import math
import time

from PySide6.QtCore import QPointF as P, QRectF as R, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from dessin import TRAIT, membre, peau, poly, rond

BOUCHE = {"monstre": 66, "chat": 40, "chien": 58}   # distance corps -> bouche
MIETTES = {"monstre": "#ff7ab8", "chat": "#7fc4ee", "chien": "#c98a45"}


def dessiner_nourriture(p, animal, reste=1.0):
    """Dessin posé au sol, centré en x=0, bas en y=0."""
    k = .35 + .65 * reste
    p.save()
    p.scale(k, k)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 60))
    p.drawEllipse(R(-20, -5, 40, 9))
    if animal == "monstre":
        anneau = rond(-18, -28, 36, 28).subtracted(rond(-6, -20, 12, 9))
        peau(p, anneau, "#d99a52")
        glace = rond(-16, -28, 32, 19).subtracted(rond(-7, -21, 14, 10))
        peau(p, glace, "#ff6fb0", contour=1.2)
        for i, c in enumerate(("#fff27a", "#35c6e8", "#ffffff", "#8be36a", "#fff27a", "#35c6e8")):
            x, y = math.cos(i * 1.1) * 11, -19 + math.sin(i * 1.1) * 6
            membre(p, c, .9, (x, y), (x + 1, y - 1), (x + 3, y - 1))
    elif animal == "chat":
        peau(p, poly((10, -11), (24, -22), (21, -11), (24, -1)), "#4a90c8")
        peau(p, rond(-22, -20, 36, 18), "#6db8e8", "ecailles")
        peau(p, rond(-16, -16, 6, 6), "#ffffff", contour=1)
        p.setPen(Qt.NoPen)
        p.setBrush(TRAIT)
        p.drawEllipse(P(-12.5, -13), 1.8, 1.8)
    else:
        for x, y in ((-12, -19), (-2, -23), (8, -19), (-6, -17), (3, -16)):
            peau(p, rond(x, y, 10, 8), "#9b6230", contour=1.2)
        peau(p, poly((-22, -13), (22, -13), (16, 0), (-16, 0)), "#d62f2f")
        peau(p, rond(-5, -10, 10, 6), "#fff0d8", contour=1)
    p.restore()


def miettes(p, animal, t, style="dessin"):
    """Miettes qui sautent autour de la bouche (repère de la créature, 160x160)."""
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(MIETTES[animal]))
    for i in range(6):
        a = (t * 2.2 + i / 6) % 1
        x = 80 + BOUCHE[animal] + (i - 2.5) * 9 * a
        y = 136 - math.sin(a * math.pi) * (14 + i % 3 * 7)
        k = 2.4 * (1 - a) + .6
        if style == "blocs":
            p.drawRect(R(x - k, y - k, 2 * k, 2 * k))
        else:
            p.drawEllipse(P(x, y), k, k)


def friandise_blocs(p, animal):
    """Friandises en pixels, posées au sol."""
    dessins = {
        "monstre": (("..rrrr..", ".rryrrr.", "rrr..brr", "bbb..bbb", ".bbbbbb.", "..bbbb.."),
                    {"r": "#ff6fb0", "y": "#fff27a", "b": "#d99a52"}),
        "chat": (("..bbbb...b", ".bbbbbb.bb", "bkbbbbbbbb", "bbbbbbb.bb", "..cccc...b"),
                 {"b": "#4ea6e0", "c": "#b5e0f7", "k": "#20182b"}),
        "chien": (("...mm.m.", "..mnmmnm", "rrrrrrrr", ".rwwwwr.", ".rrrrrr."),
                  {"m": "#9b6230", "n": "#c98a45", "r": "#d62f2f", "w": "#fff0d8"}),
    }
    lignes, couleurs = dessins[animal]
    for j, ligne in enumerate(lignes):
        for i, lettre in enumerate(ligne):
            if lettre in couleurs:
                p.fillRect(R(-len(ligne) * 2.5 + i * 5, (j - len(lignes)) * 5, 5, 5),
                           QColor(couleurs[lettre]))


class Nourriture(QWidget):
    """Petite fenêtre qui tombe à l'écran et ne bloque jamais les clics."""

    def __init__(self, animal, x, y, echelle, style="dessin"):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.animal, self.x_sol, self.y_sol, self.echelle = animal, x, y, echelle
        self.style = style
        self.reste, self.servi = 1.0, time.time()
        cote = int(70 * echelle)
        self.setFixedSize(cote, cote)
        self.move(int(x - cote / 2), int(y - cote + 6))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        age = time.time() - self.servi
        chute = max(0.0, 1 - age * 2.5) * 28          # petite chute à l'arrivée
        p.translate(self.width() / 2, self.height() - 6)
        p.scale(self.echelle, self.echelle)
        p.translate(0, -chute / self.echelle)
        if self.style == "blocs":
            k = .35 + .65 * self.reste
            p.scale(k, k)
            friandise_blocs(p, self.animal)
        else:
            dessiner_nourriture(p, self.animal, self.reste)
        if age < .5:
            self.update()
