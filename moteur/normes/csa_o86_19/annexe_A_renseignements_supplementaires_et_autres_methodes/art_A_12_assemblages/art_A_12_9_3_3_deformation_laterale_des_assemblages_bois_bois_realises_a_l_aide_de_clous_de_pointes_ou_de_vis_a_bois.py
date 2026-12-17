"""
CSA O86:19 - A.12.9.3.3 Déformation latérale des assemblages bois-bois réalisés à l'aide de clous, de
pointes ou de vis à bois (annexe A, informative, p. 342).

    12.9.3.3 Déformation des assemblages (p. 259) : « Quand il est nécessaire, lors du calcul, d'estimer
             la déformation latérale des assemblages bois sur bois réalisés au moyen de clous et de
             pointes, y compris ceux des panneaux structuraux sur bois, elle peut être évaluée conformément
             à l'article A.12.9.3.3. »
    A.12.9.3.3 : Delta = 0,5 d_F K_m (P / n_u)^1,7, pour P <= n_u / 3
    Tableau A.23 : coefficients de fluage relatif à la tenue en service, K_m

L'article 12.9.3.3 ne contient pas de formule : il renvoie à cette annexe, d'où ce fichier dans
l'annexe A (pas de fichier art_12_9_3_3 dans le chapitre 12).

Symboles (A.12.9.3.3) : Delta = déformation latérale ; d_F = diamètre nominal de l'attache ; K_m =
coefficient de fluage relatif à la tenue en service ; P = charge spécifiée par attache et par plan de
cisaillement ; n_u = résistance latérale unitaire de l'assemblage, par plan de cisaillement (12.9.3.2).

Portée : assemblages bois sur bois seulement (y compris panneaux structuraux sur bois, 12.9.3.3 ; la
version anglaise de A.12.9.3.3 le dit aussi : « including structural panel-to-lumber connections »).
Les assemblages avec une plaque d'acier ne sont pas visés.
"""

# Tableau A.23 (p. 342) : K_m selon la durée d'application de la charge (ligne) et l'humidité (colonne).
# Les trois colonnes du tableau :
#   « Cloué : état sec, chargé : état sec »
#   « Cloué : état humide, chargé : état sec »
#   « Cloué : état humide, chargé : état humide »
# Le cas « cloué : état sec, chargé : état humide » n'est pas au tableau : calcul refusé (voir K_m()).
_TABLEAU_A_23 = {
    # durée (tableau 5.1) : (sec/sec, humide/sec, humide/humide)
    "continue": (1.5, 2.0, 3.0),
    "normale": (1.2, 1.5, 2.0),
    "courte": (1.0, 1.2, 1.5),
}


def K_m(duree: str, cloue_a_l_etat_humide: bool = False, charge_a_l_etat_humide: bool = False) -> float:
    """
    Tableau A.23 Coefficients de fluage relatif à la tenue en service, K_m (p. 342).

    Args:
        duree (str): Durée d'application de la charge : « courte », « normale » ou « continue »
            (mêmes noms que le tableau 5.1).
        cloue_a_l_etat_humide (bool, optional): Le bois est humide lors du clouage. Default to False.
        charge_a_l_etat_humide (bool, optional): Le bois est humide lorsqu'il est chargé (en service).
            Default to False.

    Returns:
        float: K_m.

    Raises:
        ValueError: Si la durée est inconnue, ou pour un bois cloué à l'état sec et chargé à l'état
            humide (cas absent du tableau A.23 : la norme ne donne pas de K_m).
    """
    if duree not in _TABLEAU_A_23:
        raise ValueError(f"Tableau A.23 : durée d'application de la charge invalide : {duree!r}.")
    if not cloue_a_l_etat_humide and charge_a_l_etat_humide:
        raise ValueError(
            "Tableau A.23 : pas de K_m pour un bois cloué à l'état sec et chargé à l'état humide "
            "(cas absent du tableau)."
        )
    sec_sec, humide_sec, humide_humide = _TABLEAU_A_23[duree]
    if not cloue_a_l_etat_humide:
        return sec_sec  # cloué : état sec, chargé : état sec
    if not charge_a_l_etat_humide:
        return humide_sec  # cloué : état humide, chargé : état sec
    return humide_humide  # cloué : état humide, chargé : état humide


def Delta(d_F: float, K_m: float, P: float, n_u: float) -> float:
    """
    A.12.9.3.3 Déformation latérale des assemblages bois-bois réalisés à l'aide de clous, de pointes ou
    de vis à bois, Delta (p. 342).

    Delta = 0,5 d_F K_m (P / n_u)^1,7

    « Pour des charges spécifiées, P, non supérieures à n_u/3 » : au-delà, la formule ne s'applique
    pas et le calcul est refusé. P est une charge **spécifiée** (non pondérée), par attache et par plan
    de cisaillement.

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        K_m (float): Coefficient de fluage relatif à la tenue en service (fonction K_m(), tableau A.23).
        P (float): Charge spécifiée par attache et par plan de cisaillement, N.
        n_u (float): Résistance latérale unitaire de l'assemblage, par plan de cisaillement, N
            (12.9.3.2, fonction n_u()).

    Returns:
        float: Delta, mm.

    Raises:
        ValueError: Si une valeur est nulle ou négative, ou si P > n_u / 3.
    """
    for nom, valeur in {"d_F": d_F, "K_m": K_m, "P": P, "n_u": n_u}.items():
        if not valeur > 0:
            raise ValueError(f"A.12.9.3.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")
    # P <= n_u / 3 permis (« non supérieures à n_u/3 ») : comparé directement à n_u / 3, pour qu'une
    # charge entrée comme n_u / 3 soit toujours acceptée au seuil exact.
    if P > n_u / 3:
        raise ValueError(
            f"A.12.9.3.3 : la formule ne s'applique qu'aux charges spécifiées P non supérieures à "
            f"n_u / 3 (P = {P:g} N > n_u / 3 = {n_u / 3:g} N)."
        )
    return 0.5 * d_F * K_m * (P / n_u) ** 1.7
