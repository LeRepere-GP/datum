"""
CSA O86:19 - 5.5 Effort de contreventement latéral sur les membrures d'âme en compression des fermes de
toit en bois (p. 46).

« Le contreventement utilisé pour résister à la déformation hors plan dans les membrures d'âme en
compression axiale des fermes légères de toit en bois assemblées avec des connecteurs métalliques minces
doit être conçu pour résister à un effort égal à 1,25 % de la force de compression axiale qui s'exerce
sur cette membrure d'âme. Cette valeur doit s'appliquer également aux membrures d'âme à simple
contreventement et aux membrures d'âme à double contreventement. Dans les systèmes à éléments
répétitifs, les efforts latéraux sont cumulatifs. L'assemblage des contreventements latéraux et aux
membrures d'âme doit être calculé conformément à l'article 12. »
(« The lateral brace used to resist out-of-plane deflection in axial compression web members in
light-gauge metal plate connected wood trusses shall be designed for a force equal to 1.25% of the axial
compression force in the web member. [...] »)

La force de compression axiale entrée est la charge **pondérée** de la membrure d'âme : les pondérations
se font selon le CNB (combinaisons de charges), pas dans la norme, donc la charge est déjà pondérée à
l'entrée. L'effort obtenu est lui aussi pondéré (décision de l'utilisateur, 2 décembre 2026, PR #145).

5.5 ne donne aucun symbole à la force de compression axiale ni à l'effort de contreventement : les
variables portent donc un nom en français, sans symbole (CLAUDE.md, PR #87).

Hors de cette fonction (à la charge de l'ingénieur, comme le dit 5.5) :
- le cumul des efforts dans les systèmes à éléments répétitifs (somme des efforts des membrures
  d'âme retenues par le même contreventement) ;
- le calcul de l'assemblage du contreventement selon l'article 12.
"""

POURCENTAGE_DE_LA_FORCE_DE_COMPRESSION = 1.25  # 5.5 : effort = 1,25 % de la force de compression axiale


def effort_de_contreventement_lateral(force_de_compression_axiale: float) -> float:
    """
    5.5 Effort de contreventement latéral sur une membrure d'âme en compression d'une ferme légère de
    toit en bois (connecteurs métalliques minces) : 1,25 % de la force de compression axiale qui
    s'exerce sur cette membrure d'âme.

    La même valeur s'applique à une membrure d'âme à simple contreventement et à double
    contreventement (5.5) : la fonction n'a donc pas de paramètre pour ce choix.

    Args:
        force_de_compression_axiale (float): Force de compression axiale pondérée qui s'exerce sur la
            membrure d'âme, N (déjà pondérée à l'entrée ; valeur positive seulement, CLAUDE.md).

    Returns:
        float: Effort pondéré pour lequel le contreventement latéral doit être conçu, N.

    Raises:
        ValueError: Si la force de compression axiale est négative.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md). Une force nulle donne un effort nul.
    if force_de_compression_axiale < 0:
        raise ValueError("La force de compression axiale doit être positive ou nulle (5.5).")
    # 1,25 % = 1.25 / 100 (ex. 10 000 N x 1.25 / 100 = 125 N)
    return force_de_compression_axiale * POURCENTAGE_DE_LA_FORCE_DE_COMPRESSION / 100
