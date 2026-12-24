"""
CSA O86:19 - Tableau A.3 Dimensions minimales après rabotage du bois d'œuvre (annexe A, p. 302-303).

Voir 6.5.2 : dimensions nettes du bois sec (6.5.2.1) ou vert (6.5.2.2), arrondies au millimètre près.

Décisions validées avec l'utilisateur (CLAUDE.md) :
    - Dimensions nominales offertes : 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14 et 16 po.
    - 7 et 9 po : seulement pour le gros bois vert (165 et 216 mm).
    - Gros bois (face étroite >= 5 po nominal) vert : dimensions du gros bois du tableau A.3.
    - Mode « dimensions brutes » : convention de l'utilisateur (hors tableau A.3), conservée telle quelle.
    - Pièce en texte libre (datum-retours #20) : voir dimensions_de_la_piece().

La table de la base de données (dimensions_du_bois_d_oeuvre) suit le tableau A.3 à la lettre (issue #189). Ce
qui n'est pas dans la norme est ici : les dimensions nominales en po et les dimensions brutes.
"""

from dataclasses import dataclass
from functools import cache

from moteur.commun.piece import PieceEntree
from moteur.normes.csa_o86_19.base_de_donnees import lire

_PO_EN_MM = 25.4


# Types de bois du tableau A.3 (colonne « Bois »)
_BOIS_DE_DIMENSION = "Bois de dimension"
_GROS_BOIS = "Gros bois"

# Dimensions nominales, po, des lignes de la colonne « Grande face » du tableau A.3, de la plus petite à la
# plus grande. Le tableau A.3 donne seulement des mm : le nom courant (ex. 38 mm = 2 po) vient d'ici.
# La colonne « Face étroite » n'a pas besoin de sa propre liste : ses valeurs de 2, 3 et 4 po (38, 64 et
# 89 mm) sont les mêmes que celles de la grande face. Ses autres valeurs (51, 76 et 102 mm) n'ont pas de
# dimension nominale entière et ne sont pas offertes (décision de l'utilisateur, CLAUDE.md).
_NOMINALES = {
    _BOIS_DE_DIMENSION: (2, 3, 4, 5, 6, 8, 10, 12, 14, 16),
    _GROS_BOIS: (5, 6, 7, 8, 9, 10, 12, 14, 16),
}

# Dimensions brutes du bois vert, mm, selon la dimension nominale, po : convention de l'utilisateur, hors
# tableau A.3, conservée telle quelle (CLAUDE.md). Le bois sec brut est la dimension en po convertie en mm.
_BRUTES_VERT = {
    2: 53, 3: 78, 4: 104, 5: 130, 6: 155, 7: 184, 8: 209, 9: 235, 10: 260, 12: 311, 14: 362, 16: 412,
}


@cache
def _dimensions(bois: str) -> dict[int, tuple[int | None, int]]:
    """
    Dimensions du tableau A.3 (grande face) d'un type de bois, selon la dimension nominale.

    Lues une seule fois, puis gardées en mémoire (rapidité). Après un merge, rechargement.py recharge ce
    module, donc vide aussi cette mémoire.

    Args:
        bois (str): _BOIS_DE_DIMENSION ou _GROS_BOIS.

    Returns:
        dict[int, tuple[int | None, int]]: Dimension nominale, po : (milieu sec, vert), mm. None : « — »
            au tableau A.3 (le gros bois n'a pas de dimension en milieu sec).

    Raises:
        ValueError: Si le tableau n'a pas autant de lignes que de dimensions nominales. Sans ce contrôle, une
            ligne ajoutée au CSV décalerait en silence toutes les dimensions suivantes.
    """
    lignes = lire(
        "SELECT grande_face_milieu_sec_mm, grande_face_vert_mm FROM dimensions_du_bois_d_oeuvre "
        "WHERE bois = ? ORDER BY grande_face_vert_mm",
        (bois,),
    )
    return {
        nominale: (ligne["grande_face_milieu_sec_mm"], ligne["grande_face_vert_mm"])
        for nominale, ligne in zip(_NOMINALES[bois], lignes, strict=True)
    }


def dimensions_nominales() -> list[int]:
    """
    Dimensions nominales offertes, po (bois de dimension et gros bois du tableau A.3).

    Returns:
        list[int]: Dimensions nominales, po.
    """
    return sorted({*_NOMINALES[_BOIS_DE_DIMENSION], *_NOMINALES[_GROS_BOIS]})


def est_gros_bois(b_nominale: float, d_nominale: float) -> bool:
    """
    Tableau A.3 Gros bois : face étroite de 114 mm (5 po nominal) ou plus.

    Args:
        b_nominale (float): Largeur nominale, po.
        d_nominale (float): Hauteur nominale, po.

    Returns:
        bool: True si l'élément est du gros bois.
    """
    return min(b_nominale, d_nominale) >= 5


def dimension_nette(
    nominale: float,
    vert: bool = False,
    brut: bool = False,
    gros_bois: bool = False,
) -> int:
    """
    Tableau A.3 Dimension nette (minimale après rabotage), mm.

    Args:
        nominale (float): Dimension nominale, po (dimension réelle, po, en mode brut).
        vert (bool, optional): Bois vert (teneur en humidité > 19 %). Default to False.
        brut (bool, optional): Dimensions brutes (convention de l'utilisateur). Default to False.
        gros_bois (bool, optional): Gros bois (voir est_gros_bois). En vert, dimensions du gros
            bois du tableau A.3. Default to False.

    Returns:
        int: Dimension nette, mm.

    Raises:
        ValueError: Si la dimension nominale n'est pas au tableau A.3 (hors mode brut).
    """
    if brut:
        # Convention de l'utilisateur : seules les dimensions nominales vertes ont une valeur à part
        if vert and nominale in _BRUTES_VERT:
            return _BRUTES_VERT[nominale]
        return int(round(nominale * _PO_EN_MM))

    dimensions_du_gros_bois = _dimensions(_GROS_BOIS)
    if vert and gros_bois and nominale in dimensions_du_gros_bois:
        return dimensions_du_gros_bois[nominale][1]

    # Gros bois sec : « — » au tableau A.3, donc dimension sèche du bois de dimension
    dimensions = _dimensions(_BOIS_DE_DIMENSION)
    if nominale in dimensions:
        milieu_sec, dimension_verte = dimensions[nominale]
        return dimension_verte if vert else milieu_sec

    if nominale in dimensions_du_gros_bois:  # 7 et 9 po
        raise ValueError(
            f"La dimension nominale {nominale} po est offerte seulement pour le gros bois vert "
            "(tableau A.3) : face étroite de 5 po ou plus et bois vert."
        )
    raise ValueError(
        f"La dimension nominale {nominale} po n'est pas offerte (tableau A.3). "
        f"Dimensions disponibles : {dimensions_nominales()} po."
    )


# --- Pièce entrée en texte libre (datum-retours #20) ---

# Façon dont les dimensions entrées sont lues (DimensionsDeLaPiece.lecture)
NOMINALES = "nominales"  # dimensions nominales du tableau A.3 (ex. 2x6 sec -> 38 x 140 mm)
BRUTES = "brutes"  # convention de l'utilisateur, hors tableau A.3 (dimension_nette(brut=True))
REELLES = "réelles"  # entrées en mm : utilisées telles quelles


@dataclass(frozen=True)
class DimensionsDeLaPiece:
    """
    Dimensions nettes d'une pièce entrée en texte libre (datum-retours #20).

    Args:
        nombre_de_plis (int): Nombre de plis (sans symbole dans la norme, 6.5.3.2.4).
        largeur_d_un_pli (float): Largeur nette d'un pli, mm (sans symbole ; b est la largeur totale).
        d (float): Hauteur nette de l'élément, mm (3.2 : « depth of member »).
        vert (bool): Bois vert (teneur en humidité > 19 %).
        lecture (str): NOMINALES, BRUTES ou REELLES.
        gros_bois (bool): Gros bois (est_gros_bois), pour des dimensions nominales seulement.
        piece (PieceEntree): Ce que dit le texte (moteur/commun/piece.py).
    """

    nombre_de_plis: int
    largeur_d_un_pli: float
    d: float
    vert: bool
    lecture: str
    gros_bois: bool
    piece: PieceEntree

    @property
    def b(self) -> float:
        """b = largeur de l'élément, mm : largeur totale, tous les plis compris (3.2, p. 35 ; issue #95)."""
        return self.nombre_de_plis * self.largeur_d_un_pli

    def _largeur_x_hauteur(self) -> str:
        """« 2x6 », « 38x235 » ou « 5 1/4 x 8 7/16 », tels qu'écrits dans le texte, sans unité."""
        p = self.piece
        # « 2x6 » collé ; « 5 1/4 x 8 7/16 » espacé, pour que les fractions restent lisibles
        fractionnaire = any(c in p.texte_largeur + p.texte_hauteur for c in " -/")
        return f"{p.texte_largeur}{' x ' if fractionnaire else 'x'}{p.texte_hauteur}"

    def nom_court(self) -> str:
        """
        Nom court de la pièce, pour le titre par défaut de la note de calcul (datum-retours #7) : plis avec
        un tiret, puis « brut » ou « mm » au besoin. Ex. « 2x6 », « 3-2x6 », « 5 1/4 x 8 7/16 brut »,
        « 2-38x235 mm ». Même forme que l'ancien titre (« 3-2x6 », « ... brut »), avec « mm » en plus pour
        que des millimètres ne soient pas lus comme des pouces.
        """
        nom = self._largeur_x_hauteur()
        if self.lecture == REELLES:
            nom += " mm"
        elif self.lecture == BRUTES:
            nom += " brut"
        return nom if self.nombre_de_plis == 1 else f"{self.nombre_de_plis}-{nom}"

    def description(self) -> str:
        """
        Ce que Datum a compris, en mots, sans les dimensions nettes (l'interface les ajoute dans les deux
        unités). Ex. « 2 plis de 2x6, sec, dimensions nominales (tableau A.3) » ;
        « 5 1/4 x 8 7/16 po, sec, dimensions brutes » ; « 89x140 mm, sec, dimensions réelles ».
        """
        p = self.piece
        nom = self._largeur_x_hauteur()
        if self.lecture != NOMINALES:
            nom += " mm" if p.en_mm else " po"  # « 2x6 » nominal se lit sans unité
        if self.nombre_de_plis > 1:
            nom = f"{self.nombre_de_plis} plis de {nom}"
        etat = "vert" if self.vert else "sec"
        if self.lecture == NOMINALES:
            source = "dimensions nominales (tableau A.3" + (", gros bois vert)" if self.gros_bois and self.vert else ")")
        else:
            source = f"dimensions {self.lecture}"
        return f"{nom}, {etat}, {source}"


def dimensions_de_la_piece(piece: PieceEntree) -> DimensionsDeLaPiece:
    """
    Tableau A.3 Dimensions nettes d'une pièce entrée en texte libre (datum-retours #20).

    Lecture des dimensions (réponses de l'utilisateur, datum-retours #20, 27 novembre 2026) :
        1. en millimètres (« mm ») : dimensions réelles, utilisées telles quelles ;
        2. avec le mot « brut » : dimensions brutes (dimension_nette(brut=True), convention de
           l'utilisateur) ;
        3. sinon, si les deux dimensions sont des dimensions nominales du tableau A.3 pour ce bois (sec ou
           vert ; ex. 7 et 9 po : gros bois vert seulement) : dimensions nominales du tableau A.3 ;
        4. sinon (dimension non entière ou absente du tableau A.3, ex. 5 1/4 x 8 7/16, 2x11, 6x9 sec) :
           dimensions brutes, sans mot-clé. Les deux dimensions de la pièce sont alors brutes, comme
           avec l'ancienne case « Dimensions brutes » (une seule case pour b et d).
    L'interface affiche toujours ce qui a été compris (description()), pour qu'une erreur se voie.

    Args:
        piece (PieceEntree): Texte lu par moteur/commun/piece.lire_piece().

    Returns:
        DimensionsDeLaPiece: Nombre de plis, largeur nette d'un pli (mm), d (mm) et lecture retenue.
    """
    largeur_entree, hauteur_entree = piece.largeur_d_un_pli_entree, piece.hauteur_entree
    commun = dict(nombre_de_plis=piece.nombre_de_plis, vert=piece.vert, piece=piece)

    # 1. Millimètres : dimensions réelles
    if piece.en_mm:
        return DimensionsDeLaPiece(
            largeur_d_un_pli=largeur_entree, d=hauteur_entree, lecture=REELLES, gros_bois=False, **commun
        )

    # 3. Dimensions nominales du tableau A.3, si les deux y sont pour ce bois (sec ou vert)
    if not piece.brut:
        gros_bois = est_gros_bois(largeur_entree, hauteur_entree)
        # Le tableau est lu AVANT le try : une erreur dans le CSV (ex. ligne en trop) est aussi un ValueError.
        # Attrapée plus bas, elle ferait lire un 2x6 comme brut (51 x 152 mm au lieu de 38 x 140 mm), donc
        # une résistance trop grande, sans aucun message.
        _dimensions(_BOIS_DE_DIMENSION)
        _dimensions(_GROS_BOIS)
        try:
            # dimension_nette() refuse (ValueError) une dimension absente du tableau A.3 pour ce bois
            largeur = dimension_nette(largeur_entree, vert=piece.vert, gros_bois=gros_bois)
            d = dimension_nette(hauteur_entree, vert=piece.vert, gros_bois=gros_bois)
        except ValueError:
            pass  # 4. absente du tableau A.3 : lue comme brute, plus bas
        else:
            return DimensionsDeLaPiece(
                largeur_d_un_pli=largeur, d=d, lecture=NOMINALES, gros_bois=gros_bois, **commun
            )

    # 2. et 4. Dimensions brutes (convention de l'utilisateur, conservée telle quelle)
    return DimensionsDeLaPiece(
        largeur_d_un_pli=dimension_nette(largeur_entree, vert=piece.vert, brut=True),
        d=dimension_nette(hauteur_entree, vert=piece.vert, brut=True),
        lecture=BRUTES,
        gros_bois=False,
        **commun,
    )
