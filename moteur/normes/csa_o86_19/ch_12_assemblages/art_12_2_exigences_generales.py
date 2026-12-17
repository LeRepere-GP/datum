"""
CSA O86:19 - 12.2 Exigences générales (à partir de la p. 173).

    12.2.1.7 Coefficients de correction (p. 174)
        12.2.1.7.1 Coefficient de durée d'application de la charge, K_D : « doit être tiré du tableau
                   5.3.2 » (K_D de 5.3.2, art_5_3 : aucune formule ici)
        12.2.1.7.2 Coefficients de conditions d'utilisation, K_SF : tableau 12.1
        12.2.1.7.3 Coefficient de traitement, K_T : aucune valeur (renvoi à des essais documentés pour les
                   assemblages d'éléments traités par ignifugation ou avec d'autres produits chimiques
                   qui réduisent la résistance)

Seules les lignes « Clous, pointes et vis à bois » du tableau 12.1 sont codées pour l'instant (12.9,
clous et pointes) ; les autres attaches viendront avec leur article (ex. 12.4 boulons et goujons).

Symbole (12.2.1.7.2) : K_SF = coefficient de conditions d'utilisation des assemblages.
"""

# Attaches du tableau 12.1 (p. 175) codées pour l'instant
CLOUS_POINTES_ET_VIS_A_BOIS = "Clous, pointes et vis à bois"

# Deux lignes du tableau 12.1 pour les clous, les pointes et les vis à bois
CHARGES_LATERALES = "Charges latérales"
CHARGES_D_ARRACHEMENT = "Charges d'arrachement"

# Tableau 12.1 (p. 175) : K_SF selon la teneur en humidité du bois à la fabrication de l'assemblage
# (milieu sec <= 19 % ou vert > 19 %) et le milieu d'utilisation (sec ou humide).
# Colonnes : (sec à la fabrication et milieu sec ; sec et milieu humide ; vert et milieu sec ; vert et
# milieu humide). Les deux lignes valent pour « Toutes » les détails d'assemblage ; l'angle de la charge
# est « Toutes » (charges latérales) ou 90° (charges d'arrachement).
_TABLEAU_12_1 = {
    CLOUS_POINTES_ET_VIS_A_BOIS: {
        CHARGES_LATERALES: (1.00, 0.67, 0.80, 0.67),
        CHARGES_D_ARRACHEMENT: (1.00, 0.67, 0.40, 0.40),
    },
}


def K_SF(
    charge: str = CHARGES_LATERALES,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
    attache: str = CLOUS_POINTES_ET_VIS_A_BOIS,
) -> float:
    """
    12.2.1.7.2 Coefficients de conditions d'utilisation, K_SF : tableau 12.1 (p. 174 et 175).

    « Les coefficients de conditions d'utilisation, K_SF, pour les assemblages, doivent être tirés du
    tableau 12.1. »

    Tableau 12.1, clous, pointes et vis à bois :

    - charges latérales : 1,00 (sec, milieu sec) ; 0,67 (sec, milieu humide) ; 0,80 (vert, milieu
      sec) ; 0,67 (vert, milieu humide) ;
    - charges d'arrachement : 1,00 ; 0,67 ; 0,40 ; 0,40 (même ordre).

    « Sec » ou « vert » : teneur en humidité du bois à la fabrication de l'assemblage (sec : <= 19 % ;
    vert : > 19 %). « Milieu sec » ou « milieu humide » : conditions d'utilisation.

    Args:
        charge (str, optional): CHARGES_LATERALES ou CHARGES_D_ARRACHEMENT. Default to
            CHARGES_LATERALES.
        bois_vert_a_la_fabrication (bool, optional): Teneur en humidité du bois de plus de 19 % à la
            fabrication de l'assemblage. Default to False (sec, 19 % ou moins).
        milieu_humide (bool, optional): Assemblage utilisé en milieu humide. Default to False.
        attache (str, optional): Ligne du tableau 12.1 ; seulement CLOUS_POINTES_ET_VIS_A_BOIS pour
            l'instant. Default to CLOUS_POINTES_ET_VIS_A_BOIS.

    Returns:
        float: K_SF.

    Raises:
        ValueError: Si l'attache ou la charge n'est pas codée.
    """
    if attache not in _TABLEAU_12_1:
        raise ValueError(f"Tableau 12.1 : attache non codée ({attache!r}).")
    if charge not in _TABLEAU_12_1[attache]:
        raise ValueError(f"Tableau 12.1 : charge inconnue pour {attache} ({charge!r}).")
    sec_sec, sec_humide, vert_sec, vert_humide = _TABLEAU_12_1[attache][charge]
    if bois_vert_a_la_fabrication:
        return vert_humide if milieu_humide else vert_sec
    return sec_humide if milieu_humide else sec_sec
