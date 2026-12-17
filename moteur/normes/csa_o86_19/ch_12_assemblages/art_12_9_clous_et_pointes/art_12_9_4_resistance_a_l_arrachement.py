"""
CSA O86:19 - 12.9.4 Résistance à l'arrachement (p. 259 et 260).

    12.9.4.1 Durée d'application de charge : arrachement permis seulement pour les charges de durée
             d'application courte
    12.9.4.2 Arrachement de la face d'un élément : P_rw = phi Y_w L_p n_F J_A J_B, phi = 0,6,
             Y_w = y_w (K_SF K_T), y_w = 16,4 d_F^0,82 G^2,2 J_x
    12.9.4.3 Arrachement de fil de bout : clous et pointes plantés en bout, parallèlement au fil,
             jamais aptes à résister à l'arrachement

Fonctions simples seulement (une équation ou un coefficient chacune). La vérification d'un assemblage
(trace, note de calcul et figure) viendra avec l'onglet des clous de la page.

Symboles (12.9.4.2) : P_rw = résistance à l'arrachement pondérée ; Y_w et y_w = résistances à
l'arrachement par millimètre de pénétration ; L_p = profondeur de pénétration dans l'élément côté
pointe ; d_F = diamètre de l'attache (3.2) ; G = densité relative moyenne (tableau A.11) ; n_F = nombre
d'attaches (3.2) ; J_x, J_A et J_B = coefficients définis à 12.9.4.2.

Erreur de traduction (version française, p. 259) : y_w et L_p visent « l'élément côté pointe des vis ».
La version anglaise (p. 247) dit « point-side member », sans parler de vis : il s'agit bien de l'élément
côté pointe du clou ou de la pointe (12.9 ne vise que les clous et les pointes, 12.9.1).
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    J_B,
    J_x,
)

PHI = 0.6  # 12.9.4.2 (p. 259)

# 12.9.4.1 (p. 259) : « L'emploi de clous ou de pointes chargés en arrachement ne doit être permis que
# pour les charges de durée d'application courte. » Nom de la durée du tableau 5.1 (voir K_D() de 5.3).
DUREE_PERMISE = "courte"

# J_B (coefficient relatif au rivetage des clous) a les mêmes valeurs en 12.9.4.2 qu'en 12.9.3.1 :
# 1,6 pour les clous rivetés du côté éloigné d'un assemblage à deux éléments, 1,0 sinon. La fonction de
# 12.9.3 est donc réutilisée (importée plus haut), sans recopier sa formule. J_x aussi (0,9 pour le bois
# lamellé-croisé, 1,0 sinon, comme en 12.9.3.2). Par contre, J_A n'a pas la même valeur (0,67 ici,
# 0,83 en 12.9.3.1) : il a sa propre fonction plus bas.
__all__ = ["DUREE_PERMISE", "PHI", "J_A", "J_B", "J_x", "P_rw", "Y_w", "verifier_arrachement_permis", "y_w"]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.9.4 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# FONCTIONS SIMPLES (dans l'ordre de la norme)

# --- 12.9.4.1 Durée d'application de charge et 12.9.4.3 Arrachement de fil de bout

def verifier_arrachement_permis(duree: str, clous_plantes_en_bout: bool = False) -> None:
    """
    12.9.4.1 Durée d'application de charge (p. 259) et 12.9.4.3 Arrachement de fil de bout (p. 260) :
    refuse un calcul d'arrachement que la norme ne permet pas.

    12.9.4.1 : « L'emploi de clous ou de pointes chargés en arrachement ne doit être permis que pour les
    charges de durée d'application courte. »
    12.9.4.3 : « Les clous et les pointes plantés en bout d'un élément parallèlement au fil ne doivent
    pas être considérés comme étant aptes à résister aux charges d'arrachement. »

    Args:
        duree (str): Durée d'application de la charge du tableau 5.1 : « courte », « normale » ou
            « continue ».
        clous_plantes_en_bout (bool, optional): Les clous sont plantés en bout de l'élément,
            parallèlement au fil. Default to False.

    Raises:
        ValueError: Si la durée n'est pas courte (12.9.4.1) ou si les clous sont plantés en bout
            (12.9.4.3).
    """
    if duree != DUREE_PERMISE:
        raise ValueError(
            f"12.9.4.1 : les clous et les pointes chargés en arrachement ne sont permis que pour les "
            f"charges de durée d'application courte (durée reçue : {duree!r})."
        )
    if clous_plantes_en_bout:
        raise ValueError(
            "12.9.4.3 : les clous et les pointes plantés en bout d'un élément parallèlement au fil ne "
            "résistent pas à l'arrachement."
        )


# --- 12.9.4.2 Arrachement de la face d'un élément

def y_w(d_F: float, G: float, J_x: float = 1) -> float:
    """
    12.9.4.2 Arrachement de la face d'un élément : résistance à l'arrachement prévue par millimètre de
    pénétration dans l'élément côté pointe, y_w (p. 259).

    y_w = 16,4 d_F^0,82 G^2,2 J_x

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        G (float): Densité relative moyenne de l'élément côté pointe (tableau A.11).
        J_x (float, optional): 0,9 pour le bois lamellé-croisé, 1,0 sinon (fonction J_x(), p. 260).
            Default to 1.

    Returns:
        float: y_w, N/mm.
    """
    _verifier_positif(d_F=d_F, G=G)
    return 16.4 * d_F**0.82 * G**2.2 * J_x


def Y_w(y_w: float, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.9.4.2 Arrachement de la face d'un élément : résistance à l'arrachement par millimètre de
    pénétration, corrigée, Y_w (p. 259).

    Y_w = y_w (K_SF K_T)

    K_D n'y est pas : l'arrachement n'est permis que pour les charges de durée courte (12.9.4.1) et la
    formule de la norme ne contient que K_SF et K_T.

    Args:
        y_w (float): Résistance à l'arrachement prévue par millimètre de pénétration, N/mm (fonction
            y_w()).
        K_SF (float, optional): Coefficient de conditions d'utilisation (12.2.1.7.2). Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: Y_w, N/mm.
    """
    return y_w * (K_SF * K_T)


def J_A(clouage_en_biais: bool = False) -> float:
    """
    12.9.4.2 Arrachement de la face d'un élément : coefficient relatif au clouage en biais, J_A
    (p. 260).

    J_A = 0,67 « pour les clous plantés en biais » ; 1,00 « pour les cas autres que le clouage en
    biais ».

    Attention : en résistance latérale, J_A vaut 0,83 (12.9.3.1, fonction J_A() de
    art_12_9_3_resistance_laterale.py). Même symbole, autre valeur selon l'article.

    Args:
        clouage_en_biais (bool, optional): Clous plantés en biais. Default to False.

    Returns:
        float: J_A.
    """
    return 0.67 if clouage_en_biais else 1.00


def P_rw(Y_w: float, L_p: float, n_F: int, J_A: float = 1, J_B: float = 1) -> float:
    """
    12.9.4.2 Arrachement de la face d'un élément : résistance à l'arrachement pondérée d'un assemblage
    réalisé au moyen de clous et de pointes insérés dans la face, P_rw (p. 259).

    P_rw = phi Y_w L_p n_F J_A J_B, phi = 0,6

    P_rw « doit être égale ou supérieure à l'effet des charges pondérées » : elle est comparée à la
    charge pondérée en arrachement.

    Args:
        Y_w (float): Résistance à l'arrachement par millimètre de pénétration, N/mm (fonction Y_w()).
        L_p (float): Profondeur de pénétration dans l'élément côté pointe, mm.
        n_F (int): Nombre d'attaches dans l'assemblage.
        J_A (float, optional): Coefficient relatif au clouage en biais (fonction J_A() de cet
            article : 0,67 ou 1,00). Default to 1.
        J_B (float, optional): Coefficient relatif au rivetage des clous (fonction J_B() : 1,6 ou
            1,0). Default to 1.

    Returns:
        float: P_rw, N.
    """
    _verifier_positif(L_p=L_p, n_F=n_F)
    return PHI * Y_w * L_p * n_F * J_A * J_B
