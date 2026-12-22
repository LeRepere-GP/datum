"""
CSA O86:19 - 12.2 Exigences générales (à partir de la p. 173).

    12.2.1.7 Coefficients de correction (p. 174)
        12.2.1.7.1 Coefficient de durée d'application de la charge, K_D : « doit être tiré du tableau
                   5.3.2 » (K_D de 5.3.2, art_5_3 : aucune formule ici)
        12.2.1.7.2 Coefficients de conditions d'utilisation, K_SF : tableau 12.1
        12.2.1.7.3 Coefficient de traitement, K_T : aucune valeur (renvoi à des essais documentés pour les
                   assemblages d'éléments traités par ignifugation ou avec d'autres produits chimiques
                   qui réduisent la résistance)

Lignes du tableau 12.1 codées pour l'instant : « Clous, pointes et vis à bois » (fonction K_SF()) et
« Boulons, goujons, goujons forcés, tire-fond » (fonction K_SF_boulons_goujons_et_tire_fond()) ; les autres
attaches viendront avec leur article.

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


# Détails d'assemblage du tableau 12.1 (légende, p. 175) pour les boulons, les goujons et les tire-fond
DETAIL_A = "A"  # une seule attache ou une seule file parallèle au fil, plaques de jonction en acier
DETAIL_B = "B"  # une file, plaques en bois ; deux files à 127 mm au maximum, plaque commune en bois ; ou
#                 plusieurs files avec une plaque distincte (bois ou acier) pour chaque file
DETAIL_C = "C"  # tout autre agencement

# Tableau 12.1 (p. 175), « Boulons, goujons, goujons forcés, tire-fond » : mêmes colonnes que _TABLEAU_12_1.
# Le détail B a une ligne à 0° et une ligne à 90° ; les détails A et C valent pour tous les angles.
_KSF_SANS_REDUCTION_POUR_LE_BOIS_VERT = (1.00, 0.67, 1.00, 0.67)
_KSF_AVEC_REDUCTION_POUR_LE_BOIS_VERT = (1.00, 0.67, 0.40, 0.27)


def K_SF_boulons_goujons_et_tire_fond(
    detail_d_assemblage: str,
    theta: float,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
) -> float:
    """
    12.2.1.7.2 K_SF des boulons, goujons, goujons forcés et tire-fond : tableau 12.1 (p. 174 et 175).

    Colonnes : (sec, milieu sec ; sec, milieu humide ; vert, milieu sec ; vert, milieu humide)

    - détail A, tous les angles : 1,00 ; 0,67 ; 1,00 ; 0,67 ;
    - détail B, 0° : 1,00 ; 0,67 ; 1,00 ; 0,67 ;
    - détail B, 90° : 1,00 ; 0,67 ; 0,40 ; 0,27 ;
    - détail C, tous les angles : 1,00 ; 0,67 ; 0,40 ; 0,27.

    Note † du tableau : pour la résistance latérale des boulons et des goujons, ce K_SF s'applique à la
    rupture ductile (12.4.4.3) et au fendage (12.4.4.7) seulement ; le cisaillement et la traction
    parallèles au fil prennent K_Sv et K_St.

    Args:
        detail_d_assemblage (str): DETAIL_A, DETAIL_B ou DETAIL_C (légende du tableau 12.1).
        theta (float): Angle de la charge par rapport au fil, degrés (0 à 90).
        bois_vert_a_la_fabrication (bool, optional): Teneur en humidité du bois de plus de 19 % à la
            fabrication de l'assemblage. Default to False (sec, 19 % ou moins).
        milieu_humide (bool, optional): Assemblage utilisé en milieu humide. Default to False.

    Returns:
        float: K_SF.

    Raises:
        ValueError: Si le détail est inconnu, si theta n'est pas entre 0° et 90°, ou pour le détail B en
            bois vert à un angle autre que 0° ou 90° (le tableau ne donne pas de valeur).
    """
    if detail_d_assemblage not in (DETAIL_A, DETAIL_B, DETAIL_C):
        raise ValueError(f"Tableau 12.1 : détail d'assemblage inconnu ({detail_d_assemblage!r}).")
    if not 0 <= theta <= 90:
        raise ValueError(f"Tableau 12.1 : l'angle doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    # Le bois sec à la fabrication a les mêmes valeurs à 0° et à 90° : l'angle n'y change rien. En bois
    # vert, les deux lignes du détail B diffèrent et la norme ne dit rien entre les deux : calcul refusé.
    if detail_d_assemblage == DETAIL_B and bois_vert_a_la_fabrication and 0 < theta < 90:
        raise ValueError(
            f"Tableau 12.1 : K_SF du détail B en bois vert est donné à 0° et à 90° seulement "
            f"(angle reçu : {theta:g}°)."
        )
    sans_reduction = detail_d_assemblage == DETAIL_A or (detail_d_assemblage == DETAIL_B and theta == 0)
    sec_sec, sec_humide, vert_sec, vert_humide = (
        _KSF_SANS_REDUCTION_POUR_LE_BOIS_VERT if sans_reduction else _KSF_AVEC_REDUCTION_POUR_LE_BOIS_VERT
    )
    if bois_vert_a_la_fabrication:
        return vert_humide if milieu_humide else vert_sec
    return sec_humide if milieu_humide else sec_sec
