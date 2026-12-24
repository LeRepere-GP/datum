"""
CSA O86:19 - Tableaux A.21 et A.22 Dimensions des clous et des pointes (annexe A, p. 340 à 342).

    Tableau A.21 : dimensions des clous et des pointes selon CSA B111
    Tableau A.22 : dimensions des clous selon ASTM F1667

La note de 12.9.1 (p. 253) renvoie à ces tableaux : « Voir les tableaux A.21 et A.22 pour connaître les
dimensions courantes des clous et des pointes. » Ils forment la première liste de clous offerte dans le
calcul de 12.9.

Chaque tableau a sa table dans la base de données, à la lettre (issue #189) :
    clous_et_pointes_selon_csa_b111 (A.21) : type, calibre, longueur-étalon (mm et po), diamètre (mm et po)
    clous_selon_astm_f1667 (A.22)          : type, longueur (po), pennyweight, diamètre (mm)

Ce module réunit les deux tables dans une seule liste de Clou et y ajoute ce que les tableaux ne disent pas :
    identifiant : rang du clou dans la liste (1 à 30 : A.21 ; 31 à 41 : A.22)
    designation : nom du clou sur un chantier ou dans une commande, « calibre 9 » (calibre du tableau A.21)
                  ou « 16d » (pennyweight du tableau A.22)
    longueur    : en mm ; pour le tableau A.22, longueur en po x 25.4 mm/po (valeur exacte)

Liste prête pour d'autres fabricants (demande de Gabriel, PR #184) : les clous d'un fabricant auront leur
propre table et seront ajoutés à la fin de _liste_des_clous(), sans changer les tables de la norme. Un clou
ajouté plus tard doit respecter 12.9.1 : clous et pointes ronds ordinaires en fil d'acier ou clous ordinaires
vrillés de CSA B111 ou ASTM F1667. Si le clou voulu n'est pas dans la liste, l'utilisateur entre ses
caractéristiques à la main (clou_entre_a_la_main()).

Symbole : d_F = diamètre de l'attache (3.2). La longueur du clou n'a pas de symbole dans la norme.
"""

from dataclasses import dataclass
from fractions import Fraction
from functools import cache

from moteur.normes.csa_o86_19.base_de_donnees import lire

FABRICANT_GENERIQUE = "Générique"  # dimensions des tableaux A.21 et A.22 de la norme
ENTRE_A_LA_MAIN = "Entré à la main"  # fabricant d'un clou dont l'utilisateur entre les caractéristiques


@dataclass(frozen=True)
class Clou:
    """
    Un clou ou une pointe de la liste (ou entré à la main).

    Attributes:
        identifiant (int | None): Numéro du clou dans la liste (None s'il est entré à la main).
        fabricant (str): Fabricant (« Générique » pour les tableaux A.21 et A.22).
        norme_de_fabrication (str | None): CSA B111 ou ASTM F1667 (None s'il est entré à la main).
        type (str): Type de clou (ex. « Clous ordinaires en fil d'acier », « Pointes ordinaires »).
        designation (str | None): Désignation du clou, ex. « calibre 9 » (tableau A.21) ou « 16d »
            (tableau A.22) ; None si le clou est entré à la main.
        longueur (float): Longueur du clou, mm.
        longueur_po (str): Longueur du clou, po, telle qu'écrite dans le tableau (ex. « 2 1/2 »).
        d_F (float): Diamètre de l'attache, mm (diamètre effectif pour les clous vrillés, note * du
            tableau A.21).
        reference (str): Source (tableau et page de la norme, ou « Entré à la main »).
    """

    identifiant: int | None
    fabricant: str
    norme_de_fabrication: str | None
    type: str
    designation: str | None
    longueur: float
    longueur_po: str
    d_F: float
    reference: str

    @property
    def nom(self) -> str:
        """
        Nom affiché dans la liste, ex. « Clous ordinaires en fil d'acier 3 po (calibre 9), d_F = 3.66 mm ».

        Returns:
            str: Nom du clou.
        """
        designation = f" ({self.designation})" if self.designation else ""
        fabricant = "" if self.fabricant == FABRICANT_GENERIQUE else f"{self.fabricant} : "
        norme = f", {self.norme_de_fabrication}" if self.norme_de_fabrication else ""
        return (
            f"{fabricant}{self.type} {self.longueur_po} po{designation}, "
            f"d_F = {self.d_F:.2f} mm{norme}"
        )


def _longueur_en_mm(longueur_po: str) -> float:
    """
    Longueur d'un clou du tableau A.22, mm : po x 25.4 mm/po, sans erreur d'arrondi (fractions exactes).

    Args:
        longueur_po (str): Longueur, po, telle qu'écrite dans le tableau (ex. « 2 1/4 »).

    Returns:
        float: Longueur, mm (ex. 2 1/4 po x 25.4 mm/po = 57.15 mm).
    """
    # « 2 1/4 » -> 2 + 1/4 ; Fraction("25.4") = 254/10 exactement
    return float(sum(Fraction(morceau) for morceau in longueur_po.split()) * Fraction("25.4"))


@cache
def _liste_des_clous() -> tuple[Clou, ...]:
    """
    Tous les clous offerts : tableau A.21, puis tableau A.22, dans l'ordre des lignes de la norme.

    Lue une seule fois, puis gardée en mémoire (rapidité). Après un merge, rechargement.py recharge ce
    module, donc vide aussi cette mémoire.

    Returns:
        tuple[Clou, ...]: Clous, numérotés à partir de 1. Les numéros sont gardés dans les entrées de
            l'utilisateur : un clou ajouté plus tard va donc à la fin de la liste.
    """
    # Tableau A.21 (CSA B111) : longueur-étalon et diamètre donnés en mm
    caracteristiques = [
        dict(
            norme_de_fabrication="CSA B111",
            type=ligne["type"],
            designation=f"calibre {ligne['calibre']}",
            longueur=ligne["longueur_etalon_mm"],
            longueur_po=ligne["longueur_etalon_po"],
            d_F=ligne["diametre_mm"],
            reference=ligne["reference"],
        )
        for ligne in lire("SELECT * FROM clous_et_pointes_selon_csa_b111 ORDER BY rowid")
    ]
    # Tableau A.22 (ASTM F1667) : longueur donnée en po seulement
    caracteristiques += [
        dict(
            norme_de_fabrication="ASTM F1667",
            type=ligne["type"],
            designation=ligne["pennyweight"],
            longueur=_longueur_en_mm(ligne["longueur_po"]),
            longueur_po=ligne["longueur_po"],
            d_F=ligne["diametre_mm"],
            reference=ligne["reference"],
        )
        for ligne in lire("SELECT * FROM clous_selon_astm_f1667 ORDER BY rowid")
    ]
    return tuple(
        Clou(identifiant=numero, fabricant=FABRICANT_GENERIQUE, **valeurs)
        for numero, valeurs in enumerate(caracteristiques, start=1)
    )


def fabricants() -> list[str]:
    """
    Fabricants des clous de la liste, « Générique » (tableaux de la norme) en premier.

    Returns:
        list[str]: Fabricants, sans doublon.
    """
    noms = sorted({clou.fabricant for clou in _liste_des_clous()})
    # Les clous génériques de la norme d'abord, puis les fabricants en ordre alphabétique
    return sorted(noms, key=lambda nom: nom != FABRICANT_GENERIQUE)


def clous(fabricant: str | None = None) -> list[Clou]:
    """
    Tableaux A.21 et A.22 (et clous ajoutés d'autres fabricants) : liste des clous offerts.

    Ordre : celui de la norme (tableau A.21, CSA B111, puis tableau A.22, ASTM F1667), puis les autres
    fabricants.

    Args:
        fabricant (str | None, optional): Seulement les clous de ce fabricant. Default to None (tous).

    Returns:
        list[Clou]: Clous de la liste.
    """
    return [clou for clou in _liste_des_clous() if fabricant is None or clou.fabricant == fabricant]


def clou(identifiant: int) -> Clou:
    """
    Un clou de la liste, selon son numéro.

    Args:
        identifiant (int): Numéro du clou (Clou.identifiant).

    Returns:
        Clou: Le clou.

    Raises:
        ValueError: Si aucun clou ne porte ce numéro.
    """
    for clou_de_la_liste in _liste_des_clous():
        if clou_de_la_liste.identifiant == identifiant:
            return clou_de_la_liste
    raise ValueError(f"Aucun clou numéro {identifiant} dans la liste des clous.")


def clou_entre_a_la_main(d_F: float, longueur: float, type: str = "Clou entré à la main") -> Clou:
    """
    Clou dont l'utilisateur entre les caractéristiques, s'il n'est pas dans la liste (demande de
    Gabriel, PR #184).

    12.9.1 (p. 253) s'applique quand même : le clou doit être un clou ou une pointe rond ordinaire en
    fil d'acier, ou un clou ordinaire vrillé, défini dans CSA B111 ou ASTM F1667. L'ingénieur en est
    responsable (le logiciel ne peut pas le vérifier).

    Args:
        d_F (float): Diamètre de l'attache, mm (diamètre effectif pour un clou vrillé).
        longueur (float): Longueur du clou, mm.
        type (str, optional): Description du clou. Default to "Clou entré à la main".

    Returns:
        Clou: Le clou, sans numéro ni norme de fabrication.

    Raises:
        ValueError: Si d_F ou la longueur est nul ou négatif (valeurs positives seulement).
    """
    if not d_F > 0:
        raise ValueError(f"Clou entré à la main : d_F doit être plus grand que 0 (valeur reçue : {d_F:g} mm).")
    if not longueur > 0:
        raise ValueError(
            f"Clou entré à la main : la longueur doit être plus grande que 0 (valeur reçue : {longueur:g} mm)."
        )
    return Clou(
        identifiant=None,
        fabricant=ENTRE_A_LA_MAIN,
        norme_de_fabrication=None,
        type=type,
        designation=None,
        longueur=longueur,
        longueur_po=f"{longueur / 25.4:.2f}",  # mm / 25.4 mm/po = po
        d_F=d_F,
        reference=ENTRE_A_LA_MAIN,
    )
