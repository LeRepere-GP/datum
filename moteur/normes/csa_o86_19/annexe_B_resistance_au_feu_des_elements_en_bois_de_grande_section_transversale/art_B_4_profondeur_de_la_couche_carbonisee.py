"""
CSA O86:19 - B.4 Profondeur de la couche carbonisée (annexe B, informative, p. 348 à 350).

    B.4.2 Vitesses de combustion (tableau B.2) : beta_o et beta_n
    B.4.3 Profondeur de la couche carbonisée unidimensionnelle : x_c,0 = beta_o t
    B.4.4 Profondeur de la couche carbonisée fictive : x_c,n = beta_n t
    B.4.6 Profondeur de la couche carbonisée pour le bois lamellé-croisé (choix de beta_o ou beta_n)

B.4.1 (choix entre B.4.3 et B.4.4 selon le transfert de chaleur) et B.4.5 (arrondis de coins) seront
appliqués avec la section effective (B.6.2) : le choix de la méthode dépend de l'élément et des faces
exposées.

Symboles de l'annexe B (absents de 3.2) : beta_o, beta_n (mm/min), x_c,0, x_c,n (mm) et t, durée
d'exposition au feu (min). Dans le code : `beta_o`, `beta_n`, `x_c_0`, `x_c_n` et `t`.
"""

from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale.art_B_3_coefficients_influant_sur_la_resistance import (  # noqa: E501
    BOIS_DE_CHARPENTE_COMPOSITE,
    BOIS_ET_PLATELAGE,
    BOIS_LAMELLE_COLLE,
    BOIS_LAMELLE_CROISE_E1_E2_E3,
    BOIS_LAMELLE_CROISE_V1_V2,
)

# Tableau B.2 Vitesses de combustion, mm/min (p. 349) : produit -> (beta_o, beta_n).
# Le tableau B.2 a une seule ligne « Bois lamellé-croisé » : elle vaut pour toutes les classes de
# contraintes (V1-V2 et E1-E2-E3).
TABLEAU_B_2: dict[str, tuple[float, float]] = {
    BOIS_ET_PLATELAGE: (0.65, 0.80),
    BOIS_LAMELLE_COLLE: (0.65, 0.70),
    BOIS_LAMELLE_CROISE_V1_V2: (0.65, 0.80),
    BOIS_LAMELLE_CROISE_E1_E2_E3: (0.65, 0.80),
    BOIS_DE_CHARPENTE_COMPOSITE: (0.65, 0.70),
}


def _vitesses(produit: str) -> tuple[float, float]:
    """Ligne du tableau B.2 : (beta_o, beta_n), mm/min. ValueError si le produit est absent."""
    try:
        return TABLEAU_B_2[produit]
    except KeyError:
        raise ValueError(
            f"Produit absent du tableau B.2 : {produit!r}. Choix : {tuple(TABLEAU_B_2)}."
        ) from None


def _verifier_duree(t: float) -> None:
    """La durée d'exposition au feu t doit être positive (B.4.3 et B.4.4)."""
    if t <= 0:
        raise ValueError(f"La durée d'exposition au feu t doit être positive : t = {t:g} min (B.4).")


def _verifier_vitesse(vitesse: float, symbole: str, article: str) -> None:
    """
    La vitesse de combustion doit être positive (B.4.3 et B.4.4).

    Une vitesse nulle ou négative donnerait une profondeur de carbonisation nulle ou négative : la
    section effective (B.6.2) serait alors agrandie au lieu d'être réduite, ce qui est non
    conservateur. Calculs de base : valeurs positives seulement (CLAUDE.md).

    Args:
        vitesse (float): Vitesse de combustion, mm/min.
        symbole (str): Symbole affiché dans le message (beta_o ou beta_n).
        article (str): Article cité dans le message (B.4.3 ou B.4.4).
    """
    if vitesse <= 0:
        raise ValueError(
            f"La vitesse de combustion {symbole} doit être positive : {symbole} = {vitesse:g} mm/min ({article})."
        )


def beta_o(produit: str) -> float:
    """
    B.4.2 Vitesse de combustion unidimensionnelle, beta_o (tableau B.2, p. 349).

    Args:
        produit (str): Produit du tableau B.2 (constantes de art_B_3).

    Returns:
        float: beta_o, mm/min.

    Raises:
        ValueError: Si le produit n'est pas au tableau B.2.
    """
    return _vitesses(produit)[0]


def beta_n(produit: str) -> float:
    """
    B.4.2 Vitesse de combustion fictive, beta_n (tableau B.2, p. 349).

    Args:
        produit (str): Produit du tableau B.2 (constantes de art_B_3).

    Returns:
        float: beta_n, mm/min.

    Raises:
        ValueError: Si le produit n'est pas au tableau B.2.
    """
    return _vitesses(produit)[1]


def x_c_0(beta_o: float, t: float) -> float:
    """
    B.4.3 Profondeur de la couche carbonisée unidimensionnelle, x_c,0.

    x_c,0 = beta_o t

    Args:
        beta_o (float): Vitesse de combustion unidimensionnelle, mm/min.
        t (float): Durée d'exposition au feu, min.

    Returns:
        float: x_c,0, mm.

    Raises:
        ValueError: Si beta_o ou t n'est pas positive.
    """
    _verifier_vitesse(beta_o, "beta_o", "B.4.3")
    _verifier_duree(t)
    return beta_o * t


def x_c_n(beta_n: float, t: float) -> float:
    """
    B.4.4 Profondeur de la couche carbonisée fictive, x_c,n.

    x_c,n = beta_n t

    Args:
        beta_n (float): Vitesse de combustion fictive, mm/min.
        t (float): Durée d'exposition au feu, min.

    Returns:
        float: x_c,n, mm.

    Raises:
        ValueError: Si beta_n ou t n'est pas positive.
    """
    _verifier_vitesse(beta_n, "beta_n", "B.4.4")
    _verifier_duree(t)
    return beta_n * t


def beta_bois_lamelle_croise(produit: str, t: float, epaisseur_de_la_couche_exposee: float) -> float:
    """
    B.4.6 Profondeur de la couche carbonisée pour le bois lamellé-croisé : vitesse de combustion à
    utiliser.

    « La vitesse de combustion unidimensionnelle βo [...] doit être utilisée si la profondeur de la
    couche carbonisée n'atteint pas le premier plan de collage entre la couche exposée et la couche
    suivante pour la durée de résistance au feu exigée. Si la profondeur de la couche carbonisée dépasse
    le premier plan de collage [...], la vitesse de combustion fictive, βn, [...] doit être utilisée. »
    (« [...] does not reach the first glue line [...] exceeds the first glue line [...] »)

    Le premier plan de collage est à l'épaisseur de la couche exposée. La profondeur comparée est
    x_c,0 = beta_o t. Exactement au plan de collage (x_c,0 = épaisseur), la couche carbonisée
    « atteint » le plan : beta_n est utilisée (valeur la plus grande, donc conservateur ; le texte ne
    traite pas l'égalité, choix validé avec l'utilisateur, PR #150).

    Args:
        produit (str): BOIS_LAMELLE_CROISE_V1_V2 ou BOIS_LAMELLE_CROISE_E1_E2_E3.
        t (float): Durée d'exposition au feu (durée de résistance au feu exigée), min.
        epaisseur_de_la_couche_exposee (float): Épaisseur de la couche exposée au feu (distance entre
            la face exposée et le premier plan de collage), mm. Pas de symbole dans la norme.

    Returns:
        float: beta_o ou beta_n, mm/min.

    Raises:
        ValueError: Si le produit n'est pas du bois lamellé-croisé, si t n'est pas positive ou si
            l'épaisseur n'est pas positive.
    """
    if produit not in (BOIS_LAMELLE_CROISE_V1_V2, BOIS_LAMELLE_CROISE_E1_E2_E3):
        raise ValueError(f"B.4.6 vise seulement le bois lamellé-croisé : produit = {produit!r}.")
    if epaisseur_de_la_couche_exposee <= 0:
        raise ValueError("L'épaisseur de la couche exposée doit être positive (B.4.6).")
    profondeur_unidimensionnelle = x_c_0(beta_o(produit), t)
    if profondeur_unidimensionnelle < epaisseur_de_la_couche_exposee:
        return beta_o(produit)  # le premier plan de collage n'est pas atteint
    return beta_n(produit)  # plan de collage atteint ou dépassé
