"""
Logique de l'application de bureau de la calculatrice d'unités, sans fenêtre (testée seule, sans Tkinter).

Le calcul et les textes du résultat viennent du moteur (moteur.commun.calculatrice : calculer() et
textes_du_resultat()), les mêmes que la page Streamlit : l'application de bureau ne refait aucun calcul.
Ce module garde seulement l'historique des calculs de la séance et prépare les textes de la fenêtre
(bureau/calculatrice_unites.py).
"""

from dataclasses import dataclass, field

from moteur.commun.calculatrice import CHIFFRES_PAR_DEFAUT, Calcul, calculer, textes_du_resultat

# Nombre de calculs gardés dans l'historique (les plus récents d'abord), comme la page Streamlit
TAILLE_DE_L_HISTORIQUE = 20


def valeur_a_copier(principal: str) -> str:
    """
    Nombre seul du résultat principal, pour le coller ailleurs (ex. un tableur ou un logiciel de calcul).

    Le résultat principal est écrit « nombre unité » (ex. « 0.122 m² ») ou « nombre » pour un résultat
    sans unité (ex. « 12.0 ») : le nombre ne contient jamais d'espace (moteur.commun.nombres.cs), donc
    il est tout ce qui précède la première espace.

    Args:
        principal (str): Résultat principal, tel que donné par textes_du_resultat() (ex. « 0.122 m² »).

    Returns:
        str: Nombre seul (ex. « 0.122 »).
    """
    return principal.split(" ", 1)[0]


@dataclass
class Historique:
    """
    Calculs réussis de la séance, les plus récents d'abord.

    On garde le Calcul (valeur en unités de base), pas le texte formaté, pour réafficher tout
    l'historique quand le nombre de chiffres significatifs change, sans refaire les calculs.

    Args:
        calculs (list[tuple[str, Calcul]]): (expression entrée, Calcul), les plus récents d'abord.
    """

    calculs: list[tuple[str, Calcul]] = field(default_factory=list)

    def calculer(self, expression: str) -> Calcul:
        """
        Calcule une expression (moteur.commun.calculatrice.calculer) et l'ajoute au début de l'historique.

        Une expression déjà dans l'historique est déplacée au début plutôt que répétée (on reprend
        souvent le même calcul). L'historique garde au plus TAILLE_DE_L_HISTORIQUE (20) calculs.

        Args:
            expression (str): Texte entré (ex. « 8" x 600 mm en m² »).

        Returns:
            Calcul: Résultat du moteur.

        Raises:
            ValueError: Si le texte est vide ou si le moteur ne peut pas le calculer (le message donne la
                raison en quelques mots, ex. « addition d'unités incompatibles »). L'historique ne
                change pas.
        """
        texte = expression.strip()
        if not texte:
            raise ValueError("valeur vide")
        calcul = calculer(texte)  # lève ValueError si le texte est illisible : rien n'est ajouté
        self.calculs = [(t, c) for t, c in self.calculs if t != texte]
        self.calculs.insert(0, (texte, calcul))
        del self.calculs[TAILLE_DE_L_HISTORIQUE:]
        return calcul

    def lignes(self, chiffres: int = CHIFFRES_PAR_DEFAUT) -> list[str]:
        """
        Une ligne par calcul de l'historique, pour la liste de la fenêtre (ex. « 5 kN * 2 m = 10.0 kN·m »).

        Args:
            chiffres (int, optional): Chiffres significatifs. Default to CHIFFRES_PAR_DEFAUT (3).

        Returns:
            list[str]: « expression = résultat principal », les plus récents d'abord.
        """
        return [f"{texte} = {textes_du_resultat(calcul, chiffres)[0]}" for texte, calcul in self.calculs]

    def expression(self, position: int) -> str:
        """
        Expression entrée d'un calcul de l'historique, pour la reprendre dans le champ de saisie.

        Args:
            position (int): Position dans l'historique (0 = le plus récent).

        Returns:
            str: Expression telle qu'elle a été entrée (sans espaces au début ni à la fin).
        """
        return self.calculs[position][0]

    def effacer(self) -> None:
        """Vide l'historique."""
        self.calculs.clear()
