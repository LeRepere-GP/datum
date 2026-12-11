"""
CSA O86:19 - B.3 Coefficients influant sur la résistance (annexe B, informative, p. 347 et 348).

    B.3.2 Coefficient de résistance, phi = 1,0
    B.3.3 Coefficient de durée d'application de la charge, K_D (5.3.2, durée courte)
    B.3.4 Coefficient de système, K_H = 1,0
    B.3.9 Coefficient de correction pour le calcul de la résistance au feu, K_fi (tableau B.1)

B.3.1 : « Les résistances prévues des matériaux et des assemblages utilisés dans le calcul de la
résistance doivent être multipliées par les coefficients de correction précisés à l'article B.3 et aux
articles pertinents de cette norme. »

B.3.5 (K_Z selon la section d'origine), B.3.6 (K_L), B.3.7 (C_C) et B.3.8 (K_C) n'ont pas de formule
propre : ils renvoient aux articles des chapitres 6 et 7 avec la section effective de B.6.2. Ils seront
appliqués avec la vérification complète (B.6).
"""

from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_3_conditions_et_coefficients_influant_sur_la_resistance import (  # noqa: E501
    K_D as K_D_tableau_5_1,
)

# Produits des tableaux B.1 et B.2 (mêmes libellés que la norme)
BOIS_ET_PLATELAGE = "bois_et_platelage_en_madriers"  # bois de sciage (ch. 6) et platelage en madriers
BOIS_LAMELLE_COLLE = "bois_lamelle_colle"  # ch. 7
BOIS_LAMELLE_CROISE_V1_V2 = "bois_lamelle_croise_V1_V2"  # ch. 8, classes de contraintes V1-V2
BOIS_LAMELLE_CROISE_E1_E2_E3 = "bois_lamelle_croise_E1_E2_E3"  # ch. 8, classes de contraintes E1-E2-E3
BOIS_DE_CHARPENTE_COMPOSITE = "bois_de_charpente_composite"  # 15.3

# B.3.2 et B.3.4 : valeurs imposées pour le calcul de la résistance au feu
PHI_FEU = 1.0  # B.3.2 « Le coefficient de résistance, ϕ, doit être égal à 1,0. »
K_H_FEU = 1.0  # B.3.4 « Le coefficient de système, KH, doit être égal à 1,0. »

# Tableau B.1 Coefficient de correction pour le calcul de la résistance au feu, K_fi (p. 348)
# Note du tableau : K_fi « convertit la résistance prévue en résistance moyenne ».
TABLEAU_B_1: dict[str, float] = {
    BOIS_ET_PLATELAGE: 1.5,
    BOIS_LAMELLE_COLLE: 1.35,
    BOIS_LAMELLE_CROISE_V1_V2: 1.5,
    BOIS_LAMELLE_CROISE_E1_E2_E3: 1.25,
    BOIS_DE_CHARPENTE_COMPOSITE: 1.25,
}


def phi() -> float:
    """
    B.3.2 Coefficient de résistance, phi.

    « Le coefficient de résistance, ϕ, doit être égal à 1,0. »
    (« The resistance factor, ϕ, shall be 1.0. »)

    Returns:
        float: phi = 1,0 (calcul de la résistance au feu).
    """
    return PHI_FEU


def K_D() -> float:
    """
    B.3.3 Coefficient de durée d'application de la charge, K_D.

    « Le coefficient de durée d'application de la charge, KD, doit être déterminé conformément à
    l'article 5.3.2 pour une durée d'application courte de la charge. »
    La fonction appelle le tableau 5.1 (5.3.2.1) avec la durée « courte » : K_D = 1,15.

    Returns:
        float: K_D pour une durée d'application courte de la charge.
    """
    return K_D_tableau_5_1("courte")


def K_H() -> float:
    """
    B.3.4 Coefficient de système, K_H.

    « Le coefficient de système, KH, doit être égal à 1,0. »
    (« The system factor, KH, shall be 1.0. »)

    Returns:
        float: K_H = 1,0 (calcul de la résistance au feu).
    """
    return K_H_FEU


def K_fi(produit: str) -> float:
    """
    B.3.9 Coefficient de correction pour le calcul de la résistance au feu, K_fi (tableau B.1, p. 348).

    Args:
        produit (str): Produit du tableau B.1 : BOIS_ET_PLATELAGE, BOIS_LAMELLE_COLLE,
            BOIS_LAMELLE_CROISE_V1_V2, BOIS_LAMELLE_CROISE_E1_E2_E3 ou BOIS_DE_CHARPENTE_COMPOSITE.

    Returns:
        float: K_fi.

    Raises:
        ValueError: Si le produit n'est pas au tableau B.1.
    """
    try:
        return TABLEAU_B_1[produit]
    except KeyError:
        raise ValueError(
            f"Produit absent du tableau B.1 : {produit!r}. Choix : {tuple(TABLEAU_B_1)}."
        ) from None
