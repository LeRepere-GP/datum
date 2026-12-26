"""
CSA O86:19 - 12.4.4.2 Exigences pour la résistance latérale des boulons et des goujons (p. 201 et 202).

    a) N_f <= N_r (rupture ductile, 12.4.4.3)
    b) P_f <= P_r = la moindre de PR_rT, PG_rT et TN_rT (12.4.4.4 à 12.4.4.6)
    c) Q_f <= Q_r = QS_rT (fendage, 12.4.4.7)
    d) chargement à un angle theta par rapport au fil : N_f <= P_r Q_r / (P_r sin² theta + Q_r cos² theta)

Fonctions simples, puis la vérification avec trace d'un élément en bois fixé à une ou deux plaques d'acier
(verifier_bois_sur_plaques_d_acier()). Les assemblages bois sur bois viendront ensuite.
"""

import math

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_3_conditions_et_coefficients_influant_sur_la_resistance import (  # noqa: E501
    verifier_section_nette,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_8_resistance_a_la_traction_parallele_au_fil import (  # noqa: E501
    F_t,
    T_r,
    verifier_hauteur_msr_en_traction,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    DETAIL_A,
    DETAIL_B,
    DETAIL_C,
    K_SF_boulons_goujons_et_tire_fond,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_3_disposition_des_boulons_et_des_goujons import (  # noqa: E501
    ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES,
    espacements_minimaux_charge_parallele,
    espacements_minimaux_charge_perpendiculaire,
    une_seule_plaque_d_acier_permise,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale import (
    art_12_4_4_3_resistance_a_la_rupture_ductile as art_12_4_4_3,
    art_12_4_4_4_resistance_au_cisaillement_de_file as art_12_4_4_4,
    art_12_4_4_5_resistance_au_dechirement_de_groupe as art_12_4_4_5,
    art_12_4_4_7_resistance_au_fendage as art_12_4_4_7,
)

EDITION = "csa_o86_19"

# 12.2.2.2.1 (p. 176) : les trous de boulons mesurent de 1,0 à 2,0 mm de plus que le boulon ; les trous de
# goujons ne dépassent pas le diamètre du goujon
JEU_MINIMAL_DU_TROU_DE_BOULON = 1.0  # mm
JEU_MAXIMAL_DU_TROU_DE_BOULON = 2.0  # mm

# Facteurs de 12.4.4.4 (p. 204) et de 12.4.4.5 (p. 206) sur les valeurs du tableau 6.5 (charpente légère)
FACTEUR_F_V_CHARPENTE_LEGERE = 0.6
FACTEUR_F_T_CHARPENTE_LEGERE = 0.65


def P_r(PR_rT: float, PG_rT: float | None, TN_rT: float | None) -> float:
    """
    12.4.4.2 b) Résistance pondérée parallèle au fil, P_r (p. 201).

    P_r = « moindre des valeurs entre PR_rT, PG_rT et TN_rT »

    Args:
        PR_rT (float): Résistance pondérée au cisaillement de file, N (12.4.4.4).
        PG_rT (float | None): Résistance pondérée au déchirement de groupe, N (12.4.4.5). None si elle ne
            s'applique pas (ex. élément en compression, 12.4.4.5, p. 206).
        TN_rT (float | None): Résistance pondérée à la traction nette, N (12.4.4.6.1). None si elle ne
            s'applique pas (aucun élément en traction).

    Returns:
        float: P_r, N.
    """
    resistances = [valeur for valeur in (PR_rT, PG_rT, TN_rT) if valeur is not None]
    if not all(valeur > 0 for valeur in resistances):
        raise ValueError("12.4.4.2 b) : les résistances doivent être plus grandes que 0 N.")
    return min(resistances)


def resistance_a_un_angle(P_r: float, Q_r: float, theta: float) -> float:
    """
    12.4.4.2 d) Résistance aux ruptures fragiles à un angle theta par rapport au fil (p. 201).

    N_f <= P_r Q_r / (P_r sin² theta + Q_r cos² theta)

    La norme ne donne pas de symbole à ce terme. Il s'ajoute à N_f <= N_r (alinéa a)), il ne le remplace pas.

    Args:
        P_r (float): Résistance pondérée parallèle au fil, N (fonction P_r()).
        Q_r (float): Résistance pondérée perpendiculaire au fil, N (Q_r = QS_rT, 12.4.4.7).
        theta (float): Angle entre la charge appliquée et la direction du fil, degrés (0 à 90).

    Returns:
        float: Charge pondérée maximale N_f, N.
    """
    if not (P_r > 0 and Q_r > 0):
        raise ValueError("12.4.4.2 d) : P_r et Q_r doivent être plus grandes que 0 N.")
    if not 0 <= theta <= 90:
        raise ValueError(f"12.4.4.2 d) : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    angle = math.radians(theta)
    return P_r * Q_r / (P_r * math.sin(angle) ** 2 + Q_r * math.cos(angle) ** 2)


# FONCTION DE VÉRIFICATION

# Codes acceptés (art_6_2_materiaux). Un code inconnu ou oublié sauterait sans avertissement les facteurs 0,6 et
# 0,65 de la charpente légère, ce qui serait non conservateur : le calcul est refusé.
CATEGORIES = ("Light", "Lumber", "Beam", "Post", "MSR", "MEL")

# Formules des modes de rupture de 12.4.4.3.2 (p. 202), en LaTeX, pour la trace. Mêmes formules que
# 12.9.3.2, avec f_2 à la place de f_3 (voir art_12_4_4_3).
_RACINE_D_E = r"\sqrt{\frac{1}{6} \, \frac{f_2}{f_1 + f_2} \, \frac{f_y}{f_1}}"
_FORMULES_DES_MODES = {
    "a": r"f_1 \, d_F \, t_1",
    "b": r"f_2 \, d_F \, t_2",
    "c": r"\frac{1}{2} \, f_2 \, d_F \, t_2",
    "d": rf"f_1 \, d_F^2 \left( {_RACINE_D_E} + \frac{{1}}{{5}} \, \frac{{t_1}}{{d_F}} \right)",
    "e": rf"f_1 \, d_F^2 \left( {_RACINE_D_E} + \frac{{1}}{{5}} \, \frac{{t_2}}{{d_F}} \right)",
    "f": r"f_1 \, d_F^2 \, \frac{1}{5} \left( \frac{t_1}{d_F} + \frac{f_2}{f_1} \, \frac{t_2}{d_F} \right)",
    "g": r"f_1 \, d_F^2 \sqrt{\frac{2}{3} \, \frac{f_2}{f_1 + f_2} \, \frac{f_y}{f_1}}",
}


def _substitution_du_mode(
    lettre: str, d_F: float, t_1: float, t_2: float, f_1: float, f_2: float, f_y: float
) -> str:
    """Formule d'un mode de rupture avec les valeurs remplacées, en LaTeX (trace seulement)."""
    d, t1, t2, f1, f2, fy = (cs(valeur) for valeur in (d_F, t_1, t_2, f_1, f_2, f_y))
    sous_la_racine = rf"\frac{{{f2}}}{{{f1} + {f2}}} \times \frac{{{fy}}}{{{f1}}}"
    racine_d_e = rf"\sqrt{{\frac{{1}}{{6}} \times {sous_la_racine}}}"
    return {
        "a": rf"{f1} \times {d} \times {t1}",
        "b": rf"{f2} \times {d} \times {t2}",
        "c": rf"\frac{{1}}{{2}} \times {f2} \times {d} \times {t2}",
        "d": rf"{f1} \times {d}^2 \left( {racine_d_e} + \frac{{1}}{{5}} \times \frac{{{t1}}}{{{d}}} \right)",
        "e": rf"{f1} \times {d}^2 \left( {racine_d_e} + \frac{{1}}{{5}} \times \frac{{{t2}}}{{{d}}} \right)",
        "f": rf"{f1} \times {d}^2 \times \frac{{1}}{{5}} \left( \frac{{{t1}}}{{{d}}} + "
             rf"\frac{{{f2}}}{{{f1}}} \times \frac{{{t2}}}{{{d}}} \right)",
        "g": rf"{f1} \times {d}^2 \sqrt{{\frac{{2}}{{3}} \times {sous_la_racine}}}",
    }[lettre]


def _exiger_au_moins(article: str, description: str, valeur: float, minimum: float) -> None:
    """
    Refuse le calcul si une distance est sous son minimum (12.4.3 : « doivent être conformes »).

    Une valeur égale au minimum est acceptée : l'écart de 1e-9 mm couvre l'arrondi des nombres à virgule.
    """
    if valeur < minimum - 1e-9:
        raise ValueError(
            f"{article} : {description} doit être d'au moins {minimum:.1f} mm (valeur : {valeur:.1f} mm)."
        )


@enregistrer(EDITION, "12.4.4", "Résistance latérale des boulons et des goujons (bois et plaques d'acier)")
def verifier_bois_sur_plaques_d_acier(
    nombre_de_plaques_d_acier: int,
    epaisseur_d_une_plaque: float,
    f_u: float,
    t: float,
    d: float,
    G: float,
    d_F: float,
    theta: float,
    nombre_d_attaches_par_file: int,
    nombre_de_files: int,
    distance_d_extremite: float,
    S_P: float | None = None,
    S_Q: float | None = None,
    e_P: float | None = None,
    f_v: float | None = None,
    f_t: float | None = None,
    categorie: str = "",
    element_en_traction: bool = True,
    goujons: bool = False,
    diametre_du_trou: float | None = None,
    plaque_distincte_par_file: bool = False,
    acier: str = art_12_4_4_3.ACIER_DOUX_CSA_S16,
    f_y: float = art_12_4_4_3.F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
    K_D: float = 1,
    K_Sv: float = 1,
    K_St: float = 1,
    K_H: float = 1,
    K_Zt: float = 1,
    N_f: float | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
    source_resistances: str = "Tableaux 6.4 à 6.7",
) -> Resultat:
    """
    12.4.4.2 Résistance latérale d'un élément en bois de sciage fixé par des boulons ou des goujons à une
    plaque d'acier (cisaillement simple) ou entre deux plaques d'acier (cisaillement double).

    Étapes :

    1. Disposition (12.4.3, p. 195 à 199) : une distance sous le minimum **refuse le calcul**.
       12.4.3.1 vise un groupe où « the load component is acting parallel to the grain » (tableau 12.15) et
       12.4.3.2, où « the load component is acting perpendicular to the grain » (tableau 12.16). Une charge
       oblique a les deux composantes : les deux articles s'appliquent (« Suit la norme », Gabriel, issue
       #61, 25 déc. 2026).
    2. Section nette d'au moins 75 % de la section brute (12.2.2.5.1, 12.4.4.6.2 et 5.3.8).
    3. Rupture ductile, N_r (12.4.4.3). La plaque est l'élément 1 (latéral), le bois l'élément 2.
    4. Composante parallèle au fil (theta < 90°), P_r = la moindre de PR_rT (12.4.4.4), PG_rT (12.4.4.5) et
       TN_rT (12.4.4.6). En compression : PR_rT seule.
    5. Composante perpendiculaire au fil (theta > 0°), Q_r = QS_rT (12.4.4.7).
    6. 12.4.4.2 a) à d) : l'exigence qui a le ratio le plus élevé est la vérification finale.

    Un seul élément est en bois : les sommes « des éléments en bois qui résistent à la charge » n'ont qu'un
    terme. Les **files** sont ici les rangées d'attaches parallèles au fil (figure 12.5).

    Bois MSR et MEL :

    - f_t (12.4.4.5) : tableau 6.8 (MSR) ou 6.9 (MEL), sans facteur. **Choix de Gabriel** (26 déc. 2026,
      issue #61) : 12.4.4.5 (p. 206) nomme seulement les tableaux 6.4 à 6.7 et 7.2. Une note le dit dans la
      trace.
    - f_v (12.4.4.4) : tableau 6.4, sans facteur. C'est la norme : 6.3.2 (p. 50) y renvoie pour le cisaillement
      du bois MSR et MEL et 12.4.4.4 (p. 204) nomme ce tableau.
    - K_Zt = 1,00 (6.4.5.3) et, en traction, hauteur d'au moins 64 mm pour le MSR (tableau 6.8).

    Non couvert : bois lamellé-collé ou lamellé-croisé, éléments composés, bois traité (K_T = 1,00) et files
    décalées. La plaque d'acier elle-même n'est pas vérifiée (12.4.2.2, CSA S16 ou S136).

    Args:
        nombre_de_plaques_d_acier (int): 1 (deux éléments) ou 2 (trois éléments, bois au centre).
        epaisseur_d_une_plaque (float): Épaisseur d'une plaque d'acier (t_1), mm. Deux plaques identiques.
        f_u (float): Résistance ultime en traction de l'acier, MPa (12.4.4.3.3.2 a)).
        t (float): Épaisseur de l'élément en bois, parallèle aux attaches, mm.
        d (float): Hauteur de l'élément en bois, perpendiculaire au fil et aux attaches, mm.
        G (float): Densité relative moyenne du bois (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        theta (float): Angle entre la charge et le fil de l'élément, degrés (0 à 90).
        nombre_d_attaches_par_file (int): Attaches dans une file parallèle au fil.
        nombre_de_files (int): Files parallèles au fil.
        distance_d_extremite (float): Distance d'extrémité parallèle au fil, mm : a_L si la composante
            parallèle met l'élément en traction, a sinon.
        S_P (float | None, optional): Espacement parallèle au fil, mm. Exigé à partir de 2 attaches par file.
        S_Q (float | None, optional): Espacement perpendiculaire au fil, mm. Exigé à partir de 2 files.
        e_P (float | None, optional): Distance de la rive non chargée, mm. L'autre rive (e_Q, chargée) prend
            le reste de la hauteur d. Default to None : groupe centré dans la hauteur.
        f_v, f_t (float | None, optional): Résistances prévues en cisaillement et en traction parallèle au
            fil, MPa, **telles que données au tableau** : les facteurs 0,6 et 0,65 de la charpente légère
            sont appliqués ici. f_v est exigée si theta < 90° ; f_t aussi, si l'élément est en traction.
        categorie (str, optional): Code de la catégorie (CATEGORIES, voir art_6_2_materiaux), ex. "Light".
            Exigée si theta < 90° : elle décide des facteurs 0,6 et 0,65. Default to "" (non précisée).
        element_en_traction (bool, optional): La composante parallèle met l'élément en traction. Default to
            True.
        goujons (bool, optional): Goujons au lieu de boulons. Default to False.
        diametre_du_trou (float | None, optional): Diamètre du trou dans le bois, mm. Default to None : le
            plus grand permis par 12.2.2.2.1, choix prudent (boulon : d_F + 2 mm ; goujon : d_F).
        plaque_distincte_par_file (bool, optional): Une plaque d'acier distincte pour chaque file (détail B
            du tableau 12.1). Default to False : plaque commune.
        acier (str, optional): Sorte d'acier des plaques (art_12_4_4_3). Default to ACIER_DOUX_CSA_S16.
        f_y (float, optional): Limite d'élasticité de l'attache, MPa (12.4.4.3.3.3). Default to 310 MPa.
        bois_vert_a_la_fabrication, milieu_humide (bool, optional): Colonne du tableau 12.1 (K_SF). Default
            to False.
        K_D (float, optional): Durée d'application de la charge (5.3.2). Default to 1.
        K_Sv, K_St (float, optional): Conditions d'utilisation (tableau 6.10). Default to 1.
        K_H, K_Zt (float, optional): Coefficients de système et de dimensions, pour la traction nette
            seulement (6.5.8). Default to 1.
        N_f (float | None, optional): Charge pondérée sur l'assemblage, kN. Default to None.
        source_G, source_K_D, source_resistances (str, optional): Sources pour la note de calcul.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si une entrée est hors de la portée, manquante, nulle ou négative, ou si la disposition,
            le trou ou la section nette ne respecte pas la norme.
    """
    # --- Entrées
    if nombre_de_plaques_d_acier not in (1, 2):
        raise ValueError(
            f"12.4.4.3.2 : une ou deux plaques d'acier (valeur reçue : {nombre_de_plaques_d_acier})."
        )
    if not 0 <= theta <= 90:
        raise ValueError(f"12.4.4.2 d) : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    for nom, valeur in (
        ("l'épaisseur d'une plaque", epaisseur_d_une_plaque), ("f_u", f_u), ("t", t), ("d", d), ("G", G),
        ("d_F", d_F), ("la distance d'extrémité", distance_d_extremite), ("f_y", f_y), ("K_D", K_D),
        ("K_Sv", K_Sv), ("K_St", K_St), ("K_H", K_H), ("K_Zt", K_Zt),
    ):
        if not valeur > 0:
            raise ValueError(f"12.4.4 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")
    for nom, nombre in (("d'attaches par file", nombre_d_attaches_par_file), ("de files", nombre_de_files)):
        if nombre < 1 or nombre != int(nombre):
            raise ValueError(f"12.4.4 : le nombre {nom} doit être un entier de 1 ou plus (reçu : {nombre:g}).")
    # Un nombre entier reçu en décimal (ex. 2.0, d'un champ numérique) est accepté, puis converti
    nombre_d_attaches_par_file, nombre_de_files = int(nombre_d_attaches_par_file), int(nombre_de_files)
    # Une file d'une attache n'a pas de S_P et une file unique n'a pas de S_Q : valeur ignorée
    if nombre_d_attaches_par_file == 1:
        S_P = None
    elif S_P is None:
        raise ValueError("12.4.3 : entrer S_P (plus d'une attache par file).")
    if nombre_de_files == 1:
        S_Q = None
    elif S_Q is None:
        raise ValueError("12.4.3 : entrer S_Q (plus d'une file).")

    composante_parallele = theta < 90
    composante_perpendiculaire = theta > 0
    if categorie not in CATEGORIES and (categorie or composante_parallele):
        raise ValueError(
            f"12.4.4.4 et 12.4.4.5 : entrer la catégorie du bois ({', '.join(CATEGORIES)} ; reçue : {categorie!r})."
        )
    # Le déchirement de groupe et la traction nette visent l'élément en traction (12.4.4.5, p. 206)
    en_traction = composante_parallele and element_en_traction
    if composante_parallele:
        if f_v is None or not f_v > 0:
            raise ValueError("12.4.4.4 : entrer f_v, plus grande que 0 MPa (charge parallèle au fil).")
        if en_traction and (f_t is None or not f_t > 0):
            raise ValueError("12.4.4.5 : entrer f_t, plus grande que 0 MPa (élément en traction).")
    # Bois MSR et MEL : exigences propres à leurs tableaux et sources de f_v et de f_t
    source_f_v = source_f_t = source_resistances
    classe_mecaniquement = categorie in ("MSR", "MEL")
    if classe_mecaniquement:
        source_f_v = "Tableau 6.4 (6.3.2)"
        source_f_t = "Tableau 6.8" if categorie == "MSR" else "Tableau 6.9"
        if en_traction:
            # f_t sert au déchirement de groupe et à la traction nette : mêmes limites qu'en 6.5.8
            verifier_hauteur_msr_en_traction(categorie, d)
            if K_Zt != 1:
                raise ValueError(f"6.4.5.3 : K_Zt = 1.00 pour le bois {categorie} (valeur reçue : {K_Zt:g}).")

    # Trou dans le bois (12.2.2.2.1)
    if diametre_du_trou is None:
        diametre_du_trou = d_F if goujons else d_F + JEU_MAXIMAL_DU_TROU_DE_BOULON
    elif goujons and not 0 < diametre_du_trou <= d_F + 1e-9:
        raise ValueError("12.2.2.2.1 : le trou d'un goujon ne doit pas être plus grand que le goujon.")
    elif not goujons and not (
        JEU_MINIMAL_DU_TROU_DE_BOULON - 1e-9 <= diametre_du_trou - d_F <= JEU_MAXIMAL_DU_TROU_DE_BOULON + 1e-9
    ):
        raise ValueError("12.2.2.2.1 : le trou d'un boulon doit mesurer de 1.0 à 2.0 mm de plus que le boulon.")

    n_F = nombre_d_attaches_par_file * nombre_de_files
    distance_entre_les_files_exterieures = (nombre_de_files - 1) * (S_Q or 0)
    if e_P is None:
        e_P = (d - distance_entre_les_files_exterieures) / 2
    e_Q = d - distance_entre_les_files_exterieures - e_P  # rive opposée, chargée si theta > 0°
    symbole_de_l_extremite = "a_L" if en_traction else "a"

    # K_SF : détail d'assemblage du tableau 12.1 (légende, p. 175), plaques de jonction en acier
    if nombre_de_files == 1:
        detail = DETAIL_A
    else:
        detail = DETAIL_B if plaque_distincte_par_file else DETAIL_C
    K_SF_parallele, K_SF_perpendiculaire = (
        K_SF_boulons_goujons_et_tire_fond(detail, ligne, bois_vert_a_la_fabrication, milieu_humide)
        for ligne in (0, 90)
    )

    r = Resultat(NORME, "12.4.4", "Résistance latérale des boulons et des goujons")
    for donnee in (
        Donnee("", "Attaches", "Goujons" if goujons else "Boulons"),
        # Diamètres sans arrondi au mm : un boulon de 1/2 po (12.7 mm) serait écrit « 13 mm »
        Donnee("d_F", "Diamètre nominal de l'attache", dimension_sans_arrondi_au_mm(d_F)),
        Donnee("f_y", "Limite d'élasticité de l'attache en flexion", f_y, "MPa", "contrainte", "12.4.4.3.3.3"),
        Donnee("", "Nombre de plaques d'acier", nombre_de_plaques_d_acier),
        Donnee("", "Acier des plaques", acier),
        Donnee("", "Épaisseur d'une plaque d'acier", dimension_sans_arrondi_au_mm(epaisseur_d_une_plaque)),
        Donnee("f_u", "Résistance ultime en traction de l'acier", f_u, "MPa", "contrainte"),
        Donnee("t", "Épaisseur de l'élément en bois", t, "mm", "dimension"),
        Donnee("d", "Hauteur de l'élément en bois", d, "mm", "dimension"),
        Donnee("G", "Densité relative moyenne", G, source=source_G),
        Donnee(r"\theta", "Angle entre la charge et le fil, degrés", theta),
        Donnee("", "Nombre d'attaches par file (files parallèles au fil)", nombre_d_attaches_par_file),
        Donnee("", "Nombre de files", nombre_de_files),
        *([Donnee("S_P", "Espacement parallèle au fil", S_P, "mm", "dimension")] if S_P else []),
        *([Donnee("S_Q", "Espacement perpendiculaire au fil", S_Q, "mm", "dimension")] if S_Q else []),
        Donnee(symbole_de_l_extremite, "Distance de l'extrémité chargée" if en_traction
               else "Distance d'extrémité", distance_d_extremite, "mm", "dimension"),
        # À 0°, les deux rives sont non chargées (figure 12.5) : pas de e_Q
        *([Donnee("e_P", "Distance de la rive non chargée", e_P, "mm", "dimension"),
           Donnee("e_Q", "Distance de la rive chargée", e_Q, "mm", "dimension")]
          if composante_perpendiculaire else
          [Donnee("e_P", "Distance de rive non chargée, la plus petite", min(e_P, e_Q), "mm", "dimension")]),
        Donnee("", "Diamètre du trou dans le bois", dimension_sans_arrondi_au_mm(diametre_du_trou),
               source="12.2.2.2.1"),
        *([Donnee("f_v", "Résistance prévue en cisaillement longitudinal", f_v, "MPa", "contrainte",
                  source_f_v)] if composante_parallele else []),
        *([Donnee("f_t", "Résistance prévue en traction parallèle au fil", f_t, "MPa", "contrainte",
                  source_f_t)] if en_traction else []),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("", "Détail d'assemblage", detail, source="Tableau 12.1"),
        *([Donnee("K_{SF}", "Coefficient de conditions d'utilisation, à 0°", K_SF_parallele,
                  source="Tableau 12.1")] if composante_parallele else []),
        *([Donnee("K_{SF}", "Coefficient de conditions d'utilisation, à 90°", K_SF_perpendiculaire,
                  source="Tableau 12.1")] if composante_perpendiculaire else []),
        *([Donnee("K_{Sv}", "Coefficient de conditions d'utilisation (cisaillement)", K_Sv,
                  source="Tableau 6.10")] if composante_parallele else []),
        *([Donnee("K_{St}", "Coefficient de conditions d'utilisation (traction)", K_St,
                  source="Tableau 6.10"),
           Donnee("K_H", "Coefficient de système (traction nette)", K_H, source="Tableau 6.12"),
           Donnee("K_{Zt}", "Coefficient de dimensions (traction nette)", K_Zt, source="Tableau 6.13")]
          if en_traction else []),
        Donnee("K_T", "Coefficient de traitement (bois non traité)", 1.0, source="12.2.1.7.3"),
    ):
        r.ajouter_donnee(donnee)

    # --- 1. 12.4.3 : disposition
    # Pour chaque article applicable : (symbole, description, distance réelle, minimum, formule)
    exigences = []
    if composante_parallele:
        minimums = espacements_minimaux_charge_parallele(d_F, S_Q)
        exigences += [
            ("12.4.3.1", "S_P", "l'espacement parallèle au fil", S_P, minimums["S_P"], r"4 \, d_F"),
            ("12.4.3.1", "S_Q", "l'espacement perpendiculaire au fil", S_Q, minimums["S_Q"], r"3 \, d_F"),
            ("12.4.3.1", symbole_de_l_extremite, "la distance d'extrémité", distance_d_extremite,
             minimums[symbole_de_l_extremite],
             r"\max(5 \, d_F ; 50)" if en_traction else r"\max(4 \, d_F ; 50)"),
            ("12.4.3.1", "e_P", "la distance de rive", min(e_P, e_Q), minimums["e_P"],
             r"\max(1.5 \, d_F ; S_Q / 2)" if S_Q else r"1.5 \, d_F"),
        ]
    if composante_perpendiculaire:
        minimums = espacements_minimaux_charge_perpendiculaire(d_F)
        exigences += [
            ("12.4.3.2", "S_P", "l'espacement parallèle au fil", S_P, minimums["S_P"], r"3 \, d_F"),
            ("12.4.3.2", "S_Q", "l'espacement perpendiculaire au fil", S_Q, minimums["S_Q"], r"3 \, d_F"),
            ("12.4.3.2", "a", "la distance d'extrémité", distance_d_extremite, minimums["a"],
             r"\max(4 \, d_F ; 50)"),
            ("12.4.3.2", "e_P", "la distance de la rive non chargée", e_P, minimums["e_P"], r"1.5 \, d_F"),
            ("12.4.3.2", "e_Q", "la distance de la rive chargée", e_Q, minimums["e_Q"], r"4 \, d_F"),
        ]
    for article, symbole, description, valeur, minimum, formule in exigences:
        if valeur is None:  # S_P ou S_Q sans objet
            continue
        _exiger_au_moins(article, f"{description} ({symbole})", valeur, minimum)
        r.ajouter_etape(Etape(
            article, f"Minimum pour {description}, respecté", "", formule,
            formule.replace("S_Q", cs(S_Q) if S_Q else "").replace(r"\, d_F", rf"\times {cs(d_F)}"),
            minimum, "mm", "dimension",
        ))
    if not plaque_distincte_par_file and not une_seule_plaque_d_acier_permise(
        round(distance_entre_les_files_exterieures, 9)
    ):
        raise ValueError(
            f"12.4.3.4 : une même plaque d'acier ne peut pas recevoir des files extérieures espacées de plus "
            f"de {ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES:g} mm (espacement : "
            f"{distance_entre_les_files_exterieures:.1f} mm)."
        )

    # --- 2. 12.2.2.5.1 et 5.3.8 : section nette. Un trou par file dans une même section transversale
    A_n = t * (d - nombre_de_files * diametre_du_trou)
    verifier_section_nette(A_n, t * d)
    r.ajouter_etape(Etape(
        "5.3.8.1", "Aire de la section transversale nette", "A_n",
        r"A_n = t \, (d - \text{nombre de files} \times \text{diamètre du trou})",
        rf"{cs(t)} \times ({cs(d)} - {nombre_de_files} \times {cs(diametre_du_trou)})", A_n, "mm²", "aire",
    ))
    r.ajouter_etape(Etape(
        "5.3.8.2", "Section nette par rapport à la section brute (au moins 0.75)", "",
        r"\frac{A_n}{t \, d} \geq 0.75", rf"\frac{{{cs(A_n)}}}{{{cs(t)} \times {cs(d)}}}", A_n / (t * d),
    ))

    # --- 3. 12.4.4.3 : rupture ductile
    k_sp, phi_acier = art_12_4_4_3.K_sp(acier), art_12_4_4_3.phi_acier(acier)
    f_1 = r.ajouter_etape(Etape(
        "12.4.4.3.3.2", "Résistance à l'enfoncement de la plaque d'acier", "f_1",
        r"f_1 = K_{sp} \, (\phi_{acier} / \phi_y) \, f_u",
        rf"{k_sp:g} \times ({phi_acier:g} / {art_12_4_4_3.PHI_Y:g}) \times {cs(f_u)}",
        art_12_4_4_3.f_i_acier(k_sp, phi_acier, f_u), "MPa", "contrainte",
    ))
    f_iP = r.ajouter_etape(Etape(
        "12.4.4.3.3.1", "Résistance à l'enfoncement du bois parallèle au fil", "f_{2P}",
        r"f_{2P} = 50 \, G \, (1 - 0.01 \, d_F) \, J_X",
        rf"50 \times {cs(G)} \times (1 - 0.01 \times {cs(d_F)}) \times 1.0",
        art_12_4_4_3.f_iP(G, d_F), "MPa", "contrainte",
    ))
    f_iQ = r.ajouter_etape(Etape(
        "12.4.4.3.3.1", "Résistance à l'enfoncement du bois perpendiculaire au fil", "f_{2Q}",
        r"f_{2Q} = 22 \, G \, (1 - 0.01 \, d_F)", rf"22 \times {cs(G)} \times (1 - 0.01 \times {cs(d_F)})",
        art_12_4_4_3.f_iQ(G, d_F), "MPa", "contrainte",
    ))
    f_2 = art_12_4_4_3.f_i_theta(f_iP, f_iQ, theta, K_D, K_SF_parallele, K_SF_perpendiculaire)
    if K_SF_parallele == K_SF_perpendiculaire or not (composante_parallele and composante_perpendiculaire):
        # Formule de la norme telle quelle : un seul K_SF (à 0° ou à 90°, celui de la ligne du tableau)
        K_SF = K_SF_parallele if composante_parallele else K_SF_perpendiculaire
        formule_f_2 = (
            r"f_{2\theta} = \frac{f_{2P} \, f_{2Q}}{f_{2P} \sin^2 \theta + f_{2Q} \cos^2 \theta}"
            r" \, (K_D \, K_{SF} \, K_T)"
        )
        P, Q = cs(f_iP), cs(f_iQ)
        coefficients = rf"({cs(K_D)} \times {cs(K_SF)} \times 1.00)"
    else:
        # Détail B en bois vert, entre 0° et 90° : K_SF de chaque direction (Gabriel, issue #61)
        formule_f_2 = (
            r"f_{2\theta} = \frac{f_{2P} K_{SF}(0) \, f_{2Q} K_{SF}(90)}"
            r"{f_{2P} K_{SF}(0) \sin^2 \theta + f_{2Q} K_{SF}(90) \cos^2 \theta} \, (K_D \, K_T)"
        )
        P, Q = cs(f_iP * K_SF_parallele), cs(f_iQ * K_SF_perpendiculaire)
        coefficients = rf"({cs(K_D)} \times 1.00)"
        r.ajouter_note(
            "K_SF entre 0° et 90° (détail B, bois vert) : le tableau 12.1 (p. 175) ne donne que 0° et 90°. "
            "Interprétation : chaque direction prend le K_SF de sa ligne, puis la formule de 12.4.4.3.3.1 "
            "combine les deux."
        )
    r.ajouter_etape(Etape(
        "12.4.4.3.3.1", "Résistance à l'enfoncement du bois à l'angle de la charge (f_2)", r"f_{2\theta}",
        formule_f_2,
        rf"\frac{{{P} \times {Q}}}{{{P} \sin^2 {theta:g}° + {Q} \cos^2 {theta:g}°}} \times {coefficients}",
        f_2, "MPa", "contrainte",
    ))
    nombre_d_elements = nombre_de_plaques_d_acier + 1
    t_1, t_2 = epaisseur_d_une_plaque, t
    for symbole, description, valeur in (
        ("t_1", "Longueur d'appui dans la plaque d'acier (épaisseur)", t_1),
        ("t_2", "Longueur d'appui dans le bois (épaisseur traversée)", t_2),
    ):
        r.ajouter_etape(Etape(
            "12.4.2.1", description, symbole, rf"{symbole} = \text{{épaisseur}}", cs(valeur), valeur, "mm",
            "dimension",
        ))
    modes = art_12_4_4_3.modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_y)
    for lettre, valeur in modes.items():
        r.ajouter_etape(Etape(
            f"12.4.4.3.2 {lettre})", f"Mode de rupture {lettre})", "", _FORMULES_DES_MODES[lettre],
            _substitution_du_mode(lettre, d_F, t_1, t_2, f_1, f_2, f_y), valeur, "N",
        ))
    lettres = " ; ".join(f"{lettre})" for lettre in modes)
    n_u = r.ajouter_etape(Etape(
        "12.4.4.3.2", "Résistance latérale ductile unitaire, par plan de cisaillement (moindre valeur)", "n_u",
        rf"n_u = \min(\text{{{lettres}}})", rf"\min({' ; '.join(cs(v) for v in modes.values())})",
        min(modes.values()), "N",
    ))
    n_s = nombre_de_plaques_d_acier  # un plan de cisaillement par plaque
    n_r = r.ajouter_etape(Etape(
        "12.4.4.3.1", "Résistance latérale ductile pondérée", "N_r", r"N_r = \phi_y \, n_u \, n_s \, n_F",
        rf"{art_12_4_4_3.PHI_Y:g} \times {cs(n_u)} \times {n_s} \times {n_F}",
        art_12_4_4_3.N_r(n_u, n_s, n_F), "N",
    ))

    # --- 4. 12.4.4.4 à 12.4.4.6 : ruptures fragiles parallèles au fil
    p_r = q_r = None
    if composante_parallele:
        n_c, n_R = nombre_d_attaches_par_file, nombre_de_files
        charpente_legere = categorie == "Light"
        f_v_de_12_4_4_4 = f_v
        if charpente_legere:
            f_v_de_12_4_4_4 = r.ajouter_etape(Etape(
                "12.4.4.4", "Résistance prévue en cisaillement à utiliser, charpente légère", "",
                r"0.6 \, f_v", rf"0.6 \times {cs(f_v)}", FACTEUR_F_V_CHARPENTE_LEGERE * f_v, "MPa", "contrainte",
            ))
        a_cri = r.ajouter_etape(Etape(
            "12.4.4.4", "Distance critique de cisaillement", "a_{cri}",
            rf"a_{{cri}} = \min({symbole_de_l_extremite} ; S_P)" if S_P
            else rf"a_{{cri}} = {symbole_de_l_extremite}",
            rf"\min({cs(distance_d_extremite)} ; {cs(S_P)})" if S_P else cs(distance_d_extremite),
            art_12_4_4_4.a_cri(distance_d_extremite, S_P), "mm", "dimension",
        ))
        if not element_en_traction:
            r.ajouter_note(
                "a_cri d'un élément en compression : la norme définit a_cri avec la distance de l'extrémité "
                "chargée a_L (12.4.4.4, p. 205), que cet élément n'a pas (figure 12.5 b), p. 197). "
                "Interprétation prudente : la moindre de S_P et de la distance d'extrémité a."
            )
        # Le bois est l'élément intérieur entre deux plaques, un élément latéral avec une seule plaque
        K_ls = r.ajouter_etape(Etape(
            "12.4.4.4", "Coefficient relatif aux faces chargées (figure 12.9)", "K_{ls}",
            r"\text{élément intérieur : } 1.0 \text{ ; élément latéral : } 0.65",
            r"\text{élément intérieur}" if nombre_de_plaques_d_acier == 2 else r"\text{élément latéral}",
            art_12_4_4_4.K_ls(element_interieur=nombre_de_plaques_d_acier == 2),
        ))
        # Toutes les files ont le même nombre d'attaches et le même espacement : PR_ij est la même
        PR_ij = r.ajouter_etape(Etape(
            "12.4.4.4", "Résistance au cisaillement d'une file", "PR_{ij}",
            r"PR_{ij} = 1.2 \, f_v \, (K_D \, K_{Sv} \, K_T) \, K_{ls} \, t \, n_c \, a_{cri}",
            rf"1.2 \times {cs(f_v_de_12_4_4_4)} \times ({cs(K_D)} \times "
            rf"{cs(K_Sv)} \times 1.00) \times {cs(K_ls)} \times {cs(t)} \times {n_c} \times {cs(a_cri)}",
            art_12_4_4_4.PR_ij(f_v_de_12_4_4_4, K_ls, t, n_c, a_cri, K_D, K_Sv), "N",
        ))
        PR_rT = r.ajouter_etape(Etape(
            "12.4.4.4", "Résistance pondérée au cisaillement de file", "PR_{rT}",
            r"PR_{rT} = \phi_w \, PR_{ij \, min} \, n_R", rf"0.7 \times {cs(PR_ij)} \times {n_R}",
            art_12_4_4_4.PR_ri([PR_ij] * n_R), "N",
        ))
        PG_rT = TN_rT = None
        if en_traction:
            if n_R > 1:  # une seule file : pas de groupe à déchirer entre deux files
                f_t_de_12_4_4_5 = f_t
                if charpente_legere:
                    f_t_de_12_4_4_5 = r.ajouter_etape(Etape(
                        "12.4.4.5", "Résistance prévue en traction à utiliser, charpente légère", "",
                        r"0.65 \, f_t", rf"0.65 \times {cs(f_t)}", FACTEUR_F_T_CHARPENTE_LEGERE * f_t, "MPa",
                        "contrainte",
                    ))
                # Entre les axes des files 1 et n_R : (n_R - 1) trous (deux demi-trous aux extrémités)
                A_PG = r.ajouter_etape(Etape(
                    "12.4.4.5", "Aire nette critique entre les files extérieures", "A_{PG}",
                    r"A_{PG} = (n_R - 1) \, (S_Q - \text{diamètre du trou}) \, t",
                    rf"({n_R} - 1) \times ({cs(S_Q)} - {cs(diametre_du_trou)}) \times {cs(t)}",
                    (n_R - 1) * (S_Q - diametre_du_trou) * t, "mm²", "aire",
                ))
                if classe_mecaniquement:
                    # Choix de Gabriel (26 déc. 2026, issue #61) : la norme ne nomme pas ces tableaux ici
                    r.ajouter_note(
                        f"f_t du bois {categorie} au déchirement de groupe : valeur du {source_f_t.lower()}, sans "
                        "facteur. Interprétation : 12.4.4.5 (p. 206) nomme seulement les tableaux 6.4 à 6.7 et 7.2."
                    )
                PG_rT = r.ajouter_etape(Etape(
                    "12.4.4.5", "Résistance pondérée au déchirement de groupe", "PG_{rT}",
                    r"PG_{rT} = \phi_w \left[ \frac{PR_1 + PR_{nR}}{2} + f_t \, (K_D \, K_{St} \, K_T) \, "
                    r"A_{PG} \right]",
                    rf"0.7 \left[ \frac{{{cs(PR_ij)} + {cs(PR_ij)}}}{{2}} + "
                    rf"{cs(f_t_de_12_4_4_5)} \times ({cs(K_D)} \times "
                    rf"{cs(K_St)} \times 1.00) \times {cs(A_PG)} \right]",
                    art_12_4_4_5.PG_ri(PR_ij, PR_ij, f_t_de_12_4_4_5, A_PG, K_D, K_St), "N",
                ))
            # Traction nette : T_r de 6.5.8, avec f_t du tableau sans facteur (12.4.4.6.1)
            f_t_corrige = r.ajouter_etape(Etape(
                "6.5.8", "Résistance corrigée en traction parallèle au fil", "F_t",
                r"F_t = f_t \, (K_D \, K_H \, K_{St} \, K_T)",
                rf"{cs(f_t)} \times ({cs(K_D)} \times {cs(K_H)} \times {cs(K_St)} \times 1.00)",
                F_t(f_t, K_D, K_H, K_St), "MPa", "contrainte",
            ))
            TN_rT = r.ajouter_etape(Etape(
                "12.4.4.6.1", "Résistance pondérée à la traction nette (T_r de 6.5.8)", "TN_{rT}",
                r"TN_{rT} = \phi \, F_t \, A_n \, K_{Zt}",
                rf"0.9 \times {cs(f_t_corrige)} \times {cs(A_n)} \times {cs(K_Zt)}",
                T_r(f_t_corrige, A_n, K_Zt), "N",
            ))
        retenues = [
            (symbole, valeur)
            for symbole, valeur in (("PR_{rT}", PR_rT), ("PG_{rT}", PG_rT), ("TN_{rT}", TN_rT))
            if valeur is not None
        ]
        p_r = r.ajouter_etape(Etape(
            "12.4.4.2 b)", "Résistance pondérée parallèle au fil", "P_r",
            rf"P_r = \min({' ; '.join(symbole for symbole, _ in retenues)})",
            rf"\min({' ; '.join(cs(valeur) for _, valeur in retenues)})", P_r(PR_rT, PG_rT, TN_rT), "N",
        ))

    # --- 5. 12.4.4.7 : fendage
    if composante_perpendiculaire:
        d_e = r.ajouter_etape(Etape(
            "12.4.4.7", "Hauteur effective de l'élément", "d_e", r"d_e = d - e_P", rf"{cs(d)} - {cs(e_P)}",
            art_12_4_4_7.d_e(d, e_P), "mm", "dimension",
        ))
        QS_i = r.ajouter_etape(Etape(
            "12.4.4.7", "Résistance au fendage", "QS_i", r"QS_i = 14 \, t \sqrt{\frac{d_e}{1 - d_e / d}}",
            rf"14 \times {cs(t)} \sqrt{{\frac{{{cs(d_e)}}}{{1 - {cs(d_e)} / {cs(d)}}}}}",
            art_12_4_4_7.QS_i(t, d_e, d), "N",
        ))
        q_r = r.ajouter_etape(Etape(
            "12.4.4.2 c)", "Résistance pondérée perpendiculaire au fil (fendage, 12.4.4.7)", "Q_r",
            r"Q_r = QS_{rT} = \phi_w \, QS_i \, (K_D \, K_{SF} \, K_T)",
            rf"0.7 \times {cs(QS_i)} \times ({cs(K_D)} \times {cs(K_SF_perpendiculaire)} \times 1.00)",
            art_12_4_4_7.QS_ri(QS_i, K_D, K_SF_perpendiculaire), "N",
        ))

    # --- 6. 12.4.4.2 a) à d). Chaque exigence : (symbole de la charge, part de N_f, symbole de la
    #        résistance, résistance en N) ; part de N_f : P_f = N_f cos theta et Q_f = N_f sin theta
    cosinus, sinus = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    exigences_12_4_4_2 = [("N_f", 1.0, "N_r", n_r)]
    if p_r is not None:
        exigences_12_4_4_2.append(("P_f", cosinus, "P_r", p_r))
    if q_r is not None:
        exigences_12_4_4_2.append(("Q_f", sinus, "Q_r", q_r))
    if p_r is not None and q_r is not None:
        terme_de_d = r"\frac{P_r \, Q_r}{P_r \sin^2 \theta + Q_r \cos^2 \theta}"
        a_l_angle = r.ajouter_etape(Etape(
            "12.4.4.2 d)", "Résistance aux ruptures fragiles à l'angle de la charge", "", terme_de_d,
            rf"\frac{{{cs(p_r)} \times {cs(q_r)}}}{{{cs(p_r)} \sin^2 {theta:g}° + {cs(q_r)} \cos^2 "
            rf"{theta:g}°}}",
            resistance_a_un_angle(p_r, q_r, theta), "N",
        ))
        exigences_12_4_4_2.append(("N_f", 1.0, terme_de_d, a_l_angle))
    # La plus petite N_f permise désigne l'exigence qui gouverne
    formules = {"N_f": "{}", "P_f": r"{} / \cos \theta", "Q_f": r"{} / \sin \theta"}
    symbole_charge, part_de_N_f, symbole_resistance, resistance = min(
        exigences_12_4_4_2, key=lambda exigence: exigence[3] / exigence[1]
    )
    r.ajouter_etape(Etape(
        "12.4.4.2", "Charge pondérée N_f maximale, selon toutes les exigences a) à d)", "",
        rf"\min({' ; '.join(formules[charge].format(symbole) for charge, _, symbole, _ in exigences_12_4_4_2)})",
        rf"\min({' ; '.join(cs(valeur / part) for _, part, _, valeur in exigences_12_4_4_2)})",
        resistance / part_de_N_f, "N",
    ))

    # Exigences de la norme que Datum ne vérifie pas ici
    r.ajouter_note(
        "Plaques d'acier non vérifiées : leur résistance est à vérifier selon la norme de l'acier (12.4.2.2, "
        "p. 195). Leurs trous ont au plus 2 mm de plus que l'attache (12.2.2.2.2, p. 176)."
    )
    if composante_perpendiculaire:
        r.ajouter_note(
            "Cisaillement de l'élément non vérifié : si l'assemblage exerce un effort tranchant sur "
            "l'élément, sa résistance (6.5.4) est à calculer avec la hauteur de cisaillement d_e de la figure "
            "12.1, mesurée à partir de la rive chargée (12.2.1.6, p. 174)."
        )
    # Groupe décalé de l'axe de l'élément : la composante parallèle au fil crée aussi une flexion. L'écart entre
    # l'axe du groupe et celui de l'élément est la moitié de la différence des deux distances de rive.
    excentricite = abs(e_Q - e_P) / 2
    if composante_parallele and excentricite > 0.01:  # mm : au-dessous, simple arrondi des entrées
        r.ajouter_note(
            f"Groupe d'attaches non centré : son axe est à {excentricite:.1f} mm de celui de l'élément. La flexion "
            "que cette excentricité cause dans l'élément n'est pas vérifiée (flexion et charge axiale combinées, "
            "6.5.9)."
        )
    r.ajouter_note(
        "Bois non traité : pour un élément traité par ignifugation ou avec un produit qui réduit la "
        "résistance, la norme demande des essais documentés (12.2.1.7.3, p. 174)."
    )

    if N_f is not None:
        r.verification = verifier_etat_limite_ultime(
            N_f * part_de_N_f, resistance / 1000, symbole_charge, symbole_resistance, "kN", "force"
        )
    return r
