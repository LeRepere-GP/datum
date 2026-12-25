"""
CSA O86:19 - 12.11.2 Configuration des assemblages (p. 262).

    12.11.2.1 Avant-trous : tableau 12.28
    12.11.2.2 Disposition des vis à bois sur la face : « L'espacement minimum des attaches [...] doit être
              conforme à l'article 12.9.2.1 »
    12.11.2.3 Disposition des vis à bois dans la rive d'un panneau en bois lamellé-croisé : conforme à
              12.9.2.3
    12.11.2.4 Profondeur de pénétration et épaisseur des éléments : figure 12.17 (p. 256), la même que
              pour les clous (12.9.2.2)

Les fonctions de 12.11.2.2 à 12.11.2.4 sont donc celles de 12.9.2, importées sans recopier leurs valeurs
(tableau 12.25 et figure 12.17). d_F est alors celui de la vis (tableau 12.27).

Symboles (12.11.2.1) : d_S = diamètre de la tige ; d_R = diamètre intérieur de la partie filetée ;
G = densité relative moyenne (tableau A.11).
"""

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    epaisseur_minimale_element_central,
    epaisseur_minimale_element_cote_tete,
    espacements_minimaux_dans_la_rive_bois_lamelle_croise,
    espacements_minimaux_sur_la_face,
    penetration_minimale_element_cote_pointe,
)

__all__ = [
    "avant_trou_arrachement",
    "avant_trou_charge_laterale",
    "avant_trous_exiges",
    "epaisseur_minimale_element_central",
    "epaisseur_minimale_element_cote_tete",
    "espacements_minimaux_dans_la_rive_bois_lamelle_croise",
    "espacements_minimaux_sur_la_face",
    "penetration_minimale_element_cote_pointe",
]


def avant_trous_exiges(G: float) -> bool:
    """
    12.11.2.1 Avant-trous : dit si la norme exige des avant-trous (p. 262).

    « Des avant-trous de profondeur au moins égale à la longueur de la partie filetée de la tige des vis
    doivent être prévus pour les assemblages à vis à bois à moins que la densité des éléments en bois
    soit inférieure à 0,50. »

    Args:
        G (float): Densité relative moyenne des éléments en bois (tableau A.11).

    Returns:
        bool: True si G >= 0,50.
    """
    if not G > 0:
        raise ValueError(f"12.11.2.1 : G doit être plus grand que 0 (valeur reçue : {G:g}).")
    return G >= 0.50


def _diametre_du_tableau_12_28(diametre: float, symbole: str, G: float, jusqu_a_0_6: float,
                               au_dela: float) -> float | None:
    """Une ligne du tableau 12.28 : facteur selon G (0,5 <= G <= 0,6 ou G > 0,6) fois le diamètre, mm."""
    if not diametre > 0:
        raise ValueError(f"12.11.2.1 : {symbole} doit être plus grand que 0 (valeur reçue : {diametre:g}).")
    if not avant_trous_exiges(G):
        return None  # G < 0,50 : le tableau 12.28 ne donne aucun diamètre
    return (jusqu_a_0_6 if G <= 0.6 else au_dela) * diametre


def avant_trou_charge_laterale(d_S: float, G: float) -> float | None:
    """
    Tableau 12.28 Exigences relatives au diamètre des avant-trous, charge latérale (p. 262).

    0,85 d_S si 0,5 <= G <= 0,6 ; d_S si G > 0,6.

    Args:
        d_S (float): Diamètre de la tige de la vis, mm.
        G (float): Densité relative moyenne de l'élément en bois (tableau A.11).

    Returns:
        float | None: Diamètre de l'avant-trou, mm ; None si aucun avant-trou n'est exigé (G < 0,50).
    """
    return _diametre_du_tableau_12_28(d_S, "d_S", G, jusqu_a_0_6=0.85, au_dela=1.0)


def avant_trou_arrachement(d_R: float, G: float) -> float | None:
    """
    Tableau 12.28 Exigences relatives au diamètre des avant-trous, charge d'arrachement (p. 262).

    0,7 d_R si 0,5 <= G <= 0,6 ; 0,9 d_R si G > 0,6.

    Args:
        d_R (float): Diamètre intérieur de la partie filetée de la vis, mm.
        G (float): Densité relative moyenne de l'élément en bois (tableau A.11).

    Returns:
        float | None: Diamètre de l'avant-trou, mm ; None si aucun avant-trou n'est exigé (G < 0,50).
    """
    return _diametre_du_tableau_12_28(d_R, "d_R", G, jusqu_a_0_6=0.7, au_dela=0.9)
