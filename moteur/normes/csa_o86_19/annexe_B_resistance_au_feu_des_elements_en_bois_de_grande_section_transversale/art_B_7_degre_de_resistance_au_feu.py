"""
CSA O86:19 - B.7 Degré de résistance au feu (annexe B, informative, p. 351).

« Un degré de résistance au feu doit être attribué à un élément structural pour une durée d'exposition
si la résistance structurale effective de l'élément, pour cette exposition au feu, est supérieure aux
effets des charges spécifiées dues à la gravité. »
(« A fire-resistance rating shall be assigned to a structural member for an exposure duration if the
effective structural resistance of the member, for that fire exposure, is greater than the effects of the
specified gravity loads. »)

Deux différences avec 5.1.2 (états limites ultimes) :
- la comparaison se fait avec les charges **spécifiées** (non pondérées) dues à la gravité, pas avec les
  charges pondérées. La norme ne leur donne pas de symbole : la vérification n'en affiche pas (PR #87) ;
- la résistance doit être **supérieure** (« greater than ») : à égalité (ratio = 1,00), le degré de
  résistance au feu n'est pas attribué. 5.1.2 accepte l'égalité (« ne dépasse pas »).
"""

from moteur.commun.resultat import Verification

ARTICLE = "B.7"


def verifier_degre_de_resistance_au_feu(
    charge_specifiee: float,
    resistance: float,
    symbole_resistance: str = "",
    unite: str = "",
    grandeur: str | None = None,
) -> Verification:
    """
    B.7 Degré de résistance au feu : la résistance structurale effective doit être supérieure à la
    charge spécifiée due à la gravité.

    Args:
        charge_specifiee (float): Charge (ou moment) due aux charges spécifiées dues à la gravité, non
            pondérée (>= 0, calculs de base en valeurs positives seulement). Pas de symbole dans la norme.
        resistance (float): Résistance de la section effective (B.6.3), dans la même unité.
        symbole_resistance (str, optional): Symbole de la résistance en LaTeX (ex. "M_r").
        unite (str, optional): Unité métrique commune (ex. "kN·m").
        grandeur (str | None, optional): Grandeur pour l'affichage en impérial.

    Returns:
        Verification: Ratio charge spécifiée / résistance ; respecte = True seulement si la résistance
            est strictement supérieure (ratio < 1,00).

    Raises:
        ValueError: Si la charge spécifiée est négative.
    """
    if charge_specifiee < 0:
        raise ValueError("La charge spécifiée doit être positive ou nulle (calculs de base, B.7).")

    if resistance <= 0:
        # Aucune résistance effective : le degré de résistance au feu ne peut pas être attribué
        ratio = float("inf")
        respecte = False
    else:
        ratio = charge_specifiee / resistance
        # « supérieure à » : l'égalité (ratio = 1,00) n'attribue pas le degré de résistance au feu
        respecte = resistance > charge_specifiee

    return Verification(
        article=ARTICLE,
        symbole_charge="",  # charge spécifiée : pas de symbole dans la norme (PR #87)
        charge=charge_specifiee,
        symbole_resistance=symbole_resistance,
        resistance=resistance,
        ratio=ratio,
        respecte=respecte,
        unite=unite,
        grandeur=grandeur,
        nom_charge="Charge spécifiée",
    )
