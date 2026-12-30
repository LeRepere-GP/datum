"""
CSA O86:19 - 12.2 Exigences générales (à partir de la p. 173).

    12.2.1.7 Coefficients de correction (p. 174)
        12.2.1.7.1 Coefficient de durée d'application de la charge, K_D : « doit être tiré du tableau
                   5.3.2 » (K_D de 5.3.2, art_5_3 : aucune formule ici)
        12.2.1.7.2 Coefficients de conditions d'utilisation, K_SF : tableau 12.1
        12.2.1.7.3 Coefficient de traitement, K_T : aucune valeur (renvoi à des essais documentés pour les
                   assemblages d'éléments traités par ignifugation ou avec d'autres produits chimiques
                   qui réduisent la résistance)
    12.2.2.3.4 Coefficient d'action de groupe, J_G (p. 176) : tableaux 12.2 (plaques de jonction en bois) et
               12.3 (plaques de jonction en acier), p. 178 à 180

Lignes du tableau 12.1 codées pour l'instant : « Clous, pointes et vis à bois » (fonction K_SF()) et
« Boulons, goujons, goujons forcés, tire-fond » (fonction K_SF_boulons_goujons_et_tire_fond()) ; les autres
attaches viendront avec leur article.

Symboles : K_SF = coefficient de conditions d'utilisation des assemblages (12.2.1.7.2) ; J_G = coefficient
d'action de groupe (12.2.2.3.4) ; A_m = aire de la section transversale brute de l'élément principal ; A_s =
somme des aires des sections transversales brutes des plaques de jonction (tableaux 12.2 et 12.3).
"""

import math
from functools import cache

from moteur.normes.csa_o86_19.base_de_donnees import lire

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

    Entre 0° et 90°, la norme ne donne pas de K_SF pour le détail B. Interprétation validée avec Gabriel
    (23 déc. 2026, issue #61) : chaque direction garde le K_SF de sa ligne et la formule de Hankinson de
    12.4.4.3.3.1 les combine (f_i_theta()). Cette fonction ne donne donc que les deux lignes du tableau,
    0° et 90° ; l'angle réel de la charge n'est donné qu'à f_i_theta().

    Args:
        detail_d_assemblage (str): DETAIL_A, DETAIL_B ou DETAIL_C (légende du tableau 12.1).
        theta (float): Ligne du tableau, degrés : 0 (parallèle au fil) ou 90 (perpendiculaire au fil).
        bois_vert_a_la_fabrication (bool, optional): Teneur en humidité du bois de plus de 19 % à la
            fabrication de l'assemblage. Default to False (sec, 19 % ou moins).
        milieu_humide (bool, optional): Assemblage utilisé en milieu humide. Default to False.

    Returns:
        float: K_SF.

    Raises:
        ValueError: Si le détail est inconnu ou si theta n'est ni 0° ni 90°.
    """
    if detail_d_assemblage not in (DETAIL_A, DETAIL_B, DETAIL_C):
        raise ValueError(f"Tableau 12.1 : détail d'assemblage inconnu ({detail_d_assemblage!r}).")
    if theta not in (0, 90):
        raise ValueError(
            f"Tableau 12.1 : K_SF est donné à 0° et à 90° seulement (angle reçu : {theta:g}°). Entre les "
            f"deux, donner le K_SF de chaque direction à f_i_theta (12.4.4.3.3.1)."
        )
    sans_reduction = detail_d_assemblage == DETAIL_A or (detail_d_assemblage == DETAIL_B and theta == 0)
    sec_sec, sec_humide, vert_sec, vert_humide = (
        _KSF_SANS_REDUCTION_POUR_LE_BOIS_VERT if sans_reduction else _KSF_AVEC_REDUCTION_POUR_LE_BOIS_VERT
    )
    if bois_vert_a_la_fabrication:
        return vert_humide if milieu_humide else vert_sec
    return sec_humide if milieu_humide else sec_sec


# --- 12.2.2.3.4 Coefficient d'action de groupe, J_G

NOMBRE_MAXIMAL_D_ATTACHES_PAR_FILE = 12  # dernière colonne des tableaux 12.2 et 12.3


def _nombre(texte: str) -> float:
    """« 12 001 » -> 12001.0 (les tableaux séparent les milliers par une espace)."""
    return float(texte.replace(" ", ""))


def _plage_d_aires(libelle: str) -> tuple[float, float]:
    """
    Bornes d'une ligne des tableaux 12.2 et 12.3, mm² : (minimum, maximum).

    « < 8000 » -> (0, 8000) ; « 8001 à 12 000 » -> (8001, 12 000) ; « > 42 000 » -> (42 000, infini).
    """
    if libelle.startswith("<"):
        return 0.0, _nombre(libelle[1:])
    if libelle.startswith(">"):
        return _nombre(libelle[1:]), math.inf
    minimum, maximum = libelle.split(" à ")
    return _nombre(minimum), _nombre(maximum)


def _valeurs_de_J_G(ligne) -> tuple[float, ...]:
    """J_G d'une ligne de la base de données, de 2 à 12 attaches dans la file."""
    return tuple(ligne[f"J_G_{n}_attaches"] for n in range(2, NOMBRE_MAXIMAL_D_ATTACHES_PAR_FILE + 1))


@cache
def _tableau_12_2() -> dict[float, list[tuple[float, float, tuple[float, ...]]]]:
    """Tableau 12.2, lu une seule fois : rapport des aires -> [(aire minimale, aire maximale, J_G)]."""
    tableau = {}
    for ligne in lire("SELECT * FROM tableau_12_2_coefficient_d_action_de_groupe_bois ORDER BY rowid"):
        plage = _plage_d_aires(ligne["le_moindre_de_A_m_ou_A_s_mm2"])
        tableau.setdefault(ligne["rapport_des_aires"], []).append((*plage, _valeurs_de_J_G(ligne)))
    return tableau


@cache
def _tableau_12_3() -> dict[tuple[float, float], list[tuple[float, float, tuple[float, ...]]]]:
    """Tableau 12.3, lu une seule fois : (rapport minimal, maximal) -> [(aire minimale, maximale, J_G)]."""
    tableau = {}
    for ligne in lire("SELECT * FROM tableau_12_3_coefficient_d_action_de_groupe_acier ORDER BY rowid"):
        minimum, maximum = ligne["rapport_des_aires"].split(" à ")
        plage = _plage_d_aires(ligne["A_m_mm2"])
        tableau.setdefault((float(minimum), float(maximum)), []).append((*plage, _valeurs_de_J_G(ligne)))
    return tableau


def _J_G_selon_l_aire(lignes: list[tuple[float, float, tuple[float, ...]]], aire: float,
                      attaches_dans_la_file: int) -> float | None:
    """
    J_G de la ligne qui contient l'aire donnée ; None si l'aire est hors du tableau.

    Le tableau laisse 1 mm² entre deux lignes (« 8001 à 12 000 », puis « 12 001 à 18 000 ») et ne place pas
    8000 mm² exactement (« < 8000 », puis « 8001 »). Une aire qui tombe entre deux lignes prend la ligne des
    aires plus petites, dont J_G est plus petit (conservateur).
    """
    trouvee = None
    for minimum, maximum, valeurs in lignes:
        # « > 42 000 » : 42 000 mm² exactement reste dans la ligne précédente
        if aire > minimum if math.isinf(maximum) else aire >= minimum:
            trouvee = valeurs
    return None if trouvee is None else trouvee[int(attaches_dans_la_file) - 2]


def _verifier_les_donnees_de_J_G(attaches_dans_la_file: int, A_m: float, A_s: float) -> None:
    """Refuse une aire nulle ou négative et un nombre d'attaches hors des tableaux 12.2 et 12.3."""
    for nom, valeur in {"A_m": A_m, "A_s": A_s}.items():
        if not valeur > 0:
            raise ValueError(f"12.2.2.3.4 : {nom} doit être plus grande que 0 (valeur reçue : {valeur:g} mm²).")
    if attaches_dans_la_file != int(attaches_dans_la_file) or attaches_dans_la_file < 1:
        raise ValueError(
            f"12.2.2.3.4 : le nombre d'attaches dans la file doit être un entier de 1 ou plus "
            f"(valeur reçue : {attaches_dans_la_file:g})."
        )
    if attaches_dans_la_file > NOMBRE_MAXIMAL_D_ATTACHES_PAR_FILE:
        raise ValueError(
            f"Tableaux 12.2 et 12.3 : J_G est donné jusqu'à {NOMBRE_MAXIMAL_D_ATTACHES_PAR_FILE} attaches dans "
            f"la file ({attaches_dans_la_file} demandées)."
        )


def J_G_plaques_en_bois(attaches_dans_la_file: int, A_m: float, A_s: float) -> float:
    """
    12.2.2.3.4 Coefficient d'action de groupe, J_G, plaques de jonction en bois : tableau 12.2 (p. 178).

    « Le coefficient d'action de groupe, J_G, pour les assemblages réalisés au moyen d'anneaux fendus, de
    disques de cisaillement et de tire-fond doit être tiré des tableaux 12.2 et 12.3. »

    - Ligne : « Le moindre de A_m ou A_s ».
    - Rapport des aires (note *) : « valeur moindre entre A_m/A_s et A_s/A_m », donc 1,0 au plus.
    - « Interpoler les valeurs du tableau pour les rapports d'aire entre 0,5 et 1,0; les extrapoler pour les
      rapports d'aire inférieurs à 0,5. » : la droite qui passe par les valeurs à 0,5 et à 1,0 est prolongée.

    Une seule attache dans la file : absente du tableau, J_G = 1,00 (aucun partage de la charge entre
    attaches), comme pour 2 attaches.

    Args:
        attaches_dans_la_file (int): Nombre d'attaches dans la file, dans la direction de la charge
            (12.2.2.3.2), 1 à 12.
        A_m (float): Aire de la section transversale brute de l'élément principal, mm².
        A_s (float): Somme des aires des sections transversales brutes des plaques de jonction, mm².

    Returns:
        float: J_G.

    Raises:
        ValueError: Si une aire est nulle ou négative ou si le nombre d'attaches est hors du tableau.
    """
    _verifier_les_donnees_de_J_G(attaches_dans_la_file, A_m, A_s)
    if attaches_dans_la_file == 1:
        return 1.0
    aire = min(A_m, A_s)
    rapport_des_aires = min(A_m / A_s, A_s / A_m)
    # La première ligne commence à 0 mm² : toute aire positive a une ligne
    a_0_5, a_1_0 = (_J_G_selon_l_aire(_tableau_12_2()[rapport], aire, attaches_dans_la_file)
                    for rapport in (0.5, 1.0))
    return a_0_5 + (a_1_0 - a_0_5) * (rapport_des_aires - 0.5) / (1.0 - 0.5)


def J_G_plaques_en_acier(attaches_dans_la_file: int, A_m: float, A_s: float) -> float:
    """
    12.2.2.3.4 Coefficient d'action de groupe, J_G, plaques de jonction en acier : tableau 12.3 (p. 179 et 180).

    - Ligne : rapport des aires A_m/A_s (note *), puis A_m.
    - Aucune interpolation : le tableau donne des plages.
    - Rapport à la limite de deux plages (12, 18, 24, 30 ou 35, écrits dans les deux) : la **première** plage,
      comme le manuel CWC 2021 (décision de Gabriel, 30 déc. 2026, issue #61). À 24, 30 et 35, J_G est plus grand
      que dans la plage suivante. Si la première plage n'a pas de ligne pour A_m (à 12 seulement : elle finit à
      130 000 mm²), la plage suivante est la seule valeur du tableau.
    - Hors du tableau (rapport de moins de 2 ou de plus de 42, A_m plus petite que la première ligne ou plus
      grande que la dernière) : la norme ne donne pas de J_G, calcul refusé. Une ou deux attaches font
      exception : J_G = 1,00 dans toutes les lignes, donc aussi à l'extérieur.

    Args:
        attaches_dans_la_file (int): Nombre d'attaches dans la file, dans la direction de la charge
            (12.2.2.3.2), 1 à 12.
        A_m (float): Aire de la section transversale brute de l'élément principal, mm².
        A_s (float): Somme des aires des sections transversales brutes des plaques de jonction en acier, mm².

    Returns:
        float: J_G.

    Raises:
        ValueError: Si une aire est nulle ou négative ou si l'assemblage est hors du tableau.
    """
    _verifier_les_donnees_de_J_G(attaches_dans_la_file, A_m, A_s)
    if attaches_dans_la_file <= 2:
        return 1.0
    rapport_des_aires = A_m / A_s
    # Plages dans l'ordre du tableau : la première qui contient le rapport et qui a une ligne pour A_m est prise
    for (minimum, maximum), lignes in _tableau_12_3().items():
        # Écart relatif de 1e-9 : un rapport de 12 calculé 12.000000000000002 reste à la limite de 12
        if not minimum * (1 - 1e-9) <= rapport_des_aires <= maximum * (1 + 1e-9):
            continue
        # Plage « 2 à 12 » : pas de ligne au-delà de 130 000 mm² ; les autres finissent par « > 130 000 »
        if A_m > lignes[-1][1]:
            continue
        valeur = _J_G_selon_l_aire(lignes, A_m, attaches_dans_la_file)
        if valeur is not None:
            return valeur
    raise ValueError(
        f"Tableau 12.3 : pas de J_G pour un rapport des aires A_m/A_s = {rapport_des_aires:.2f} avec "
        f"A_m = {A_m:.0f} mm² et {attaches_dans_la_file} attaches dans la file."
    )
