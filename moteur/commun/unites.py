"""
Unités : conversions entre le métrique et l'impérial.

Tous les calculs se font en métrique, comme dans les normes. Ces conversions servent UNIQUEMENT à
l'affichage des entrées et des résultats pour l'utilisateur (ARCHITECTURE.md, section 8).

Facteurs exacts (définitions internationales) :
    1 po = 25,4 mm ; 1 pi = 304,8 mm ; 1 lb (force) = 4,448 221 615 260 5 N.
"""

from dataclasses import dataclass

_LB_EN_N = 4.4482216152605
_PO_EN_MM = 25.4
_PI_EN_MM = 304.8


@dataclass(frozen=True)
class Grandeur:
    """
    Une grandeur physique avec son unité métrique et son unité impériale d'affichage.

    Args:
        unite_metrique (str): Unité métrique d'affichage (ex. "kN").
        unite_imperiale (str): Unité impériale d'affichage (ex. "lb").
        facteur (float): Nombre d'unités métriques dans 1 unité impériale.
        decimales_metrique (int): Décimales à l'affichage en métrique.
        decimales_imperiale (int): Décimales à l'affichage en impérial.
    """

    unite_metrique: str
    unite_imperiale: str
    facteur: float
    decimales_metrique: int
    decimales_imperiale: int


GRANDEURS: dict[str, Grandeur] = {
    # Dimensions d'une section (b, d, longueur d'appui...) : mm et po
    "dimension": Grandeur("mm", "po", _PO_EN_MM, 0, 2),
    # Longueurs d'un élément (L, L_e...) : mm et pi
    "longueur": Grandeur("mm", "pi", _PI_EN_MM, 0, 2),
    # Aires : mm² et po²
    "aire": Grandeur("mm²", "po²", _PO_EN_MM**2, 0, 2),
    # Forces : kN et lb
    "force": Grandeur("kN", "lb", _LB_EN_N / 1000, 2, 0),
    # Moments : kN·m et lb·po (préférence de l'utilisateur)
    "moment": Grandeur("kN·m", "lb·po", _LB_EN_N * _PO_EN_MM / 1e6, 2, 0),
    # Contraintes et résistances prévues : MPa et psi
    "contrainte": Grandeur("MPa", "psi", _LB_EN_N / _PO_EN_MM**2, 2, 0),
}


def grandeur(nom: str) -> Grandeur:
    """
    Retourne la grandeur demandée.

    Raises:
        KeyError: Si la grandeur n'existe pas.
    """
    if nom not in GRANDEURS:
        raise KeyError(f"Grandeur inconnue : {nom!r}. Choix : {sorted(GRANDEURS)}.")
    return GRANDEURS[nom]


def vers_imperial(valeur: float, nom_grandeur: str) -> float:
    """Convertit une valeur métrique (unité d'affichage) en impérial."""
    return valeur / grandeur(nom_grandeur).facteur


def vers_metrique(valeur: float, nom_grandeur: str) -> float:
    """Convertit une valeur impériale en métrique (unité d'affichage)."""
    return valeur * grandeur(nom_grandeur).facteur


def deux_unites(valeur: float, nom_grandeur: str) -> str:
    """
    Formate une valeur métrique avec son équivalent impérial, pour la note de calcul.

    Exemple : deux_unites(38, "dimension") -> "38 mm (1.50 po)".
    Le point est utilisé comme séparateur décimal.
    """
    g = grandeur(nom_grandeur)
    imperial = vers_imperial(valeur, nom_grandeur)
    return (
        f"{valeur:.{g.decimales_metrique}f} {g.unite_metrique} "
        f"({imperial:.{g.decimales_imperiale}f} {g.unite_imperiale})"
    )


def dimension_sans_arrondi_au_mm(valeur: float) -> str:
    """
    Formate une dimension d'attache, de plaque ou de panneau, en mm (0.01 mm près) et en po (0.001 po près).

    deux_unites() arrondit au mm, comme les dimensions du bois de sciage. Ce serait trompeur pour un boulon de
    1/2 po (12.7 mm, écrit « 13 mm ») ou un panneau de 12.5 mm (écrit « 12 mm »).

    Exemple : dimension_sans_arrondi_au_mm(12.7) -> "12.7 mm (0.500 po)".
    """
    return f"{round(valeur, 2):g} mm ({vers_imperial(valeur, 'dimension'):.3f} po)"


# --- Saisie des valeurs : calculatrice avec unités (PR #99) ---
# Fonction générale, sans interface : reçoit le texte entré dans un champ (n'importe quelles unités, même
# mélangées, avec des opérations) et rend la valeur métrique utilisée dans les calculs (mm, kN, kN·m).
# Sert dans Streamlit aujourd'hui et servira dans la future interface web.

import math as _math  # noqa: E402
import re as _re  # noqa: E402
from fractions import Fraction as _Fraction  # noqa: E402

# Unités acceptées : nombre d'unités métriques de la famille (mm, kN, kN·m) dans 1 unité
_SEPARATEUR_DE_PRODUIT = r"(?:\s*[·*.\-]\s*|\s+|)"  # kN·m, kN*m, kN.m, kN-m, kN m, kNm
_UNITES_D_ENTREE = {
    "longueur": {
        r"mm": 1.0,
        r"cm": 10.0,
        r"m": 1000.0,
        r'(?:"|po|pouces?|in(?:ch(?:es)?)?)': _PO_EN_MM,
        r"(?:'|pi|pieds?|ft|feet|foot)": _PI_EN_MM,
    },
    "force": {
        r"n": 0.001,
        r"kn": 1.0,
        r"(?:lbf|lbs|lb)": _LB_EN_N / 1000,
        r"(?:kips?|k)": _LB_EN_N,
    },
    "moment": {
        rf"kn{_SEPARATEUR_DE_PRODUIT}mm": 1e-3,
        rf"kn{_SEPARATEUR_DE_PRODUIT}m": 1.0,
        rf"n{_SEPARATEUR_DE_PRODUIT}mm": 1e-6,
        rf"n{_SEPARATEUR_DE_PRODUIT}m": 1e-3,
        rf"(?:lbf|lbs|lb){_SEPARATEUR_DE_PRODUIT}(?:po|in)": _LB_EN_N * _PO_EN_MM / 1e6,
        rf"(?:lbf|lbs|lb){_SEPARATEUR_DE_PRODUIT}(?:pi|ft)": _LB_EN_N * _PI_EN_MM / 1e6,
        rf"(?:kips?|k){_SEPARATEUR_DE_PRODUIT}(?:po|in)": _LB_EN_N * _PO_EN_MM / 1e3,
        rf"(?:kips?|k){_SEPARATEUR_DE_PRODUIT}(?:pi|ft)": _LB_EN_N * _PI_EN_MM / 1e3,
    },
}
_FAMILLE = {"dimension": "longueur", "longueur": "longueur", "force": "force", "moment": "moment"}
_NOMS = {"dimension": "une dimension", "longueur": "une longueur", "force": "une force", "moment": "un moment"}
_PIEDS = r"(?:'|pi|pieds?|ft|feet|foot)"

# Nombres : espaces de milliers (« 40 000 »), nombre fractionnaire (« 2 1/4 »), fraction (« 3/4 »).
# Une fraction collée (« 3/4 ») est un seul nombre, sauf entre deux « / » (« 12/6/2 » = (12/6)/2) ou devant
# une puissance, qui ne porte que sur le diviseur (« 3/2^2 » = 3/4, pas (3/2)^2).
_JETON_NOMBRE = (
    r"(?<![/\d.])\d+\s+\d+/\d+(?![\d/.])(?!\s*\^)"  # 2 1/4
    r"|(?<![/\d.])\d+/\d+(?![\d/.])(?!\s*\^)"  # 3/4
    r"|\d{1,3}(?:\s\d{3})+(?:\.\d+)?(?:e[+-]?\d+)?(?!\d)"  # 40 000 ou 1 000.5
    r"|(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?"  # 3.5, .5, notation scientifique 1e3, 1.5e-3
)

# « 40 000/2 » a la même forme que « 2 1/4 » : un entier, une espace et une fraction. Trois chiffres après
# l'espace sont des milliers (40 000 divisé par 2), sinon la valeur serait 40 + 000/2 = 40.
_MILLIERS_DEVANT_UNE_DIVISION = _re.compile(r"(\d+)\s+(\d{3})/(\d+)")
# Le diviseur continue après ses premiers chiffres : milliers (« /2 000 ») ou notation scientifique (« /2e3 »)
_SUITE_DU_DIVISEUR = _re.compile(r"\s\d{3}(?!\d)|e[+-]?\d")


def _lire_nombre(texte: str, position: int) -> tuple[float, int] | None:
    """
    Nombre écrit à cette position (voir _JETON_NOMBRE). Sert aux champs et à la calculatrice d'unités.

    Args:
        texte (str): Texte normalisé (normaliser_saisie()).
        position (int): Position où le nombre doit commencer.

    Returns:
        tuple[float, int] | None: Valeur (sans unité) et position de la fin du nombre. None : pas de nombre ici.

    Raises:
        ValueError: Division par zéro, nombre trop grand, ou écriture ambiguë : « 2 500/800 » peut être
            2500/800 = 3.125 ou 2 + 500/800 = 2.625.
    """
    m = _re.compile(_JETON_NOMBRE).match(texte, position)
    if not m:
        return None
    nombre, fin = m.group(0), m.end()
    milliers = _MILLIERS_DEVANT_UNE_DIVISION.fullmatch(nombre)
    if milliers:
        entier, groupe, diviseur = milliers.groups()
        # Une fraction plus petite que 1 (500/800) ou plus de 3 chiffres devant l'espace (« 1234 500/2 ») :
        # l'intention n'est pas claire, donc refus au lieu de deviner. Un groupe qui commence par 0
        # (« 40 000/2 », « 1 050/200 ») ne peut être que des milliers.
        fraction_possible = int(groupe) < int(diviseur) and not groupe.startswith("0")
        if fraction_possible or len(entier) > 3:
            raise ValueError(
                f"écriture ambiguë ({nombre}) : mettre des parenthèses, "
                f"ex. ({entier} {groupe})/{diviseur} ou {entier} + {groupe}/{diviseur}")
        if _SUITE_DU_DIVISEUR.match(texte, fin):
            # Seuls les milliers sont lus ici ; la division est faite ensuite par le lecteur
            nombre, fin = f"{entier}{groupe}", position + milliers.end(2)
        else:
            # Un seul nombre, comme « 2500/2 » : l'unité qui suit s'applique au quotient (« 5 kN + 2 500/2 N »)
            nombre = f"{entier}{groupe}/{diviseur}"
    if "/" in nombre:
        morceaux = nombre.split()
        if any("/" in morceau and int(morceau.split("/")[1]) == 0 for morceau in morceaux):
            raise ValueError("division par zéro")
        return float(sum(_Fraction(morceau) for morceau in morceaux)), fin
    valeur = float(nombre.replace(" ", ""))
    if not _math.isfinite(valeur):
        raise ValueError("nombre trop grand")  # ex. 1e400
    return valeur, fin


def _additionner(termes: list[tuple[float, int, bool]]) -> float:
    """
    Somme des termes, de gauche à droite. Sert aux champs et à la calculatrice d'unités.

    Un pourcentage ajouté à une valeur (ou soustrait) s'applique à cette valeur, comme dans une
    calculatrice courante (décision de Gabriel, 31 déc. 2026, issue #180) : « 10 kN + 10% » = 11 kN et non
    10 kN + 0.10 kN. La valeur est la somme de tout ce qui précède : « 10 kN + 5 kN + 10% » = 16.5 kN.
    Des pourcentages seuls s'additionnent : « 100% + 15% » = 115% = 1.15.

    Args:
        termes (list[tuple[float, int, bool]]): Pour chaque terme : valeur (toutes dans la même unité ;
            0.10 pour 10%), signe (1 ou -1) et si c'est un pourcentage.

    Returns:
        float: Somme, dans l'unité des termes.

    Raises:
        ValueError: Si un pourcentage est devant la valeur (« 10% + 10 kN ») : 0.10 prendrait l'unité
            voisine et la somme serait 10.1 kN, sans message.
    """
    total, seulement_des_pourcentages = 0.0, True
    for position, (valeur, signe, est_un_pourcentage) in enumerate(termes):
        if est_un_pourcentage and not seulement_des_pourcentages:
            total += signe * valeur * total
            continue
        if not est_un_pourcentage:
            if position and seulement_des_pourcentages:
                raise ValueError("pourcentage devant une valeur : écrire la valeur en premier (ex. 10 kN + 10%)")
            seulement_des_pourcentages = False
        total += signe * valeur
    return total


class _Quantite:
    """
    Valeur métrique (mm, kN, kN·m) avec son exposant de dimension (0 : nombre pur ; 1 : la grandeur) et le
    facteur de l'unité entrée (ex. 25.4 pour « po »), qu'un nombre sans unité voisin d'une somme reprend
    (« 2 + 3 po » = 5 po).
    """

    __slots__ = ("valeur", "dimension", "facteur_de_saisie", "est_un_pourcentage")

    def __init__(self, valeur: float, dimension: int, facteur_de_saisie: float = 1.0,
                 est_un_pourcentage: bool = False):
        self.valeur, self.dimension = valeur, dimension
        # Vrai pour « 10% » écrit seul, qui s'applique à la valeur qui le précède dans une somme (voir
        # _additionner). Le résultat d'un produit (« 50% de 4 ») est un nombre ordinaire.
        self.est_un_pourcentage = est_un_pourcentage
        # Un nombre pur, même obtenu par un rapport (« 6 po / 2 pi »), n'a pas d'unité à transmettre
        self.facteur_de_saisie = facteur_de_saisie if dimension else 1.0


class _Lecteur:
    """
    Analyse d'une expression (descente récursive) : somme -> produit -> puissance -> unaire -> atome.
    Opérations : + - * / × ÷ ^ %, parenthèses ( ) et crochets [ ]. Aucun eval() : seuls ces symboles sont
    reconnus.
    """

    def __init__(self, texte: str, famille: str, defaut: float):
        self.s, self.i, self.famille, self.defaut = texte, 0, famille, defaut
        self.apres_un_pourcentage = False  # « 50% de 4 » : « de » veut dire « fois » après un %
        unites = _UNITES_D_ENTREE[famille]
        self.unites = [(u, unites[u]) for u in sorted(unites, key=len, reverse=True)]

    # -- outils --
    def _espaces(self):
        while self.i < len(self.s) and self.s[self.i] == " ":
            self.i += 1

    def _voir(self) -> str:
        self._espaces()
        return self.s[self.i] if self.i < len(self.s) else ""

    def _erreur(self):
        raise ValueError(f"texte illisible, ou unité qui ne convient pas à {_NOMS[self.famille]}")

    def _unite(self):
        """Unité qui suit (facteur, est-ce des pieds), ou None."""
        self._espaces()
        for motif, facteur in self.unites:
            m = _re.compile(rf"(?:{motif})(?![a-z])").match(self.s, self.i)
            if m:
                self.i = m.end()
                return facteur, _re.fullmatch(_PIEDS, m.group(0)) is not None
        return None

    def _nombre(self):
        self._espaces()
        lu = _lire_nombre(self.s, self.i)
        if lu is None:
            return None
        valeur, self.i = lu
        return valeur

    # -- grammaire --
    def lire(self) -> "_Quantite":
        resultat = self._somme()
        if self._voir():
            self._erreur()
        return resultat

    def _somme(self) -> "_Quantite":
        termes, signes = [self._produit()], [1]
        while self._voir() in ("+", "-"):
            signe = 1 if self.s[self.i] == "+" else -1
            self.i += 1
            termes.append(self._produit())
            signes.append(signe)
        if len(termes) == 1:
            return termes[0]
        # Un terme sans unité prend l'unité du terme suivant qui en a une (« 2 + 3 po » = 5 po) ; sinon,
        # celle du terme précédent ; un nombre pur seul reste un nombre pur.
        dimensions = {t.dimension for t in termes if t.dimension != 0}
        if len(dimensions) > 1:
            raise ValueError("addition d'unités incompatibles")
        valeurs = []
        for k, t in enumerate(termes):
            if t.dimension == 0 and dimensions and not t.est_un_pourcentage:
                voisin = next((u for u in termes[k + 1:] if u.dimension), None) or next(
                    u for u in reversed(termes[:k]) if u.dimension)
                valeurs.append(t.valeur * voisin.facteur_de_saisie)
            else:
                valeurs.append(t.valeur)
        total = _additionner([(valeur, signe, t.est_un_pourcentage)
                              for valeur, signe, t in zip(valeurs, signes, termes)])
        # La somme garde l'unité de son dernier terme : « (2 po + 3 po) + 4 » = 9 po, comme sans parenthèses
        derniere_unite = next((t.facteur_de_saisie for t in reversed(termes) if t.dimension), 1.0)
        return _Quantite(total, dimensions.pop() if dimensions else 0, derniere_unite,
                         est_un_pourcentage=all(t.est_un_pourcentage for t in termes))

    def _produit(self) -> "_Quantite":
        gauche = self._puissance()
        while True:
            c = self._voir()
            # « 50% de 4 » = 50% x 4 (demande de l'utilisateur) : « de » ou « of », seulement après un %
            m = _re.compile(r"(?:de|of)(?![a-z])").match(self.s, self.i) if self.apres_un_pourcentage else None
            if m:
                self.i = m.end()
                operateur = "*"
            elif c in ("*", "/", "×", "÷", "x"):
                operateur = c
                if operateur == "x" and not _re.match(r"x\s*[-+\d.(\[]", self.s[self.i:]):
                    break  # « x » seulement comme « fois » devant un nombre, un signe ou une parenthèse
                self.i += 1
            else:
                break
            self.apres_un_pourcentage = False
            droite = self._puissance()
            if operateur in ("/", "÷"):
                if droite.valeur == 0:
                    raise ValueError("division par zéro")
                # L'unité est gardée : « 10 po / 2 + 3 » = 8 po
                gauche = _Quantite(gauche.valeur / droite.valeur, gauche.dimension - droite.dimension,
                                   gauche.facteur_de_saisie / droite.facteur_de_saisie)
            elif gauche.dimension and droite.dimension:
                # « 2 po * 3 po » = 6 po (demande de l'utilisateur) : la même unité des deux côtés n'est
                # comptée qu'une fois. Deux unités différentes (« 2 po * 3 mm » : 6 po ou 6 mm ?) : refus.
                if (gauche.dimension, droite.dimension) != (1, 1) or not _math.isclose(
                        gauche.facteur_de_saisie, droite.facteur_de_saisie):
                    raise ValueError(
                        "multiplication de deux unités différentes : écrire l'unité une seule fois "
                        "(ex. 2 * 3 po)")
                gauche = _Quantite(gauche.valeur * droite.valeur / droite.facteur_de_saisie, 1,
                                   gauche.facteur_de_saisie)
            else:
                gauche = _Quantite(gauche.valeur * droite.valeur, gauche.dimension + droite.dimension,
                                   gauche.facteur_de_saisie if gauche.dimension else droite.facteur_de_saisie)
        return gauche

    def _puissance(self) -> "_Quantite":
        base = self._unaire()
        if self._voir() == "^":
            self.i += 1
            exposant = self._unaire()
            if exposant.dimension != 0 or exposant.valeur != int(exposant.valeur):
                raise ValueError("exposant invalide (nombre entier seulement)")
            try:
                valeur = base.valeur ** exposant.valeur
                facteur = base.facteur_de_saisie ** exposant.valeur
            except OverflowError:
                raise ValueError("nombre trop grand") from None
            except ZeroDivisionError:
                raise ValueError("division par zéro") from None
            if not _math.isfinite(valeur):
                raise ValueError("nombre trop grand")
            base = _Quantite(valeur, base.dimension * int(exposant.valeur), facteur)
        return base

    def _unaire(self) -> "_Quantite":
        if self._voir() in ("-", "+"):
            signe = -1 if self.s[self.i] == "-" else 1
            self.i += 1
            q = self._unaire()
            return _Quantite(signe * q.valeur, q.dimension, q.facteur_de_saisie, q.est_un_pourcentage)
        return self._atome()

    def _atome(self) -> "_Quantite":
        c = self._voir()
        if c in ("(", "["):
            fermeture = ")" if c == "(" else "]"
            self.i += 1
            q = self._somme()
            if self._voir() != fermeture:
                self._erreur()
            self.i += 1
        else:
            valeur = self._nombre()
            if valeur is None:
                self._erreur()
            q = _Quantite(valeur, 0)
        self.apres_un_pourcentage = False
        if self._voir() == "%":
            self.i += 1
            q = _Quantite(q.valeur / 100, q.dimension, q.facteur_de_saisie,
                          est_un_pourcentage=q.dimension == 0)
            self.apres_un_pourcentage = True
        # Unité collée au nombre ou à la parenthèse : « 3 po », « (2 + 3) po »
        unite = self._unite() if q.dimension == 0 else None
        if unite is None:
            return q
        facteur, pieds = unite
        q = _Quantite(q.valeur * facteur, 1, facteur)
        # Valeurs juxtaposées, additionnées : « 8 pi 38 mm », « 8' 6" », « 8 pi 6 » (pouces après les pieds)
        position = self.i
        suivant = self._nombre()
        if suivant is not None:
            unite_suivante = self._unite()
            if unite_suivante is None and pieds:
                unite_suivante = (_PO_EN_MM, False)
            if unite_suivante is None:
                self.i = position
            else:
                return _Quantite(q.valeur + suivant * unite_suivante[0], 1, unite_suivante[0])
        return q


def normaliser_saisie(texte: str) -> str:
    """
    Texte entré, prêt à lire : minuscules, virgule décimale en point, apostrophes et guillemets
    typographiques en ' et ", espaces insécables et tabulations en espaces, signe moins typographique en -.
    Sert aux champs (lire_grandeur) et à la calculatrice d'unités (calculatrice.calculer).
    """
    return (texte.strip().lower().replace(",", ".").replace("’", "'").replace("′", "'")
            .replace("”", '"').replace("″", '"').replace("''", '"').replace(" ", " ")
            .replace(" ", " ").replace("−", "-").replace("\t", " "))


def lire_grandeur(texte: str, nom_grandeur: str, imperial_par_defaut: bool = False) -> float:
    """
    Valeur entrée au clavier, comme dans une calculatrice, en unité métrique de la grandeur (mm, kN, kN·m).

    - Unités : longueurs (mm, cm, m, po, ", in, pi, ', ft), forces (N, kN, lb, kip), moments (kN·m, N·m,
      N·mm, lb·po, lb·pi, kip·pi, kip·po ; « · », « * », « . », « - » ou rien entre les deux).
    - Notation scientifique : « 1e3 mm », « 1.5E-3 m », « 2,5e4 N » (demande de l'utilisateur).
    - Décimales avec un point ou une virgule (« 3.5 » = « 3,5 ») ; la virgule est toujours décimale, même
      suivie de 3 chiffres (« 1,500 » = 1.5, décision de l'utilisateur). Milliers : une espace (« 40 000 »),
      aussi devant une division (« 40 000/2 » = 20 000) ; « 2 500/800 », ambigu, est refusé.
    - Opérations : + - * / (aussi x, × et ÷), ^ (puissance entière), % (pourcentage), parenthèses ( ) et [ ].
      « x » est une multiplication (demande de l'utilisateur) : « 2 x 3 po » = « 2x3 po » = 6 po.
      « de » (ou « of ») après un pourcentage veut dire « fois » : « 50% de 4 » = 2.
      Un pourcentage ajouté ou soustrait s'applique à la valeur qui précède : « 10 kN + 10% » = 11 kN.
      « - » est toujours une soustraction (décision de l'utilisateur) : « 8-6 » = 2.
    - Pieds, pouces et fractions : « 8' 6" », « 8 pi 6 po », « 8 pi 6 » (pouces après les pieds),
      « 3 pi 2 1/4 po », « 1/2 po », « 2 1/4" ».
    - Valeurs juxtaposées additionnées : « 8 pi 38 mm » = 2438.4 mm + 38 mm = 2476.4 mm.
    - Un nombre sans unité dans une somme prend l'unité du terme suivant (« 2 + 3 po » = 5 po).
    - Une unité à la toute fin s'applique au résultat si le reste n'a pas d'unité (décision de
      l'utilisateur) : « (2+3)/2 po » = 2 1/2 po, « 3*4 kN » = 12 kN.
    - Un résultat sans unité prend l'unité par défaut : métrique (mm, kN, kN·m) ou impériale (po pour une
      dimension, pi pour une longueur, lb, lb·po), selon imperial_par_defaut. « (2+3)/2 » = 2.5.
    - Multiplication : la même unité des deux côtés n'est comptée qu'une fois (« 2 po * 3 po » = 6 po,
      demande de l'utilisateur) ; deux unités différentes (« 2 po * 3 mm ») sont refusées.
    - Les unités sont vérifiées : « 5 kN » dans un champ de longueur ou « 3 po + 2 kN » sont refusés.

    Exemple de l'utilisateur : « 8 pieds + 36 po - 50 mm » = 2438.4 mm + 914.4 mm - 50 mm = 3302.8 mm.

    Args:
        texte (str): Texte entré.
        nom_grandeur (str): « dimension », « longueur », « force » ou « moment ».
        imperial_par_defaut (bool, optional): Unité par défaut impériale. Default to False (métrique).

    Returns:
        float: Valeur en mm, kN ou kN·m.

    Raises:
        ValueError: Si le texte est illisible, si les unités ne conviennent pas ou si la grandeur n'est
            pas offerte. Le message donne la raison en quelques mots (ex. « le résultat n'est pas une
            longueur »), pour l'interface.
    """
    if nom_grandeur not in _FAMILLE:
        raise ValueError(f"Saisie libre non offerte pour la grandeur {nom_grandeur!r}.")
    famille = _FAMILLE[nom_grandeur]
    s = normaliser_saisie(texte)
    if not s:
        raise ValueError("valeur vide")
    if imperial_par_defaut:
        defaut = {"longueur": _PI_EN_MM if nom_grandeur == "longueur" else _PO_EN_MM,
                  "force": _LB_EN_N / 1000, "moment": _LB_EN_N * _PO_EN_MM / 1e6}[famille]
    else:
        defaut = 1.0
    try:
        # Unité à la toute fin, reste sans unité : elle s'applique au résultat (« (2+3)/2 po »)
        lecteur = _Lecteur(s, famille, defaut)
        for position in range(len(s) - 1, -1, -1):
            if s[position] in "0123456789.)]% ":
                fin = s[position + 1:].strip()
                reste = s[:position + 1].strip()
                if fin and _re.fullmatch("|".join(f"(?:{u})" for u, _ in lecteur.unites), fin):
                    facteur = next(f for u, f in lecteur.unites if _re.fullmatch(u, fin))
                    try:
                        sans_unite = _Lecteur(reste, famille, defaut).lire()
                    except ValueError:
                        break
                    if sans_unite.dimension == 0:
                        return sans_unite.valeur * facteur
                break
        resultat = lecteur.lire()
    except ValueError:
        raise
    except ZeroDivisionError:
        raise ValueError("division par zéro") from None
    except OverflowError:
        raise ValueError("nombre trop grand") from None
    if resultat.dimension != 0 and resultat.dimension != 1:
        raise ValueError(f"le résultat n'est pas {_NOMS[nom_grandeur]}")
    valeur = resultat.valeur * (defaut if resultat.dimension == 0 else 1.0)
    if not _math.isfinite(valeur):
        raise ValueError("nombre trop grand")  # ex. 1e308 * 10
    return valeur + 0.0  # « -0 » -> 0.0 (pas de « -0.00 kN » à l'affichage)


# --- Écriture des longueurs impériales (affichage) ---

def _seiziemes(valeur_metrique: float) -> int:
    """Longueur en mm, en seizièmes de pouce (arrondie au 1/16 po près ; 1 po = 25.4 mm)."""
    return round(valeur_metrique / _PO_EN_MM * 16)


def _pouces_et_fraction(seiziemes: int) -> str:
    """191 seizièmes -> « 11 15/16 » ; 8 -> « 1/2 » ; 48 -> « 3 ». Sans tiret (« - » = soustraction)."""
    signe = "-" if seiziemes < 0 else ""
    entiers, reste = divmod(abs(seiziemes), 16)
    if not reste:
        return f"{signe}{entiers}"
    fraction = _Fraction(reste, 16)
    return f"{signe}{entiers} {fraction}" if entiers else f"{signe}{fraction}"


def ecrire_pouces(valeur_metrique: float) -> str:
    """
    Longueur métrique (mm) en pouces et fraction de pouce, au 1/16 po près, sans l'unité.
    Ex. 88.9 mm -> « 3 1/2 » ; 38 mm -> « 1 1/2 » ; 19.05 mm -> « 3/4 ».
    """
    return _pouces_et_fraction(_seiziemes(valeur_metrique))


def ecrire_pieds_pouces(valeur_metrique: float) -> str:
    """
    Longueur métrique (mm) en pieds et pouces, au 1/16 po près. Ex. 2590.8 mm -> « 8 pi 6 po » ;
    971.55 mm -> « 3 pi 2 1/4 po ». Le texte se relit avec lire_grandeur() (sans tiret).
    """
    pieds, seiziemes = divmod(_seiziemes(valeur_metrique), 12 * 16)
    return f"{pieds} pi {_pouces_et_fraction(seiziemes)} po"
