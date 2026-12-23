"""
Couleurs de la calculatrice de bureau (style « doux » de la maquette « Clous en style doux », approuvée par
Gabriel ; affichage sombre seulement, à sa demande) : presque une seule teinte et un seul accent, l'orange
de Datum.

Les champs, les boutons et les cartes ont la même couleur que la fenêtre : ce sont les ombres
(bureau/relief.py) et un mince contour qui les font ressortir. Le rouge est réservé aux erreurs.
"""

from bureau.animation import melanger

# Rôle de chaque couleur. Contraste du texte, de l'accent et de l'erreur sur le fond : au moins 4.5
# (norme WCAG, texte normal), vérifié dans tests/bureau/test_couleurs.py.
COULEURS = {
    "fond": "#232322",
    "texte": "#F4F1EA",  # sable de la marque
    "secondaire": "#B3AD9F",  # conversions, aide, raccourcis
    "lumiere": "#30302E",  # côté éclairé des reliefs
    "ombre": "#131312",  # côté ombragé des reliefs
    "contour": "#3D3C39",
    "accent": "#E39A3B",  # orange de la marque, éclairci pour être lisible sur un fond sombre
    "erreur": "#F2766B",
}


def entre(role_de_depart: str, role_d_arrivee: str, t: float) -> str:
    """
    Couleur entre deux rôles, pour un fondu ou une teinte atténuée.

    Args:
        role_de_depart (str): Rôle à t = 0 (ex. « fond »).
        role_d_arrivee (str): Rôle à t = 1 (ex. « texte »).
        t (float): Avancement, de 0 à 1.

    Returns:
        str: Couleur « #rrggbb ».
    """
    return melanger(COULEURS[role_de_depart], COULEURS[role_d_arrivee], t)
