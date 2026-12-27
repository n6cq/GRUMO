"""Dessins texturés des créatures (tournées vers la droite, pieds à y=150)."""
import math
import random
from PySide6.QtCore import QPointF as P, QRectF as R, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QRadialGradient

TRAIT = QColor("#20182b")


def rond(x, y, l, h):
    c = QPainterPath()
    c.addEllipse(R(x, y, l, h))
    return c


def poly(*pts):
    c = QPainterPath(P(*pts[0]))
    for pt in pts[1:]:
        c.lineTo(*pt)
    c.closeSubpath()
    return c


def peau(p, chemin, couleur, motif=None, contour=2.2):
    """Volume (dégradé), texture découpée dans la forme, puis contour."""
    base, r = QColor(couleur), chemin.boundingRect()
    g = QRadialGradient(r.left() + r.width() * .35, r.top() + r.height() * .25,
                        max(r.width(), r.height()))
    g.setColorAt(0, base.lighter(145))
    g.setColorAt(.45, base)
    g.setColorAt(1, base.darker(165))
    if motif in ("poils", "rayures") and r.width() > 35:
        p.setPen(QPen(base.darker(140), 1.6, Qt.SolidLine, Qt.RoundCap))
        for i in range(70):
            a = chemin.pointAtPercent(i / 70)
            v = a - r.center()
            p.drawLine(a, a + v * (4.5 / max(1, math.hypot(v.x(), v.y()))) + P(-2, 1))
    p.fillPath(chemin, g)
    if motif:
        p.save()
        p.setClipPath(chemin, Qt.IntersectClip)
        hasard = random.Random(int(r.width() * 7))  # motif stable
        sombre = QColor(base.darker(150))
        sombre.setAlpha(150)
        p.setBrush(Qt.NoBrush)
        for i in range(int(r.width() * r.height() / 55)):
            x, y = r.left() + hasard.random() * r.width(), r.top() + hasard.random() * r.height()
            p.setPen(QPen(sombre, 1.1))
            if motif == "ecailles":
                p.drawArc(R(x, y, 7, 6), 180 * 16, 180 * 16)
            else:                                      # poils
                p.drawLine(P(x, y), P(x - 3, y + 4))
        if motif == "rayures":
            p.setPen(QPen(sombre, 5, Qt.SolidLine, Qt.RoundCap))
            for x in range(int(r.left()) + 8, int(r.right()), 17):
                p.drawLine(P(x, r.top()), P(x - 6, r.top() + r.height() * .4))
        p.restore()
    if r.width() > 20:
        p.save()
        p.setClipPath(chemin, Qt.IntersectClip)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(20, 0, 40, 55), 9))
        p.drawPath(chemin.translated(-2, -4))
        p.setPen(QPen(QColor(255, 255, 255, 110), 3))
        p.drawPath(chemin.translated(2.5, 3))
        p.restore()
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(TRAIT, contour, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(chemin)


def membre(p, couleur, ep, a, c, b):
    """Membre courbe avec contour et reflet."""
    chemin = QPainterPath(P(*a))
    chemin.quadTo(P(*c), P(*b))
    p.setBrush(Qt.NoBrush)
    base = QColor(couleur)
    for teinte, largeur in ((TRAIT, ep + 4 if ep >= 1 else 1.4), (base, ep), (base.lighter(130), ep * .3)):
        p.setPen(QPen(teinte, largeur, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(chemin)


def oeil(p, x, y, r, ferme, iris, regard=(0, 0)):
    if ferme:
        membre(p, TRAIT, 1, (x - r, y), (x, y + 6), (x + r, y))
        return
    peau(p, rond(x - r, y - r, 2 * r, 2 * r), "#f4f4f4")
    rx, ry = regard[0] * r * .2, regard[1] * r * .2
    p.save()
    p.setClipPath(rond(x - r, y - r, 2 * r, 2 * r), Qt.IntersectClip)
    for couleur, k, dx, dy in ((iris, .65, .2, 0), (TRAIT, .38, .25, 0), ("white", .18, .05, -.25)):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(couleur))
        p.drawEllipse(P(x + r * dx + rx, y + r * dy + ry), r * k, r * k)
    p.restore()


def pattes(p, c, phase, allure):
    """Pas en diagonale : la patte se lève en avançant, puis pousse au sol."""
    for i, (x, decalage) in enumerate(((52, 0), (92, math.pi), (68, math.pi), (108, 0))):
        a = phase + decalage + (.35 if i >= 2 else 0)
        avance = -math.cos(a) * 10 * allure
        leve = max(0, math.sin(a)) * 9 * allure
        teinte = QColor(c).darker(130 if i < 2 else 100)
        bout = (x + avance, 145 - leve)
        membre(p, teinte, 11, (x, 114), (x - 4 + avance * .3, 132 - leve), bout)
        peau(p, rond(bout[0] - 6, bout[1] - 4, 17, 10), teinte)
        for k in (3, 7):
            membre(p, TRAIT, .1, (bout[0] + k, bout[1] + 1), (bout[0] + k + 1, bout[1] + 3), (bout[0] + k, bout[1] + 5))


def tete(p, miam, hochement, pivot):
    """Déplace la tête : hochement en marchant, puis baisse pour manger."""
    p.save()
    p.translate(miam * 6, miam * 32 + hochement)
    p.translate(*pivot)
    p.rotate(miam * 10)
    p.translate(-pivot[0], -pivot[1])


def dessiner(p, g):
    t, etat = g.t, g.etat
    colere, dodo, actif = etat == "colere", etat == "dodo", etat == "video"
    allure = getattr(g, "allure", 0.0 if dodo or actif else 1.0)
    phase = getattr(g, "phase", t * 9)
    miam = getattr(g, "miam", 0.0)
    regard = getattr(g, "regard", (0, 0))
    ferme = dodo or t % 4 < .12 or (4.3 < t % 8 < 4.42)
    souffle = math.sin(t * (2 if dodo else 3)) * (2.5 if dodo else 1.5)
    rebond = -abs(math.sin(phase)) * 3.5 * allure
    hochement = math.sin(phase * 2 - 1) * 1.8 * allure
    mache = abs(math.sin(t * 14)) if miam > .85 else 0

    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 60))                       # ombre au sol
    p.drawEllipse(R(34 - rebond, 141, 100 + 2 * rebond, 13))

    if g.animal == "monstre":
        c = "#d9534f" if colere else "#2fae9b"
        membre(p, c, 12, (50, 110 + rebond), (2, 132), (20 + math.sin(t * 2) * 5, 88 + math.sin(t * 4) * 11))
        pattes(p, c, phase, allure)
        p.save()
        p.translate(0, rebond)
        for i, x in enumerate((44, 61, 78)):
            vague = math.sin(t * 5 - i) * 3
            peau(p, poly((x, 90), (x + 3 + vague, 64 + souffle - abs(vague)), (x + 19, 86)), "#e8455a")
        peau(p, rond(34, 76 + souffle, 82, 56 - souffle), c, "ecailles")
        peau(p, rond(56, 104, 46, 24), "#bfe8c9", contour=1)   # ventre
        tete(p, miam, hochement, (95, 85))
        ouvert = abs(math.sin(t * 12)) * 20 if actif or colere else 4 + mache * 16
        peau(p, poly((92, 86), (146, 88 + ouvert), (112, 102 + ouvert)), c)
        peau(p, poly((100, 84), (148, 80), (140, 88 + ouvert)), "#5a1830")
        peau(p, rond(80, 40 + souffle, 66, 52), c, "ecailles")
        for x in (112, 124, 136):
            peau(p, poly((x, 85), (x + 4, 94), (x + 8, 84)), "#fff8e0", contour=1)
        oeil(p, 110, 62 + souffle, 14, ferme, "#35c6e8", regard)
        if not actif and not dodo and not miam and t % 5 < .5:
            langue = math.sin((t % 5) / .5 * math.pi)
            membre(p, "#e8455a", 4, (140, 87), (140 + 18 * langue, 82), (140 + 15 * langue, 87 + 15 * langue))
        p.restore()
        p.restore()

    elif g.animal == "chat":
        c = "#e0704a" if colere else "#9fb83a"
        onde = math.sin(t * (1.2 if dodo else 2.6))
        membre(p, c, 11, (48, 116 + rebond), (8 - onde * 6, 104), (28 + onde * 16, 54 + abs(onde) * 6))
        pattes(p, c, t * 14 if actif else phase, 1 if actif else allure)
        p.save()
        p.translate(0, rebond)
        peau(p, rond(38, 84 + souffle, 80, 48 - souffle), c, "rayures")
        tete(p, miam, hochement, (95, 85))
        frisson = 6 if t % 3.7 < .18 else 0
        for a, b, d in (((78, 60), (82 - frisson, 20 + frisson), (106, 46)), ((108, 46), (136, 20), (134, 62))):
            peau(p, poly(a, b, d), c, "poils")
            m = ((a[0] + b[0] + d[0]) / 3, (a[1] + b[1] + d[1]) / 3)
            peau(p, poly(*[((q[0] + m[0]) / 2, (q[1] + m[1]) / 2) for q in (a, b, d)]), "#e89aa4", contour=1)
        peau(p, rond(72, 38 + souffle, 70, 60), c, "rayures")
        peau(p, rond(94, 74 + souffle, 28, 18), "#e6efc0", contour=1)
        for x in (93, 122):
            oeil(p, x, 66 + souffle, 10, ferme, "#f2c230", regard)
            if not ferme:                                  # paupière blasée
                bas = 58 if miam > .5 else 64
                peau(p, poly((x - 11, 55), (x + 11, 55), (x + 11, bas), (x - 11, bas)), c)
        if mache:
            peau(p, rond(103, 84, 10, 3 + mache * 7), "#5a1830", contour=1)
        peau(p, poly((103, 77), (113, 77), (108, 83)), "#d96b7c", contour=1)
        for dy in (-3, 3, 9):
            v = math.sin(t * 5 + dy) * 2
            membre(p, TRAIT, .1, (118, 82), (136, 80 + dy), (155, 78 + dy * 2 + v))
        p.restore()
        p.restore()
        if actif:
            for x in (110, 120, 130):
                membre(p, "white", 2, (x, 130), (x + 7, 136), (x + 4, 149))

    else:
        c, brun = ("#c9503c" if colere else "#c4813a"), "#57321f"
        queue = math.sin(t * (4 if dodo else 16)) * 14
        membre(p, brun, 8, (46, 104 + rebond), (26, 96), (26 + queue, 66 + abs(queue) * .3))
        pattes(p, c, phase, allure)
        p.save()
        p.translate(0, rebond)
        peau(p, rond(38, 82 + souffle, 82, 50 - souffle), c, "poils")
        peau(p, rond(52, 88, 28, 21), brun, "poils", 1)
        tete(p, miam, hochement, (100, 90))
        peau(p, rond(82, 38 + souffle, 56, 60), c, "poils")
        membre(p, "#d62f2f", 7, (88, 93), (104, 106), (124, 92))
        balance = math.sin(phase * 2) * 3 * allure
        peau(p, rond(98 + balance, 100, 11, 11), "#f4c84a")           # médaille
        if mache:
            peau(p, rond(114, 88 + souffle, 24, 4 + mache * 10), "#5a1830", contour=1)
        peau(p, rond(103, 66 + souffle - mache * 2, 46, 29), "#f0d2a0", "poils")
        peau(p, rond(135, 66 + souffle - mache * 2, 17, 13), "#2a1a18")
        oreille = hochement * 3 + math.sin(t * 2.5) * 2
        membre(p, brun, 15, (92, 46), (64 - oreille, 52 - oreille), (76 - oreille, 86 + oreille))
        oeil(p, 113, 58 + souffle, 10, ferme, "#8a5325", regard)
        if actif:
            membre(p, "#ff7a93", 12, (130, 89), (156, 96), (150, 92 - math.sin(t * 9) * 16))
        elif not dodo and not miam:
            membre(p, "#ff7a93", 8, (124, 93), (126, 102), (124, 108 + math.sin(t * 9) * 3))
        p.restore()
        p.restore()
