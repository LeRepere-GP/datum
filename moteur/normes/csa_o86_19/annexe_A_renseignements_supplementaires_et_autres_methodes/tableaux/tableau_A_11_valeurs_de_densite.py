"""
CSA O86:19 - Tableau A.11 Valeurs de densité (annexe A, p. 330).

Densité moyenne du bois anhydre, G. Seules les colonnes « Bois de charpente classé visuellement » et
« Classes E du MSR (ou MEL) de É-P-S » sont codées pour l'instant.
"""

# Bois de charpente classé visuellement
_VISUEL = {"df": 0.49, "hf": 0.46, "spf": 0.42, "ns": 0.35}


def G(essence: str, E: float = 0) -> float:
    """
    Tableau A.11 Densité moyenne du bois anhydre, G.

    Bois classé visuellement : selon le groupe d'essences. MSR et MEL de É-P-S : selon la classe E.
    MSR et MEL d'une autre essence : voir G_du_bois_classe_mecaniquement().

    Args:
        essence (str): Groupe d'essences : "df", "hf", "spf", "ns" ; pour le MSR et le MEL :
            "courant", "normal" ou "rare".
        E (float, optional): Module d'élasticité de la classe MSR ou MEL, MPa. Default to 0.

    Returns:
        float: G.

    Raises:
        ValueError: Si l'essence ou la classe E n'est pas au tableau A.11.
    """
    if essence in _VISUEL:
        return _VISUEL[essence]

    if 8300 <= E <= 11700:
        return 0.42
    if 12400 <= E <= 13100:
        return 0.47
    if 13800 <= E <= 16500:
        return 0.50
    raise ValueError(f"Pas de densité au tableau A.11 pour {essence} avec E = {E} MPa.")


def G_du_bois_classe_mecaniquement(groupe_d_essences: str, E: float) -> float:
    """
    Tableau A.11, note * (p. 330) : densité moyenne du bois anhydre, G, du bois MSR ou MEL.

    « Pour les essences de bois de charpente classés mécaniquement par résistance (MSR) ou évalués par
    machine (MEL) autres que É-P-S, utiliser les valeurs du bois de charpente classé visuellement. »

    Args:
        groupe_d_essences (str): Groupe d'essences : "df", "hf", "spf" ou "ns".
        E (float): Module d'élasticité de la classe MSR ou MEL, MPa (sert à l'É-P-S seulement).

    Returns:
        float: G.

    Raises:
        ValueError: Si le groupe d'essences est inconnu, ou si la classe E de l'É-P-S n'est pas au tableau.
    """
    if groupe_d_essences not in _VISUEL:
        raise ValueError(f"Groupe d'essences inconnu au tableau A.11 : {groupe_d_essences!r}.")
    if groupe_d_essences == "spf":
        return G("courant", E)  # colonne « Classes E du MSR (ou MEL) de É-P-S »
    return G(groupe_d_essences)
