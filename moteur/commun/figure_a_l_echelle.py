"""
Figure à l'échelle d'un assemblage cloué ou vissé, bois sur bois, avec des cotes modifiables (demande de Gabriel,
2 janv. 2027 : « ajuster les dimensions comme le Sp par exemple, directement dans la figure et celle ci s'ajuste à
l'échelle »). Utilisée par la page web des assemblages ; les figures de figures.py restent schématiques.

Le dessin est fait en **mm réels** (1 unité du SVG = 1 mm) : pièces, attaches, espacements et coupe ont la même échelle.
Seuls les textes, les traits et les décalages des cotes sont mesurés en pixels, convertis en mm par « u » (mm par pixel), pour
rester lisibles quelle que soit la taille des pièces.

Textes (demandes de Gabriel, 2 janv. 2027) : les cotes sont des **nombres sans unité** (la page écrit une seule fois
« Dimensions en mm » ou « en po ») et les pièces s'appellent **Pièce 1, 2 et 3**, dans l'ordre où l'attache les traverse,
donc avec les numéros de t_1 et de t_2 (12.9.3.2). Pièces à un angle : chaque cote porte le numéro de sa pièce entre
parenthèses, ex. e_(2) = distance de rive dans la pièce 2.

Aucun calcul de la norme ici : la disposition vient de disposition_des_clous() ou de disposition_des_clous_a_angle()
(12.9.2). Chaque cote modifiable est un groupe <g data-cote="S_P"> que la page rend cliquable.

Couleurs : noir pour les traits (règle de Gabriel), accent pour les cotes, rouge pour une cote plus petite que le minimum. La
feuille de style de la page les remplace selon l'affichage, clair ou sombre.
"""

import math
import re
from dataclasses import dataclass, field

from moteur.commun.groupe_centre import places_centrees
from moteur.commun.unites import ecrire_pouces

NOIR, ROUGE = "#000000", "#C00000"
LARGEUR, HAUTEUR = 560, 500  # pixels visés pour toute la figure : donnent l'échelle
POLICE = "font-family='system-ui,sans-serif'"


@dataclass(frozen=True)
class Assemblage:
    """
    Ce qu'il faut dessiner. Dimensions en mm.

    Args:
        t_lateral, d_lateral (float): Épaisseur et largeur de la face de la pièce 1, côté tête (chargée dans son fil).
        t_principal, d_principal (float): Les mêmes, pour la pièce 2.
        trois (bool): Trois éléments : la pièce 3, côté pointe, est identique à la pièce 1.
        angle (float): Angle entre les fils, degrés (0 : pièces parallèles).
        d_F, longueur (float): Diamètre et longueur de l'attache.
        n_F (int): Nombre d'attaches.
        disposition (Disposition | DispositionAAngle): Disposition calculée par 12.9.2.
        minimums (dict): Minimums du tableau 12.25, pour l'arrondi des cotes (valeur_affichee()).
        traction (bool): Sens de N_f.
        sans_depassement (bool): La pièce 1 s'arrête à la rive de la pièce 2 (pièces à un angle).
        noms (dict): Nom affiché de chaque cote (ex. "e_continu" -> "e_{(2)}") ; symbole lui-même par défaut.
        imperial (bool): Cotes en pouces (fractions au 1/16 po) au lieu de mm.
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
    sans_depassement: bool = False
    noms: dict = field(default_factory=dict)
    imperial: bool = False


def valeur_affichee(valeur: float, minimum: float, imperial: bool = False) -> str:
    """
    Cote sans unité, au mm ou au 1/16 po près (valeur et minimum en mm). Un espacement permis n'est jamais écrit sous
    son minimum (ex. 77.3 mm exigés : 78), ni un espacement trop petit au-dessus de sa valeur.
    """
    pas = 25.4 / 16 if imperial else 1
    if valeur >= minimum - 1e-6:
        nombre = max(round(valeur / pas), math.ceil(round(minimum / pas, 6)))
    else:
        nombre = math.floor(round(valeur / pas, 6))
    return ecrire_pouces(nombre * pas) if imperial else str(nombre)


def _n(valeur: float) -> str:
    """Nombre court pour le SVG (0.01 mm suffit)."""
    return f"{valeur:.2f}".rstrip("0").rstrip(".")


class _Dessin:
    """Accumule les éléments du SVG et le cadre (min et max) qui les contient tous. u : mm par pixel."""

    def __init__(self, u: float, accent: str, trop_petites: frozenset, a: Assemblage):
        self.u, self.accent, self.trop_petites, self.a = u, accent, trop_petites, a
        self.parties: list[str] = []
        self.noms: list[str] = []  # noms des pièces, dessinés en dernier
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

    def texte(self, x: float, y: float, ecrit: str, ancre: str, couleur=NOIR, gras=False) -> str:
        """Texte avec ses symboles (« S_P » ou « e_{(2)} » : indice abaissé) ; retourne le SVG, sans l'ajouter."""
        taille = 14 * self.u
        # Morceaux pairs : texte ordinaire ; impairs : indices
        morceaux = re.split(r"_(?:\{([^}]*)\}|(\w+))", ecrit)
        morceaux = [m for i, m in enumerate(morceaux) if m is not None or i % 3 == 0]
        largeur = self.largeur_du_texte(ecrit)
        gauche = x - {"start": 0, "middle": largeur / 2, "end": largeur}[ancre]
        self._cadrer((gauche, y - taille), (gauche + largeur, y + 0.4 * taille))
        contenu = morceaux[0]
        for indice, suite in zip(morceaux[1::2], morceaux[2::2]):
            contenu += (f"<tspan dy='{_n(0.25 * taille)}' font-size='{_n(0.75 * taille)}'>{indice}</tspan>"
                        f"<tspan dy='{_n(-0.25 * taille)}'>{suite or '&#8203;'}</tspan>")
        return (f"<text x='{_n(x)}' y='{_n(y)}' font-size='{_n(taille)}' text-anchor='{ancre}' fill='{couleur}' "
                + ("font-weight='700' " if gras else "") + f"{POLICE}>{contenu}</text>")

    def largeur_du_texte(self, ecrit: str) -> float:
        """Largeur approximative d'un texte de 14 pixels, en mm."""
        return len(re.sub(r"[_{}]", "", ecrit)) * 7.6 * self.u

    def nom_de_piece(self, x: float, y: float, numero: int, ancre: str = "middle", rotation: float = 0):
        """
        « Pièce 1 », « Pièce 2 » ou « Pièce 3 », centré en hauteur sur y. rotation (degrés) : dans le sens du fil d'une pièce
        inclinée. Un fond de la couleur de la page cache les lignes de rappel qui passent derrière.
        """
        u, large = self.u, 62 * self.u
        gauche = x - {"middle": large / 2, "end": large - 4 * u}[ancre]
        tourne = f" transform='rotate({_n(-rotation)} {_n(x)} {_n(y)})'" if rotation else ""
        self.noms.append(f"<g{tourne}><rect x='{_n(gauche)}' y='{_n(y - 9 * u)}' width='{_n(large)}' height='{_n(18 * u)}' "
                         f"fill='#FFFFFF'/>{self.texte(x, y + 5 * u, f'Pièce {numero}', ancre, gras=True)}</g>")

    def cote(self, symbole: str, p1, p2, valeur: float, etiquette, ancre: str, rappels=(), modifiable=True,
             piece=0):
        """
        Cote entre deux points, avec ses lignes de rappel (paires de points) et son étiquette « S_P = 78 », sans unité.

        piece : numéro de la pièce où S_P ou S_Q est mesurée, écrit dans l'indice (à 30° ou moins, S_Q est dans les deux).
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
        ecrite = valeur_affichee(valeur, self.a.minimums.get(symbole, 0) if modifiable else 0, self.a.imperial)
        nom = f"{symbole[0]}_{{{symbole[2:]}({piece})}}" if piece else self.a.noms.get(symbole, symbole)
        etiquette = f"{nom} = {ecrite}"
        contenu += self.texte(x, y, etiquette, ancre, ROUGE if symbole in self.trop_petites else NOIR)
        if modifiable:
            large = self.largeur_du_texte(etiquette) + 12 * u
            gauche = x - 6 * u if ancre == "start" else x - large + 6 * u
            contenu = (f"<g data-cote='{symbole}'><rect x='{_n(gauche)}' y='{_n(y - 19 * u)}' width='{_n(large)}' "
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
            f"stroke-linecap='round'/>" + self.texte(*etiquette, symbole, ancre))

    def svg(self) -> str:
        marge = 8 * self.u
        x, y = min(self.xs) - marge, min(self.ys) - marge
        cadre = f"{_n(x)} {_n(y)} {_n(max(self.xs) + marge - x)} {_n(max(self.ys) + marge - y)}"
        return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{cadre}' fill='none'>{''.join(self.parties + self.noms)}</svg>"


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


def _ecarter(hauteurs: list[float], ecart: float) -> list[float]:
    """Hauteurs de textes (croissantes), éloignées d'au moins « ecart » autour de leur centre : lisibles sur une pièce mince."""
    ecartees = hauteurs[:1]
    for y in hauteurs[1:]:
        ecartees.append(max(y, ecartees[-1] + ecart))
    decalage = (sum(ecartees) - sum(hauteurs)) / len(hauteurs)
    return [y - decalage for y in ecartees]


def _coupe(dessin: _Dessin, a: Assemblage, bas: float):
    """Coupe dans l'assemblage, au-dessus de la vue en plan (bas : y du dessous) : épaisseurs et une attache réelles."""
    u = dessin.u
    couches = [(a.t_lateral, a.d_lateral), (a.t_principal, a.d_principal)] + ([(a.t_lateral, a.d_lateral)] if a.trois else [])
    if a.angle:  # pièces croisées : même largeur de coupe, leurs largeurs ne sont pas dans le même plan
        couches = [(t, a.d_lateral) for t, _ in couches]
    haut = y = bas - sum(t for t, _ in couches)
    demie = max(largeur for _, largeur in couches) / 2
    # Nom à gauche de chaque pièce ; t_1 et t_2 sont à droite
    milieux = [haut + sum(t for t, _ in couches[:i]) + couches[i][0] / 2 for i in range(len(couches))]
    for numero, milieu in enumerate(_ecarter(milieux, 18 * u), 1):
        dessin.nom_de_piece(-demie - 12 * u, milieu, numero, "end")
    for t, largeur in couches:
        dessin.ligne((-largeur / 2, y), (largeur / 2, y), (largeur / 2, y + t), (-largeur / 2, y + t), ferme=True)
        y += t
    # Attache vue de côté : tête fraisée, tige et pointe, à ses dimensions réelles
    r, pointe = a.d_F / 2, haut + a.longueur
    dessin.ligne((-2 * r, haut), (2 * r, haut), (r, haut + 2 * r), (r, pointe - 3 * r), (0, pointe), (-r, pointe - 3 * r),
                 (-r, haut + 2 * r), ferme=True, epaisseur=1.2)
    x = demie + 12 * u
    joint = haut + a.t_lateral
    fin = joint + a.t_principal if a.trois else min(pointe, bas)
    # t_1 et t_2 de 12.9.3.2 : à trois éléments, t_1 est l'épaisseur côté tête ou la pénétration côté pointe, la moindre
    cotes_t = [("t_1", haut, joint), ("t_2", joint, fin)]
    if a.trois and min(pointe, bas) - fin < a.t_lateral - 1e-9:
        cotes_t[0] = ("t_1", fin, min(pointe, bas))
    cotes_t.sort(key=lambda cote: cote[1])
    for (symbole, y1, y2), milieu in zip(cotes_t, _ecarter([(y1 + y2) / 2 for _, y1, y2 in cotes_t], 18 * u)):
        dessin.cote(symbole, (x, y1), (x, y2), y2 - y1, (x + 8 * u, milieu + 5 * u), "start",
                    (((r, y2), (x, y2)),) if y2 == pointe else (), modifiable=False)


def _plan_aligne(dessin: _Dessin, a: Assemblage) -> float:
    """Vue en plan de pièces parallèles, fil horizontal. Retourne le y du dessus."""
    u, d = dessin.u, a.disposition
    etroite = min(a.d_lateral, a.d_principal)
    e = d.espacements
    demi_L = max(d.longueur_de_chevauchement or 0, d.longueur_minimale, 40 * u) / 2
    suite = max(0.35 * etroite, 70 * u)  # place du nom de chaque pièce ; pièces dessinées un peu plus loin que le chevauchement
    l, p = a.d_lateral / 2, a.d_principal / 2
    # Pièce 1, par-dessus : son extrémité est à gauche
    dessin.ligne((demi_L + suite, -l), (-demi_L, -l), (-demi_L, l), (demi_L + suite, l), (demi_L + suite, -l))
    # Pièce 2 : extrémité à droite, arêtes cachées sous la pièce 1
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
    dessin.nom_de_piece(demi_L + suite / 2, 0, 1)
    dessin.nom_de_piece(-demi_L - suite / 2, 0, 2)
    # Charge dans l'axe, au-delà de la pièce 1 et des cotes
    x = demi_L + suite + 116 * u
    dessin.fleche(x + (0 if a.traction else 32 * u), 0, 1 if a.traction else -1, 0, "N_f", (x + 16 * u, 24 * u), "middle")
    return -max(l, p)


def _plan_a_angle(dessin: _Dessin, a: Assemblage) -> float:
    """
    Vue en plan de pièces croisées : pièce 2 horizontale, pièce 1 par-dessus, chargée dans son fil vers
    le haut. Un point de la pièce 1 est donné par s (le long de son fil) et t (en travers). Retourne le y du dessus.
    """
    u, d, e = dessin.u, a.disposition, a.disposition.espacements
    angle = math.radians(a.angle)
    sin, cos = math.sin(angle), math.cos(angle)
    l, p = a.d_lateral / 2, a.d_principal / 2

    def point(s, t):
        return s * cos + t * sin, -s * sin + t * cos

    def s_a(y, t):
        """Position s, sur la ligne t de la pièce 1, du point qui est à la hauteur y."""
        return (t * cos - y) / sin

    couche = a.angle <= 60  # pièce 1 inclinée : son nom est écrit dans le sens de son fil
    suite = max(0.35 * a.d_lateral, (70 if couche else 34) * u)  # au-delà du croisement : place du nom de la pièce 1
    cote_sur_la_rive = a.sans_depassement and a.angle == 90  # a de la pièce 1 et e de la pièce 2 : une seule cote
    y_bout = p + d.depassement * sin  # bout de la pièce 1, coupé parallèle à la pièce 2
    s_haut = max(s_a(-p, -l), s_a(-p, l)) + suite
    coins = [point(s_a(y_bout, -l), -l), point(s_haut, -l), point(s_haut, l), point(s_a(y_bout, l), l)]
    dessin.ligne(*coins, ferme=True)

    def x_rive(y, t):
        return point(s_a(y, t), t)[0]

    x_gauche = min(x_rive(p, -l), x_rive(-p, -l)) - suite
    x_droite = max(x_rive(-p, l), x_rive(p, l)) + max(suite, 74 * u)
    for y in (-p, p):
        x1, x2 = x_rive(y, -l), x_rive(y, l)
        dessin.ligne((x_gauche, y), (x1, y))
        dessin.ligne((x2, y), (x_droite, y))
        dessin.ligne((x1, y), (x2, y), cache=True)
    dessin.ligne((x_gauche, -p), (x_gauche, p))
    dessin.ligne((x_droite, -p), (x_droite, p))
    dessin.nom_de_piece(*point((max(s_a(-p, -l), s_a(-p, l)) + s_haut) / 2, 0), 1,
                        rotation=a.angle if couche else 0)
    dessin.nom_de_piece(x_droite - 35 * u, -p + 14 * u, 2)  # coin du haut : aucune cote n'y passe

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

        # Pièce 2, à gauche : e, puis S_P (plus de 30°) ou S_Q entre les deux premières lignes
        x, symbole = x_gauche - 14 * u, d.symbole_dans_l_element_continu
        texte_S = (ys[0] + ys[1]) / 2 + 5 * u if len(ys) > 1 else math.inf
        texte_e = min((-p + ys[0]) / 2 + 5 * u, texte_S - 27 * u)
        if not cote_sur_la_rive:
            # Pièce 1 arrêtée au bord : cette distance suit a, elle se change avec elle
            dessin.cote("e_continu", (x, -p), (x, ys[0]), e["e_continu"], (x - 8 * u, texte_e), "end",
                        (((x, ys[0]), occupee(ligne=0)),), modifiable=not a.sans_depassement)
        if len(ys) > 1:
            dessin.cote(symbole, (x, ys[0]), (x, ys[1]), e["lignes"], (x - 8 * u, texte_S), "end",
                        (((x, ys[0]), occupee(ligne=0)), ((x, ys[1]), occupee(ligne=1))), piece=2)
        # Pièce 1, à son bout du haut : e, puis S_Q entre les deux premières rangées
        s = s_haut + 14 * u
        debout = a.angle >= 45  # pièce 1 plutôt verticale : étiquettes de part et d'autre de la cote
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
            dessin.cote("S_Q", p1, p2, e["S_Q"], etiquette_S, "start", ((occupee(rangee=1), p2),), piece=1)
        # Distance d'extrémité a : de la dernière attache au bout de la pièce 1, à côté d'elle
        t, tc = ts[-1], l + 14 * u
        s_clou, s_bout = s_a(ys[-1], t), s_a(y_bout, t)
        x, y = point(s_bout, tc)
        dessin.cote("a", point(s_clou, tc), (x, y), e["a"], (x + 8 * u, max(y, p) + 18 * u), "start",
                    ((point(s_clou, t), point(s_clou, tc)), (point(s_bout, t), (x, y))))
    # Charge dans le fil de la pièce 1, au-delà de ses cotes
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
        dessin = _Dessin(u, accent, trop_petites, a)
        haut = (_plan_a_angle if a.angle else _plan_aligne)(dessin, a)
        _coupe(dessin, a, haut - 26 * u)
        return dessin

    # u dépend de la taille du dessin, qui dépend de u (textes) : trois passes suffisent pour qu'elle se stabilise
    u = 1.0
    for _ in range(3):
        dessin = dessiner(u)
        u = max((max(dessin.xs) - min(dessin.xs)) / LARGEUR, (max(dessin.ys) - min(dessin.ys)) / HAUTEUR) * 1.02
    return dessiner(u).svg()
