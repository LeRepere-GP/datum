"""
CSA O86:19 - 5.4.2 Flèche élastique (p. 44).

« La flèche élastique des éléments de charpente soumis à des combinaisons de charges, dans le calcul aux
états limites de tenue en service, ne doit pas dépasser 1/180 de la portée. Dans le cas des éléments qui
présentent une contreflèche au moins égale à la flèche due aux charges permanentes, la flèche
supplémentaire due aux surcharges et aux charges dues à la neige et au vent ne doit pas dépasser
1/180 de la portée. La flèche due aux combinaisons de charges qui servent au calcul des états limites de
tenue en service doit être limitée afin d'éviter l'endommagement des éléments structuraux ou des
éléments non structuraux y étant attachés. »
(« The elastic deflection of structural members under the load combinations for serviceability limit
states shall not exceed 1/180 of the span. [...] »)

La portée a le symbole ℓ à 3.2 (« ℓ = portée, mm », p. 37). En Python, ℓ est lu comme la lettre l
(normalisation Unicode NFKC) : le code l'écrit donc `l_portee` (réponse de l'utilisateur, 28 novembre
2026, PR #119) ; l'affichage garde ℓ.

La flèche elle-même n'est pas calculée ici (pas de formule dans la norme) : elle vient de l'analyse de
l'ingénieur, qui l'entre (réponse de l'utilisateur, 28 novembre 2026, PR #119). La flèche n'a pas de
symbole à 5.4.2 (Δ est défini seulement dans 5.4.4) : elle n'en a pas ici (règle de la PR #87). La note de 5.4.2 renvoie à A.5.4.2 (systèmes à ossature en bois).
"""

import math

# cs() : même nombre de chiffres significatifs que les autres calculs affichés (PR #55)
from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat, Verification
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME

EDITION = "csa_o86_19"
FRACTION_DE_LA_PORTEE = 180  # 5.4.2 : flèche <= 1/180 de la portée
# Description de l'étape de la limite (sans symbole dans la norme) : le Résumé s'en sert pour la retrouver
DESCRIPTION_DE_LA_LIMITE = "Flèche élastique maximale"
# 3e phrase de 5.4.2 : exigence sans valeur chiffrée, que Datum ne peut pas vérifier (page et note PDF)
NOTE_DES_ELEMENTS_ATTACHES = (
    "5.4.2 : la flèche doit aussi être limitée pour éviter l'endommagement des éléments structuraux ou non structuraux "
    "attachés (ex. plafond de plâtre). Non vérifié : la norme ne donne pas de valeur."
)


def fleche_elastique_maximale(l_portee: float) -> float:
    """
    5.4.2 Flèche élastique maximale sous les combinaisons de charges de tenue en service : ℓ / 180.

    La même limite s'applique à la flèche supplémentaire (surcharges, neige et vent) d'un élément dont
    la contreflèche est au moins égale à la flèche due aux charges permanentes.

    Args:
        l_portee (float): ℓ, portée, mm (3.2).

    Returns:
        float: Flèche élastique maximale, mm.

    Raises:
        ValueError: Si la portée n'est pas positive.
    """
    if l_portee <= 0:
        raise ValueError("La portée ℓ doit être positive (5.4.2).")
    return l_portee / FRACTION_DE_LA_PORTEE


def verifier_fleche_contre_la_limite(
    fleche: float, fleche_maximale: float, article: str, limite: str
) -> Verification:
    """
    5.4.2 et 5.4.3 La flèche élastique ne doit pas dépasser la limite (« ne doit pas dépasser »).

    Ratio = flèche / flèche maximale ; un ratio exactement égal à 1,00 respecte la limite. Ce n'est pas un
    état limite ultime (5.1.2) : la flèche n'est pas une charge pondérée, d'où cette fonction séparée.

    Args:
        fleche (float): Flèche élastique entrée par l'ingénieur, mm (>= 0).
        fleche_maximale (float): ℓ / 180 (5.4.2) ou ℓ / 360 (5.4.3), mm.
        article (str): "5.4.2" ou "5.4.3".
        limite (str): ℓ / 180 ou ℓ / 360, en LaTeX, affichée à la place du symbole d'une
            résistance (la norme n'en donne pas). Ce n'est pas un nouveau symbole : c'est le calcul lui-même.

    Returns:
        Verification: Ratio et état (respecté ou dépassé), en mm.

    Raises:
        ValueError: Si la flèche est négative.
    """
    if fleche < 0:
        raise ValueError(f"La flèche doit être positive ou nulle (calculs de base, {article}).")
    ratio = fleche / fleche_maximale
    # Égalité à l'arrondi de l'ordinateur près : 2.2 po pour 33 pi / 180 = 2.2 po donne 1.0000000000000002 après la
    # conversion en mm, alors que la flèche ne dépasse pas la limite
    respecte = ratio <= 1 or math.isclose(ratio, 1, rel_tol=1e-9)
    return Verification(
        article=article, symbole_charge="", charge=fleche, symbole_resistance=limite, resistance=fleche_maximale,
        ratio=ratio, respecte=respecte, unite="mm", grandeur="dimension",
        nom_charge="Flèche",  # pas de symbole à 5.4.2 ni à 5.4.3 : son nom est affiché (Résumé, note PDF)
    )


@enregistrer(EDITION, "5.4.2", "Flèche élastique")
def verifier_fleche_elastique(l_portee: float, fleche: float | None = None, contrefleche: bool = False) -> Resultat:
    """
    5.4.2 Flèche élastique sous les combinaisons de charges de tenue en service : flèche <= ℓ / 180.

    La flèche vient de l'analyse de l'ingénieur (pas de formule de flèche dans la norme).

    Args:
        l_portee (float): ℓ, portée, mm (3.2). Affichage : ℓ.
        fleche (float | None, optional): Flèche élastique sous les combinaisons de charges de tenue en
            service, mm. Avec contrefleche=True : seulement la flèche supplémentaire due aux surcharges, à la
            neige et au vent, mm. None : pas encore entrée, la trace donne seulement la limite.
        contrefleche (bool, optional): True si la contreflèche est au moins égale à la flèche due aux charges
            permanentes (2e phrase de 5.4.2). La limite reste ℓ / 180 ; seule la flèche à entrer change.
            Default to False.

    Returns:
        Resultat: Trace : ℓ / 180, puis la flèche comparée à cette limite (en mm), si elle est donnée.

    Raises:
        ValueError: Si la portée n'est pas positive ou si la flèche est négative.
    """
    r = Resultat(NORME, "5.4.2", "Flèche élastique")
    r.ajouter_donnee(Donnee(r"\ell", "Portée", l_portee, "mm", "longueur"))
    if fleche is not None:
        description = (
            "Flèche supplémentaire (surcharges, neige et vent)" if contrefleche
            else "Flèche élastique (combinaisons de charges de tenue en service)"
        )
        r.ajouter_donnee(Donnee(
            "", description, dimension_sans_arrondi_au_mm(fleche),  # pas de symbole à 5.4.2 ; 10.5 mm, pas « 10 mm »
        ))
    maximale = r.ajouter_etape(Etape(
        "5.4.2", DESCRIPTION_DE_LA_LIMITE, "", r"\ell / 180", rf"{cs(l_portee)} / 180",
        fleche_elastique_maximale(l_portee), "mm", "dimension",
    ))
    if fleche is not None:
        r.verification = verifier_fleche_contre_la_limite(fleche, maximale, "5.4.2", r"\ell / 180")
    r.ajouter_note(NOTE_DES_ELEMENTS_ATTACHES)
    if contrefleche:
        r.ajouter_note(
            "5.4.2 : contreflèche au moins égale à la flèche due aux charges permanentes ; la flèche vérifiée est la "
            "flèche supplémentaire due aux surcharges et aux charges dues à la neige et au vent."
        )
    return r
