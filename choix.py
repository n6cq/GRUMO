"""Fenêtre de départ : choisir une ou plusieurs créatures."""
import math
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from dessin import dessiner


class Carte(QPushButton):
    def __init__(self, animal, decalage):
        super().__init__()
        self.animal, self.t, self.etat = animal, decalage, "marche"
        self.setCheckable(True)
        self.setFixedSize(190, 210)
        self.setCursor(Qt.PointingHandCursor)

    def avancer(self):
        self.t += 0.03
        self.etat = ("marche", "video", "dodo")[int(self.t / 3) % 3]
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.drawText(0, 198, 190, 0, Qt.AlignHCenter | Qt.TextDontClip, "")
        p.drawText(self.rect().adjusted(0, 0, 0, -10), Qt.AlignHCenter | Qt.AlignBottom,
                   self.animal.capitalize() + ("  ✓" if self.isChecked() else ""))
        saut = abs(math.sin(self.t * 4)) * 8 if self.underMouse() else 0
        p.translate(15, 15 - saut)
        dessiner(p, self)


class Choix(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Grumo, par N6CQ")
        self.setStyleSheet(
            "QDialog{background:#171522} QLabel{color:white;font:bold 20px}"
            "QPushButton{background:#f4f2fb;border-radius:18px;border:4px solid transparent;"
            "color:#171522;font:bold 14px;padding:8px}"
            "QPushButton:checked{border-color:#8d6bff;background:#e5dcff}")
        page, ligne = QVBoxLayout(self), QHBoxLayout()
        logo = QLabel("N6CQ")
        image = Path(__file__).with_name("logo.png")
        if image.exists():
            logo.setPixmap(QPixmap(str(image)).scaledToHeight(80, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignCenter)
        page.addWidget(logo)
        self.cartes = [Carte(n, i * 3) for i, n in enumerate(("monstre", "chat", "chien"))]
        for carte in self.cartes:
            ligne.addWidget(carte)
            carte.toggled.connect(self.actualiser)
        page.addLayout(ligne)
        self.lancer = QPushButton("Lancer")
        self.lancer.clicked.connect(self.accept)
        page.addWidget(self.lancer)
        self.cartes[0].setChecked(True)
        timer = QTimer(self)
        timer.timeout.connect(lambda: [c.avancer() for c in self.cartes])
        timer.start(30)

    def actualiser(self):
        self.lancer.setEnabled(bool(self.selection()))

    def selection(self):
        return [c.animal for c in self.cartes if c.isChecked()]
