"""
CSA O86:19 - A.6.5.9 Flexion et compression combinées (annexe A, informative, p. 309 et 310 ; anglais
p. 294).

« Les éléments soumis à la fois à la flexion et à la compression peuvent aussi être calculés au moyen de
l'équation d'interaction suivante : »

    (P_f / P_r)² + [M_f + P_f Δ_L (1 / (1 - P_f / P_E))] / M_r <= 1

où
    P_f = charge de compression axiale pondérée, N
    P_r = résistance pondérée à la compression parallèle au fil, calculée selon l'article 6.5.5, N
    M_f = moment de flexion pondéré, N·mm
    Δ_L = flèche latérale, calculée pour les combinaisons de charges relatives aux conditions d'utilisation
    P_E = charge critique (de flambage) d'Euler dans le plan du moment appliqué
        = π² E_05 K_SE K_T I / L_e², avec L_e = K_e L (K_e : tableau A.4)
    M_r = résistance pondérée au moment de flexion, calculée selon l'article 6.5.3, N·mm

Texte anglais : « Members subject to combined bending and compressive loads may be designed using the
alternative interaction equation [...] Δ_L = lateral deflection calculated using serviceability load
combinations ».

Différence avec 6.5.9 : le facteur d'amplification 1 / (1 - P_f / P_E) s'applique seulement au moment
additionnel P_f Δ_L (effet P-delta de la flèche latérale) et non à M_f.

Décisions de l'utilisateur (issue #124, 30 novembre 2026) : A.6.5.9 est offert **en option**, à côté de
6.5.9. La flèche latérale Δ_L est **entrée par l'ingénieur** (la norme ne donne pas de formule de flèche).
P_E, P_r et M_r suivent les mêmes décisions que 6.5.9 (voir
art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees.py).
"""

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (  # noqa: E501
    ajouter_les_donnees_et_P_E,
    verification_de_l_equation_d_interaction,
    verification_P_f_atteint_P_E,
)

EDITION = "csa_o86_19"


# FONCTION SIMPLE
def equation_d_interaction_detaillee(
    P_f: float, P_r: float, M_f: float, M_r: float, P_E: float, Delta_L: float
) -> float:
    """
    A.6.5.9 Équation d'interaction détaillée, flexion et compression combinées (p. 309).

    (P_f / P_r)² + [M_f + P_f Δ_L (1 / (1 - P_f / P_E))] / M_r <= 1

    Retourne le membre de gauche de l'équation : l'élément est conforme si la valeur est <= 1.

    Args:
        P_f (float): Charge de compression axiale pondérée, N.
        P_r (float): Résistance pondérée à la compression parallèle au fil (6.5.5), N.
        M_f (float): Moment de flexion pondéré, N·mm.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.
        P_E (float): Charge critique d'Euler dans le plan du moment appliqué, N (voir P_E() de 6.5.9).
        Delta_L (float): Δ_L, flèche latérale sous les combinaisons de charges de tenue en service, mm.

    Returns:
        float: Valeur du membre de gauche, sans unité (conforme si <= 1).

    Raises:
        ValueError: Si P_f, M_f ou Δ_L est négative, si P_r, M_r ou P_E n'est pas positive, ou si
            P_f >= P_E.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md) ; une valeur nulle est permise
    # (ex. Δ_L = 0 mm : aucun moment additionnel ; M_f = 0 N·mm : seulement la flèche latérale).
    if P_f < 0 or M_f < 0 or Delta_L < 0:
        raise ValueError("P_f, M_f et Δ_L ne doivent pas être négatives (A.6.5.9).")
    # Les résistances et P_E sont aux dénominateurs : elles doivent être positives
    if P_r <= 0 or M_r <= 0 or P_E <= 0:
        raise ValueError("P_r, M_r et P_E doivent être positives (A.6.5.9).")
    # Comme en 6.5.9 : si P_f >= P_E, l'amplification serait infinie ou négative (faussement favorable)
    if P_f >= P_E:
        raise ValueError("P_f doit être inférieure à P_E, sinon l'élément flambe (A.6.5.9).")

    terme_de_compression = (P_f / P_r) ** 2
    coefficient_d_amplification = 1 / (1 - P_f / P_E)
    # Moment additionnel dû à la flèche latérale (N x mm = N·mm), amplifié ; M_f n'est pas amplifié
    moment_additionnel = P_f * Delta_L * coefficient_d_amplification
    terme_de_flexion = (M_f + moment_additionnel) / M_r
    return terme_de_compression + terme_de_flexion


# VÉRIFICATION
@enregistrer(EDITION, "A.6.5.9", "Flexion et compression combinées (équation détaillée)")
def verifier_flexion_et_compression_detaillee(
    b: float,
    d: float,
    axe: str,
    L: float,
    K_e: float,
    E_05: float,
    P_f: float,
    P_r: float,
    M_f: float,
    M_r: float,
    Delta_L: float,
    K_SE: float = 1,
    K_T: float = 1,
    plis: int = 1,
    source_E_05: str = "Tableaux 6.4 à 6.9",
    source_K_e: str = "Tableau A.4",
    assemblage: str | None = None,
) -> Resultat:
    """
    A.6.5.9 Flexion et compression combinées, équation détaillée avec la flèche latérale Δ_L (option).

    Mêmes données et même P_E que 6.5.9 (ajouter_les_donnees_et_P_E()), plus Δ_L entrée par l'ingénieur.
    Si P_f >= P_E : non conforme, sans ratio, comme 6.5.9 (décision 4 de l'issue #124).

    Args:
        b, d, axe, L, K_e, E_05, K_SE, K_T, plis, source_E_05, source_K_e, assemblage: Voir
            verifier_flexion_et_compression() de 6.5.9.
        P_f (float): Charge de compression axiale pondérée, kN.
        P_r (float): Résistance pondérée à la compression parallèle au fil (6.5.5), N.
        M_f (float): Moment de flexion pondéré, kN·m.
        M_r (float): Résistance pondérée au moment de flexion (6.5.3), N·mm.
        Delta_L (float): Δ_L, flèche latérale sous les combinaisons de charges de tenue en service, mm
            (entrée par l'ingénieur).

    Returns:
        Resultat: Trace du calcul ; vérification sans unité (membre de gauche comparé à 1), ou non
            conforme avec un motif si P_f >= P_E.

    Raises:
        ValueError: Si une valeur est invalide (charge ou flèche négative, résistance nulle, axe inconnu…).
    """
    if P_f < 0 or M_f < 0 or Delta_L < 0:
        raise ValueError("P_f, M_f et Δ_L ne doivent pas être négatives (A.6.5.9).")
    r = Resultat(NORME, "A.6.5.9", "Flexion et compression combinées (équation détaillée)", "colonne")
    p_e = ajouter_les_donnees_et_P_E(r, b, d, axe, L, K_e, E_05, P_f, P_r, M_f, M_r, K_SE, K_T, plis,
                                     source_E_05, source_K_e, assemblage)
    r.ajouter_donnee(Donnee(r"\Delta_L", "Flèche latérale (combinaisons de tenue en service)", Delta_L, "mm",
                            "dimension"))

    if P_f * 1000 >= p_e:  # P_f en kN, P_E en N
        r.verification = verification_P_f_atteint_P_E(P_f, p_e)
        return r

    # Toutes les grandeurs en N, mm et N·mm (P_f en kN x 1000 ; M_f en kN·m x 1 000 000)
    valeur = r.ajouter_etape(Etape(
        "A.6.5.9", "Équation d'interaction détaillée, flexion et compression combinées", "",
        r"\left(\frac{P_f}{P_r}\right)^2 + \frac{M_f + P_f \, \Delta_L \left[\frac{1}{1 - P_f / P_E}\right]}"
        r"{M_r} \leq 1",
        rf"\left(\frac{{{cs(P_f * 1000)}}}{{{cs(P_r)}}}\right)^2 + \frac{{{cs(M_f * 1e6)} + {cs(P_f * 1000)} "
        rf"\times {cs(Delta_L)} \left[\frac{{1}}{{1 - {cs(P_f * 1000)} / {cs(p_e)}}}\right]}}{{{cs(M_r)}}}",
        equation_d_interaction_detaillee(P_f * 1000, P_r, M_f * 1e6, M_r, p_e, Delta_L),
    ))
    verification = verification_de_l_equation_d_interaction(valeur)
    # Article de la vérification : l'annexe A.6.5.9 (la fonction commune met 6.5.9)
    r.verification = type(verification)(**{**verification.__dict__, "article": "A.6.5.9"})
    return r
