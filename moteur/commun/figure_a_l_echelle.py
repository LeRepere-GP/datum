"""
Figure à l'échelle d'un assemblage cloué ou vissé, bois sur bois, avec des cotes modifiables (demande de Gabriel,
2 janv. 2027 : « ajuster les dimensions comme le Sp par exemple, directement dans la figure et celle ci s'ajuste à
l'échelle »). Utilisée par la page web des assemblages ; les figures de figures.py restent schématiques.

Le dessin est fait en **mm réels** (1 unité du SVG = 1 mm) : pièces, attaches, espacements et coupe ont la même échelle.
Seuls les textes, les traits et les décalages des cotes sont mesurés en pixels, convertis en mm par « u » (mm par pixel), pour
rester lisibles quelle que soit la taille des pièces.

Aucun calcul de la norme ici : la disposition vient de disposition_des_clous() ou de disposition_des_clous_a_angle()
(12.9.2). Chaque cote modifiable est un groupe <g data-cote="S_P"> que la page rend cliquable.

Couleurs : noir pour les traits (règle de Gabriel), accent pour les cotes, rouge pour une cote plus petite que le minimum. La
feuille de style de la page les remplace selon l'affichage, clair ou sombre.
"""

import math
from dataclasses import dataclass

from moteur.commun.groupe_centre import places_centrees

NOIR, ROUGE = "#000000", "#C00000"
LARGEUR, HAUTEUR = 560, 500  # pixels visés pour toute la figure : donnent l'échelle
POLICE = "font-family='system-ui,sans-serif'"


@dataclass(frozen=True)
class Assemblage:
    """
    Ce qu'il faut dessiner. Dimensions en mm.

    Args:
        t_lateral, d_lateral (float): Épaisseur et largeur de la face de la pièce latérale (chargée dans son fil).
        t_principal, d_principal (float): Les mêmes, pour la pièce principale.
        trois (bool): Trois éléments (une pièce latérale de chaque côté).
        angle (float): Angle entre les fils, degrés (0 : pièces parallèles).
        d_F, longueur (float): Diamètre et longueur de l'attache.
        n_F (int): Nombre d'attaches.
        disposition (Disposition | DispositionAAngle): Disposition calculée par 12.9.2.
        minimums (dict): Minimums du tableau 12.25, pour l'arrondi des cotes (valeur_affichee()).
        traction (bool): Sens de N_f.
    """

    t_lateral: float
    d_lateral: float
    t_principal: float
    d_principal: float
    trois: bool
    angle: float
    d_F: float
    longueur: float
    n_F: int
    disposition: object
    minimums: dict
    traction: bool = True


def valeur_affichee(valeur: float, minimum: float) -> int:
    """Cote au mm près ; un espacement permis n'est jamais écrit sous son minimum (ex. 77.3 mm exigés : 78 mm)."""
    return max(round(valeur), math.ceil(round(minimum, 6))) if valeur >= minimum - 1e-6 else math.floor(valeur)


def _n(valeur: float) -> str:
    """Nombre court pour le SVG (0.01 mm suffit)."""
    return f"{valeur:.2f}".rstrip("0").rstrip(".")


class _Dessin:
    """Accumule les éléments du SVG et le cadre (min et max) qui les contient tous. u : mm par pixel."""

    def __init__(self, u: float, accent: str, trop_petites: frozenset, minimums: dict):
        self.u, self.accent, self.trop_petites, self.minimums = u, accent, trop_petites, minimums
        self.parties: list[str] = []
        self.xs: list[float] = []
        self.ys: list[float] = []

    def _cadrer(self, *points):
        for x, y in points:
            self.xs.append(x)
            self.ys.append(y)

    def ligne(self, *points, cache=False, couleur=NOIR, epaisseur=2.0, ferme=False):
        """Ligne brisée ; « cache » : arête cachée, en tirets."""
        self._cadrer(*points)
        trace = "M" + " L".join(f"{_n(x)} {_n(y)}" for x, y in points) + ("Z" if ferme else "")
        tirets = f" stroke-dasharray='{_n(4 * self.u)} {_n(3 * self.u)}'" if cache else ""
        self.parties.append(f"<path d='{trace}' stroke='{couleur}' stroke-width='"
                            f"{_n((1 if cache else epaisseur) * self.u)}'{tirets}/>")

    def attache(self, x: float, y: float, d_F: float, decalee: bool):
        """Attache vue de dessus, à son diamètre réel (au moins 2.5 pixels de rayon) ; décalée : rond vide (figure 12.16)."""
        rayon = max(d_F / 2, 2.5 * self.u)
        self._cadrer((x, y))
        self.parties.append(
            f"<circle cx='{_n(x)}' cy='{_n(y)}' r='{_n(rayon)}' "
            + (f"stroke='{NOIR}' stroke-width='{_n(1.3 * self.u)}'/>" if decalee else f"fill='{NOIR}'/>"))

    def texte(self, x: float, y: float, symbole: str, suite: str, ancre: str, couleur=NOIR) -> str:
        """Symbole de la norme (indice abaissé) suivi de sa valeur ; retourne le SVG, sans l'ajouter."""
        taille = 14 * self.u
        base, _, indice = symbole.partition("_")
        largeur = (len(base + suite) * 7.6 + len(indice) * 6) * self.u
        gauche = x - {"start": 0, "middle": largeur / 2, "end": largeur}[ancre]
        self._cadrer((gauche, y - taille), (gauche + largeur, y + 0.4 * taille))
        sous = (f"<tspan dy='{_n(0.25 * taille)}' font-size='{_n(0.75 * taille)}'>{indice}</tspan>"
                f"<tspan dy='{_n(-0.25 * taille)}'>{suite}</tspan>") if indice else suite
        return (f"<text x='{_n(x)}' y='{_n(y)}' font-size='{_n(taille)}' text-anchor='{ancre}' fill='{couleur}' "
                f"{POLICE}>{base}{sous}</text>")

    def cote(self, symbole: str, p1, p2, valeur: float, etiquette, ancre: str, rappels=(), modifiable=True):
        """
        Cote entre deux points, avec ses lignes de rappel (paires de points) et son étiquette « S_P = 78 mm ».

        Modifiable : groupe cliquable, avec une zone invisible plus grande que le texte pour le doigt.
        """
        u = self.u
        couleur = ROUGE if symbole in self.trop_petites else self.accent
        longueur = math.dist(p1, p2) or 1
        # Petits traits aux deux bouts, perpendiculaires à la cote
        nx, ny = -(p2[1] - p1[1]) / longueur * 5 * u, (p2[0] - p1[0]) / longueur * 5 * u
        trace = (f"M{_n(p1[0])} {_n(p1[1])} L{_n(p2[0])} {_n(p2[1])}"
                 + "".join(f" M{_n(x - nx)} {_n(y - ny)} L{_n(x + nx)} {_n(y + ny)}" for x, y in (p1, p2)))
        self._cadrer(p1, p2)
        fines = "".join(f" M{_n(a[0])} {_n(a[1])} L{_n(b[0])} {_n(b[1])}" for a, b in rappels)
        contenu = (f"<path d='{trace}' stroke='{couleur}' stroke-width='{_n(1.6 * u)}'/>"
                   + (f"<path d='{fines.strip()}' stroke='{couleur}' stroke-width='{_n(0.8 * u)}' "
                      f"stroke-dasharray='{_n(3 * u)} {_n(3 * u)}'/>" if fines else ""))
        x, y = etiquette
        ecrite = valeur_affichee(valeur, self.minimums.get(symbole, 0))
        contenu += self.texte(x, y, symbole, f" = {ecrite} mm" if modifiable else "", ancre,
                              ROUGE if symbole in self.trop_petites else NOIR)
        if modifiable:
            gauche = x - {"start": 6, "end": 92}[ancre] * u
            contenu = (f"<g data-cote='{symbole}'><rect x='{_n(gauche)}' y='{_n(y - 19 * u)}' width='{_n(98 * u)}' "
                       f"height='{_n(27 * u)}' rx='{_n(6 * u)}' fill='transparent'/><path d='{trace}' stroke='transparent' "
                       f"stroke-width='{_n(18 * u)}'/>{contenu}</g>")
        self.parties.append(contenu)

    def fleche(self, x: float, y: float, dx: float, dy: float, symbole: str, etiquette, ancre: str):
        """Flèche de charge de 32 pixels dans la direction (dx, dy), de longueur 1."""
        u = self.u
        x2, y2 = x + 32 * u * dx, y + 32 * u * dy
        pointes = "".join(f" M{_n(x2)} {_n(y2)} L{_n(x2 - 8 * u * dx - s * 5 * u * dy)} {_n(y2 - 8 * u * dy + s * 5 * u * dx)}"
                          for s in (-1, 1))
        self._cadrer((x, y), (x2, y2))
        self.parties.append(
            f"<path d='M{_n(x)} {_n(y)} L{_n(x2)} {_n(y2)}{pointes}' stroke='{self.accent}' stroke-width='{_n(2.2 * u)}' "
            f"stroke-linecap='round'/>" + self.texte(*etiquette, symbole, "", ancre))

    def svg(self) -> str:
        marge = 8 * self.u
        x, y = min(self.xs) - marge, min(self.ys) - marge
        cadre = f"{_n(x)} {_n(y)} {_n(max(self.xs) + marge - x)} {_n(max(self.ys) + marge - y)}"
        return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{cadre}' fill='none'>{''.join(self.parties)}</svg>"


def _lignes_centrees(nombre: int, espacement: float) -> list[float]:
    return [(i - (nombre - 1) / 2) * espacement for i in range(nombre)]


def _places(a: Assemblage) -> tuple[list, list]:
    """Places occupées (rangée, clou) des attaches alignées, puis décalées : mêmes règles que figures.py."""
    d, un_seul_axe = a.disposition, not a.angle
    grille = d.rangees * d.clous_par_rangee
    alignees = grille if d.clous_decales else min(a.n_F, grille)
    places = (places_centrees(alignees, d.rangees, d.clous_par_rangee, un_seul_axe)
              or places_centrees(alignees + 1, d.rangees, d.clous_par_rangee, un_seul_axe) or [])
    decalees = places_centrees(d.clous_decales, d.rangees - 1, d.clous_par_rangee - 1, un_seul_axe) or [] if d.clous_decales else []
    return places, decalees


def _poser(dessin: _Dessin, a: Assemblage, point):
    """Dessine les attaches ; point(rangée, clou) donne leur position, décimales permises (clou décalé = + 0.5)."""
    places, decalees = _places(a)
    for i, j in places:
        dessin.attache(*point(i, j), a.d_F, False)
    for i, j in decalees:
        dessin.attache(*point(i + 0.5, j + 0.5), a.d_F, True)


def _coupe(dessin: _Dessin, a: Assemblage, bas: float):
    """Coupe dans l'assemblage, au-dessus de la vue en plan (bas : y du dessous) : épaisseurs et une attache réelles."""
    u = dessin.u
    couches = [(a.t_lateral, a.d_lateral), (a.t_principal, a.d_principal)] + ([(a.t_lateral, a.d_lateral)] if a.trois else [])
    if a.angle:  # pièces croisées : même largeur de coupe, leurs largeurs ne sont pas dans le même plan
        couches = [(t, a.d_lateral) for t, _ in couches]
    haut = y = bas - sum(t for t, _ in couches)
    for t, largeur in couches:
        dessin.ligne((-largeur / 2, y), (largeur / 2, y), (largeur / 2, y + t), (-largeur / 2, y + t), ferme=True)
        y += t
    # Attache vue de côté : tête fraisée, tige et pointe, à ses dimensions réelles
    r, pointe = a.d_F / 2, haut + a.longueur
    dessin.ligne((-2 * r, haut), (2 * r, haut), (r, haut + 2 * r), (r, pointe - 3 * r), (0, pointe), (-r, pointe - 3 * r),
                 (-r, haut + 2 * r), ferme=True, epaisseur=1.2)
    x = max(largeur for _, largeur in couches) / 2 + 12 * u
    joint = haut + a.t_lateral
    dessin.cote("t_1", (-x, haut), (-x, joint), 0, (-x - 8 * u, (haut + joint) / 2 + 5 * u), "end", modifiable=False)
    fin = joint + a.t_principal if a.trois else min(pointe, bas)
    dessin.cote("t_2", (x, joint), (x, fin), 0, (x + 8 * u, (joint + fin) / 2 + 5 * u), "start",
                () if a.trois else (((r, fin), (x, fin)),), modifiable=False)


def _plan_aligne(dessin: _Dessin, a: Assemblage) -> float:
    """Vue en plan de pièces parallèles, fil horizontal. Retourne le y du dessus."""
    u, d = dessin.u, a.disposition
    etroite = min(a.d_lateral, a.d_principal)
    e = d.espacements
    demi_L = max(d.longueur_de_chevauchement or 0, d.longueur_minimale, 40 * u) / 2
    suite = max(0.35 * etroite, 40 * u)  # pièces dessinées un peu plus loin que le chevauchement
    l, p = a.d_lateral / 2, a.d_principal / 2
    # Pièce latérale, par-dessus : son extrémité est à gauche
    dessin.ligne((demi_L + suite, -l), (-demi_L, -l), (-demi_L, l), (demi_L + suite, l), (demi_L + suite, -l))
    # Pièce principale : extrémité à droite, arêtes cachées sous la pièce latérale
    for y in (-p, p):
        dessin.ligne((-demi_L - suite, y), (-demi_L, y))
        dessin.ligne((-demi_L, y), (demi_L, y), cache=p <= l)
    dessin.ligne((-demi_L - suite, -p), (-demi_L - suite, p))
    visible = min(l, p)
    dessin.ligne((demi_L, -visible), (demi_L, visible), cache=True)
    for s in (-1, 1):
        if p > l:
            dessin.ligne((demi_L, s * l), (demi_L, s * p))
    if d.rangees and e:
        xs, ys = _lignes_centrees(d.clous_par_rangee, e["S_P"]), _lignes_centrees(d.rangees, e["S_Q"])
        _poser(dessin, a, lambda i, j: (xs[0] + j * e["S_P"], ys[0] + i * e["S_Q"]))
        bas, bord = max(l, p) + 16 * u, etroite / 2
        dessin.cote("a", (-demi_L, bas), (xs[0], bas), e["a"], (-demi_L - 8 * u, bas + 5 * u), "end",
                    (((xs[0], ys[-1]), (xs[0], bas)), ((-demi_L, l), (-demi_L, bas))))
        if len(xs) > 1:
            dessin.cote("S_P", (xs[0], bas), (xs[1], bas), e["S_P"], (xs[1] + 8 * u, bas + 5 * u), "start",
                        (((xs[1], ys[-1]), (xs[1], bas)),))
        x, texte_S = demi_L + suite + 14 * u, (ys[0] + ys[1]) / 2 + 5 * u if len(ys) > 1 else math.inf
        texte_e = min((-bord + ys[0]) / 2 + 5 * u, texte_S - 27 * u)
        dessin.cote("e", (x, -bord), (x, ys[0]), e["e"], (x + 8 * u, texte_e), "start", (((xs[-1], ys[0]), (x, ys[0])),))
        if len(ys) > 1:
            dessin.cote("S_Q", (x, ys[0]), (x, ys[1]), e["S_Q"], (x + 8 * u, texte_S), "start",
                        (((xs[-1], ys[1]), (x, ys[1])),))
    # Charge dans l'axe, au-delà de la pièce latérale et des cotes
    x = demi_L + suite + 116 * u
    dessin.fleche(x + (0 if a.traction else 32 * u), 0, 1 if a.traction else -1, 0, "N_f", (x + 16 * u, 24 * u), "middle")
    return -max(l, p)


def _plan_a_angle(dessin: _Dessin, a: Assemblage) -> float:
    """
    Vue en plan de pièces croisées : pièce principale horizontale, pièce latérale par-dessus, chargée dans son fil vers
    le haut. Un point de la pièce latérale est donné par s (le long de son fil) et t (en travers). Retourne le y du dessus.
    """
    u, d, e = dessin.u, a.disposition, a.disposition.espacements
    angle = math.radians(a.angle)
    sin, cos = math.sin(angle), math.cos(angle)
    l, p = a.d_lateral / 2, a.d_principal / 2

    def point(s, t):
        return s * cos + t * sin, -s * sin + t * cos

    def s_a(y, t):
        """Position s, sur la ligne t de la pièce latérale, du point qui est à la hauteur y."""
        return (t * cos - y) / sin

    suite = max(0.35 * a.d_lateral, 34 * u)
    y_bout = p + d.depassement * sin  # bout de la pièce latérale, coupé parallèle à la pièce principale
    s_haut = max(s_a(-p, -l), s_a(-p, l)) + suite
    coins = [point(s_a(y_bout, -l), -l), point(s_haut, -l), point(s_haut, l), point(s_a(y_bout, l), l)]
    dessin.ligne(*coins, ferme=True)

    def x_rive(y, t):
        return point(s_a(y, t), t)[0]

    x_gauche = min(x_rive(p, -l), x_rive(-p, -l)) - suite
    x_droite = max(x_rive(-p, l), x_rive(p, l)) + suite
    for y in (-p, p):
        x1, x2 = x_rive(y, -l), x_rive(y, l)
        dessin.ligne((x_gauche, y), (x1, y))
        dessin.ligne((x2, y), (x_droite, y))
        dessin.ligne((x1, y), (x2, y), cache=True)
    dessin.ligne((x_gauche, -p), (x_gauche, p))
    dessin.ligne((x_droite, -p), (x_droite, p))

    if d.rangees and e:
        ts, ys = _lignes_centrees(d.rangees, e["S_Q"]), _lignes_centrees(d.clous_par_rangee, e["lignes"])

        def place(i, j):
            t, y = ts[0] + i * e["S_Q"], ys[0] + j * e["lignes"]
            return point(s_a(y, t), t)

        _poser(dessin, a, place)
        occupees = _places(a)[0]

        def occupee(rangee=None, ligne=None):
            """Première attache posée de la rangée (ou de la ligne) : bout de la ligne de rappel, jamais une place vide."""
            return next((place(i, j) for i, j in occupees if rangee in (None, i) and ligne in (None, j)),
                        place(rangee or 0, ligne or 0))

        # Pièce principale, à gauche : e, puis S_P (plus de 30°) ou S_Q entre les deux premières lignes
        x, symbole = x_gauche - 14 * u, d.symbole_dans_l_element_continu
        texte_S = (ys[0] + ys[1]) / 2 + 5 * u if len(ys) > 1 else math.inf
        texte_e = min((-p + ys[0]) / 2 + 5 * u, texte_S - 27 * u)
        dessin.cote("e", (x, -p), (x, ys[0]), e["e_continu"], (x - 8 * u, texte_e), "end", (((x, ys[0]), occupee(ligne=0)),))
        if len(ys) > 1:
            dessin.cote(symbole, (x, ys[0]), (x, ys[1]), e["lignes"], (x - 8 * u, texte_S), "end",
                        (((x, ys[1]), occupee(ligne=1)),))
        # Pièce latérale, à son bout du haut : e, puis S_Q entre les deux premières rangées
        s = s_haut + 14 * u
        debout = a.angle >= 45  # pièce latérale plutôt verticale : étiquettes de part et d'autre de la cote
        p0, p1 = point(s, -l), point(s, ts[0])
        p2 = point(s, ts[1]) if len(ts) > 1 else p1
        if debout:
            y_S = p2[1] + 5 * u
            etiquette_e, ancre_e, etiquette_S = (p0[0] - 8 * u, p0[1] + 5 * u), "end", (p2[0] + 8 * u, y_S)
        else:
            y_S = (p1[1] + p2[1]) / 2 + 5 * u
            etiquette_S = (p2[0] + 10 * u, y_S)
            etiquette_e, ancre_e = (p1[0] + 10 * u, min((p0[1] + p1[1]) / 2 + 5 * u, y_S - 27 * u)), "start"
        dessin.cote("e", p0, p1, e["e"], etiquette_e, ancre_e, ((occupee(rangee=0), p1),))
        if len(ts) > 1:
            dessin.cote("S_Q", p1, p2, e["S_Q"], etiquette_S, "start", ((occupee(rangee=1), p2),))
        # Distance d'extrémité a : de la dernière attache au bout de la pièce latérale, à côté d'elle
        t, tc = ts[-1], l + 14 * u
        s_clou, s_bout = s_a(ys[-1], t), s_a(y_bout, t)
        x, y = point(s_bout, tc)
        dessin.cote("a", point(s_clou, tc), (x, y), e["a"], (x + 8 * u, max(y, p) + 18 * u), "start",
                    ((point(s_clou, t), point(s_clou, tc)), (point(s_bout, t), (x, y))))
    # Charge dans le fil de la pièce latérale, au-delà de ses cotes
    sens = 1 if a.traction else -1
    # Pièce peu inclinée : ses étiquettes sont dans le prolongement de son fil, la charge est dessinée après elles
    loin = s_haut + (36 if a.angle >= 45 else 36 + 95 * cos) * u
    x, y = point(loin + (0 if a.traction else 32 * u), 0)
    xe, ye = point(loin + 16 * u, 0)
    dessin.fleche(x, y, sens * cos, -sens * sin, "N_f", (xe - 12 * u * sin - 4 * u, ye - 6 * u * cos + 5 * u), "end")
    return min(y for y in dessin.ys)


def figure_a_l_echelle(a: Assemblage, accent: str, trop_petites: frozenset = frozenset()) -> str:
    """
    SVG de l'assemblage : coupe en haut, vue en plan en bas, à la même échelle.

    Args:
        a (Assemblage): Pièces, attache et disposition.
        accent (str): Couleur des cotes et de la charge.
        trop_petites (frozenset): Symboles des cotes plus petites que le minimum, en rouge.

    Returns:
        str: SVG, 1 unité = 1 mm.
    """
    def dessiner(u: float) -> _Dessin:
        dessin = _Dessin(u, accent, trop_petites, a.minimums)
        haut = (_plan_a_angle if a.angle else _plan_aligne)(dessin, a)
        _coupe(dessin, a, haut - 26 * u)
        return dessin

    # u dépend de la taille du dessin, qui dépend de u (textes) : trois passes suffisent pour qu'elle se stabilise
    u = 1.0
    for _ in range(3):
        dessin = dessiner(u)
        u = max((max(dessin.xs) - min(dessin.xs)) / LARGEUR, (max(dessin.ys) - min(dessin.ys)) / HAUTEUR) * 1.02
    return dessiner(u).svg()
