"""Grumo : un petit monstre qui vit sur ton bureau."""
import math
import random
import sys
import time

from PySide6.QtCore import QPointF, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from choix import Choix
from dessin_bloc import coeur, dessiner_style, pouf
from nourriture import BOUCHE, Nourriture, miettes

BASE = 160               # taille de la fenêtre à l'échelle 1
DODO_INACTIF = 30        # secondes sans bouger la souris avant de dormir
DODO_CARESSE = 0.4       # secondes de survol avant de s'endormir
PETIT = 0.6              # taille de départ
CLICS_COLERE = 5         # clics en moins de 2 s pour l'énerver
DUREE_COLERE = 12        # secondes
CHANCE_BLOCAGE = 1 / 5
DUREE_BLOCAGE = 2.5      # secondes
DELAI_REPAS = (90, 240)  # secondes entre deux friandises (au hasard)
DUREE_REPAS = 3


def echap_appuye():
    if sys.platform != "win32":
        return False
    import ctypes
    return bool(ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000)


VIDEOS = ("youtube", "netflix", "twitch", "vlc", "prime video", "disney+", "lecteur multim")
RECHERCHES = ("nouvel onglet", "new tab", "recherche google", "google - ", "bing")


def fenetre_active():
    """Renvoie (lieu, rectangle) selon le titre de la fenêtre active (Windows)."""
    if sys.platform != "win32":
        return None, None
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    h = u.GetForegroundWindow()
    titre = ctypes.create_unicode_buffer(300)
    u.GetWindowTextW(wintypes.HWND(h), titre, 300)
    nom = titre.value.lower()
    lieu = ("video" if any(m in nom for m in VIDEOS)
            else "recherche" if any(m in nom for m in RECHERCHES) else None)
    if not lieu:
        return None, None
    rc = wintypes.RECT()
    u.GetWindowRect(wintypes.HWND(h), ctypes.byref(rc))
    ecran = QGuiApplication.primaryScreen()
    k = ecran.devicePixelRatio()
    rect = QRectF(rc.left / k, rc.top / k, (rc.right - rc.left) / k, (rc.bottom - rc.top) / k)
    return lieu, rect.intersected(QRectF(ecran.availableGeometry()))


class Grumo(QWidget):
    def __init__(self, animal, style="dessin"):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.reglages = QSettings("Grumo", "Grumo")
        self.echelle = float(self.reglages.value("taille", PETIT))

        zone = QGuiApplication.primaryScreen().availableGeometry()
        self.x = float(zone.center().x())
        self.y = float(zone.bottom())    # position des pieds
        self.etat = "marche"             # marche, dodo, colere, mange
        self.direction = 1
        self.clics = []
        self.coeurs = []                 # [x, y, age]
        self.fin_etat = 0
        self.survol_depuis = None
        self.blocage = None              # (position, heure de fin)
        self.prochain_essai = 0
        self.dernier_curseur = QCursor.pos()
        self.dernier_mouvement = time.time()
        self.t = 0.0
        self.cible = None
        self.fin_pause = 0
        self.saut = 0.0
        self.animal = animal
        self.style = style
        self.etat_vu, self.elan, self.couche, self.apparition = "marche", 0.0, 0.0, 0.0
        self.lieu, self.rect_lieu = None, None
        self.debut_lieu, self.prochaine_detection = 0, 0

        self.phase, self.allure, self.miam, self.sens = 0.0, 0.0, 0.0, 1.0
        self.regard = (0, 0)
        self.ancienne_position = (self.x, self.y)
        self.repas = None                # la friandise à l'écran
        self.prochain_repas = time.time() + random.uniform(20, 60)

        self.redimensionner()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)

    def redimensionner(self):
        taille = int(BASE * self.echelle)
        self.setFixedSize(taille, taille)

    def centre_corps(self):
        return QPointF(self.x, self.y - 50 * self.echelle)

    # ---------- comportement ----------
    def tick(self):
        maintenant = time.time()
        self.t += 0.016
        if self.etat != self.etat_vu:        # petit rebond à chaque changement
            self.etat_vu, self.elan = self.etat, 1.0
        self.elan = max(0.0, self.elan - 0.04)
        self.apparition = min(1.0, self.apparition + 0.03)
        self.couche += ((self.etat == "dodo") - self.couche) * 0.08
        curseur = QCursor.pos()

        if self.blocage:
            position, fin = self.blocage
            if maintenant >= fin or echap_appuye():
                self.blocage = None
                self.prochain_essai = maintenant + 3
            else:
                QCursor.setPos(position)
                curseur = position

        if curseur != self.dernier_curseur:
            self.dernier_mouvement = maintenant
            self.dernier_curseur = curseur

        centre = self.centre_corps()
        dessus = math.hypot(curseur.x() - centre.x(), curseur.y() - centre.y()) < 45 * self.echelle
        ecran = QGuiApplication.screenAt(curseur) or QGuiApplication.primaryScreen()
        zone = ecran.availableGeometry()

        if self.etat == "colere":
            self.poursuivre(curseur, centre, maintenant)
        else:
            if self.etat == "mange":
                if maintenant > self.fin_etat:
                    self.finir_repas()
                elif self.repas:
                    self.repas.reste = min(1.0, (self.fin_etat - maintenant) / (DUREE_REPAS - .5))
                    self.repas.update()
            elif self.repas:
                self.aller_manger(maintenant)
            elif dessus:
                self.cible = None
                self.survol_depuis = self.survol_depuis or maintenant
                if maintenant - self.survol_depuis > DODO_CARESSE:
                    self.etat = "dodo"
            else:
                self.survol_depuis = None
                inactif = maintenant - self.dernier_mouvement > DODO_INACTIF
                self.etat = "dodo" if inactif else "marche"
                if maintenant > self.prochaine_detection:
                    self.prochaine_detection = maintenant + 0.5
                    lieu, rect = fenetre_active()
                    if lieu != self.lieu:
                        self.debut_lieu = maintenant
                    self.lieu, self.rect_lieu = lieu, rect
                if self.lieu == "video":
                    self.jouer_video()
                elif self.lieu == "recherche" and maintenant - self.debut_lieu < 15:
                    r = self.rect_lieu
                    arrive = self.aller(r.center().x(), r.top() + 45 + 40 * self.echelle, 5)
                    self.etat = "dodo" if arrive else "marche"
                elif self.etat == "marche":
                    self.balader(maintenant)

        if self.etat != "colere" and not self.repas and maintenant > self.prochain_repas:
            self.servir()
        self.animer(curseur)
        self.coeurs = [[x, y - 1.2, a + 0.016] for x, y, a in self.coeurs if a < 1.2]
        self.saut = max(0.0, self.saut - 0.03)
        hauteur_saut = math.sin(self.saut * math.pi) * 30 * self.echelle
        self.move(int(self.x - self.width() / 2), int(self.y - self.height() + 4 - hauteur_saut))
        self.update()

    def aller(self, x, y, vitesse):
        dx, dy = x - self.x, y - self.y
        d = math.hypot(dx, dy)
        if d <= vitesse:
            self.x, self.y = x, y
            return True
        self.direction = 1 if dx > 0 else -1
        self.x += dx / d * vitesse
        self.y += dy / d * vitesse
        return False

    # ---------- repas ----------
    def servir(self, pres=False):
        ecran = QGuiApplication.screenAt(self.centre_corps().toPoint()) or QGuiApplication.primaryScreen()
        zone = ecran.availableGeometry()
        marge = self.width()
        gauche, droite = zone.left() + marge, zone.right() - marge
        x = self.x + random.choice((-1, 1)) * 220 if pres else random.randint(gauche, droite)
        y = self.y if pres else random.randint(zone.top() + self.height(), zone.bottom())
        self.repas = Nourriture(self.animal, max(gauche, min(droite, x)), y, self.echelle, self.style)
        self.repas.show()
        self.raise_()

    def aller_manger(self, maintenant):
        sens = 1 if self.repas.x_sol > self.x else -1
        if abs(self.repas.x_sol - self.x) < BOUCHE[self.animal] * self.echelle + 4:
            sens = self.direction
        x = self.repas.x_sol - sens * BOUCHE[self.animal] * self.echelle
        self.survol_depuis = None
        if self.aller(x, self.repas.y_sol, 2.6):
            self.direction = sens
            self.etat = "mange"
            self.fin_etat = maintenant + DUREE_REPAS
        else:
            self.etat = "marche"
        if maintenant - self.repas.servi > 45:   # inaccessible : on abandonne
            self.retirer_repas()

    def retirer_repas(self):
        if self.repas:
            self.repas.close()
            self.repas = None
        self.prochain_repas = time.time() + random.uniform(*DELAI_REPAS)

    def finir_repas(self):
        self.etat = "marche"
        self.retirer_repas()
        self.echelle = min(1.3, self.echelle + 0.03)
        self.reglages.setValue("taille", self.echelle)
        self.redimensionner()
        self.coeurs += [[random.randint(45, 120), random.randint(40, 70), 0] for _ in range(3)]

    def animer(self, curseur):
        """Valeurs lissées : pas, demi-tour, tête baissée, regard."""
        dx, dy = self.x - self.ancienne_position[0], self.y - self.ancienne_position[1]
        self.ancienne_position = (self.x, self.y)
        vitesse = math.hypot(dx, dy)
        self.allure += (min(1.0, vitesse / 1.2) - self.allure) * 0.15
        self.phase += min(0.3, 0.05 + vitesse * 0.07) if self.allure > .02 else 0
        self.miam += ((self.etat == "mange") - self.miam) * 0.14
        if self.miam < .01:
            self.miam = 0.0
        self.sens += (self.direction - self.sens) * 0.22
        centre = self.centre_corps()
        ex, ey = curseur.x() - centre.x(), curseur.y() - centre.y()
        d = max(60.0, math.hypot(ex, ey))
        self.regard = (ex / d * self.direction, ey / d)

    def closeEvent(self, event):
        self.retirer_repas()
        super().closeEvent(event)

    def jouer_video(self):
        r = self.rect_lieu
        if self.animal == "chat":       # grimpe le long du bord gauche
            x = r.left() + 40 * self.echelle
            y = r.center().y() + math.sin(self.t * 0.6) * r.height() * 0.35
        elif self.animal == "chien":    # lèche l'écran
            x = r.center().x() + math.sin(self.t * 0.5) * r.width() * 0.2
            y = r.center().y() + 60
        else:                           # croque le haut du cadre
            x = r.center().x() + math.sin(self.t * 0.4) * r.width() * 0.45
            y = r.top() + 130 * self.echelle
        arrive = self.aller(x, y, 4)
        self.etat = "video" if arrive or self.etat == "video" else "marche"
        if self.etat == "video":
            self.direction = 1 if self.animal != "chat" else -1

    def balader(self, maintenant):
        if maintenant < self.fin_pause:
            return
        ecran = QGuiApplication.screenAt(self.centre_corps().toPoint())
        zone = (ecran or QGuiApplication.primaryScreen()).availableGeometry()
        if self.cible is None:
            marge = self.width() // 2
            self.cible = QPointF(
                random.randint(zone.left() + marge, zone.right() - marge),
                random.randint(zone.top() + self.height(), zone.bottom()))
        dx, dy = self.cible.x() - self.x, self.cible.y() - self.y
        distance = math.hypot(dx, dy)
        if distance < 3:          # arrivé : petite pause, parfois un saut
            self.cible = None
            self.fin_pause = maintenant + random.uniform(0.5, 3)
            if random.random() < 0.4:
                self.saut = 1.0
            return
        self.direction = 1 if dx > 0 else -1
        self.x += dx / distance * 1.4
        self.y += dy / distance * 1.4

    def poursuivre(self, curseur, centre, maintenant):
        if maintenant > self.fin_etat:
            self.etat = "marche"
            return
        dx, dy = curseur.x() - centre.x(), curseur.y() - centre.y()
        distance = math.hypot(dx, dy)
        if distance > 8:
            self.direction = 1 if dx > 0 else -1
            vitesse = min(6.0, distance)
            self.x += dx / distance * vitesse
            self.y += dy / distance * vitesse
        attrape = distance < 30 * self.echelle
        if attrape and not self.blocage and maintenant > self.prochain_essai:
            self.prochain_essai = maintenant + 2
            if random.random() < CHANCE_BLOCAGE:
                self.blocage = (curseur, maintenant + DUREE_BLOCAGE)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or self.etat == "colere":
            return
        maintenant = time.time()
        self.clics = [c for c in self.clics if maintenant - c < 2] + [maintenant]
        self.survol_depuis = None
        self.dernier_mouvement = maintenant
        self.etat = "marche"
        if len(self.clics) >= CLICS_COLERE:
            self.etat = "colere"
            self.fin_etat = maintenant + DUREE_COLERE
            self.clics.clear()
            self.coeurs.clear()
        elif len(self.clics) >= 2 and maintenant - self.clics[-2] < 0.5:
            for _ in range(4):
                self.coeurs.append([random.randint(35, 125), random.randint(40, 70), 0])

    # Qt envoie le 2e clic rapide ici : on le compte comme les autres
    mouseDoubleClickEvent = mousePressEvent

    def contextMenuEvent(self, event):
        menu = QMenu()
        noms = {"monstre": "Donner un donut 🍩", "chat": "Donner un poisson 🐟", "chien": "Donner des croquettes 🦴"}
        nourrir = menu.addAction(noms[self.animal])
        regime = menu.addAction("Remettre à sa taille normale")
        sous = menu.addMenu("Changer de créature")
        style = menu.addAction("Passer en dessin" if self.style == "blocs" else "Passer en blocs")
        animaux = {sous.addAction(n.capitalize()): n for n in ("monstre", "chat", "chien")}
        quitter = menu.addAction("Quitter")
        choix = menu.exec(event.globalPos())
        if choix in animaux:
            self.retirer_repas()
            self.animal = animaux[choix]
            self.elan = 1.0
        elif choix == style:
            self.retirer_repas()
            self.style = "dessin" if self.style == "blocs" else "blocs"
            self.apparition = 0.0
        elif choix == quitter:
            QApplication.quit()
        elif choix == regime:
            self.echelle = PETIT
            self.reglages.setValue("taille", self.echelle)
            self.redimensionner()
        elif choix == nourrir:
            self.retirer_repas()
            self.servir(pres=True)

    # ---------- dessin ----------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.echelle, self.echelle)
        p.save()
        if self.animal == "chat" and self.etat == "video":   # à la verticale
            p.translate(80, 90)
            p.rotate(-90)
            p.translate(-80, -90)
        p.translate(80, 0)                   # demi-tour progressif
        p.scale(math.copysign(max(0.12, abs(self.sens)), self.sens), 1)
        p.translate(-80, 0)
        onde = math.sin(self.elan * math.pi * 3) * self.elan * 0.12
        a = self.apparition
        p.translate(80, 150)                 # apparition, rebond, coucher en douceur
        p.scale(a * (1 + onde), a * (1 - onde) * (1 - 0.25 * self.couche))
        p.translate(-80, -150)
        dessiner_style(p, self)
        if self.etat == "mange":
            miettes(p, self.animal, self.t, self.style)
        p.restore()
        if self.style == "blocs":
            pouf(p, self.apparition)
        if self.etat == "dodo":
            p.setPen(QColor("#1b1b2f"))
            p.drawText(QPointF(112, 50 - (self.t * 12) % 20), "Z z z")
        p.setPen(Qt.NoPen)
        for x, y, age in self.coeurs:
            if self.style == "blocs":
                coeur(p, x, y, max(0, int(255 * (1 - age / 1.2))))
                continue
            p.setBrush(QColor(255, 80, 140, max(0, int(255 * (1 - age / 1.2)))))
            c = QPainterPath(QPointF(x, y + 8))
            c.cubicTo(x - 16, y - 4, x - 6, y - 14, x, y - 4)
            c.cubicTo(x + 6, y - 14, x + 16, y - 4, x, y + 8)
            p.drawPath(c)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    choix = Choix()
    if not choix.exec():
        sys.exit()
    creatures = [Grumo(animal, style) for animal, style in choix.selection()]
    for i, creature in enumerate(creatures):
        creature.x += (i - (len(creatures) - 1) / 2) * 180
        creature.show()
    sys.exit(app.exec())
