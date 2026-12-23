"""
Couleurs de la calculatrice de bureau, en clair et en sombre (style « doux » de la maquette « Clous en
style doux », approuvée par Gabriel) : presque une seule teinte et un seul accent, l'orange de Datum.

Les champs, les boutons et les cartes ont la même couleur que la fenêtre : ce sont les ombres
(bureau/relief.py) et un mince contour qui les font ressortir. Le rouge est réservé aux erreurs. Aucune
fenêtre ici (testé seul, sans Tkinter).
"""

from collections.abc import Callable

from bureau.animation import melanger

# Rôle de chaque couleur. Contraste du texte, de l'accent et de l'erreur sur le fond : au moins 4.5
# (norme WCAG, texte normal), vérifié dans tests/bureau/test_theme.py.
COULEURS = {
    "clair": {
        "fond": "#ECE8DF",  # sable de la marque, un peu plus foncé pour que la lumière ressorte
        "texte": "#2B2B2B",
        "secondaire": "#5C584F",  # conversions, aide, raccourcis
        "lumiere": "#FFFDF8",  # côté éclairé des reliefs
        "ombre": "#C9C3B5",  # côté ombragé des reliefs
        "contour": "#D3CDBF",
        "accent": "#985600",  # orange brûlé de la marque (#9E5A00), un peu plus foncé pour rester lisible
        "erreur": "#B3201A",
    },
    "sombre": {
        "fond": "#232322",
        "texte": "#F4F1EA",
        "secondaire": "#B3AD9F",
        "lumiere": "#30302E",
        "ombre": "#131312",
        "contour": "#3D3C39",
        "accent": "#E39A3B",
        "erreur": "#F2766B",
    },
}


class Theme:
    """
    Couleurs affichées en ce moment. Pendant le passage du clair au sombre, elles sont entre les deux
    thèmes ; chaque élément inscrit par suivre() se recolore alors en même temps que les autres.

    Args:
        nom (str): Thème de départ, « clair » ou « sombre ».
    """

    def __init__(self, nom: str):
        self.nom = nom
        self._couleurs = dict(COULEURS[nom])
        self._abonnes: list[Callable[[], None]] = []

    def __getitem__(self, role: str) -> str:
        """Couleur actuelle d'un rôle (ex. theme["accent"]), « #RRGGBB »."""
        return self._couleurs[role]

    def entre(self, role_de_depart: str, role_d_arrivee: str, t: float) -> str:
        """Couleur entre deux rôles : t = 0 donne le premier et t = 1, le second."""
        return melanger(self[role_de_depart], self[role_d_arrivee], t)

    def suivre(self, recolorer: Callable[[], None]) -> None:
        """
        Inscrit un élément : recolorer() est appelée tout de suite, puis à chaque changement de couleurs.

        Args:
            recolorer (Callable[[], None]): Applique les couleurs actuelles à l'élément.
        """
        self._abonnes.append(recolorer)
        recolorer()

    def changer(self, nom: str) -> Callable[[float], None]:
        """
        Commence le passage vers un autre thème.

        Args:
            nom (str): « clair » ou « sombre ».

        Returns:
            Callable[[float], None]: Étape du fondu : recolore tout selon l'avancement, de 0 à 1.
        """
        self.nom = nom
        depart, arrivee = dict(self._couleurs), COULEURS[nom]

        def etape(t: float) -> None:
            self._couleurs = {role: melanger(depart[role], arrivee[role], t) for role in arrivee}
            for recolorer in self._abonnes:
                recolorer()

        return etape
