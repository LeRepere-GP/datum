"""
Groupe de clous centré sur l'axe des éléments (règle de Gabriel, 24 déc. 2026).

« Il faut toujours que le groupe de clous soit centré sur l'axe neutre de l'élément » : la norme donne les
espacements minimaux (12.9.2.1), pas la position des clous dans la grille. Quand il reste des places vides, les
clous sont placés de façon symétrique, sinon la charge serait excentrée par rapport au groupe.

Ces fonctions servent à la fois au calcul de la disposition (art_12_9_2) et aux figures : ce qui est dessiné est
donc exactement ce qui est calculé.
"""


def clous_de_chaque_rangee(nombre: int, rangees: int) -> list[int] | None:
    """
    Nombre de clous de chaque rangée, symétrique de part et d'autre de l'axe de l'élément.

    Chaque rangée reçoit le même nombre de clous ; ceux qui restent vont par paires dans les rangées
    extérieures, puis dans la rangée du milieu (sur l'axe) si leur nombre est impair. Ex. 5 clous en 3 rangées :
    2, 1 et 2 ; 7 clous en 3 rangées : 2, 3 et 2 ; 10 clous en 4 rangées : 3, 2, 2 et 3.

    Args:
        nombre (int): Nombre de clous à répartir.
        rangees (int): Nombre de rangées (au moins 1).

    Returns:
        list[int] | None: Clous de chaque rangée. None si le nombre est impair et que les rangées sont en
            nombre pair : aucune rangée n'est sur l'axe, donc aucune répartition symétrique n'existe.
    """
    if nombre % 2 and rangees % 2 == 0:
        return None
    par_rangee, reste = divmod(nombre, rangees)
    clous = [par_rangee] * rangees
    if reste % 2:
        clous[rangees // 2] += 1  # rangée du milieu, sur l'axe
    for i in range(reste // 2):
        clous[i] += 1
        clous[-1 - i] += 1
    return clous


def places_centrees(nombre: int, lignes: int, colonnes: int, un_seul_axe: bool = False) -> list[tuple[int, int]] | None:
    """
    Places à occuper dans une grille de lignes x colonnes pour que le groupe soit centré.

    La symétrie par rapport aux deux axes de la grille est essayée d'abord. Sinon :

    - pièces à un angle (un_seul_axe=False) : chaque clou a son opposé par rapport au centre de la grille. Le
      centre du groupe est alors au croisement des axes des deux pièces ;
    - pièces alignées (un_seul_axe=True) : chaque clou a son opposé de l'autre côté de l'axe des éléments (le
      milieu des lignes).

    Les places les plus loin du centre sont occupées en premier.

    Args:
        nombre (int): Nombre de places à occuper.
        lignes (int): Nombre de lignes de la grille.
        colonnes (int): Nombre de colonnes de la grille.
        un_seul_axe (bool, optional): True si seul l'axe des lignes compte (pièces alignées). Default to False.

    Returns:
        list[tuple[int, int]] | None: Places (ligne, colonne), ou None si aucun choix n'est centré.
    """
    if not 0 <= nombre <= lignes * colonnes:
        return None

    def oppose_en_travers(i: int, j: int) -> tuple[int, int]:
        return lignes - 1 - i, j

    def oppose_en_long(i: int, j: int) -> tuple[int, int]:
        return i, colonnes - 1 - j

    def oppose_au_centre(i: int, j: int) -> tuple[int, int]:
        return lignes - 1 - i, colonnes - 1 - j

    for symetries in (
        (oppose_en_travers, oppose_en_long, oppose_au_centre),  # les deux axes
        (oppose_en_travers,) if un_seul_axe else (oppose_au_centre,),
    ):
        # Places qui vont ensemble (4, 2 ou 1) : les occuper toutes garde le groupe centré
        ensembles = {
            frozenset([(i, j), *(symetrie(i, j) for symetrie in symetries)])
            for i in range(lignes) for j in range(colonnes)
        }

        def distance(ensemble: frozenset) -> tuple:
            """Grands ensembles d'abord, puis les plus loin du centre (l'ordre des places départage les égalités)."""
            i, j = min(ensemble)
            return -len(ensemble), -((2 * i - lignes + 1) ** 2 + (2 * j - colonnes + 1) ** 2), i, j

        places: list[tuple[int, int]] = []
        for ensemble in sorted(ensembles, key=distance):
            if len(places) + len(ensemble) <= nombre:
                places.extend(ensemble)
        if len(places) == nombre:
            return sorted(places)
    return None
