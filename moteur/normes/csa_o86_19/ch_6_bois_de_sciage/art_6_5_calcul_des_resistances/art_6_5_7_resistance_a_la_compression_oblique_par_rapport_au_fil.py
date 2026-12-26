"""
CSA O86:19 - 6.5.7 Résistance à la compression oblique par rapport au fil (p. 73 et 74).

    N_r = P_r Q_r / (P_r sin²θ + Q_r cos²θ)

où
    P_r = résistance pondérée à la compression parallèle au fil, N (voir l'article 6.5.5.2.4, en
          supposant que K_C = 1,00)
    Q_r = résistance pondérée à la compression perpendiculaire au fil, N (voir l'article 6.5.6.2)
    θ   = angle entre la direction du fil et la direction de la charge, degrés

Texte anglais (version anglaise, p. 69) : « The factored compressive resistance at an angle to grain,
N_r, shall be calculated as follows [...] where P_r = factored compressive resistance parallel to grain,
N (see Clause 6.5.5.2.4, assuming K_C = 1.00); Q_r = factored compressive resistance perpendicular to
grain, N (see Clause 6.5.6.2); θ = angle between direction of grain and direction of load, degrees ».

Application aux embrèvements (issue #122, décisions de l'utilisateur du 30 novembre 2026)
------------------------------------------------------------------------------------------

Dans un bâtiment, l'appui oblique au fil survient surtout dans les embrèvements : une pièce secondaire
(ex. un arbalétrier) s'appuie dans une entaille de la pièce principale (ex. un entrait). La norme ne
traite pas directement de ces assemblages (Guide de conception des assemblages pour les charpentes en
bois, cecobois, 2e éd., 2020, ch. 5.1, p. 89 à 92 : « La norme de calcul canadienne ne traite pas
directement de ces techniques d'assemblage »). Le modèle retenu par l'utilisateur, à partir de ses
croquis (embrèvement simple de la figure 66 et embrèvement double de la figure 69 du guide) :

    - Le bout de la pièce secondaire est toujours appuyé complètement dans l'entaille (jamais dans le
      vide). Les embrèvements « à entaille triangulaire » (seule la coupe avant porte) et « arrière »
      seul ne sont pas utilisés en pratique et ne sont pas offerts.
    - Toute l'entaille (coupe avant, fond et marches) forme un seul appui. La charge qui le traverse
      est la charge axiale pondérée de la pièce secondaire, au complet : P_f, « charge de compression
      axiale pondérée » (3.2, p. 35 ; décision de l'utilisateur, 11 déc. 2026). Sa direction est l'axe de la pièce secondaire :
      θ = angle entre la pièce secondaire et le fil de la pièce principale.
    - P_r (6.5.5.2.4, K_C = 1,00) est calculée sur la surface projetée perpendiculairement au fil :
      A = b × profondeur totale de l'entaille (somme des hauteurs projetées de toutes les surfaces
      d'appui, la « surface parallèle » des croquis). La profondeur n'a pas de symbole dans la norme.
    - Q_r (6.5.6.2) est calculée sur la surface projetée parallèlement au fil : A_b = b L_b, où L_b est
      la longueur horizontale complète des surfaces qui portent, d'une limite de l'appui à l'autre (la
      « surface perpendiculaire » des croquis). Une face qui suit la pièce secondaire (parallèle à la
      charge) ne porte pas et n'en fait pas partie : L_b est donc entrée directement. Le tableau 6.16 définit L_b comme une « longueur d'appui (mesurée
      parallèlement au fil) » : c'est bien cette projection.
    - K_Zc (6.5.5.2.4) est celui de la pièce principale, avec la plus grande de b et d et la longueur L
      de la pièce (choix conservateur proposé dans la PR #142, non contesté). K_B
      (6.5.6.5, avec ce L_b) et K_Zcp (6.5.6.4, largeur / hauteur de la pièce principale) sont calculés
      selon les articles de la norme.
    - Non vérifiés ici (notes de la trace) : cisaillement de la longueur d'extrémité, section réduite
      de la pièce principale, pièce secondaire, précision du contact (guide cecobois, p. 90 à 92).
    - Pièce principale de plusieurs plis (décision de l'utilisateur, 2 décembre 2026, PR #144) :
      permise, avec b = largeur totale, tous les plis compris (3.2, issue #95). L'assemblage des plis,
      qui doit les faire agir ensemble à l'entaille, n'est pas vérifié (note de la trace).
"""

import math

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
    art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil as art_6_5_6,
)

EDITION = "csa_o86_19"


# FONCTIONS SIMPLES (dans l'ordre de la norme)
def N_r(P_r: float, Q_r: float, theta: float) -> float:
    """
    6.5.7 Résistance pondérée à la compression oblique par rapport au fil, N_r (p. 73).

    N_r = P_r Q_r / (P_r sin²θ + Q_r cos²θ)

    À θ = 0°, la charge est parallèle au fil et N_r = P_r ; à θ = 90°, elle est perpendiculaire au fil
    et N_r = Q_r. Entre les deux, N_r passe graduellement de P_r à Q_r.

    Args:
        P_r (float): Résistance pondérée à la compression parallèle au fil, N (6.5.5.2.4, avec
            K_C = 1,00).
        Q_r (float): Résistance pondérée à la compression perpendiculaire au fil, N (6.5.6.2).
        theta (float): θ, angle entre la direction du fil et la direction de la charge, degrés
            (de 0° à 90°).

    Returns:
        float: N_r, N.

    Raises:
        ValueError: Si P_r ou Q_r n'est pas positive, ou si θ n'est pas entre 0° et 90°.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md). Une résistance nulle donnerait aussi
    # une division par zéro à θ = 0° ou 90°.
    if P_r <= 0 or Q_r <= 0:
        raise ValueError("P_r et Q_r doivent être positives (6.5.7).")
    # θ est l'angle entre deux directions (fil et charge) : il est toujours entre 0° et 90°. Un angle
    # hors de cet intervalle est une erreur d'entrée, pas un autre cas de la norme.
    if not 0 <= theta <= 90:
        raise ValueError("θ doit être entre 0° et 90° (angle entre le fil et la charge, 6.5.7).")
    # La norme donne θ en degrés ; math.sin() et math.cos() demandent des radians
    theta_en_radians = math.radians(theta)
    return (P_r * Q_r) / (P_r * math.sin(theta_en_radians) ** 2 + Q_r * math.cos(theta_en_radians) ** 2)


# VÉRIFICATIONS
# Notes affichées dans la trace : exigences et vérifications hors de 6.5.7 (guide cecobois, ch. 5.1)
NOTES_DE_L_EMBREVEMENT = (
    "Modèle de l'utilisateur (issue #122) : la norme ne traite pas directement des embrèvements "
    "(guide cecobois des assemblages, ch. 5.1, p. 89). Toute l'entaille forme un seul appui, le bout "
    "de la pièce secondaire est appuyé complètement et la charge axiale de la pièce secondaire est "
    "reprise au complet.",
    "Le contact entre les surfaces doit être assuré par un découpage précis (ou par des cales "
    "d'ajustement pour un embrèvement double) : la résistance réelle dépend de la précision de "
    "l'assemblage (guide cecobois, p. 89 à 92).",
    "À vérifier séparément : le cisaillement longitudinal de la longueur d'extrémité de la pièce "
    "principale (figure 65 du guide), la section réduite de la pièce principale à l'entaille et la "
    "compression de la pièce secondaire.",
)

# Note ajoutée seulement pour une pièce principale de plusieurs plis (PR #144)
NOTE_DES_PLIS = (
    "Pièce principale de plusieurs plis : b = largeur totale, tous les plis compris (3.2, issue #95). "
    "Les plis doivent être assemblés pour agir ensemble à l'entaille : assemblage non vérifié ici, à "
    "la charge de l'ingénieur."
)


@enregistrer(EDITION, "6.5.7", "Compression oblique par rapport au fil : embrèvement")
def verifier_compression_oblique_embrevement(
    b: float,
    d: float,
    L: float,
    profondeur_de_l_entaille: float,
    L_b: float,
    theta: float,
    f_c: float,
    f_cp: float,
    K_D: float = 1,
    K_H: float = 1,
    K_Sc: float = 1,
    K_Scp: float = 1,
    K_T: float = 1,
    loin_de_l_extremite: bool = False,
    hors_fortes_contraintes_de_flexion: bool = False,
    piece_principale_de_plusieurs_plis: bool = False,
    charge_axiale: float | None = None,
    source_resistances: str = "Tableaux 6.4 à 6.9",
    source_K_D: str = "Tableau 5.1",
    source_f_cp: str | None = None,
) -> Resultat:
    """
    6.5.7 Résistance pondérée à la compression oblique par rapport au fil, N_r, de la pièce principale
    d'un embrèvement (simple ou double), selon le modèle validé par l'utilisateur (issue #122, voir la
    docstring du module).

    Les fonctions simples de 6.5.5 et de 6.5.6 sont réutilisées telles quelles ; seules les surfaces
    changent : A = b × profondeur totale de l'entaille pour P_r et A_b = b L_b pour Q_r.

    Args:
        b (float): Largeur de la pièce principale (et largeur d'appui), mm.
        d (float): Hauteur de la pièce principale, mm.
        L (float): Longueur de la pièce principale, mm (pour K_Zc, comme en 6.5.5).
        profondeur_de_l_entaille (float): Profondeur totale de l'entaille, mm : somme des hauteurs
            projetées perpendiculairement au fil de toutes les surfaces d'appui (pas de symbole dans la
            norme). Plus petite que d.
        L_b (float): Longueur d'appui horizontale complète des surfaces qui portent, d'une limite de
            l'appui à l'autre (mesurée parallèlement au fil, tableau 6.16), mm.
        theta (float): θ, angle entre la pièce secondaire (direction de la charge) et le fil de la
            pièce principale, degrés (plus de 0° et au plus 90°).
        f_c (float): Résistance prévue en compression parallèle au fil, MPa.
        f_cp (float): Résistance prévue en compression perpendiculaire au fil, MPa.
        K_D (float, optional): Coefficient de durée d'application de la charge. Default to 1.
        K_H (float, optional): Coefficient de système (F_c seulement, 6.5.5.2.4). Default to 1.
        K_Sc (float, optional): Coefficient de conditions d'utilisation, compression parallèle.
            Default to 1.
        K_Scp (float, optional): Coefficient de conditions d'utilisation, compression perpendiculaire.
            Default to 1.
        K_T (float, optional): Coefficient de traitement (« autres propriétés »). Default to 1.
        loin_de_l_extremite, hors_fortes_contraintes_de_flexion (bool, optional): Conditions a) et
            b) de 6.5.6.5 pour K_B. Default to False (K_B = 1,00).
        piece_principale_de_plusieurs_plis (bool, optional): True si la pièce principale est faite
            de plusieurs plis (b est alors la largeur totale) : ajoute la note sur l'assemblage des
            plis. Le calcul ne change pas. Default to False.
        charge_axiale (float | None, optional): Charge axiale pondérée de la pièce secondaire, P_f,
            kN (« charge de compression axiale pondérée », 3.2). Default to None (résistance
            seulement).
        source_resistances (str, optional): Source de f_c (et de f_cp, si source_f_cp est None) pour la
            note de calcul. Default to "Tableaux 6.4 à 6.9".
        source_K_D (str, optional): Source de K_D pour la note de calcul : « Tableau 5.1 » ou
            « 5.3.2.2 ». Default to "Tableau 5.1".
        source_f_cp (str | None, optional): Source de f_cp si elle diffère de celle de f_c : bois MSR ou
            MEL dont f_cp vient du tableau 6.4 selon l'essence (note † du tableau 6.8). Default to None.

    Returns:
        Resultat: Trace du calcul. P_r, Q_r et N_r en N ; vérification en kN.

    Raises:
        ValueError: Si une dimension n'est pas positive, si la profondeur de l'entaille atteint la
            hauteur de la pièce principale ou si θ n'est pas entre 0° (exclu) et 90°.
    """
    # Calculs de base : valeurs positives seulement (CLAUDE.md)
    if min(b, d, L, profondeur_de_l_entaille, L_b) <= 0:
        raise ValueError("Les dimensions de la pièce et de l'entaille doivent être positives (6.5.7).")
    # L'entaille enlève une partie de la hauteur : elle ne peut pas traverser la pièce principale
    if profondeur_de_l_entaille >= d:
        raise ValueError("La profondeur de l'entaille doit être plus petite que la hauteur d de la "
                         "pièce principale.")
    # θ = 0° : les deux pièces seraient parallèles (pas d'embrèvement). 90° : appui perpendiculaire
    # (6.5.6), toujours permis par N_r() (N_r = Q_r).
    if not 0 < theta <= 90:
        raise ValueError("θ doit être plus grand que 0° et au plus 90° (angle entre les pièces, 6.5.7).")

    r = Resultat(NORME, "6.5.7", "Compression oblique par rapport au fil (embrèvement)", "embrevement")
    for donnee in (
        Donnee("b", "Largeur de la pièce principale (largeur d'appui)", b, "mm", "dimension"),
        Donnee("d", "Hauteur de la pièce principale", d, "mm", "dimension"),
        Donnee("L", "Longueur de la pièce principale", L, "mm", "longueur"),
        # Pas de symbole dans la norme pour la profondeur de l'entaille (règle de la PR #87)
        Donnee("", "Profondeur totale de l'entaille", profondeur_de_l_entaille, "mm", "dimension"),
        Donnee("L_b", "Longueur d'appui (horizontale, d'une limite de l'appui à l'autre)", L_b,
               "mm", "dimension"),
        Donnee(r"\theta", "Angle entre la pièce secondaire (charge) et le fil", theta, "°"),
        Donnee("f_c", "Résistance prévue en compression parallèle au fil", f_c, "MPa", "contrainte",
               source_resistances),
        Donnee("f_{cp}", "Résistance prévue en compression perpendiculaire au fil", f_cp, "MPa",
               "contrainte", source_f_cp or source_resistances),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("K_H", "Coefficient de système", K_H, source="Tableau 6.12"),
        Donnee("K_{Sc}", "Coefficient de conditions d'utilisation (compression)", K_Sc,
               source="Tableau 6.10"),
        Donnee("K_{Scp}", "Coefficient de conditions d'utilisation (compression perpendiculaire)",
               K_Scp, source="Tableau 6.10"),
        Donnee("K_T", "Coefficient de traitement", K_T, source="Tableau 6.11"),
    ):
        r.ajouter_donnee(donnee)

    # --- P_r : compression parallèle au fil (6.5.5.2.4, avec K_C = 1,00 selon 6.5.7) ---
    f_c_corrige = r.ajouter_etape(Etape(
        "6.5.5.2.4", "Résistance corrigée en compression parallèle au fil", "F_c",
        r"F_c = f_c \, (K_D \, K_H \, K_{Sc} \, K_T)",
        rf"{cs(f_c)} \times ({cs(K_D)} \times {cs(K_H)} \times {cs(K_Sc)} \times {cs(K_T)})",
        art_6_5_5.F_c(f_c, K_D, K_H, K_Sc, K_T), "MPa", "contrainte",
    ))
    # K_Zc de la pièce principale (choix proposé dans la PR #142, non contesté) : 6.5.5.2.1 vérifie
    # P_r selon les deux axes et, avec K_C = 1,00, la plus petite P_r est celle de la plus grande
    # dimension (K_Zc diminue quand la dimension augmente). On prend donc la plus grande de b et d :
    # conservateur.
    plus_grande_dimension = max(b, d)
    k_zc = r.ajouter_etape(Etape(
        "6.5.5.2.4", "Coefficient de dimensions en compression (plus grande dimension de la pièce)",
        "K_{Zc}", r"K_{Zc} = 6.3 \, (\max(b \, ; \, d) \, L)^{-0.13} \leq 1.3",
        rf"6.3 \times ({cs(plus_grande_dimension)} \times {cs(L)})^{{-0.13}}",
        art_6_5_5.K_Zc(plus_grande_dimension, L),
    ))
    # Surface projetée perpendiculairement au fil (la « surface parallèle » des croquis)
    aire_parallele = r.ajouter_etape(Etape(
        "6.5.7", "Aire d'appui en compression parallèle (b × profondeur totale de l'entaille)", "A",
        r"A = b \times \text{profondeur totale de l'entaille}",
        rf"{cs(b)} \times {cs(profondeur_de_l_entaille)}",
        b * profondeur_de_l_entaille, "mm²", "aire",
    ))
    p_r = r.ajouter_etape(Etape(
        "6.5.7", "Résistance pondérée à la compression parallèle au fil (K_C = 1.00)", "P_r",
        r"P_r = \phi \, F_c \, A \, K_{Zc} \, K_C, \quad K_C = 1.00",
        rf"0.8 \times {cs(f_c_corrige)} \times {cs(aire_parallele)} \times {cs(k_zc)} \times 1.00",
        art_6_5_5.P_r(f_c_corrige, aire_parallele, k_zc, 1.0), "N",
    ))

    # --- Q_r : compression perpendiculaire au fil (6.5.6.2) ---
    f_cp_corrige = r.ajouter_etape(Etape(
        "6.5.6.2", "Résistance corrigée en compression perpendiculaire au fil", "F_{cp}",
        r"F_{cp} = f_{cp} \, (K_D \, K_{Scp} \, K_T)",
        rf"{cs(f_cp)} \times ({cs(K_D)} \times {cs(K_Scp)} \times {cs(K_T)})",
        art_6_5_6.F_cp(f_cp, K_D, K_Scp, K_T), "MPa", "contrainte",
    ))
    # Étape K_B de 6.5.6 : la formule affichée suit la branche appliquée (conditions a) et b) non
    # remplies, L_b >= 150 mm ou formule de la note du tableau 6.16), pour que la trace ne montre jamais
    # une égalité fausse comme « (333 + 9.525) / 333 = 1.00 » (revue de fin de phase 1, issue #180)
    k_b = r.ajouter_etape(art_6_5_6._etape_K_B(
        L_b, "L_b", loin_de_l_extremite, hors_fortes_contraintes_de_flexion,
        "Coefficient de longueur d'appui",
    ))
    # Largeur / hauteur de la pièce principale : la composante perpendiculaire de la charge agit dans
    # le sens de la hauteur d (6.5.6.4)
    k_zcp = r.ajouter_etape(Etape(
        "6.5.6.4", "Coefficient de dimensions pour l'appui", "K_{Zcp}",
        r"K_{Zcp} : \text{tableau 6.15, largeur / hauteur}",
        rf"{cs(b)} / {cs(d)} = {cs(b / d)}",
        art_6_5_6.K_Zcp(b, d),
    ))
    # Surface projetée parallèlement au fil (la « surface perpendiculaire » des croquis)
    a_b = r.ajouter_etape(Etape(
        "6.5.6.2", "Surface d'appui", "A_b", r"A_b = b \, L_b", rf"{cs(b)} \times {cs(L_b)}",
        b * L_b, "mm²", "aire",
    ))
    q_r = r.ajouter_etape(Etape(
        "6.5.6.2", "Résistance pondérée à la compression perpendiculaire au fil", "Q_r",
        r"Q_r = \phi \, F_{cp} \, A_b \, K_B \, K_{Zcp}",
        rf"0.8 \times {cs(f_cp_corrige)} \times {cs(a_b)} \times {cs(k_b)} \times {cs(k_zcp)}",
        art_6_5_6.Q_r(f_cp_corrige, a_b, k_b, k_zcp), "N",
    ))

    # --- N_r : compression oblique (6.5.7) ---
    sin2 = math.sin(math.radians(theta)) ** 2
    cos2 = math.cos(math.radians(theta)) ** 2
    n_r = r.ajouter_etape(Etape(
        "6.5.7", "Résistance pondérée à la compression oblique par rapport au fil", "N_r",
        r"N_r = \frac{P_r \, Q_r}{P_r \sin^2\theta + Q_r \cos^2\theta}",
        rf"\frac{{{cs(p_r)} \times {cs(q_r)}}}{{{cs(p_r)} \times {cs(sin2)} + {cs(q_r)} \times {cs(cos2)}}}",
        N_r(p_r, q_r, theta), "N",
    ))

    for note in NOTES_DE_L_EMBREVEMENT:
        r.ajouter_note(note)
    # Plusieurs plis : même calcul avec b = largeur totale ; seul l'assemblage reste à vérifier
    if piece_principale_de_plusieurs_plis:
        r.ajouter_note(NOTE_DES_PLIS)

    if charge_axiale is not None:
        # Charge axiale de la pièce secondaire = P_f, « charge de compression axiale pondérée » (3.2,
        # p. 35), comparée à N_r (décision de l'utilisateur, 11 déc. 2026)
        r.verification = verifier_etat_limite_ultime(charge_axiale, n_r / 1000, "P_f", "N_r", "kN", "force")
    return r
