"""
CSA O86:19 - 12.11.4 Résistance à l'arrachement (p. 265 et 266).

    12.11.4.1 Généralités : la moindre de P_rw (12.11.4.2) et de P_pt (12.11.4.3)
    12.11.4.2 Résistance à l'arrachement de l'élément côté pointe des vis : P_rw = phi Y_w L_pt n_F,
              phi = 0,6, Y_w = y_w (K_D K_T K_SF), y_w = 59 d_F^0,82 G^1,77 J_x
    12.11.4.3 Résistance au poinçonnement de la tête à travers l'élément côté tête des vis, phi = 0,4 :
              a) plaque de jonction en acier : P_pt = 1,5 phi t_1 d_w f_u n_F
              b) bois ou panneau structural : P_pt = 65 phi t_1 n_F K_D
    12.11.4.4 Arrachement de fil de bout : vis posées dans le fil de bout, jamais aptes à supporter les
              charges d'arrachement

Fonctions simples, puis la vérification avec trace d'un assemblage à deux éléments
(verifier_resistance_a_l_arrachement()). L'arrachement se vérifie pour deux
éléments seulement (décision de Gabriel, 1er janv. 2027).

Différences avec les clous (12.9.4) : l'arrachement des vis n'est pas limité aux charges de durée
d'application courte et Y_w contient K_D.

Symboles : L_pt = profondeur de pénétration de la tige filetée dans l'élément côté pointe des vis ;
d_w = diamètre de la tête des vis ; f_u = résistance ultime en traction de l'acier.
"""

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_1_generalites import (
    d_F as d_F_du_calibre,
    nombre_de_vis_requis,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_2_configuration_des_assemblages import (  # noqa: E501
    avant_trous_exiges,
    epaisseur_minimale_element_cote_tete,
    penetration_minimale_element_cote_pointe,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    EPAISSEUR_MINIMALE_PLAQUE_D_ACIER,  # figure 12.17, à laquelle renvoie 12.11.2.4
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    J_x,  # 0,9 pour le bois lamellé-croisé, 1,0 sinon : mêmes valeurs en 12.9.3.2 et en 12.11.4.2
)

EDITION = "csa_o86_19"

# Matériaux de l'élément côté tête des vis : les deux formules de P_pt (12.11.4.3) et les trois épaisseurs
# minimales de la figure 12.17
BOIS = "Bois d'œuvre"
CONTREPLAQUE_OU_OSB = "Contreplaqué ou OSB"
ACIER = "Acier"
MATERIAUX_COTE_TETE = (BOIS, CONTREPLAQUE_OU_OSB, ACIER)

PHI_ARRACHEMENT = 0.6  # 12.11.4.2 (p. 265)
PHI_POINCONNEMENT = 0.4  # 12.11.4.3 (p. 266)

__all__ = [
    "ACIER", "BOIS", "CONTREPLAQUE_OU_OSB", "MATERIAUX_COTE_TETE", "PHI_ARRACHEMENT", "PHI_POINCONNEMENT",
    "J_x", "L_pt", "P_pt_acier", "P_pt_bois", "P_rw", "Y_w", "nombre_requis", "resistance_ponderee_a_l_arrachement",
    "symbole_de_la_resistance",
    "verifier_arrachement_permis", "verifier_resistance_a_l_arrachement", "y_w",
]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.11.4 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# --- 12.11.4.1 Généralités

def resistance_ponderee_a_l_arrachement(P_rw: float, P_pt: float) -> float:
    """
    12.11.4.1 Généralités : résistance pondérée à l'arrachement d'un assemblage à vis à bois (p. 265).

    Elle « doit être la moindre des valeurs entre la résistance pondérée à l'arrachement des vis dans
    l'élément côté pointe des vis (voir l'article 12.11.4.2) et la résistance pondérée au poinçonnement
    de la tête de vis à travers l'élément côté tête des vis (voir l'article 12.11.4.3) ». La norme ne
    lui donne pas de symbole.

    Args:
        P_rw (float): Résistance pondérée à l'arrachement de l'élément côté pointe, N (fonction P_rw()).
        P_pt (float): Résistance pondérée au poinçonnement de la tête, N (fonction P_pt_acier() ou
            P_pt_bois()).

    Returns:
        float: min(P_rw ; P_pt), N.
    """
    return min(P_rw, P_pt)


# --- 12.11.4.2 Résistance à l'arrachement de l'élément côté pointe des vis

def y_w(d_F: float, G: float, J_x: float = 1) -> float:
    """
    12.11.4.2 Résistance prévue à l'arrachement par millimètre de pénétration de la tige filetée dans
    l'élément côté pointe des vis, y_w (p. 265 et 266).

    y_w = 59 d_F^0,82 G^1,77 J_x

    Args:
        d_F (float): Diamètre nominal de la vis, mm (tableau 12.27).
        G (float): Densité relative moyenne de l'élément côté pointe des vis (tableau A.11).
        J_x (float, optional): 0,9 dans le bois lamellé-croisé, 1,0 sinon (fonction J_x()).
            Default to 1.

    Returns:
        float: y_w, N/mm.
    """
    _verifier_positif(d_F=d_F, G=G)
    return 59 * d_F**0.82 * G**1.77 * J_x


def Y_w(y_w: float, K_D: float = 1, K_T: float = 1, K_SF: float = 1) -> float:
    """
    12.11.4.2 Résistance à l'arrachement par millimètre de pénétration, corrigée, Y_w (p. 265).

    Y_w = y_w (K_D K_T K_SF)

    Args:
        y_w (float): Résistance prévue par millimètre de pénétration, N/mm (fonction y_w()).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1).
            Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation, ligne « Charges
            d'arrachement » du tableau 12.1 (12.2.1.7.2). Default to 1.

    Returns:
        float: Y_w, N/mm.
    """
    _verifier_positif(y_w=y_w)
    return y_w * (K_D * K_T * K_SF)


def L_pt(longueur_de_la_vis: float, longueur_filetee: float, epaisseur_cote_tete: float,
         epaisseur_cote_pointe: float) -> float:
    """
    12.11.4.2 Profondeur de pénétration de la tige filetée dans l'élément côté pointe des vis, L_pt
    (p. 266), pour un assemblage à deux éléments.

    La norme définit L_pt sans formule : c'est la partie du filet située dans l'élément côté pointe. Le
    filet occupe le bout de la vis, de (longueur - longueur filetée) à la pointe. Le filet resté dans
    l'élément côté tête, ou sorti de l'autre côté de l'assemblage, ne compte pas.

    Args:
        longueur_de_la_vis (float): Longueur de la vis, mm.
        longueur_filetee (float): Longueur de la partie filetée, mesurée à partir de la pointe, mm.
        epaisseur_cote_tete (float): Épaisseur de l'élément côté tête des vis, mm.
        epaisseur_cote_pointe (float): Épaisseur de l'élément côté pointe des vis, mm.

    Returns:
        float: L_pt, mm (0 si aucun filet n'est dans l'élément côté pointe).

    Raises:
        ValueError: Si une valeur est nulle ou négative, ou si le filet est plus long que la vis.
    """
    _verifier_positif(longueur_de_la_vis=longueur_de_la_vis, longueur_filetee=longueur_filetee,
                      epaisseur_cote_tete=epaisseur_cote_tete, epaisseur_cote_pointe=epaisseur_cote_pointe)
    if longueur_filetee > longueur_de_la_vis:
        raise ValueError(
            f"12.11.4.2 : la longueur filetée ({longueur_filetee:g} mm) dépasse la longueur de la vis "
            f"({longueur_de_la_vis:g} mm)."
        )
    # Positions mesurées à partir de la face côté tête de l'assemblage
    debut = max(longueur_de_la_vis - longueur_filetee, epaisseur_cote_tete)
    fin = min(longueur_de_la_vis, epaisseur_cote_tete + epaisseur_cote_pointe)
    return max(fin - debut, 0)


def P_rw(Y_w: float, L_pt: float, n_F: int) -> float:
    """
    12.11.4.2 Résistance pondérée à l'arrachement de l'élément côté pointe des vis, P_rw (p. 265).

    P_rw = phi Y_w L_pt n_F, phi = 0,6

    Args:
        Y_w (float): Résistance à l'arrachement par millimètre de pénétration, N/mm (fonction Y_w()).
        L_pt (float): Profondeur de pénétration de la tige FILETÉE dans l'élément côté pointe, mm.
            Assemblage à trois éléments : « la plus grande longueur de pénétration dans un élément
            quelconque autre que celui côté tête des vis » (p. 266).
        n_F (int): Nombre d'attaches dans l'assemblage.

    Returns:
        float: P_rw, N.
    """
    _verifier_positif(Y_w=Y_w, L_pt=L_pt, n_F=n_F)
    return PHI_ARRACHEMENT * Y_w * L_pt * n_F


# --- 12.11.4.3 Résistance au poinçonnement de la tête à travers l'élément côté tête des vis

def P_pt_acier(t_1: float, d_w: float, f_u: float, n_F: int) -> float:
    """
    12.11.4.3 a) Résistance pondérée au poinçonnement de la tête, P_pt, « pour les assemblages avec
    plaques de jonction en acier » (p. 266).

    P_pt = 1,5 phi t_1 d_w f_u n_F, phi = 0,4

    K_D n'est pas dans cette formule : la rupture est dans l'acier.

    Args:
        t_1 (float): Épaisseur de l'élément côté tête des vis (plaque d'acier), mm.
        d_w (float): Diamètre de la tête des vis, mm.
        f_u (float): Résistance ultime en traction de l'acier, MPa (note de 12.11.4.3 : ex. 400 MPa pour
            l'ASTM A36/A36M, 450 MPa pour les nuances 300W et 350W de CSA G40.21, 310 MPa pour l'acier
            formé à froid de nuance SS 230).
        n_F (int): Nombre d'attaches dans l'assemblage.

    Returns:
        float: P_pt, N.
    """
    _verifier_positif(t_1=t_1, d_w=d_w, f_u=f_u, n_F=n_F)
    return 1.5 * PHI_POINCONNEMENT * t_1 * d_w * f_u * n_F


def P_pt_bois(t_1: float, n_F: int, K_D: float = 1) -> float:
    """
    12.11.4.3 b) Résistance pondérée au poinçonnement de la tête, P_pt, « pour les assemblages constitués
    d'éléments côté tête des vis en bois d'œuvre, en bois lamellé-collé, en bois lamellé-croisé ou en
    panneau structural » (p. 266).

    P_pt = 65 phi t_1 n_F K_D, phi = 0,4

    Args:
        t_1 (float): Épaisseur de l'élément côté tête des vis, mm.
        n_F (int): Nombre d'attaches dans l'assemblage.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1).
            Default to 1.

    Returns:
        float: P_pt, N.
    """
    _verifier_positif(t_1=t_1, n_F=n_F, K_D=K_D)
    return 65 * PHI_POINCONNEMENT * t_1 * n_F * K_D


# --- 12.11.4.4 Arrachement de fil de bout

def verifier_arrachement_permis(vis_posees_dans_le_fil_de_bout: bool) -> None:
    """
    12.11.4.4 Arrachement de fil de bout : refuse un calcul que la norme ne permet pas (p. 266).

    « Les vis à bois posées dans le fil de bout ne doivent pas être considérées comme étant aptes à
    supporter les charges d'arrachement. »

    Args:
        vis_posees_dans_le_fil_de_bout (bool): Les vis sont posées dans le fil de bout.

    Raises:
        ValueError: Si les vis sont posées dans le fil de bout.
    """
    if vis_posees_dans_le_fil_de_bout:
        raise ValueError(
            "12.11.4.4 : les vis à bois posées dans le fil de bout ne résistent pas à l'arrachement."
        )


# --- Vérification d'un assemblage à deux éléments (12.11.4.1 à 12.11.4.4)

@enregistrer(EDITION, "12.11.4", "Résistance à l'arrachement des vis à bois")
def verifier_resistance_a_l_arrachement(
    calibre: int,
    longueur_de_la_vis: float,
    longueur_filetee: float,
    t_1: float,
    epaisseur_de_l_element_cote_pointe: float,
    G: float,
    n_F: int,
    materiau_cote_tete: str = BOIS,
    d_w: float | None = None,
    f_u: float | None = None,
    K_D: float = 1,
    K_SF: float = 1,
    vis_posees_dans_le_fil_de_bout: bool = False,
    P_fw: float | None = None,
    G_de_l_element_cote_tete: float | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
    source_n_F: str = "",
) -> Resultat:
    """
    12.11.4 Résistance pondérée à l'arrachement d'un assemblage à deux éléments réalisé au moyen de vis à
    bois (p. 265 et 266), avec les exigences de configuration de 12.11.2.4.

    Étapes :

    1. 12.11.4.4 : vis posées dans le fil de bout, calcul refusé.
    2. 12.11.2.4 et figure 12.17 (p. 256) : épaisseur minimale de l'élément côté tête et pénétration d'au
       moins 5 d_F dans l'élément côté pointe. Une exigence non respectée refuse le calcul.
    3. 12.11.4.2 : L_pt, y_w, Y_w et P_rw, dans l'élément côté pointe.
    4. 12.11.4.3 : P_pt, poinçonnement de la tête à travers l'élément côté tête, a) acier ou b) bois et
       panneau structural.
    5. 12.11.4.1 : la moindre de P_rw et de P_pt, comparée à la charge pondérée.

    Deux profondeurs différentes : la figure 12.17 vise toute la pénétration de la vis dans l'élément côté
    pointe ; L_pt compte seulement la partie filetée.

    Symboles : 12.11.4 n'en donne ni à la charge ni à la moindre des deux résistances. La charge est P_fw,
    choisi par Gabriel (30 déc. 2026) sur le modèle de P_rw ; P_f est déjà la charge parallèle au fil
    (12.4.4.2 b), p. 201). La résistance qui gouverne garde son symbole (P_rw ou P_pt).

    Portée : élément côté pointe en bois de sciage (J_x = 1,0). K_T = 1,00 : 12.2.1.7.3 ne donne aucune
    valeur (note de la trace, comme pour les clous, PR #190).

    Args:
        calibre (int): Calibre de la vis (tableau 12.27) : 6, 8, 10 ou 12.
        longueur_de_la_vis (float): Longueur de la vis, mm.
        longueur_filetee (float): Longueur de la partie filetée, mesurée à partir de la pointe, mm.
        t_1 (float): Épaisseur de l'élément côté tête des vis, mm.
        epaisseur_de_l_element_cote_pointe (float): Épaisseur de l'élément côté pointe des vis, mm.
        G (float): Densité relative moyenne de l'élément côté pointe des vis (tableau A.11).
        n_F (int): Nombre d'attaches dans l'assemblage.
        materiau_cote_tete (str, optional): BOIS, CONTREPLAQUE_OU_OSB ou ACIER. Default to BOIS.
        d_w (float | None, optional): Diamètre de la tête des vis, mm ; exigé avec l'acier seulement.
            Default to None.
        f_u (float | None, optional): Résistance ultime en traction de l'acier, MPa ; exigée avec l'acier
            seulement. Default to None.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1).
            Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation, ligne « Charges
            d'arrachement » du tableau 12.1. Default to 1.
        vis_posees_dans_le_fil_de_bout (bool, optional): Vis dans le fil de bout. Default to False.
        P_fw (float | None, optional): Charge d'arrachement pondérée sur l'assemblage, kN.
            Default to None (pas de vérification).
        G_de_l_element_cote_tete (float | None, optional): Densité relative moyenne de l'élément côté tête,
            s'il est en bois d'œuvre (tableau A.11). Sert seulement à la note des avant-trous (12.11.2.1), jamais
            à P_rw ni à P_pt. Default to None (même densité G que l'élément côté pointe).
        source_G (str, optional): Source de G pour la note. Default to "Tableau A.11".
        source_K_D (str, optional): Source de K_D pour la note. Default to "Tableau 5.1".
        source_n_F (str, optional): Source de n_F pour la note (nombre proposé). Default to "" (entré).

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si le calcul n'est pas permis (fil de bout), si le calibre ou le matériau est inconnu,
            si une valeur est nulle, négative ou manquante, ou si une exigence de la figure 12.17 n'est
            pas respectée.
    """
    verifier_arrachement_permis(vis_posees_dans_le_fil_de_bout)
    if materiau_cote_tete not in MATERIAUX_COTE_TETE:
        raise ValueError(f"12.11.4.3 : matériau de l'élément côté tête inconnu ({materiau_cote_tete!r}).")
    acier = materiau_cote_tete == ACIER
    if acier and (d_w is None or f_u is None):
        raise ValueError(
            "12.11.4.3 a) : entrer le diamètre de la tête des vis (d_w) et la résistance ultime de l'acier (f_u)."
        )
    d_F = d_F_du_calibre(calibre)
    # L_pt() vérifie aussi que les longueurs et les épaisseurs sont positives
    valeur_L_pt = L_pt(longueur_de_la_vis, longueur_filetee, t_1, epaisseur_de_l_element_cote_pointe)
    _verifier_positif(G=G, n_F=n_F, K_D=K_D, K_SF=K_SF)
    # 12.11.2.1 vise la densité « des éléments en bois », donc aussi celle de l'élément côté tête en bois. Un
    # panneau n'en change rien : sa densité (0,42 ou 0,49 selon 12.9.3.2) est toujours inférieure à 0,50.
    densites_du_bois = [G]
    if materiau_cote_tete == BOIS and G_de_l_element_cote_tete is not None:
        _verifier_positif(G_de_l_element_cote_tete=G_de_l_element_cote_tete)
        densites_du_bois.append(G_de_l_element_cote_tete)

    r = Resultat(NORME, "12.11.4", "Résistance à l'arrachement des vis à bois")
    for donnee in (
        Donnee("", "Calibre de la vis à bois", str(calibre), source="Tableau 12.27"),
        Donnee("d_F", "Diamètre nominal de l'attache", d_F, "mm", "dimension", "Tableau 12.27"),
        Donnee("", "Longueur de la vis", longueur_de_la_vis, "mm", "dimension"),
        Donnee("", "Longueur de la partie filetée", longueur_filetee, "mm", "dimension"),
        Donnee("", "Matériau de l'élément côté tête", materiau_cote_tete),
        # Panneau ou acier : épaisseur sans arrondi au mm (ex. 12.5 mm), comme pour les clous (12.9.3)
        Donnee("t_1", "Épaisseur de l'élément côté tête des vis", t_1, "mm", "dimension")
        if materiau_cote_tete == BOIS else
        Donnee("t_1", "Épaisseur de l'élément côté tête des vis", dimension_sans_arrondi_au_mm(t_1)),
        # d_w et f_u n'entrent que dans la formule de l'acier (12.11.4.3 a)
        *([Donnee("d_w", "Diamètre de la tête des vis", dimension_sans_arrondi_au_mm(d_w)),
           Donnee("f_u", "Résistance ultime en traction de l'acier", f_u, "MPa", "contrainte")] if acier else []),
        Donnee("", "Épaisseur de l'élément côté pointe", epaisseur_de_l_element_cote_pointe, "mm", "dimension"),
        Donnee("G", "Densité relative moyenne, élément côté pointe", G, source=source_G),
        *([Donnee("G", "Densité relative moyenne, élément côté tête", G_de_l_element_cote_tete, source=source_G)]
          if len(densites_du_bois) == 2 else []),
        Donnee("n_F", "Nombre d'attaches dans l'assemblage", n_F, source=source_n_F),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("K_{SF}", "Coefficient de conditions d'utilisation", K_SF, source="Tableau 12.1"),
        Donnee("K_T", "Coefficient de traitement", 1.0, source="12.2.1.7.3"),
    ):
        r.ajouter_donnee(donnee)

    # --- 12.11.2.4 et figure 12.17 : épaisseur et pénétration minimales
    # Écart de 1e-9 mm : une valeur égale au minimum est acceptée malgré l'arrondi des nombres à virgule
    if acier:
        minimum, formule, substitution = EPAISSEUR_MINIMALE_PLAQUE_D_ACIER, r"0.9 \, \text{mm}", "0.9"
    elif materiau_cote_tete == CONTREPLAQUE_OU_OSB:
        minimum = epaisseur_minimale_element_cote_tete(d_F, contreplaque_ou_osb=True)
        formule, substitution = r"\max(2.5 \, d_F ; 7.5 \, \text{mm})", rf"\max(2.5 \times {cs(d_F)} ; 7.5)"
    else:
        minimum = epaisseur_minimale_element_cote_tete(d_F, contreplaque_ou_osb=False)
        formule, substitution = r"3 \, d_F", rf"3 \times {cs(d_F)}"
    r.ajouter_etape(Etape("12.11.2.4", "Épaisseur minimale de l'élément côté tête (figure 12.17)", "",
                          formule, substitution, minimum, "mm", "dimension"))
    if t_1 < minimum - 1e-9:
        raise ValueError(
            f"12.11.2.4 (figure 12.17) : l'élément côté tête doit avoir au moins {minimum:.1f} mm d'épaisseur "
            f"(épaisseur entrée : {t_1:g} mm)."
        )
    penetration = r.ajouter_etape(Etape(
        "12.11.2.4", "Profondeur de pénétration de la vis dans l'élément côté pointe", "",
        r"\min(\text{longueur de la vis} - t_1 ; \text{épaisseur côté pointe})",
        rf"\min({cs(longueur_de_la_vis)} - {cs(t_1)} ; {cs(epaisseur_de_l_element_cote_pointe)})",
        min(longueur_de_la_vis - t_1, epaisseur_de_l_element_cote_pointe), "mm", "dimension",
    ))
    penetration_minimale = r.ajouter_etape(Etape(
        "12.11.2.4", "Profondeur de pénétration minimale (figure 12.17)", "",
        r"5 \, d_F", rf"5 \times {cs(d_F)}", penetration_minimale_element_cote_pointe(d_F), "mm", "dimension",
    ))
    if penetration < penetration_minimale - 1e-9:
        raise ValueError(
            f"12.11.2.4 (figure 12.17) : la vis doit pénétrer d'au moins 5 d_F = {penetration_minimale:.1f} mm dans "
            f"l'élément côté pointe (pénétration : {max(penetration, 0):.1f} mm)."
        )

    # --- 12.11.4.2 : arrachement de l'élément côté pointe. Le filet occupe la pointe de la vis, donc une
    # vis qui pénètre d'au moins 5 d_F a toujours L_pt > 0, sauf si le filet ressort au complet.
    if valeur_L_pt <= 0:
        raise ValueError("12.11.4.2 : aucune partie filetée de la vis n'est dans l'élément côté pointe.")
    r.ajouter_etape(Etape(
        "12.11.4.2", "Pénétration de la tige filetée dans l'élément côté pointe", "L_{pt}",
        r"L_{pt} = \min(\text{vis} ; \text{épaisseurs}) - \max(\text{tige sans filet} ; t_1)",
        rf"\min({cs(longueur_de_la_vis)} ; {cs(t_1 + epaisseur_de_l_element_cote_pointe)})"
        rf" - \max({cs(longueur_de_la_vis - longueur_filetee)} ; {cs(t_1)})",
        valeur_L_pt, "mm", "dimension",
    ))
    valeur_y_w = r.ajouter_etape(Etape(
        "12.11.4.2", "Résistance prévue à l'arrachement par mm de pénétration", "y_w",
        r"y_w = 59 \, d_F^{0.82} \, G^{1.77} \, J_x",
        rf"59 \times {cs(d_F)}^{{0.82}} \times {cs(G)}^{{1.77}} \times 1.0", y_w(d_F, G), "N/mm",
    ))
    valeur_Y_w = r.ajouter_etape(Etape(
        "12.11.4.2", "Résistance à l'arrachement par mm de pénétration, corrigée", "Y_w",
        r"Y_w = y_w \, (K_D \, K_T \, K_{SF})",
        rf"{cs(valeur_y_w)} \times ({cs(K_D)} \times 1.00 \times {cs(K_SF)})",
        Y_w(valeur_y_w, K_D, 1.0, K_SF), "N/mm",
    ))
    valeur_P_rw = r.ajouter_etape(Etape(
        "12.11.4.2", "Résistance pondérée à l'arrachement de l'élément côté pointe", "P_{rw}",
        r"P_{rw} = \phi \, Y_w \, L_{pt} \, n_F",
        rf"{cs(PHI_ARRACHEMENT)} \times {cs(valeur_Y_w)} \times {cs(valeur_L_pt)} \times {n_F}",
        P_rw(valeur_Y_w, valeur_L_pt, n_F), "N",
    ))

    # --- 12.11.4.3 : poinçonnement de la tête à travers l'élément côté tête
    if acier:
        etape_P_pt = Etape(
            "12.11.4.3 a)", "Résistance pondérée au poinçonnement de la tête, plaque d'acier", "P_{pt}",
            r"P_{pt} = 1.5 \, \phi \, t_1 \, d_w \, f_u \, n_F",
            rf"1.5 \times {cs(PHI_POINCONNEMENT)} \times {cs(t_1)} \times {cs(d_w)} \times {cs(f_u)} \times {n_F}",
            P_pt_acier(t_1, d_w, f_u, n_F), "N",
        )
    else:
        etape_P_pt = Etape(
            "12.11.4.3 b)", "Résistance pondérée au poinçonnement de la tête, bois ou panneau", "P_{pt}",
            r"P_{pt} = 65 \, \phi \, t_1 \, n_F \, K_D",
            rf"65 \times {cs(PHI_POINCONNEMENT)} \times {cs(t_1)} \times {n_F} \times {cs(K_D)}",
            P_pt_bois(t_1, n_F, K_D), "N",
        )
    valeur_P_pt = r.ajouter_etape(etape_P_pt)

    # --- 12.11.4.1 : la moindre des deux
    resistance = r.ajouter_etape(Etape(
        "12.11.4.1", "Résistance pondérée à l'arrachement de l'assemblage (la moindre)", "",
        r"\min(P_{rw} ; P_{pt})", rf"\min({cs(valeur_P_rw)} ; {cs(valeur_P_pt)})",
        resistance_ponderee_a_l_arrachement(valeur_P_rw, valeur_P_pt), "N",
    ))

    r.ajouter_note(
        "12.2.1.7.3 : K_T = 1.00. Les assemblages d'éléments traités par ignifugation ou avec d'autres "
        "produits chimiques qui réduisent la résistance doivent être calculés à partir de résultats d'essais "
        "documentés (4.3.2) : ce calcul ne les couvre pas."
    )
    # Un seul élément en bois de G >= 0,50 suffit pour exiger des avant-trous
    if any(avant_trous_exiges(densite) for densite in densites_du_bois):
        r.ajouter_note(
            "12.11.2.1 : G >= 0.50, des avant-trous au moins aussi profonds que la longueur de la partie filetée "
            "sont exigés (diamètre au tableau 12.28)."
        )
    r.ajouter_note("12.11.1 : vis à bois conformes à ASME B18.6.1 seulement.")
    r.ajouter_note("12.11.2.2 : l'espacement des vis (tableau 12.25) n'est pas vérifié par ce calcul.")

    if P_fw is not None:
        symbole = symbole_de_la_resistance(r)
        r.verification = verifier_etat_limite_ultime(
            P_fw, resistance / 1000, "P_{fw}", symbole, "kN", "force",
        )
    return r


def symbole_de_la_resistance(resultat: Resultat) -> str:
    """Symbole de la résistance qui gouverne dans la trace (12.11.4.1) : la moindre de P_rw et de P_pt."""
    return min(("P_{rw}", "P_{pt}"), key=lambda symbole: resultat.etape(symbole).valeur)


def nombre_requis(P_fw: float, **entrees) -> int:
    """
    12.11.4.1 : plus petit nombre de vis n_F tel que P_fw est au plus égale à la moindre de P_rw et de P_pt.

    Args:
        P_fw (float): Charge d'arrachement pondérée sur l'assemblage, kN (> 0).
        **entrees: Les autres arguments de verifier_resistance_a_l_arrachement(), sauf n_F.

    Returns:
        int: Nombre de vis (au moins 1).

    Raises:
        ValueError: Si verifier_resistance_a_l_arrachement() refuse l'assemblage.
    """
    def resistance(n_F: int) -> float:
        trace = verifier_resistance_a_l_arrachement(n_F=n_F, **entrees)
        return resistance_ponderee_a_l_arrachement(trace.etape("P_{rw}").valeur, trace.etape("P_{pt}").valeur)

    return nombre_de_vis_requis(P_fw, resistance)
