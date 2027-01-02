"""
CSA O86:19 - 12.6.2 Disposition des tire-fond dans les assemblages (p. 210 à 212).

    12.6.2.1 Composante de charge parallèle au fil : tableau 12.18 (figure 12.11 a)
    12.6.2.2 Composante de charge perpendiculaire au fil : tableau 12.19 (figure 12.11 b)
    12.6.2.3 Disposition dans la rive d'un panneau en bois lamellé-croisé : « l'espacement minimum entre
             les attaches prescrit à l'article 12.4.3.3 doit être respecté », fonction importée
    12.6.2.4 Distance maximale perpendiculaire au fil : même limite de 125 mm que 12.4.3.4, fonction importée
    12.6.2.5 Avant-trous des tire-fond

Fonctions simples seulement (un tableau ou une limite chacune) ; la vérification avec trace viendra ensuite.

Symboles : d_F = diamètre nominal du tire-fond ; S_P, S_Q, a, a_L, e, e_P et e_Q sont définis aux tableaux
12.18 et 12.19. Le français dit « distance de l'extrémité [...] perpendiculaire au fil » pour e, e_P et e_Q ;
le texte anglais dit « edge distance », donc la distance de **rive**, comme le montre la figure 12.11.
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_3_disposition_des_boulons_et_des_goujons import (  # noqa: E501
    espacements_minimaux_dans_la_rive_du_clt,  # 12.6.2.3
    une_seule_plaque_d_acier_permise,  # 12.6.2.4 (p. 211) : même texte que 12.4.3.4 (p. 199)
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond.art_12_6_3_profondeur_de_penetration_des_tire_fond import (  # noqa: E501
    trois_quarts_de_po_dans_38_mm,
)

# Tableaux 12.18 et 12.19 : distance d'extrémité minimale, peu importe le diamètre (« Maximum {4 d_F, 50 mm} »)
DISTANCE_D_EXTREMITE_MINIMALE = 50.0  # mm

# 12.6.2.5 b) (p. 211) : trois sortes de bois pour l'avant-trou de la partie filetée
BOIS_DE_FEUILLUS_DENSES = "Bois de feuillus denses"
SAPIN_DE_DOUGLAS_MELEZE = "Sapin de Douglas-mélèze"
ESSENCES_MOINS_DENSES = "Essences moins denses"
_AVANT_TROUS = {  # diamètre / d_F : (minimum, maximum)
    BOIS_DE_FEUILLUS_DENSES: (0.65, 0.85),
    SAPIN_DE_DOUGLAS_MELEZE: (0.60, 0.75),
    ESSENCES_MOINS_DENSES: (0.40, 0.70),
}

__all__ = [
    "BOIS_DE_FEUILLUS_DENSES", "ESSENCES_MOINS_DENSES", "SAPIN_DE_DOUGLAS_MELEZE", "S_P_minimum_de_l_element_attache",
    "avant_trou_de_la_partie_filetee", "espacements_minimaux_charge_parallele",
    "espacements_minimaux_charge_perpendiculaire", "espacements_minimaux_dans_la_rive_du_clt",
    "espacements_minimaux_de_l_assemblage", "une_seule_plaque_d_acier_permise",
]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.6.2 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g} mm).")


def espacements_minimaux_charge_parallele(d_F: float, S_Q: float | None = None) -> dict[str, float]:
    """
    12.6.2.1 Composante de charge parallèle au fil : tableau 12.18 (p. 210).

    - S_P (espacement parallèle au fil) : 4 d_F
    - S_Q (espacement perpendiculaire au fil) : 2 d_F (3 d_F pour les boulons, tableau 12.15)
    - a (distance de l'extrémité non chargée) : maximum {4 d_F, 50 mm}
    - a_L (distance de l'extrémité chargée) : maximum {7 d_F, 50 mm} (5 d_F pour les boulons)
    - e (distance de rive non chargée) : maximum {1,5 d_F ou 1/2 S_Q}

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        S_Q (float | None, optional): Espacement perpendiculaire au fil **réel** entre les files, mm : e
            augmente avec lui. None pour une seule file, qui n'a pas de S_Q : e = 1,5 d_F. Default to None.

    Returns:
        dict[str, float]: "S_P", "S_Q", "a", "a_L" et "e" -> espacement ou distance minimum, mm.

    Raises:
        ValueError: Si d_F ou S_Q est nul ou négatif.
    """
    _verifier_positif(d_F=d_F)
    if S_Q is not None:
        _verifier_positif(S_Q=S_Q)
    return {
        "S_P": 4 * d_F,
        "S_Q": 2 * d_F,
        "a": max(4 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "a_L": max(7 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "e": max(1.5 * d_F, (S_Q or 0) / 2),
    }


def espacements_minimaux_charge_perpendiculaire(
    d_F: float, t: float, S_P_de_l_element_attache: float | None = None
) -> dict[str, float]:
    """
    12.6.2.2 Composante de charge perpendiculaire au fil : tableau 12.19 (p. 210 et 211).

    - S_P (espacement parallèle au fil) : 2,5 d_F si t = 2 d_F ; 5 d_F si t >= 6 d_F ; interpolation
      linéaire entre les deux, donc 2,5 d_F + (t - 2 d_F) x 2,5 / 4
    - S_Q (espacement perpendiculaire au fil) : max {3 d_F ; S_P de l'élément attaché}
    - a (distance de l'extrémité non chargée) : maximum {4 d_F, 50 mm}
    - e_P (distance de rive non chargée) : 1,5 d_F
    - e_Q (distance de rive chargée) : 4 d_F

    **t n'est défini ni par le tableau ni par 12.6.2.** Décision de Gabriel (29 déc. 2026, issue #61) : t est
    celui de chaque élément chargé perpendiculairement au fil, soit t_1 (épaisseur) pour l'élément latéral et
    t_2 (pénétration, 12.6.3) pour l'élément principal. Le tableau va dans ce sens : S_Q dépend du « S_P de
    l'élément attaché », donc S_P se calcule élément par élément.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        t (float): t_1 (élément latéral) ou t_2 (élément principal), mm (voir ci-dessus). Au moins 2 d_F : le tableau ne donne rien
            en dessous (2 d_F est aussi l'épaisseur minimale d'un élément latéral en bois, 12.6.4.1). Exception :
            38 mm pour un tire-fond de 3/4 po (trois_quarts_de_po_dans_38_mm()), calculé comme t = 2 d_F = 38,1 mm.
        S_P_de_l_element_attache (float | None, optional): S_P **minimum** de l'autre élément de l'assemblage, mm, et
            non son espacement réel (S_P_minimum_de_l_element_attache()). None si l'autre élément n'est pas en bois
            (plaque d'acier) : S_Q = 3 d_F. Default to None.

    Returns:
        dict[str, float]: "S_P", "S_Q", "a", "e_P" et "e_Q" -> espacement ou distance minimum, mm.

    Raises:
        ValueError: Si une valeur est nulle ou négative ou si t < 2 d_F.
    """
    _verifier_positif(d_F=d_F, t=t)
    if S_P_de_l_element_attache is not None:
        _verifier_positif(S_P_de_l_element_attache=S_P_de_l_element_attache)
    if trois_quarts_de_po_dans_38_mm(d_F, t):
        t = 2 * d_F  # 38 mm accepté pour 3/4 po : S_P = 2,5 d_F, jamais moins que la première valeur du tableau
    if t < 2 * d_F - 1e-9:  # 1e-9 mm : t = 2 d_F est accepté malgré l'arrondi des nombres à virgule
        raise ValueError(
            f"12.6.2.2 (tableau 12.19) : t = {t:g} mm est plus petit que 2 d_F = {2 * d_F:g} mm, le tableau ne "
            f"donne pas d'espacement."
        )
    # Interpolation entre (2 d_F ; 2,5 d_F) et (6 d_F ; 5 d_F), constante au-delà de 6 d_F
    S_P = min(2.5 * d_F + (t - 2 * d_F) * 2.5 / 4, 5 * d_F)
    return {
        "S_P": S_P,
        "S_Q": max(3 * d_F, S_P_de_l_element_attache or 0),
        "a": max(4 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "e_P": 1.5 * d_F,
        "e_Q": 4 * d_F,
    }


def S_P_minimum_de_l_element_attache(d_F: float, t: float, parallele: bool, perpendiculaire: bool) -> float:
    """
    Tableau 12.19 (p. 210) « S_P de l'élément attaché », qui fixe S_Q sous une charge perpendiculaire au fil.

    Le tableau ne dit pas s'il s'agit de l'espacement réel ou du minimum. Décision de Gabriel (1er janv. 2027,
    issue #61) : l'espacement **minimum**, comme la figure 7.10 du manuel CWC 2021 (vol. 1, p. 500).

    - Élément attaché chargé parallèlement à son fil : 4 d_F (tableau 12.18).
    - Élément attaché chargé perpendiculairement à son fil : S_P du tableau 12.19, 2,5 d_F à 5 d_F selon t. La
      figure du manuel prend 3 d_F dans ce cas ; la valeur de la norme, jusqu'à 5 d_F, est gardée (même décision).
    - Charge oblique : le plus grand des deux, car les minimums des deux tableaux s'appliquent à cet élément.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        t (float): t_1 ou t_2 de l'élément attaché, mm (voir espacements_minimaux_charge_perpendiculaire()).
        parallele (bool): La charge a une composante parallèle au fil de l'élément attaché.
        perpendiculaire (bool): La charge a une composante perpendiculaire au fil de l'élément attaché.

    Returns:
        float: S_P minimum de l'élément attaché, mm.

    Raises:
        ValueError: Si la charge n'a aucune composante, si une valeur est nulle ou négative ou si t < 2 d_F.
    """
    if not (parallele or perpendiculaire):
        raise ValueError("12.6.2.2 : la charge doit avoir au moins une composante dans l'élément attaché.")
    minimums = []
    if parallele:
        minimums.append(espacements_minimaux_charge_parallele(d_F)["S_P"])
    if perpendiculaire:
        minimums.append(espacements_minimaux_charge_perpendiculaire(d_F, t)["S_P"])
    return max(minimums)


def espacements_minimaux_de_l_assemblage(
    d_F: float, theta: float, t_2: float, t_1_en_bois: float | None = None, en_traction: bool = True
) -> dict[str, float]:
    """
    12.6.2.1 et 12.6.2.2 Plus petits espacements permis dans tous les éléments en bois de l'assemblage à la fois,
    proposés par Datum tant que l'utilisateur n'entre pas les siens.

    Une charge oblique a les deux composantes : les minimums des deux tableaux s'appliquent (issue #61, 25 déc. 2026).
    Avec un élément latéral en bois (même fil que l'élément principal), le S_P minimum de chaque élément fixe le S_Q de
    l'autre (S_P_minimum_de_l_element_attache()).

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        theta (float): Angle entre la charge et le fil, degrés (0 à 90).
        t_2 (float): Pénétration dans l'élément principal, mm.
        t_1_en_bois (float | None, optional): Épaisseur de l'élément latéral en bois, mm. None pour une plaque d'acier.
        en_traction (bool, optional): La composante parallèle met les éléments en traction. Default to True.

    Returns:
        dict[str, float]: "S_P", "S_Q" et la distance d'extrémité, "a_L" (extrémité chargée) ou "a", mm.

    Raises:
        ValueError: Si theta est hors de 0° à 90°, si une valeur est nulle ou négative ou si une épaisseur est plus
            petite que 2 d_F.
    """
    if not 0 <= theta <= 90:
        raise ValueError(f"12.6.2 : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    parallele, perpendiculaire = theta < 90, theta > 0
    extremite = "a_L" if en_traction and parallele else "a"
    minimums = []
    if parallele:
        minimums.append(espacements_minimaux_charge_parallele(d_F))
    if perpendiculaire:
        epaisseurs = [t_2] if t_1_en_bois is None else [t_1_en_bois, t_2]
        S_P_attaches = [None] if t_1_en_bois is None else [
            S_P_minimum_de_l_element_attache(d_F, t, parallele, perpendiculaire) for t in reversed(epaisseurs)]
        minimums += [espacements_minimaux_charge_perpendiculaire(d_F, t, S_P)
                     for t, S_P in zip(epaisseurs, S_P_attaches, strict=True)]
    return {symbole: max(m[symbole] for m in minimums if symbole in m) for symbole in ("S_P", "S_Q", extremite)}


def avant_trou_de_la_partie_filetee(d_F: float, bois: str) -> tuple[float, float]:
    """
    12.6.2.5 b) Avant-trous des tire-fond : plage de diamètre pour la partie filetée de la tige (p. 211).

    0,65 d_F à 0,85 d_F (feuillus denses) ; 0,60 d_F à 0,75 d_F (sapin de Douglas-mélèze) ; 0,40 d_F à
    0,70 d_F (essences moins denses). « Le plus grand diamètre d'avant-trou de chaque plage doit s'appliquer
    aux tire-fond de plus grand diamètre. »

    Autour de la partie non filetée, le trou de dégagement a le diamètre d_F (alinéa a). Note : l'avant-trou
    n'est pas obligatoire pour un tire-fond d'au plus 10 mm soumis à l'arrachement dans du bois de G <= 0,5,
    si la disposition prévient le fendage inhabituel.

    Args:
        d_F (float): Diamètre nominal du tire-fond, mm.
        bois (str): BOIS_DE_FEUILLUS_DENSES, SAPIN_DE_DOUGLAS_MELEZE ou ESSENCES_MOINS_DENSES.

    Returns:
        tuple[float, float]: Diamètres minimal et maximal de l'avant-trou, mm.

    Raises:
        ValueError: Si d_F est nul ou négatif ou si le bois est inconnu.
    """
    _verifier_positif(d_F=d_F)
    if bois not in _AVANT_TROUS:
        raise ValueError(f"12.6.2.5 : bois inconnu ({bois!r}).")
    minimum, maximum = _AVANT_TROUS[bois]
    return minimum * d_F, maximum * d_F
