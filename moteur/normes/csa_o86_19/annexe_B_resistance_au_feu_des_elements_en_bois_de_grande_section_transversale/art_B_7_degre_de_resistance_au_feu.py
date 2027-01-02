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

from collections.abc import Callable
from dataclasses import dataclass

from moteur.commun.resultat import Resultat, Verification
from moteur.commun.resume import texte_de_la_duree

ARTICLE = "B.7"
# Durée où la recherche s'arrête, min. Ce n'est pas une limite de la norme : aucune pièce courante n'en approche et une
# durée coupée ici est plus courte que la vraie (prudent).
DUREE_MAXIMALE_CHERCHEE = 240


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


@dataclass(frozen=True)
class DegreDeResistanceAuFeu:
    """
    Degré de résistance au feu trouvé par degre_de_resistance_au_feu().

    Args:
        duree (int): Plus longue durée d'exposition permise, min (arrondie à la minute inférieure). 0 : aucune.
        trace (Resultat | None): Trace du calcul à cette durée. duree = 0 : trace du calcul à 1 min, qui montre l'échec, ou
            None si le moteur refuse le calcul dès 1 min.
        limite (str): Ce qui arrête le calcul à la minute suivante (phrase complète).
    """

    duree: int
    trace: Resultat | None
    limite: str


def degre_de_resistance_au_feu(verifier_a_la_duree: Callable[[int], Resultat]) -> DegreDeResistanceAuFeu:
    """
    B.1.3 et B.7 Degré de résistance au feu : la plus longue durée d'exposition pour laquelle la résistance de la
    section effective est supérieure à la charge.

    B.1.3 (p. 344) : « Un élément structural offre un degré de résistance au feu pour une durée d'exposition au feu si la
    résistance structurale réduite de l'élément, après le temps d'exposition spécifié, est supérieure aux effets des
    charges spécifiées. »

    La norme vérifie une durée donnée ; ici, on cherche la durée. Le calcul est refait minute par minute à partir de 1 min
    et s'arrête à la **première** minute qui ne passe pas : jamais de durée trouvée au-delà d'un échec. Une minute où le
    moteur refuse le calcul (section effective de moins de 70 mm, tableau B.2 ; d/b trop grand, 6.5.3.2 ; C_C > 50,
    6.5.5.2.2) ne passe pas non plus.

    Args:
        verifier_a_la_duree (Callable[[int], Resultat]): Vérification au feu (B.6.3) à une durée en min, avec la
            charge spécifiée D + L (ex. verifier_flexion_au_feu()). Sert pour tout produit de l'annexe B (bois de sciage, puis bois
            lamellé-collé et lamellé-croisé).

    Returns:
        DegreDeResistanceAuFeu: Durée, trace à cette durée et ce qui la limite.

    Raises:
        ValueError: Si la vérification est faite sans charge : sans elle, aucune durée n'a de sens.
    """
    duree, trace, limite = 0, None, f"la recherche s'arrête à {texte_de_la_duree(DUREE_MAXIMALE_CHERCHEE)}."
    for t in range(1, DUREE_MAXIMALE_CHERCHEE + 1):
        try:
            suivante = verifier_a_la_duree(t)
        except ValueError as refus:
            limite = str(refus)
            break
        if suivante.verification is None:
            raise ValueError("Une charge est requise pour trouver le degré de résistance au feu (B.7).")
        if not suivante.verification.respecte:
            limite = "la résistance de la section effective n'est plus supérieure à la charge (B.7)."
            if trace is None:
                trace = suivante  # échec dès la première minute : gardé, pour paraître dans le résumé et dans la note
            break
        duree, trace = t, suivante
    if trace is not None:
        trace.duree_de_resistance_au_feu = duree
        trace.titre += f" ({texte_de_la_duree(duree)})"
        trace.ajouter_note(
            "Aucun degré de résistance au feu : après 1 min, la résistance n'est pas supérieure à la charge (B.7)."
            if not duree else f"Degré de résistance au feu : {texte_de_la_duree(duree)} (B.1.3 et B.7), plus longue durée permise, à la minute "
            f"inférieure. À la minute suivante : {limite}"
        )
    return DegreDeResistanceAuFeu(duree, trace, limite)
