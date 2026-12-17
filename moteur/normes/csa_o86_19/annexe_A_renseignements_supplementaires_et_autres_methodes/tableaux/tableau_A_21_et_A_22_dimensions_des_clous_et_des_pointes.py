"""
CSA O86:19 - Tableaux A.21 et A.22 Dimensions des clous et des pointes (annexe A, p. 340 à 342).

    Tableau A.21 : dimensions des clous et des pointes selon CSA B111
    Tableau A.22 : dimensions des clous selon ASTM F1667

La note de 12.9.1 (p. 253) renvoie à ces tableaux : « Voir les tableaux A.21 et A.22 pour connaître les
dimensions courantes des clous et des pointes. » Ils forment la première liste de clous offerte dans le
calcul de 12.9 (table « clous », lue dans base_de_donnees/tableaux/clous.csv, la seule source : Gabriel
la modifie dans Excel).

Colonnes de la table « clous » :
    fabricant            : « Générique » pour les tableaux A.21 et A.22 ; le nom du fabricant sinon
    norme_de_fabrication : CSA B111 ou ASTM F1667 (12.9.1)
    type                 : type de clou, tel qu'écrit dans le tableau de la norme ou du fabricant
    designation          : désignation du clou dans l'industrie, telle qu'on la dit sur un chantier ou
                           dans une commande : « calibre 9 » (calibre du tableau A.21, CSA B111) ou
                           « 16d » (pennyweight du tableau A.22, ASTM F1667). Une seule colonne, car on
                           désigne un clou par l'un ou l'autre selon sa norme (demande de Gabriel, PR #188)
    longueur_mm          : longueur du clou, mm (tableau A.22 : po x 25.4 mm/po, valeurs exactes)
    longueur_po          : longueur du clou, po, telle qu'écrite dans le tableau (ex. « 2 1/2 »)
    d_F_mm               : d_F, mm ; pour les clous vrillés, le diamètre effectif (note * du tableau A.21)
    d_F_po               : d_F, po, tel qu'écrit au tableau A.21 (vide pour le tableau A.22 ; la pointe
                           de 9 po donne 0.325 po au tableau, contre 0.324 po à celle de 8 po)
    reference            : source de la ligne (tableau et page)

Liste prête pour d'autres fabricants (demande de Gabriel, PR #184) : chaque clou a un fabricant
(« Générique » pour les tableaux de la norme). Un clou ajouté plus tard doit respecter 12.9.1 : clous et
pointes ronds ordinaires en fil d'acier ou clous ordinaires vrillés de CSA B111 ou ASTM F1667. Si le clou
voulu n'est pas dans la liste, l'utilisateur entre ses caractéristiques à la main (clou_entre_a_la_main()).

Symbole : d_F = diamètre de l'attache (3.2). La longueur du clou n'a pas de symbole dans la norme.
"""

from dataclasses import dataclass

from moteur.normes.csa_o86_19.base_de_donnees import lire

FABRICANT_GENERIQUE = "Générique"  # dimensions des tableaux A.21 et A.22 de la norme
ENTRE_A_LA_MAIN = "Entré à la main"  # fabricant d'un clou dont l'utilisateur entre les caractéristiques
NORMES_DE_FABRICATION = ("CSA B111", "ASTM F1667")  # 12.9.1 (p. 253)


@dataclass(frozen=True)
class Clou:
    """
    Un clou ou une pointe de la liste (ou entré à la main).

    Attributes:
        identifiant (int | None): Numéro du clou dans la base de données (None s'il est entré à la main).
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


def _clou(ligne) -> Clou:
    """Transforme une ligne de la table « clous » en Clou."""
    return Clou(
        identifiant=ligne["id"],
        fabricant=ligne["fabricant"],
        norme_de_fabrication=ligne["norme_de_fabrication"],
        type=ligne["type"],
        designation=ligne["designation"],
        longueur=ligne["longueur_mm"],
        longueur_po=ligne["longueur_po"],
        d_F=ligne["d_F_mm"],
        reference=ligne["reference"],
    )


def fabricants() -> list[str]:
    """
    Fabricants des clous de la liste, « Générique » (tableaux de la norme) en premier.

    Returns:
        list[str]: Fabricants, sans doublon.
    """
    lignes = lire("SELECT DISTINCT fabricant FROM clous")
    noms = sorted(ligne["fabricant"] for ligne in lignes)
    # Les clous génériques de la norme d'abord, puis les fabricants en ordre alphabétique
    return sorted(noms, key=lambda nom: nom != FABRICANT_GENERIQUE)


def clous(fabricant: str | None = None) -> list[Clou]:
    """
    Tableaux A.21 et A.22 (et clous ajoutés d'autres fabricants) : liste des clous offerts.

    Ordre : fabricant (« Générique » en premier), puis norme de fabrication (CSA B111, puis ASTM F1667),
    puis l'ordre des lignes des tableaux (type, puis longueur croissante).

    Args:
        fabricant (str | None, optional): Seulement les clous de ce fabricant. Default to None (tous).

    Returns:
        list[Clou]: Clous de la liste.
    """
    if fabricant is None:
        lignes = lire("SELECT * FROM clous ORDER BY id")
    else:
        lignes = lire("SELECT * FROM clous WHERE fabricant = ? ORDER BY id", (fabricant,))
    liste = [_clou(ligne) for ligne in lignes]
    # sorted() garde l'ordre des lignes (id) à l'intérieur d'un même fabricant et d'une même norme
    return sorted(
        liste,
        key=lambda clou: (
            clou.fabricant != FABRICANT_GENERIQUE,
            clou.fabricant,
            NORMES_DE_FABRICATION.index(clou.norme_de_fabrication),
        ),
    )


def clou(identifiant: int) -> Clou:
    """
    Un clou de la liste, selon son numéro dans la base de données.

    Args:
        identifiant (int): Numéro du clou (Clou.identifiant).

    Returns:
        Clou: Le clou.

    Raises:
        ValueError: Si aucun clou ne porte ce numéro.
    """
    lignes = lire("SELECT * FROM clous WHERE id = ?", (identifiant,))
    if not lignes:
        raise ValueError(f"Aucun clou numéro {identifiant} dans la liste des clous.")
    return _clou(lignes[0])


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
