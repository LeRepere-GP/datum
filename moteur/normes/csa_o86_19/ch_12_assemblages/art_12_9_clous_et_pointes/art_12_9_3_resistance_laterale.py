"""
CSA O86:19 - 12.9.3 Résistance latérale (p. 256 à 259).

    12.9.3.1 Généralités : N_r = phi N_u n_F n_S J_F, N_u = n_u (K_D K_SF K_T), J_F = J_E J_A J_B J_D
    12.9.3.2 Résistance latérale unitaire : n_u = la valeur moindre des modes de rupture a) à g), avec
             f_1, f_2, f_3 (bois, panneaux structuraux, acier) et f_y
    12.9.3.3 Déformation des assemblages : renvoie à A.12.9.3.3 (annexe A, fichier
             annexe_A_.../art_A_12_assemblages/art_A_12_9_3_3_...py), sans formule ici

Fonctions simples (une équation ou un coefficient chacune), puis la vérification d'un assemblage à la fin
(verifier_resistance_laterale(), trace pour l'onglet Clous, la note de calcul et la figure) : bois sur bois,
ou une plaque d'acier ou un panneau structural (Plaque) cloué sur du bois. t_1 et t_2 de 12.9.3.2 renvoient à
12.9.2.2 (épaisseurs et pénétrations minimales, dans art_12_9_2_configuration_des_assemblages.py), appelé par
la vérification.

Symboles de 3.2 (p. 35 à 38) : d_F = diamètre de l'attache ; N_r = « résistance latérale pondérée de
l'assemblage » (3.2 donne aussi N_r de 6.5.7, la compression oblique : même symbole, autre article) ;
N_u = « résistance latérale de l'assemblage » ; n_F = « nombre d'attaches dans un assemblage » ;
J = « coefficients de correction de la résistance d'un assemblage utilisés avec les indices ». Les
autres symboles (n_u, n_S, J_E, J_A, J_B, J_D, J_F, J_x, f_1, f_2, f_3, f_y, G, K_sp, f_u) sont définis à
12.9.3.1 et 12.9.3.2.
"""

import math
from dataclasses import dataclass

from moteur.commun.groupe_centre import clous_de_chaque_rangee
from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux.tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes import (  # noqa: E501
    Clou,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ANGLE_LIMITE,
    EPAISSEUR_MINIMALE_PLAQUE_D_ACIER,
    Disposition,
    DispositionAAngle,
    disposition_des_clous,
    disposition_des_clous_a_angle,
    espacements_retenus,
    espacements_trop_petits,
    epaisseur_minimale_element_central,
    epaisseur_minimale_element_cote_tete,
    espacements_minimaux_sur_la_face,
    penetration_minimale_element_cote_pointe,
)

EDITION = "csa_o86_19"
PHI = 0.8  # 12.9.3.1 (p. 256)

# 12.9.3.2 (p. 257) : « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à g)
# doivent être considérés. Pour les assemblages à trois éléments, seules les formules a), c), d) et g)
# doivent être considérées. »
MODES_DEUX_ELEMENTS = ("a", "b", "d", "e", "f", "g")
MODES_TROIS_ELEMENTS = ("a", "c", "d", "g")

# 12.9.3.2 (p. 258) : densité relative G des panneaux structuraux
G_CONTREPLAQUE_SAPIN_DE_DOUGLAS = 0.49
G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB = 0.42

# 12.9.3.2 (p. 259) : deux sortes d'acier, avec leur K_sp et leur phi_acier
ACIER_DOUX_CSA_S16 = "acier doux visé par CSA S16"
ACIER_FORME_A_FROID_CSA_S136 = "acier de faible épaisseur formé à froid visé par CSA S136"
_K_SP = {ACIER_DOUX_CSA_S16: 3.0, ACIER_FORME_A_FROID_CSA_S136: 2.7}
_PHI_ACIER = {ACIER_DOUX_CSA_S16: 0.80, ACIER_FORME_A_FROID_CSA_S136: 0.4}
PHI_BOIS = 0.8  # 12.9.3.2 (p. 259) : phi_bois des éléments en bois d'assemblages par clous et pointes

# 12.9.3.2 (p. 258) : deux sortes de panneaux structuraux, chacune avec sa densité relative G
PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS = "contreplaqué en sapin de Douglas"
PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB = "contreplaqué de résineux canadiens ou OSB"
_G_DES_PANNEAUX = {
    PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS: G_CONTREPLAQUE_SAPIN_DE_DOUGLAS,
    PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB: G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB,
}

# 12.9.3.2, note (p. 259) : « La résistance en traction minimale prévue de l'acier, f_u, est précisée dans
# les normes pertinentes, p. ex. » ces trois nuances. MPa, par sorte d'acier.
F_U_DE_LA_NOTE = {
    ACIER_DOUX_CSA_S16: {"300W ou 350W (CSA G40.21)": 450, "A36 (ASTM A36/A36M)": 400},
    ACIER_FORME_A_FROID_CSA_S136: {"SS 230": 310},
}


@dataclass(frozen=True)
class Plaque:
    """
    Élément côté tête qui n'est pas en bois de sciage : plaque d'acier ou panneau structural (12.9.3.2).

    Attributes:
        materiau (str): ACIER_DOUX_CSA_S16, ACIER_FORME_A_FROID_CSA_S136,
            PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS ou PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB.
        f_u (float | None): Résistance ultime en traction de l'acier, MPa (note de 12.9.3.2 : F_U_DE_LA_NOTE).
            Obligatoire pour l'acier ; None pour un panneau, dont G vient de l'article.

    Raises:
        ValueError: Si le matériau est inconnu, si f_u manque ou n'est pas positive pour l'acier, ou si f_u est
            donnée pour un panneau.
    """

    materiau: str
    f_u: float | None = None

    def __post_init__(self) -> None:
        if self.materiau not in _K_SP and self.materiau not in _G_DES_PANNEAUX:
            raise ValueError(f"12.9.3.2 : matériau de la plaque inconnu ({self.materiau!r}).")
        if self.en_acier and (self.f_u is None or not self.f_u > 0):
            raise ValueError("12.9.3.2 : entrer f_u, la résistance ultime en traction de l'acier (plus grande que 0 MPa).")
        if not self.en_acier and self.f_u is not None:
            raise ValueError("12.9.3.2 : f_u ne vaut que pour l'acier, pas pour un panneau structural.")

    @property
    def en_acier(self) -> bool:
        """True pour les deux aciers, False pour les panneaux structuraux."""
        return self.materiau in _K_SP

    @property
    def G(self) -> float | None:
        """Densité relative G du panneau (12.9.3.2, p. 258) ; None pour l'acier."""
        return _G_DES_PANNEAUX.get(self.materiau)

    @property
    def nom(self) -> str:
        """Nom de l'élément pour la trace, ex. « Plaque en acier doux visé par CSA S16 »."""
        return f"{'Plaque en' if self.en_acier else 'Panneau en'} {self.materiau}"


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.9.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# FONCTIONS SIMPLES (dans l'ordre de la norme)

# --- 12.9.3.1 Généralités

def N_u(n_u: float, K_D: float = 1, K_SF: float = 1, K_T: float = 1) -> float:
    """
    12.9.3.1 Généralités : résistance latérale de l'assemblage, N_u (p. 256).

    N_u = n_u (K_D K_SF K_T)

    Args:
        n_u (float): Résistance latérale unitaire de l'assemblage, par plan de cisaillement, N
            (12.9.3.2).
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1, qui renvoie
            à 5.3.2). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation (12.2.1.7.2).
            Default to 1.
        K_T (float, optional): Coefficient de traitement (12.2.1.7.3). Default to 1.

    Returns:
        float: N_u, N.
    """
    return n_u * (K_D * K_SF * K_T)


def J_E(clouage_en_fil_de_bout: bool = False) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif au clouage en fil de bout, J_E (p. 256).

    J_E = 0,67 pour le clouage en fil de bout ; 1,0 pour tous les autres cas.

    Args:
        clouage_en_fil_de_bout (bool, optional): Les clous sont enfoncés dans le bout de l'élément
            (fil de bout). Default to False.

    Returns:
        float: J_E.
    """
    return 0.67 if clouage_en_fil_de_bout else 1.0


def J_A(clouage_en_biais: bool = False) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif au clouage en biais, J_A (p. 257).

    J_A = 0,83 « pour le clouage en biais où les clous sont amorcés au tiers environ de leur longueur
    depuis l'extrémité d'un élément et enfoncés à un angle de 30° environ par rapport au fil de
    l'élément » ; 1,00 pour les cas autres que le clouage en biais.

    Args:
        clouage_en_biais (bool, optional): Clouage en biais tel que décrit ci-dessus. Default to False.

    Returns:
        float: J_A.
    """
    return 0.83 if clouage_en_biais else 1.00


# Attache en biais : angle entre l'attache et la perpendiculaire à la face des éléments (décision de Gabriel, issue
# #217, 30 déc. 2026). La norme écrit « à un angle de 30° environ par rapport au fil de l'élément » (12.9.3.1, p. 257 ;
# 12.11.3.1, p. 263) ; les pièces étant superposées, l'attache fait ici 60° avec leur fil.
ANGLE_EN_BIAIS = 30.0  # degrés


def profondeur_en_biais(longueur: float) -> float:
    """
    12.9.3.1 et 12.11.3.1 : profondeur atteinte par une attache en biais, mesurée perpendiculairement au plan de
    cisaillement, à partir de la face côté tête.

    La norme décrit la pose, sans formule. Décision de Gabriel (issue #217, 30 déc. 2026) : la pose en biais est la
    pose normale (éléments superposés) avec une attache inclinée de 30° par rapport à la perpendiculaire à la face.
    La profondeur est donc longueur x cos 30°, au lieu de la longueur. t_1 reste l'épaisseur de l'élément côté tête.

    Args:
        longueur (float): Longueur de l'attache, mm.

    Returns:
        float: Profondeur totale, élément côté tête compris, mm.
    """
    _verifier_positif(longueur=longueur)
    return longueur * math.cos(math.radians(ANGLE_EN_BIAIS))


def t_1_au_bout(distance_de_bout: float) -> float:
    """
    12.9.3.1 et 12.11.3.1 : t_1 d'une attache en biais qui assemble le bout d'une pièce sur l'autre (ex. montant sur
    lisse), règle de Gabriel (issue #221, 30 déc. 2026).

    L'attache entre dans la face de la pièce de bout, à la distance a de son extrémité (tableau 12.25), à 30° de son
    fil. t_1 est mesuré perpendiculairement à cette face, jusqu'au joint : t_1 = a x tan 30°.

    Args:
        distance_de_bout (float): Distance a entre l'attache et l'extrémité de la pièce de bout, mm.

    Returns:
        float: t_1, mm.
    """
    _verifier_positif(distance_de_bout=distance_de_bout)
    return distance_de_bout * math.tan(math.radians(ANGLE_EN_BIAIS))


def J_B(clous_rivetes: bool = False, nombre_d_elements: int = 2) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif au rivetage des clous, J_B (p. 257).

    J_B = 1,6 « pour les clous rivetés du côté éloigné d'un assemblage à deux éléments » ;
    1,0 « pour les clous non rivetés ou dans le cas d'un assemblage à trois éléments ou plus ».

    Args:
        clous_rivetes (bool, optional): Clous rivetés (repliés) du côté éloigné. Default to False.
        nombre_d_elements (int, optional): Nombre d'éléments assemblés (2, 3 ou plus ; pas de symbole
            dans la norme). Default to 2.

    Returns:
        float: J_B.
    """
    _verifier_positif(nombre_d_elements=nombre_d_elements)
    # Le gain de 1,6 ne vaut que pour un assemblage à deux éléments : à trois éléments ou plus, les
    # clous rivetés prennent 1,0, comme les clous non rivetés.
    return 1.6 if clous_rivetes and nombre_d_elements == 2 else 1.0


def J_D(diaphragme_ou_mur_de_refend: bool = False) -> float:
    """
    12.9.3.1 Généralités : coefficient relatif aux diaphragmes et murs de refend, J_D (p. 257).

    J_D = 1,3 « pour les attaches utilisées dans un diaphragme ou un mur de refend » ; 1,0 pour tous
    les autres cas.

    Args:
        diaphragme_ou_mur_de_refend (bool, optional): Attaches d'un diaphragme ou d'un mur de refend.
            Default to False.

    Returns:
        float: J_D.
    """
    return 1.3 if diaphragme_ou_mur_de_refend else 1.0


def J_F(J_E: float = 1, J_A: float = 1, J_B: float = 1, J_D: float = 1) -> float:
    """
    12.9.3.1 Généralités : produit des coefficients J, J_F (p. 256).

    J_F = J_E J_A J_B J_D

    Args:
        J_E, J_A, J_B, J_D (float, optional): Coefficients de 12.9.3.1 (fonctions J_E(), J_A(),
            J_B() et J_D()). Default to 1.

    Returns:
        float: J_F.
    """
    return J_E * J_A * J_B * J_D


def N_r(N_u: float, n_F: int, n_S: int, J_F: float = 1) -> float:
    """
    12.9.3.1 Généralités : résistance latérale pondérée de l'assemblage, N_r (p. 256).

    N_r = phi N_u n_F n_S J_F, phi = 0,8

    Args:
        N_u (float): Résistance latérale de l'assemblage, N (fonction N_u()).
        n_F (int): Nombre d'attaches dans l'assemblage.
        n_S (int): Nombre de plans de cisaillement par attache.
        J_F (float, optional): Produit des coefficients J (fonction J_F()). Default to 1.

    Returns:
        float: N_r, N.
    """
    _verifier_positif(n_F=n_F, n_S=n_S)
    return PHI * N_u * n_F * n_S * J_F


def nombre_de_clous_requis(N_f: float, N_u: float, n_S: int, J_F: float = 1) -> int:
    """
    12.9.3.1 Généralités (p. 256) : plus petit nombre de clous n_F tel que N_f <= N_r.

    N_r = phi N_u n_F n_S J_F est proportionnelle à n_F, donc n_F = plafond(N_f / N_r d'un seul clou).
    La norme ne donne pas de nombre minimal de clous : le résultat peut être 1.

    Args:
        N_f (float): Charge pondérée sur l'assemblage (12.4.4.2), kN (> 0).
        N_u (float): Résistance latérale de l'assemblage, N (fonction N_u()).
        n_S (int): Nombre de plans de cisaillement par attache.
        J_F (float, optional): Produit des coefficients J (fonction J_F()). Default to 1.

    Returns:
        int: Nombre de clous (au moins 1).
    """
    _verifier_positif(N_f=N_f, N_u=N_u, J_F=J_F)

    def respecte(n_F: int) -> bool:
        # Même comparaison que la vérification de la trace (kN), avant tout arrondi
        return verifier_etat_limite_ultime(N_f, N_r(N_u, n_F, n_S, J_F) / 1000).respecte

    n_F = max(1, math.ceil(N_f * 1000 / N_r(N_u, 1, n_S, J_F)))  # 1 kN = 1000 N
    # L'arrondi des nombres à virgule peut décaler le plafond d'un clou quand N_f = N_r exactement
    # (ratio = 1.00) : le nombre est ajusté pour être le plus petit qui respecte la vérification.
    if n_F > 1 and respecte(n_F - 1):
        n_F -= 1
    elif not respecte(n_F):
        n_F += 1
    return n_F


# --- 12.9.3.2 Résistance latérale unitaire : résistances à l'enfoncement f_1, f_2, f_3 et f_y

def J_x(bois_lamelle_croise: bool = False) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : coefficient J_x des résistances à l'enfoncement (p. 258).

    J_x = 0,9 pour le bois lamellé-croisé ; 1,0 pour tous les autres cas.

    Args:
        bois_lamelle_croise (bool, optional): L'élément est en bois lamellé-croisé. Default to False.

    Returns:
        float: J_x.
    """
    return 0.9 if bois_lamelle_croise else 1.0


def f_1_bois(G: float, d_F: float, J_x: float = 1) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement d'un élément en bois, f_1 ou
    f_2 (p. 258).

    « Pour les éléments en bois : f_1 = f_2 = 50 G (1 - 0,01 d_F) J_x »

    La même formule donne f_1 (élément latéral) et f_2 (élément côté pointe, ou élément central d'un
    assemblage à trois éléments) : chacun avec le G de son élément.

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        J_x (float, optional): 0,9 pour le bois lamellé-croisé, 1,0 sinon (fonction J_x()).
            Default to 1.

    Returns:
        float: f_1 (ou f_2), MPa.
    """
    _verifier_positif(G=G, d_F=d_F)
    return 50 * G * (1 - 0.01 * d_F) * J_x


def f_3(G: float, d_F: float, J_x: float = 1) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement de l'élément en bois côté
    pointe (deux éléments) ou de l'élément central (trois éléments), f_3 (p. 258).

    f_3 = 110 G^1,8 (1 - 0,01 d_F) J_x

    Seule la formule pour le bois est donnée : f_3 vise toujours un élément en bois (modes d), e) et g)).

    Args:
        G (float): Densité relative moyenne de l'élément (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        J_x (float, optional): 0,9 pour le bois lamellé-croisé, 1,0 sinon (fonction J_x()).
            Default to 1.

    Returns:
        float: f_3, MPa.
    """
    _verifier_positif(G=G, d_F=d_F)
    return 110 * G**1.8 * (1 - 0.01 * d_F) * J_x


def f_1_panneau_structural(G: float, d_F: float) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement d'un panneau structural, f_1 ou
    f_2 (p. 258).

    « Pour les panneaux structuraux : f_1 = f_2 = 104 G (1 - 0,1 d_F) »

    Args:
        G (float): 0,49 pour le contreplaqué en sapin de Douglas ; 0,42 pour le contreplaqué de
            résineux canadiens et OSB (constantes G_CONTREPLAQUE_...).
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: f_1 (ou f_2), MPa.

    Raises:
        ValueError: Si (1 - 0,1 d_F) <= 0 (d_F >= 10 mm) : la formule ne donne plus de résistance.
    """
    _verifier_positif(G=G, d_F=d_F)
    # Le terme (1 - 0,1 d_F) devient nul à d_F = 10 mm : la formule ne s'applique plus au-delà.
    if 1 - 0.1 * d_F <= 0:
        raise ValueError(
            f"12.9.3.2 : f_1 = 104 G (1 - 0,1 d_F) d'un panneau structural est nulle ou négative avec "
            f"d_F = {d_F:g} mm (10 mm ou plus) : calcul refusé."
        )
    return 104 * G * (1 - 0.1 * d_F)


def K_sp(acier: str) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : coefficient K_sp de l'acier (p. 259).

    K_sp = 3,0 pour l'acier doux visé par CSA S16 ; 2,7 pour l'acier de faible épaisseur formé à froid
    visé par CSA S136.

    Args:
        acier (str): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136.

    Returns:
        float: K_sp.
    """
    if acier not in _K_SP:
        raise ValueError(f"12.9.3.2 : acier inconnu ({acier!r}).")
    return _K_SP[acier]


def phi_acier(acier: str) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : coefficient de résistance des éléments en acier
    d'assemblages par clous et pointes, phi_acier (p. 259).

    phi_acier = 0,80 pour l'acier doux visé par CSA S16 ; 0,4 pour l'acier de faible épaisseur formé à
    froid visé par CSA S136.

    Args:
        acier (str): ACIER_DOUX_CSA_S16 ou ACIER_FORME_A_FROID_CSA_S136.

    Returns:
        float: phi_acier.
    """
    if acier not in _PHI_ACIER:
        raise ValueError(f"12.9.3.2 : acier inconnu ({acier!r}).")
    return _PHI_ACIER[acier]


def f_1_acier(K_sp: float, phi_acier: float, f_u: float, phi_bois: float = PHI_BOIS) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : résistance à l'enfoncement d'un élément en acier, f_1 ou
    f_2 (p. 259).

    « Pour l'acier : f_1 = f_2 = K_sp (phi_acier / phi_bois) f_u », phi_bois = 0,8

    Args:
        K_sp (float): Coefficient de l'acier (fonction K_sp()).
        phi_acier (float): Coefficient de résistance de l'acier (fonction phi_acier()).
        f_u (float): Résistance ultime en traction de l'acier, MPa (note de 12.9.3.2 : ex. 400 MPa
            pour l'ASTM A36/A36M, 450 MPa pour les nuances 300W et 350W de CSA G40.21, 310 MPa pour
            l'acier formé à froid de nuance SS 230).
        phi_bois (float, optional): Coefficient de résistance des éléments en bois. Default to 0,8.

    Returns:
        float: f_1 (ou f_2), MPa.
    """
    _verifier_positif(K_sp=K_sp, phi_acier=phi_acier, f_u=f_u, phi_bois=phi_bois)
    return K_sp * (phi_acier / phi_bois) * f_u


def f_y(d_F: float) -> float:
    """
    12.9.3.2 Résistance latérale unitaire : limite d'élasticité de l'attache en flexion, f_y (p. 259).

    f_y = 50 (16 - d_F)

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: f_y, MPa.

    Raises:
        ValueError: Si d_F >= 16 mm : f_y serait nulle ou négative.
    """
    _verifier_positif(d_F=d_F)
    if d_F >= 16:
        raise ValueError(
            f"12.9.3.2 : f_y = 50 (16 - d_F) est nulle ou négative avec d_F = {d_F:g} mm (16 mm ou plus) : "
            f"calcul refusé."
        )
    return 50 * (16 - d_F)


# --- 12.9.3.2 Résistance latérale unitaire : modes de rupture a) à g) (p. 257-258)

def n_u_a(f_1: float, d_F: float, t_1: float) -> float:
    """
    12.9.3.2 a) Résistance latérale unitaire, mode de rupture a) (p. 257).

    a) f_1 d_F t_1

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Épaisseur de l'élément côté tête (voir n_u()), mm.

    Returns:
        float: Valeur du mode a), N.
    """
    return f_1 * d_F * t_1


def n_u_b(f_2: float, d_F: float, t_2: float) -> float:
    """
    12.9.3.2 b) Résistance latérale unitaire, mode de rupture b) (p. 257). Deux éléments seulement.

    b) f_2 d_F t_2

    Args:
        f_2 (float): Résistance à l'enfoncement de l'élément côté pointe (élément principal), MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe, mm.

    Returns:
        float: Valeur du mode b), N.
    """
    return f_2 * d_F * t_2


def n_u_c(f_2: float, d_F: float, t_2: float) -> float:
    """
    12.9.3.2 c) Résistance latérale unitaire, mode de rupture c) (p. 257). Trois éléments seulement.

    c) 1/2 f_2 d_F t_2

    Args:
        f_2 (float): Résistance à l'enfoncement de l'élément central, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_2 (float): Épaisseur de l'élément central, mm.

    Returns:
        float: Valeur du mode c), N.
    """
    return 0.5 * f_2 * d_F * t_2


def _racine_des_modes_d_e_g(coefficient: float, f_1: float, f_3: float, f_y: float) -> float:
    """Terme commun des modes d), e) et g) : racine de (coefficient x f_3 / (f_1 + f_3) x f_y / f_1)."""
    return math.sqrt(coefficient * f_3 / (f_1 + f_3) * f_y / f_1)


def n_u_d(f_1: float, f_3: float, f_y: float, d_F: float, t_1: float) -> float:
    """
    12.9.3.2 d) Résistance latérale unitaire, mode de rupture d) (p. 257).

    d) f_1 d_F² ( racine( 1/6 x f_3 / (f_1 + f_3) x f_y / f_1 ) + 1/5 x t_1 / d_F )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_3 (float): Résistance à l'enfoncement de l'élément en bois côté pointe (deux éléments) ou de
            l'élément central (trois éléments), MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Épaisseur de l'élément côté tête (voir n_u()), mm.

    Returns:
        float: Valeur du mode d), N.
    """
    return f_1 * d_F**2 * (_racine_des_modes_d_e_g(1 / 6, f_1, f_3, f_y) + 1 / 5 * t_1 / d_F)


def n_u_e(f_1: float, f_3: float, f_y: float, d_F: float, t_2: float) -> float:
    """
    12.9.3.2 e) Résistance latérale unitaire, mode de rupture e) (p. 257). Deux éléments seulement.

    e) f_1 d_F² ( racine( 1/6 x f_3 / (f_1 + f_3) x f_y / f_1 ) + 1/5 x t_2 / d_F )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_3 (float): Résistance à l'enfoncement de l'élément en bois côté pointe, MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe, mm.

    Returns:
        float: Valeur du mode e), N.
    """
    return f_1 * d_F**2 * (_racine_des_modes_d_e_g(1 / 6, f_1, f_3, f_y) + 1 / 5 * t_2 / d_F)


def n_u_f(f_1: float, f_2: float, d_F: float, t_1: float, t_2: float) -> float:
    """
    12.9.3.2 f) Résistance latérale unitaire, mode de rupture f) (p. 258). Deux éléments seulement.

    f) f_1 d_F² x 1/5 x ( t_1 / d_F + f_2 / f_1 x t_2 / d_F )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_2 (float): Résistance à l'enfoncement de l'élément côté pointe (élément principal), MPa.
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1 (float): Épaisseur de l'élément côté tête, mm.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe, mm.

    Returns:
        float: Valeur du mode f), N.
    """
    return f_1 * d_F**2 * 1 / 5 * (t_1 / d_F + f_2 / f_1 * t_2 / d_F)


def n_u_g(f_1: float, f_3: float, f_y: float, d_F: float) -> float:
    """
    12.9.3.2 g) Résistance latérale unitaire, mode de rupture g) (p. 258).

    g) f_1 d_F² racine( 2/3 x f_3 / (f_1 + f_3) x f_y / f_1 )

    Args:
        f_1 (float): Résistance à l'enfoncement de l'élément latéral, MPa.
        f_3 (float): Résistance à l'enfoncement de l'élément en bois côté pointe (deux éléments) ou de
            l'élément central (trois éléments), MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        float: Valeur du mode g), N.
    """
    return f_1 * d_F**2 * _racine_des_modes_d_e_g(2 / 3, f_1, f_3, f_y)


def modes_de_rupture(
    nombre_d_elements: int,
    d_F: float,
    t_1: float,
    t_2: float,
    f_1: float,
    f_2: float,
    f_3: float,
    f_y: float,
) -> dict[str, float]:
    """
    12.9.3.2 Résistance latérale unitaire : valeurs des modes de rupture à considérer (p. 257).

    « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à g) doivent être
    considérés. Pour les assemblages à trois éléments, seules les formules a), c), d) et g) doivent
    être considérées. »

    Le sens de t_1, t_2, f_2 et f_3 dépend du nombre d'éléments (p. 258) :
    - deux éléments : t_1 = épaisseur de l'élément côté tête ; t_2 = profondeur de pénétration dans
      l'élément côté pointe (élément principal) ; f_2 = résistance de l'élément côté pointe (modes b) et
      f)) ; f_3 = résistance de l'élément en bois côté pointe (modes d), e) et g)) ;
    - trois éléments : t_1 = épaisseur de l'élément côté tête ou profondeur de pénétration dans
      l'élément côté pointe, « le moindre des deux » (voir 12.9.2.2) ; t_2 = épaisseur de l'élément
      central ; f_2 et f_3 = résistances de l'élément central (mode c) pour f_2, modes d) et g) pour f_3).

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1, t_2 (float): Épaisseurs ou pénétrations décrites ci-dessus, mm.
        f_1, f_2, f_3 (float): Résistances à l'enfoncement décrites ci-dessus, MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.

    Returns:
        dict[str, float]: Lettre du mode (« a » à « g ») -> valeur, N, pour les modes à considérer
            seulement, dans l'ordre de la norme.

    Raises:
        ValueError: Si nombre_d_elements n'est pas 2 ou 3, ou si une valeur est nulle ou négative.
    """
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.9.3.2 : la norme donne les modes de rupture des assemblages à deux ou à trois éléments "
            f"seulement (valeur reçue : {nombre_d_elements})."
        )
    _verifier_positif(d_F=d_F, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_2, f_3=f_3, f_y=f_y)
    toutes = {
        "a": lambda: n_u_a(f_1, d_F, t_1),
        "b": lambda: n_u_b(f_2, d_F, t_2),
        "c": lambda: n_u_c(f_2, d_F, t_2),
        "d": lambda: n_u_d(f_1, f_3, f_y, d_F, t_1),
        "e": lambda: n_u_e(f_1, f_3, f_y, d_F, t_2),
        "f": lambda: n_u_f(f_1, f_2, d_F, t_1, t_2),
        "g": lambda: n_u_g(f_1, f_3, f_y, d_F),
    }
    a_considerer = MODES_DEUX_ELEMENTS if nombre_d_elements == 2 else MODES_TROIS_ELEMENTS
    return {lettre: toutes[lettre]() for lettre in a_considerer}


def n_u(
    nombre_d_elements: int,
    d_F: float,
    t_1: float,
    t_2: float,
    f_1: float,
    f_2: float,
    f_3: float,
    f_y: float,
) -> float:
    """
    12.9.3.2 Résistance latérale unitaire, n_u, par plan de cisaillement (p. 257).

    « La résistance latérale unitaire, n_u par plan de cisaillement, doit être la valeur moindre
    calculée à l'aide des alinéas a) à g). » Seuls les modes à considérer selon le nombre d'éléments
    entrent dans le minimum (voir modes_de_rupture(), qui décrit le sens de t_1, t_2, f_2 et f_3 selon
    le nombre d'éléments).

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de l'attache, mm.
        t_1, t_2 (float): Épaisseurs ou pénétrations (voir modes_de_rupture()), mm.
        f_1, f_2, f_3 (float): Résistances à l'enfoncement (voir modes_de_rupture()), MPa.
        f_y (float): Limite d'élasticité de l'attache en flexion, MPa.

    Returns:
        float: n_u, N.
    """
    return min(modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y).values())


# FONCTION DE VÉRIFICATION

def _sous_le_minimum(valeur: float, minimum: float) -> bool:
    """
    Vrai si une épaisseur ou une pénétration (mm) est sous son minimum de 12.9.2.2 (« >= »).

    Une valeur égale au minimum est acceptée, même si l'arrondi des nombres à virgule la rend un peu
    plus petite (ex. 56.3 mm - 38 mm = 18.299999… mm pour un minimum de 5 x 3.66 mm = 18.3 mm) :
    l'écart de 1e-9 mm est sans importance physique.
    """
    return valeur < minimum - 1e-9

# Formules des modes de rupture de 12.9.3.2 (p. 257-258), en LaTeX, pour la trace
_FORMULES_DES_MODES = {
    "a": r"f_1 \, d_F \, t_1",
    "b": r"f_2 \, d_F \, t_2",
    "c": r"\frac{1}{2} \, f_2 \, d_F \, t_2",
    "d": r"f_1 \, d_F^2 \left( \sqrt{\frac{1}{6} \, \frac{f_3}{f_1 + f_3} \, \frac{f_y}{f_1}}"
         r" + \frac{1}{5} \, \frac{t_1}{d_F} \right)",
    "e": r"f_1 \, d_F^2 \left( \sqrt{\frac{1}{6} \, \frac{f_3}{f_1 + f_3} \, \frac{f_y}{f_1}}"
         r" + \frac{1}{5} \, \frac{t_2}{d_F} \right)",
    "f": r"f_1 \, d_F^2 \, \frac{1}{5} \left( \frac{t_1}{d_F} + \frac{f_2}{f_1} \, \frac{t_2}{d_F} \right)",
    "g": r"f_1 \, d_F^2 \sqrt{\frac{2}{3} \, \frac{f_3}{f_1 + f_3} \, \frac{f_y}{f_1}}",
}


def _substitution_du_mode(lettre: str, d_F: float, t_1: float, t_2: float, f_1: float, f_2: float,
                          f_3: float, f_y: float) -> str:
    """Formule d'un mode de rupture avec les valeurs remplacées, en LaTeX (trace seulement)."""
    racine = {
        "1/6": rf"\sqrt{{\frac{{1}}{{6}} \times \frac{{{cs(f_3)}}}{{{cs(f_1)}+{cs(f_3)}}} \times "
               rf"\frac{{{cs(f_y)}}}{{{cs(f_1)}}}}}",
        "2/3": rf"\sqrt{{\frac{{2}}{{3}} \times \frac{{{cs(f_3)}}}{{{cs(f_1)}+{cs(f_3)}}} \times "
               rf"\frac{{{cs(f_y)}}}{{{cs(f_1)}}}}}",
    }
    return {
        "a": rf"{cs(f_1)} \times {cs(d_F)} \times {cs(t_1)}",
        "b": rf"{cs(f_2)} \times {cs(d_F)} \times {cs(t_2)}",
        "c": rf"\frac{{1}}{{2}} \times {cs(f_2)} \times {cs(d_F)} \times {cs(t_2)}",
        "d": rf"{cs(f_1)} \times {cs(d_F)}^2 \left( {racine['1/6']} + \frac{{1}}{{5}} \times "
             rf"\frac{{{cs(t_1)}}}{{{cs(d_F)}}} \right)",
        "e": rf"{cs(f_1)} \times {cs(d_F)}^2 \left( {racine['1/6']} + \frac{{1}}{{5}} \times "
             rf"\frac{{{cs(t_2)}}}{{{cs(d_F)}}} \right)",
        "f": rf"{cs(f_1)} \times {cs(d_F)}^2 \times \frac{{1}}{{5}} \left( \frac{{{cs(t_1)}}}{{{cs(d_F)}}} + "
             rf"\frac{{{cs(f_2)}}}{{{cs(f_1)}}} \times \frac{{{cs(t_2)}}}{{{cs(d_F)}}} \right)",
        "g": rf"{cs(f_1)} \times {cs(d_F)}^2 \times {racine['2/3']}",
    }[lettre]


# Étapes communes aux clous (12.9) et aux vis à bois (12.11), qui ont les mêmes formules et la même figure 12.17 :
# le calcul et sa trace sont écrits une seule fois, avec les articles et les mots propres à chaque attache.

@dataclass(frozen=True)
class SorteDAttache:
    """
    Articles et mots propres à une sorte d'attache, pour la trace et les messages de refus.

    Attributes:
        article_configuration (str): Article des épaisseurs et de la pénétration minimales (figure 12.17).
        article_resistance (str): Article de la résistance latérale unitaire n_u.
        article_en_biais (str): Article qui décrit la pose en biais (J_A).
        le_nom, du_nom, un_nom_plus_long (str): Nom de l'attache, accordé (ex. « le clou », « du clou »,
            « un clou plus long »).
        article_disposition (str): Article de la disposition sur la face (tableau 12.25 et figure 12.16).
        nom, pluriel (str): Nom de l'attache, sans article (« clou » et « clous », « vis » et « vis »).
        accord (str): Terminaison des adjectifs au singulier : « » (masculin) ou « e » (féminin).
    """

    article_configuration: str
    article_resistance: str
    article_en_biais: str
    le_nom: str
    du_nom: str
    un_nom_plus_long: str
    article_disposition: str
    nom: str
    pluriel: str
    accord: str

    # Descriptions des grandeurs de la disposition dans la trace : la page les cherche par ces mêmes mots
    @property
    def rangees_proposees(self) -> str:
        return f"Rangées de {self.pluriel} proposées"

    @property
    def par_rangee_proposes(self) -> str:
        return f"{self.pluriel.capitalize()} par rangée proposé{self.accord}s"

    @property
    def de_chaque_rangee(self) -> str:
        return f"{self.pluriel.capitalize()} de chaque rangée, centré{self.accord}s sur l'axe des éléments"

    @property
    def decales(self) -> str:
        return f"{self.pluriel.capitalize()} décalé{self.accord}s"

    @property
    def nombre_maximal(self) -> str:
        return f"Nombre maximal de {self.pluriel}"


CLOU = SorteDAttache("12.9.2.2", "12.9.3.2", "12.9.3.1", "le clou", "du clou", "un clou plus long",
                     "12.9.2.1", "clou", "clous", "")


def etapes_de_la_configuration(
    r: Resultat,
    attache: SorteDAttache,
    d_F: float,
    longueur: float,
    epaisseur_de_l_element_cote_tete: float,
    epaisseur_de_l_element_principal: float,
    epaisseur_de_l_element_cote_pointe: float | None = None,
    plaque: Plaque | None = None,
    en_biais: bool = False,
    distance_de_bout: float | None = None,
) -> float:
    """
    12.9.2.2 et 12.11.2.4, figure 12.17 (p. 256) : épaisseurs minimales et profondeur de pénétration, ajoutées
    à la trace. Une exigence non respectée refuse le calcul.

    Args:
        r (Resultat): Trace à compléter.
        attache (SorteDAttache): Clou ou vis à bois (articles et mots des messages).
        d_F (float): Diamètre nominal de l'attache, mm.
        longueur (float): Longueur de l'attache, mm.
        epaisseur_de_l_element_cote_tete (float): mm.
        epaisseur_de_l_element_principal (float): Élément côté pointe (deux éléments) ou élément central (trois
            éléments), mm.
        epaisseur_de_l_element_cote_pointe (float | None, optional): Trois éléments seulement, mm. Default to
            None (deux éléments).
        plaque (Plaque | None, optional): Plaque côté tête. Default to None (élément en bois).
        en_biais (bool, optional): Attache en biais (profondeur_en_biais()). Default to False.
        distance_de_bout (float | None, optional): En biais, bout d'une pièce sur l'autre (t_1_au_bout()) : distance
            a, mm. L'élément côté tête est la pièce de bout. Default to None (pièces superposées).

    Returns:
        float: Profondeur de pénétration dans l'élément côté pointe, mm.

    Raises:
        ValueError: Si une épaisseur ou la pénétration est sous son minimum, ou si une attache en biais est demandée
            avec trois éléments ou une plaque, ou ressort de la pièce de bout avant le joint.
    """
    trois_elements = epaisseur_de_l_element_cote_pointe is not None
    if en_biais and (trois_elements or plaque is not None):
        # Géométrie validée pour deux éléments en bois (issues #217 et #221)
        raise ValueError(
            f"{attache.article_en_biais} : la pose en biais est calculée pour deux éléments en bois seulement."
        )
    # Élément côté tête : trois minimums dans la figure, selon son matériau
    if plaque is None:
        formule, substitution, regle = r"3 \, d_F", rf"3 \times {cs(d_F)}", "3 d_F = "
        minimum = epaisseur_minimale_element_cote_tete(d_F, contreplaque_ou_osb=False)
    elif plaque.en_acier:
        minimum = EPAISSEUR_MINIMALE_PLAQUE_D_ACIER  # valeur fixe, sans formule
        formule, substitution, regle = r"\text{plaque d'acier}", "0.9", ""
    else:
        formule, substitution = r"\max(2.5 \, d_F ; 7.5)", rf"\max(2.5 \times {cs(d_F)} ; 7.5)"
        regle = "2.5 d_F et 7.5 mm (panneau structural), soit "
        minimum = epaisseur_minimale_element_cote_tete(d_F, contreplaque_ou_osb=True)
    minimum_cote_tete = r.ajouter_etape(Etape(
        attache.article_configuration, "Épaisseur minimale de l'élément côté tête (figure 12.17)", "",
        formule, substitution, minimum, "mm", "dimension",
    ))
    if _sous_le_minimum(epaisseur_de_l_element_cote_tete, minimum_cote_tete):
        raise ValueError(
            f"{attache.article_configuration} (figure 12.17) : l'élément côté tête doit avoir au moins {regle}"
            f"{minimum_cote_tete:.1f} mm d'épaisseur (épaisseur entrée : {epaisseur_de_l_element_cote_tete:g} mm)."
        )
    if distance_de_bout is not None and t_1_au_bout(distance_de_bout) > epaisseur_de_l_element_cote_tete:
        raise ValueError(
            f"{attache.article_en_biais} : en biais, {attache.le_nom} ressort de la pièce de bout avant le joint "
            f"(épaisseur d'au moins a x tan 30° = {t_1_au_bout(distance_de_bout):.1f} mm requise ; épaisseur entrée : "
            f"{epaisseur_de_l_element_cote_tete:g} mm)."
        )
    if trois_elements:
        minimum_central = r.ajouter_etape(Etape(
            attache.article_configuration, "Épaisseur minimale de l'élément central (figure 12.17)", "",
            r"8 \, d_F", rf"8 \times {cs(d_F)}",
            epaisseur_minimale_element_central(d_F, contreplaque_ou_osb=False), "mm", "dimension",
        ))
        if _sous_le_minimum(epaisseur_de_l_element_principal, minimum_central):
            raise ValueError(
                f"{attache.article_configuration} (figure 12.17) : l'élément central doit avoir au moins 8 d_F = "
                f"{minimum_central:.1f} mm d'épaisseur (épaisseur entrée : "
                f"{epaisseur_de_l_element_principal:g} mm)."
            )
        # L'attache traverse l'élément côté tête et l'élément central, puis pénètre dans l'élément côté
        # pointe, sans dépasser son épaisseur
        longueur_restante = longueur - epaisseur_de_l_element_cote_tete - epaisseur_de_l_element_principal
        epaisseur_cote_pointe = epaisseur_de_l_element_cote_pointe
        formule_penetration = (
            r"\min(\text{longueur " + attache.du_nom + r"} - \text{épaisseurs traversées} ; "
            r"\text{épaisseur côté pointe})"
        )
        substitution_penetration = (
            rf"\min({cs(longueur)} - {cs(epaisseur_de_l_element_cote_tete)} - "
            rf"{cs(epaisseur_de_l_element_principal)} ; {cs(epaisseur_cote_pointe)})"
        )
    else:
        # En biais, seule la profondeur perpendiculaire au joint compte. Avant le joint, l'attache traverse
        # l'épaisseur de l'élément côté tête ou, au bout d'une pièce, la distance a
        avant_le_joint = epaisseur_de_l_element_cote_tete if distance_de_bout is None else distance_de_bout
        longueur_restante = (profondeur_en_biais(longueur) if en_biais else longueur) - avant_le_joint
        epaisseur_cote_pointe = epaisseur_de_l_element_principal
        inclinaison = r" \times \cos 30°" if en_biais else ""
        formule_penetration = (
            r"\min(\text{longueur " + attache.du_nom + "}" + inclinaison + " - "
            + (r"\text{épaisseur côté tête}" if distance_de_bout is None else "a") + " ; "
            r"\text{épaisseur côté pointe})"
        )
        substitution_penetration = (
            rf"\min({cs(longueur)}{inclinaison} - {cs(avant_le_joint)} ; "
            rf"{cs(epaisseur_cote_pointe)})"
        )
    if longueur_restante <= 0:
        traversees = epaisseur_de_l_element_cote_tete + (epaisseur_de_l_element_principal if trois_elements else 0)
        if distance_de_bout is not None:
            raise ValueError(
                f"{attache.article_en_biais} : en biais, {attache.le_nom} de {longueur:g} mm n'atteint pas l'élément côté "
                f"pointe (distance de bout a = {distance_de_bout:.1f} mm). Choisir {attache.un_nom_plus_long}."
            )
        raise ValueError(
            f"{attache.article_configuration} : {attache.le_nom} de {longueur:g} mm n'atteint pas l'élément côté "
            f"pointe (épaisseurs traversées : {traversees:g} mm{', attache en biais' if en_biais else ''})."
        )
    penetration = r.ajouter_etape(Etape(
        attache.article_configuration, "Profondeur de pénétration dans l'élément côté pointe", "",
        formule_penetration, substitution_penetration, min(longueur_restante, epaisseur_cote_pointe),
        "mm", "dimension",
    ))
    minimum_penetration = r.ajouter_etape(Etape(
        attache.article_configuration, "Profondeur de pénétration minimale (figure 12.17)", "",
        r"5 \, d_F", rf"5 \times {cs(d_F)}", penetration_minimale_element_cote_pointe(d_F), "mm", "dimension",
    ))
    if _sous_le_minimum(penetration, minimum_penetration):
        raise ValueError(
            f"{attache.article_configuration} (figure 12.17) : la pointe doit pénétrer d'au moins 5 d_F = "
            f"{minimum_penetration:.1f} mm dans l'élément côté pointe (pénétration : {penetration:.1f} mm). "
            f"Choisir {attache.un_nom_plus_long}."
        )
    return penetration


def etapes_de_l_enfoncement(
    r: Resultat,
    attache: SorteDAttache,
    d_F: float,
    trois_elements: bool,
    epaisseur_de_l_element_cote_tete: float,
    epaisseur_de_l_element_principal: float,
    penetration: float,
    G: float,
    G_de_l_element_principal: float,
    plaque: Plaque | None = None,
    distance_de_bout: float | None = None,
) -> tuple[float, float, float, float, float]:
    """
    12.9.3.2 et 12.11.3.2 (p. 258, 259, 264 et 265) : t_1, t_2 et résistances à l'enfoncement f_1, f_2 et f_3,
    ajoutés à la trace.

    Args:
        r (Resultat): Trace à compléter.
        attache (SorteDAttache): Clou ou vis à bois.
        d_F (float): Diamètre nominal de l'attache, mm.
        trois_elements (bool): Assemblage à trois éléments (sinon deux) : change le sens de t_1 et de t_2.
        epaisseur_de_l_element_cote_tete, epaisseur_de_l_element_principal (float): mm.
        penetration (float): Profondeur de pénétration dans l'élément côté pointe, mm
            (etapes_de_la_configuration()).
        G (float): Densité relative moyenne de l'élément latéral en bois (ne sert pas avec une plaque).
        G_de_l_element_principal (float): Densité de l'élément côté pointe (deux éléments) ou central (trois).
        plaque (Plaque | None, optional): Plaque côté tête. Default to None (élément en bois).
        distance_de_bout (float | None, optional): En biais, bout d'une pièce sur l'autre : distance a, mm
            (t_1_au_bout()). Default to None.

    Returns:
        tuple[float, float, float, float, float]: t_1 et t_2 (mm), puis f_1, f_2 et f_3 (MPa).
    """
    nom_principal = "central" if trois_elements else "principal"
    if trois_elements:
        t_1 = r.ajouter_etape(Etape(
            attache.article_resistance, "Épaisseur de l'élément côté tête ou pénétration côté pointe, le moindre",
            "t_1",
            r"t_1 = \min(\text{épaisseur côté tête} ; \text{pénétration côté pointe})",
            rf"\min({cs(epaisseur_de_l_element_cote_tete)} ; {cs(penetration)})",
            min(epaisseur_de_l_element_cote_tete, penetration), "mm", "dimension",
        ))
        t_2 = r.ajouter_etape(Etape(
            attache.article_resistance, "Épaisseur de l'élément central", "t_2",
            r"t_2 = \text{épaisseur centrale}", cs(epaisseur_de_l_element_principal),
            epaisseur_de_l_element_principal, "mm", "dimension",
        ))
    else:
        if distance_de_bout is not None:
            t_1 = r.ajouter_etape(Etape(
                attache.article_en_biais, "Pénétration dans la pièce de bout, perpendiculaire à sa face", "t_1",
                r"t_1 = a \times \tan 30°", rf"{cs(distance_de_bout)} \times \tan 30°",
                t_1_au_bout(distance_de_bout), "mm", "dimension",
            ))
        else:
            t_1 = r.ajouter_etape(Etape(
                attache.article_resistance, "Épaisseur de l'élément côté tête", "t_1",
                r"t_1 = \text{épaisseur côté tête}", cs(epaisseur_de_l_element_cote_tete),
                epaisseur_de_l_element_cote_tete, "mm", "dimension",
            ))
        t_2 = r.ajouter_etape(Etape(
            attache.article_resistance, "Profondeur de pénétration dans l'élément côté pointe", "t_2",
            r"t_2 = \text{pénétration côté pointe}", cs(penetration), penetration, "mm", "dimension",
        ))
    # Éléments en bois : f_1 = f_2 = 50 G (1 - 0,01 d_F) J_x, J_x = 1,0 (bois de sciage).
    # Chacune avec le G de son élément : f_1, l'élément latéral ; f_2 et f_3, l'élément côté pointe
    # (deux éléments) ou central (trois éléments).
    def substitution_f(G_de_l_element: float) -> str:
        return rf"50 \times {cs(G_de_l_element)} \times (1 - 0.01 \times {cs(d_F)}) \times 1.0"

    if plaque is None:
        formule, substitution = r"f_1 = 50 \, G \, (1 - 0.01 \, d_F) \, J_x", substitution_f(G)
        valeur_f_1 = f_1_bois(G, d_F)
    elif plaque.en_acier:
        K, phi = K_sp(plaque.materiau), phi_acier(plaque.materiau)
        formule = r"f_1 = K_{sp} \, (\phi_{acier} / \phi_{bois}) \, f_u"
        substitution = rf"{cs(K)} \times ({cs(phi)} / {cs(PHI_BOIS)}) \times {cs(plaque.f_u)}"
        valeur_f_1 = f_1_acier(K, phi, plaque.f_u)
    else:
        # Attention : 0,1 d_F pour un panneau, 0,01 d_F pour le bois de sciage
        formule = r"f_1 = 104 \, G \, (1 - 0.1 \, d_F)"
        substitution = rf"104 \times {cs(plaque.G)} \times (1 - 0.1 \times {cs(d_F)})"
        valeur_f_1 = f_1_panneau_structural(plaque.G, d_F)
    f_1 = r.ajouter_etape(Etape(
        attache.article_resistance, "Résistance à l'enfoncement de l'élément latéral", "f_1",
        formule, substitution, valeur_f_1, "MPa", "contrainte",
    ))
    f_2 = r.ajouter_etape(Etape(
        attache.article_resistance, f"Résistance à l'enfoncement de l'élément {nom_principal}", "f_2",
        r"f_2 = 50 \, G \, (1 - 0.01 \, d_F) \, J_x", substitution_f(G_de_l_element_principal),
        f_1_bois(G_de_l_element_principal, d_F), "MPa", "contrainte",
    ))
    f_3_bois = r.ajouter_etape(Etape(
        attache.article_resistance, f"Résistance à l'enfoncement de l'élément {nom_principal}, modes d), e) et g)",
        "f_3",
        r"f_3 = 110 \, G^{1.8} \, (1 - 0.01 \, d_F) \, J_x",
        rf"110 \times {cs(G_de_l_element_principal)}^{{1.8}} \times (1 - 0.01 \times {cs(d_F)}) \times 1.0",
        f_3(G_de_l_element_principal, d_F), "MPa", "contrainte",
    ))
    return t_1, t_2, f_1, f_2, f_3_bois


def etapes_des_modes_de_rupture(r: Resultat, attache: SorteDAttache, nombre_d_elements: int, d_F: float, t_1: float,
                                t_2: float, f_1: float, f_2: float, f_3: float, f_y: float) -> float:
    """
    12.9.3.2 et 12.11.3.2 (p. 257, 258, 263 et 264) : modes de rupture à considérer et n_u, la valeur moindre,
    ajoutés à la trace.

    Args:
        r (Resultat): Trace à compléter.
        attache (SorteDAttache): Clou ou vis à bois.
        nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y: Voir modes_de_rupture() (mm et MPa).

    Returns:
        float: n_u, N.
    """
    modes = modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y)
    for lettre, valeur in modes.items():
        r.ajouter_etape(Etape(
            f"{attache.article_resistance} {lettre})", f"Mode de rupture {lettre})", "",
            _FORMULES_DES_MODES[lettre],
            _substitution_du_mode(lettre, d_F, t_1, t_2, f_1, f_2, f_3, f_y), valeur, "N",
        ))
    lettres = " ; ".join(f"{lettre})" for lettre in modes)
    return r.ajouter_etape(Etape(
        attache.article_resistance, "Résistance latérale unitaire, par plan de cisaillement (valeur moindre)", "n_u",
        rf"n_u = \min(\text{{{lettres}}})", rf"\min({' ; '.join(cs(v) for v in modes.values())})",
        n_u(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y), "N",
    ))


@enregistrer(EDITION, "12.9.3", "Résistance latérale des clous et des pointes")
def verifier_resistance_laterale(
    clou: Clou,
    nombre_d_elements: int,
    epaisseur_de_l_element_cote_tete: float,
    epaisseur_de_l_element_principal: float,
    G: float,
    n_F: int,
    categorie_d_essences: str,
    epaisseur_de_l_element_cote_pointe: float | None = None,
    K_D: float = 1,
    K_SF: float = 1,
    clouage_en_fil_de_bout: bool = False,
    clouage_en_biais: bool = False,
    clous_rivetes: bool = False,
    diaphragme_ou_mur_de_refend: bool = False,
    N_f: float | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
    largeur_de_la_face: float | None = None,
    longueur_de_chevauchement: float | None = None,
    source_n_F: str = "",
    G_de_l_element_principal: float | None = None,
    angle_entre_les_pieces: float = 0,
    largeur_de_l_element_continu: float | None = None,
    plaque: Plaque | None = None,
    biais_au_bout: bool = False,
) -> Resultat:
    """
    12.9.3 Résistance latérale pondérée d'un assemblage cloué (clous et pointes), avec les exigences de
    configuration de 12.9.2 : bois sur bois à deux ou à trois éléments, ou plaque (acier ou panneau
    structural) côté tête sur un élément en bois.

    Étapes, dans l'ordre de la norme :

    1. 12.9.2.2 et figure 12.17 (p. 254 et 256) : épaisseurs et profondeur de pénétration minimales :
       élément côté tête >= 3 d_F (bois de sciage), >= 2,5 d_F et au moins 7,5 mm (panneau structural)
       ou >= 0,9 mm (acier) ; pénétration dans l'élément côté pointe >= 5 d_F et, à trois éléments,
       élément central >= 8 d_F. Une exigence non respectée refuse le calcul (« doivent être telles que
       précisées »).
    2. 12.9.3.2 (p. 257-259) : t_1, t_2, f_1, f_2, f_3, f_y, les modes de rupture à considérer et n_u, la
       valeur moindre.
    3. 12.9.3.1 (p. 256-257) : N_u = n_u (K_D K_SF K_T), J_F = J_E J_A J_B J_D et
       N_r = phi N_u n_F n_S J_F, phi = 0,8.
    4. 12.9.2.1, tableau 12.25 (p. 253) : espacements minimaux S_P, S_Q, a et e, affichés pour la pose
       (aucune entrée à comparer : l'ingénieur s'y conforme). Si la largeur de la face est donnée : la
       disposition proposée (disposition_des_clous() de 12.9.2 : rangées, distance de rive et longueur
       de chevauchement minimale) et, si la longueur de chevauchement est donnée, le nombre maximal de
       clous qui y entrent. Les n_F clous qui n'entrent pas ne refusent pas le calcul de N_r : une note
       de la trace le dit (l'interface l'affiche en erreur). Clouage en fil de bout : aucune
       disposition proposée (voir disposition_applicable()).
    5. Vérification : N_f <= N_r (12.9.3.1 : N_r « doit être égale ou supérieure à l'effet des charges
       pondérées »). N_f = « charge pondérée sur l'assemblage », symbole défini en 12.4.4.2 a) (p. 201),
       choisi par Gabriel pour 12.9 (17 déc. 2026) : 12.9.3.1 ne donne pas de symbole.

    Sens de t_1 et t_2 (12.9.3.2, p. 258) :

    - deux éléments : t_1 = épaisseur de l'élément côté tête ; t_2 = profondeur de pénétration dans
      l'élément côté pointe (élément principal). La pénétration est la longueur du clou moins
      l'épaisseur de l'élément côté tête, sans dépasser l'épaisseur de l'élément principal (un clou plus
      long le traverse) ;
    - trois éléments : t_1 = épaisseur de l'élément côté tête ou profondeur de pénétration dans
      l'élément côté pointe, « le moindre des deux » ; t_2 = épaisseur de l'élément central. La
      pénétration est la longueur du clou moins les épaisseurs de l'élément côté tête et de l'élément
      central, sans dépasser l'épaisseur de l'élément côté pointe.

    Clouage en biais (J_A = 0,83) : la longueur du clou est remplacée par longueur x cos 30° (profondeur_en_biais(),
    issue #217), pour deux éléments en bois seulement. Bout d'une pièce sur l'autre (biais_au_bout, issue #221) :
    distance de bout = a (tableau 12.25), t_1 = a x tan 30° et t_2 = longueur x cos 30° - a.

    n_S (nombre de plans de cisaillement par attache) : 1 à deux éléments, 2 à trois éléments (le clou
    traverse l'élément central et pénètre dans l'élément côté pointe d'au moins 5 d_F).

    Densité de chaque élément (12.9.3.2, p. 258) : f_1 est la résistance à l'enfoncement « de l'élément
    latéral » ; f_2 et f_3, celles « de l'élément côté pointe des vis (élément principal) » (deux
    éléments) ou « de l'élément central » (trois éléments). f_1 prend donc G et f_2 et f_3 prennent
    G_de_l_element_principal. À trois éléments, la norme n'a qu'un seul f_1 pour les deux éléments
    latéraux (côté tête et côté pointe) : ils ont ici la même densité G.

    Portée : éléments en bois de sciage (J_x = 1,0, sans bois lamellé-croisé). L'acier et les
    panneaux structuraux (12.9.3.2) sont offerts côté tête d'un assemblage à deux éléments (Plaque).
    K_T = 1,00 : 12.2.1.7.3 ne donne pas de valeur ; les assemblages d'éléments traités par ignifugation
    ou avec d'autres produits chimiques qui réduisent la résistance demandent des essais (note de la
    trace).

    Args:
        clou (Clou): Clou de la liste (tableaux A.21 et A.22) ou entré à la main (clou_entre_a_la_main()).
        nombre_d_elements (int): 2 ou 3 (12.9.3.2 ; plus de 3 : calcul refusé, PR #184).
        epaisseur_de_l_element_cote_tete (float): Épaisseur de l'élément côté tête, mm.
        epaisseur_de_l_element_principal (float): Épaisseur de l'élément côté pointe (deux éléments) ou
            de l'élément central (trois éléments), mm.
        G (float): Densité relative moyenne de l'élément latéral (deux éléments : côté tête ; trois
            éléments : côté tête et côté pointe), tableau A.11.
        n_F (int): Nombre d'attaches dans l'assemblage.
        categorie_d_essences (str): Colonne du tableau 12.25 (CATEGORIES_D_ESSENCES de 12.9.2).
        epaisseur_de_l_element_cote_pointe (float | None, optional): Trois éléments seulement : épaisseur
            de l'élément côté pointe, mm. Default to None.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1, 5.3.2).
            Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation (12.2.1.7.2, tableau 12.1).
            Default to 1.
        clouage_en_fil_de_bout, clouage_en_biais, clous_rivetes, diaphragme_ou_mur_de_refend (bool,
            optional): Conditions des coefficients J_E, J_A, J_B et J_D (12.9.3.1). Default to False.
        N_f (float | None, optional): Charge pondérée sur l'assemblage, kN. Default to None (pas de
            vérification).
        source_G (str, optional): Source de G pour la note. Default to "Tableau A.11".
        source_K_D (str, optional): Source de K_D pour la note. Default to "Tableau 5.1".
        largeur_de_la_face (float | None, optional): Largeur de la face clouée, perpendiculaire au fil
            (la plus petite des éléments), mm. Default to None (aucune disposition proposée).
        longueur_de_chevauchement (float | None, optional): Longueur où les éléments se chevauchent, mm.
            Default to None (seule la longueur minimale est proposée).
        source_n_F (str, optional): Source de n_F pour la note (ex. nombre proposé par Datum). Default to
            "" (nombre entré par l'utilisateur).
        G_de_l_element_principal (float | None, optional): Densité relative moyenne de l'élément
            principal (deux éléments : côté pointe) ou central (trois éléments), tableau A.11. Default to
            None (même densité G que l'élément latéral).
        angle_entre_les_pieces (float, optional): Angle entre les fils des pièces, degrés, de 0 à 90 (figure
            12.16). Change seulement la disposition, jamais N_r (12.9.3.2 : f_1, f_2 et f_3 n'en dépendent
            pas). Plus de 0° : largeur_de_la_face est celle de l'élément incliné (chargé dans son fil) et la
            longueur de chevauchement ne s'applique pas. Default to 0 (pièces alignées).
        largeur_de_l_element_continu (float | None, optional): Avec un angle seulement : largeur de la face
            de l'élément qui passe tout droit, perpendiculaire à son fil, mm. Default to None (même largeur
            que l'élément incliné).
        plaque (Plaque | None, optional): Élément côté tête en acier ou en panneau structural, à deux
            éléments et sans angle seulement. Son épaisseur est epaisseur_de_l_element_cote_tete. L'élément
            principal reste en bois : sa densité est G_de_l_element_principal, ou G si elle n'est pas donnée
            (G ne sert alors pas à la plaque). La résistance de la plaque elle-même n'est pas vérifiée
            (NOTE_PLAQUE_NON_VERIFIEE). Default to None (élément côté tête en bois).
        biais_au_bout (bool, optional): Avec clouage_en_biais : bout d'une pièce (élément côté tête) sur l'autre
            (ex. montant sur lisse, issue #221), au lieu de pièces superposées. Default to False.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si le nombre d'éléments n'est pas 2 ou 3, si une valeur est nulle ou négative, si
            une exigence de 12.9.2.2 n'est pas respectée, si le clou n'atteint pas l'élément côté
            pointe, si des clous rivetés ne traversent pas l'assemblage, si l'angle n'est pas entre 0 et
            90°, si une longueur de chevauchement est donnée avec un angle, ou si une plaque est donnée avec
            trois éléments ou avec un angle.
    """
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.9.3.2 : la norme donne la résistance des assemblages à deux ou à trois éléments "
            f"seulement (nombre d'éléments reçu : {nombre_d_elements})."
        )
    verifier_l_angle_entre_les_pieces(CLOU, angle_entre_les_pieces, longueur_de_chevauchement, plaque)
    if biais_au_bout and not clouage_en_biais:
        raise ValueError("12.9.3.1 : le bout d'une pièce sur l'autre est une pose en biais (cocher le clouage en biais).")
    trois_elements = nombre_d_elements == 3
    if plaque is not None and trois_elements:
        # Figure 12.17 (p. 256) : l'acier est montré seulement côté tête d'un assemblage à deux éléments, et
        # f_3 (12.9.3.2) n'est donnée que pour le bois. Deux plaques, une sur chaque face, se calculent comme
        # deux assemblages à deux éléments, chacun avec ses clous.
        raise ValueError(
            "12.9.2.2 (figure 12.17) : une plaque se calcule côté tête d'un assemblage à deux éléments seulement."
        )
    if trois_elements and epaisseur_de_l_element_cote_pointe is None:
        raise ValueError("12.9.3.2 : entrer l'épaisseur de l'élément côté pointe (trois éléments).")
    if G_de_l_element_principal is None:
        G_de_l_element_principal = G  # tous les éléments du même bois
    _verifier_positif(
        epaisseur_de_l_element_cote_tete=epaisseur_de_l_element_cote_tete,
        epaisseur_de_l_element_principal=epaisseur_de_l_element_principal,
        G=G,
        G_de_l_element_principal=G_de_l_element_principal,
        n_F=n_F,
        **({"epaisseur_de_l_element_cote_pointe": epaisseur_de_l_element_cote_pointe} if trois_elements else {}),
    )
    d_F = clou.d_F
    nom_principal = "central" if trois_elements else "principal"

    r = Resultat(NORME, "12.9.3", "Résistance latérale des clous et des pointes", "clous")
    # Données : symboles de la norme seulement ; les épaisseurs et la longueur du clou n'ont pas de symbole
    for donnee in (
        Donnee("", "Clou", clou.nom, source=clou.reference),
        Donnee("d_F", "Diamètre de l'attache", d_F, "mm", "dimension", clou.reference),
        Donnee("", "Longueur du clou", clou.longueur, "mm", "dimension", clou.reference),
        Donnee("", "Nombre d'éléments", nombre_d_elements),
        # Plaque : épaisseur écrite sans arrondi au mm (ex. 12.5 mm), l'arrondi des dimensions du bois de sciage
        # serait trompeur pour un élément aussi mince
        Donnee("", "Épaisseur de l'élément côté tête", epaisseur_de_l_element_cote_tete, "mm", "dimension")
        if plaque is None else
        Donnee("", "Épaisseur de l'élément côté tête",
               dimension_sans_arrondi_au_mm(epaisseur_de_l_element_cote_tete)),
        Donnee("", "Épaisseur de l'élément central" if trois_elements
               else "Épaisseur de l'élément principal (côté pointe)", epaisseur_de_l_element_principal, "mm",
               "dimension"),
        *([Donnee("", "Épaisseur de l'élément côté pointe", epaisseur_de_l_element_cote_pointe, "mm",
                  "dimension")] if trois_elements else []),
        # Plaque : les données de son matériau (12.9.3.2), puis la densité du bois de l'élément principal
        *(donnees_de_la_plaque(plaque) if plaque is not None else []),
        *([Donnee("G", "Densité relative moyenne, élément principal en bois", G_de_l_element_principal,
                  source=source_G)] if plaque is not None else []),
        # Bois sur bois. Une seule ligne si les éléments sont du même bois ; sinon une par bois. Le symbole reste G : la
        # norme n'en donne pas d'autre (12.9.3.2), la description dit de quel élément il s'agit.
        *([] if plaque is not None else
          [Donnee("G", "Densité relative moyenne", G, source=source_G)] if G == G_de_l_element_principal else [
            Donnee("G", "Densité relative moyenne, éléments latéraux" if trois_elements
                   else "Densité relative moyenne, élément côté tête", G, source=source_G),
            Donnee("G", f"Densité relative moyenne, élément {nom_principal}", G_de_l_element_principal,
                   source=source_G),
        ]),
        Donnee("n_F", "Nombre d'attaches dans l'assemblage", n_F, source=source_n_F),
        # n_S : un plan de cisaillement par élément ajouté (2 éléments : 1 ; 3 éléments : 2)
        Donnee("n_S", "Nombre de plans de cisaillement par attache", 2 if trois_elements else 1,
               source="12.9.3.1"),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("K_{SF}", "Coefficient de conditions d'utilisation", K_SF, source="Tableau 12.1"),
        Donnee("K_T", "Coefficient de traitement", 1.0, source="12.2.1.7.3"),
        Donnee("", "Catégorie d'essences (espacements)", categorie_d_essences, source="Tableau 12.25"),
    ):
        r.ajouter_donnee(donnee)
    n_S = 2 if trois_elements else 1

    espacements = espacements_minimaux_sur_la_face(d_F, categorie_d_essences)
    distance_de_bout = None
    if biais_au_bout:
        # a sert dès le début : elle fixe la position du clou, donc t_1 et t_2 (issue #221)
        r.ajouter_donnee(Donnee("", "Pose en biais", POSE_AU_BOUT))
        distance_de_bout = etape_d_un_espacement(r, "12.9.2.1", "a", d_F, espacements)

    # --- 1. 12.9.2.2 et figure 12.17 : épaisseurs et pénétration minimales
    penetration = etapes_de_la_configuration(
        r, CLOU, d_F, clou.longueur, epaisseur_de_l_element_cote_tete, epaisseur_de_l_element_principal,
        epaisseur_de_l_element_cote_pointe if trois_elements else None, plaque, clouage_en_biais, distance_de_bout,
    )
    # J_B = 1,6 (12.9.3.1) vise les clous « rivetés du côté éloigné » : le clou doit traverser
    # l'assemblage pour être riveté. À trois éléments, J_B = 1,0 de toute façon (fonction J_B()).
    # En biais, seule la profondeur perpendiculaire au joint compte.
    longueur_apres_la_tete = (
        profondeur_en_biais(clou.longueur) if clouage_en_biais else clou.longueur
    ) - (distance_de_bout if biais_au_bout else epaisseur_de_l_element_cote_tete)
    if clous_rivetes and not trois_elements and longueur_apres_la_tete <= epaisseur_de_l_element_principal:
        raise ValueError(
            "12.9.3.1 : des clous rivetés du côté éloigné doivent traverser l'assemblage (longueur du "
            f"clou de {clou.longueur:g} mm, épaisseurs de "
            f"{epaisseur_de_l_element_cote_tete + epaisseur_de_l_element_principal:g} mm)."
        )

    # --- 2. 12.9.3.2 : t_1, t_2, résistances à l'enfoncement, modes de rupture et n_u
    t_1, t_2, f_1, f_2, f_3_bois = etapes_de_l_enfoncement(
        r, CLOU, d_F, trois_elements, epaisseur_de_l_element_cote_tete, epaisseur_de_l_element_principal,
        penetration, G, G_de_l_element_principal, plaque, distance_de_bout,
    )
    f_y_clou = r.ajouter_etape(Etape(
        "12.9.3.2", "Limite d'élasticité de l'attache en flexion", "f_y",
        r"f_y = 50 \, (16 - d_F)", rf"50 \times (16 - {cs(d_F)})", f_y(d_F), "MPa", "contrainte",
    ))
    n_u_valeur = etapes_des_modes_de_rupture(r, CLOU, nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3_bois, f_y_clou)

    # --- 3. 12.9.3.1 : N_u, J_F et N_r
    N_u_valeur = r.ajouter_etape(Etape(
        "12.9.3.1", "Résistance latérale de l'assemblage", "N_u",
        r"N_u = n_u \, (K_D \, K_{SF} \, K_T)",
        rf"{cs(n_u_valeur)} \times ({cs(K_D)} \times {cs(K_SF)} \times 1.00)", N_u(n_u_valeur, K_D, K_SF, 1.0), "N",
    ))
    j_e = J_E(clouage_en_fil_de_bout)
    j_a = J_A(clouage_en_biais)
    j_b = J_B(clous_rivetes, nombre_d_elements)
    j_d = J_D(diaphragme_ou_mur_de_refend)
    J_F_valeur = r.ajouter_etape(Etape(
        "12.9.3.1", "Produit des coefficients J", "J_F",
        r"J_F = J_E \, J_A \, J_B \, J_D",
        rf"{cs(j_e)} \times {cs(j_a)} \times {cs(j_b)} \times {cs(j_d)}", J_F(j_e, j_a, j_b, j_d),
    ))
    N_r_valeur = r.ajouter_etape(Etape(
        "12.9.3.1", "Résistance latérale pondérée de l'assemblage", "N_r",
        r"N_r = \phi \, N_u \, n_F \, n_S \, J_F",
        rf"{cs(PHI)} \times {cs(N_u_valeur)} \times {n_F} \times {n_S} \times {cs(J_F_valeur)}",
        N_r(N_u_valeur, n_F, n_S, J_F_valeur), "N",
    ))

    # --- 4. 12.9.2.1, tableau 12.25 : espacements minimaux pour la pose
    for symbole in DESCRIPTIONS_DES_ESPACEMENTS:
        if not (biais_au_bout and symbole == "a"):  # a : déjà dans la trace
            etape_d_un_espacement(r, "12.9.2.1", symbole, d_F, espacements)
    etapes_de_la_disposition(
        r, CLOU, n_F, d_F, categorie_d_essences, largeur_de_la_face, longueur_de_chevauchement, angle_entre_les_pieces,
        largeur_de_l_element_continu, clouage_en_fil_de_bout, biais_au_bout,
    )

    # Notes de la norme, sans valeur calculée
    if clouage_en_biais:
        r.ajouter_note(note_de_la_pose_en_biais(CLOU, biais_au_bout))
    if plaque is not None:
        r.ajouter_note(NOTE_PLAQUE_NON_VERIFIEE)
        r.ajouter_note(NOTE_ESPACEMENTS_AVEC_UNE_PLAQUE)
    r.ajouter_note(
        "12.2.1.7.3 : K_T = 1.00. Les assemblages d'éléments traités par ignifugation ou avec d'autres "
        "produits chimiques qui réduisent la résistance doivent être calculés à partir de résultats d'essais "
        "documentés (4.3.2) : ce calcul ne les couvre pas."
    )
    r.ajouter_note(
        "12.9.2.1 : espacements du tableau 12.25 pour une teneur en humidité de 10 % ou plus lors du clouage. "
        "Note de la norme : sous 10 %, l'espacement devrait être augmenté et les trous pré-percés."
    )
    r.ajouter_note("12.9.1 : clous et pointes ronds ordinaires en fil d'acier ou clous ordinaires vrillés "
                   "de CSA B111 ou ASTM F1667 seulement.")

    if N_f is not None:
        r.verification = verifier_etat_limite_ultime(N_f, N_r_valeur / 1000, "N_f", "N_r", "kN", "force")
    return r


def donnees_de_la_plaque(plaque: Plaque, article: str = "12.9.3.2") -> list[Donnee]:
    """Données de la trace propres à la plaque : matériau et valeurs de 12.9.3.2 (p. 258 et 259) ou
    de 12.11.3.2 (p. 264 et 265, les mêmes), l'article donné."""
    donnees = [Donnee("", "Matériau de l'élément côté tête", plaque.nom, source=article)]
    if not plaque.en_acier:
        return donnees + [Donnee("G", "Densité relative du panneau structural", plaque.G, source=article)]
    return donnees + [
        Donnee("f_u", "Résistance ultime en traction de l'acier", plaque.f_u, "MPa", "contrainte"),
        Donnee("K_{sp}", "Coefficient de l'acier", K_sp(plaque.materiau), source=article),
        Donnee(r"\phi_{acier}", "Coefficient de résistance de l'acier", phi_acier(plaque.materiau), source=article),
        Donnee(r"\phi_{bois}", "Coefficient de résistance du bois", PHI_BOIS, source=article),
    ]


# Tableau 12.25 : espacements et distances, dans l'ordre du tableau
DESCRIPTIONS_DES_ESPACEMENTS = {
    "S_P": "Espacement parallèle au fil, minimum (tableau 12.25)",
    "S_Q": "Espacement perpendiculaire au fil, minimum (tableau 12.25)",
    "a": "Distance d'extrémité parallèle au fil, minimum (tableau 12.25)",
    "e": "Distance de rive perpendiculaire au fil, minimum (tableau 12.25)",
}


def etape_d_un_espacement(r: Resultat, article: str, symbole: str, d_F: float, espacements: dict[str, float]) -> float:
    """
    12.9.2.1 et 12.11.2.2 : un espacement minimal du tableau 12.25, ajouté à la trace.

    Args:
        r (Resultat): Trace à compléter.
        article (str): Article de l'attache (« 12.9.2.1 » ou « 12.11.2.2 »).
        symbole (str): S_P, S_Q, a ou e.
        d_F (float): Diamètre nominal de l'attache, mm.
        espacements (dict[str, float]): espacements_minimaux_sur_la_face(), mm.

    Returns:
        float: L'espacement, mm.
    """
    multiple = espacements[symbole] / d_F
    return r.ajouter_etape(Etape(
        article, DESCRIPTIONS_DES_ESPACEMENTS[symbole], symbole,
        rf"{symbole} = {multiple:g} \, d_F", rf"{multiple:g} \times {cs(d_F)}",
        espacements[symbole], "mm", "dimension",
    ))


# Donnée de la trace « Pose en biais » : bout d'une pièce sur l'autre (lue par la figure)
POSE_AU_BOUT = "Bout d'une pièce sur l'autre"


def note_sans_disposition(attache: SorteDAttache, au_bout: bool = False) -> str:
    """
    Note de la trace quand aucune disposition n'est proposée (affichée aussi à l'écran) : attache dans le bois de
    bout ou, avec au_bout, pose en biais au bout d'une pièce sur l'autre.
    """
    if au_bout:
        return (
            f"{attache.article_disposition} : aucune disposition proposée pour le bout d'une pièce sur l'autre, qui ne "
            "se chevauchent pas. Respecter les espacements et les distances du tableau 12.25 dans les deux pièces : "
            "ils ne sont pas vérifiés."
        )
    return (
        f"{attache.article_disposition} : aucune disposition proposée pour les {attache.pluriel} dans le fil de bout. "
        "La figure 12.16 montre seulement des attaches posées sur la face d'éléments qui se chevauchent."
    )


NOTE_SANS_DISPOSITION_AU_BOUT = note_sans_disposition(CLOU, au_bout=True)


def note_de_la_pose_en_biais(attache: SorteDAttache, au_bout: bool = False) -> str:
    """Note de la trace d'une attache en biais : géométrie prise pour t_1 et t_2 (issues #217 et #221)."""
    if au_bout:
        return (
            f"{attache.article_en_biais} : pose en biais, bout d'une pièce sur l'autre. L'attache entre à la distance a "
            "(tableau 12.25) de l'extrémité de la pièce de bout, à 30° de son fil : t_1 = a x tan 30° et "
            f"t_2 = longueur {attache.du_nom} x cos 30° - a (la norme ne donne pas de formule). "
            "Le calcul vaut pour une attache placée à cette distance : plus loin de l'extrémité, t_2 diminue."
        )
    return (
        f"{attache.article_en_biais} : pose en biais, à 30° de la perpendiculaire à la face des éléments. La pénétration "
        f"est calculée avec la longueur {attache.du_nom} x cos 30° (la norme ne donne pas de formule). "
        "Pièces superposées. Les espacements et "
        "les distances sont mesurés aux têtes, sur la face : l'inclinaison rapproche l'attache d'une extrémité et "
        "cette distance réduite n'est pas vérifiée."
    )


# Avec une plaque : limite du calcul, affichée aussi en avertissement à l'écran. Le mode a) couvre seulement
# l'enfoncement du clou dans la plaque (f_1) ; le reste vient de CSA S16, CSA S136 ou du chapitre 9.
NOTE_PLAQUE_NON_VERIFIEE = (
    "La résistance de la plaque elle-même n'est pas vérifiée (traction, cisaillement, déchirure, distances aux "
    "bords de la plaque) : à vérifier selon CSA S16 (acier doux), CSA S136 (acier formé à froid) ou le chapitre 9 "
    "de CSA O86 (panneaux structuraux)."
)
NOTE_ESPACEMENTS_AVEC_UNE_PLAQUE = (
    "12.9.2.1 : le tableau 12.25 vise le bois. Les espacements sont ceux de l'élément en bois, selon son fil. La "
    "disposition proposée garde aussi a et e jusqu'aux bords de la plaque."
)

# Début des notes de la trace quand les n_F clous n'entrent pas (lu par les_clous_entrent())
DEBUT_NOTE_IMPOSSIBLE = "Disposition impossible"
# Début de la note quand les n_F clous entrent, mais pas centrés sur l'axe des éléments (règle de Gabriel)
DEBUT_NOTE_NON_CENTREE = "Groupe non centré"
# Début de la note d'un espacement choisi par l'utilisateur, plus petit que le minimum du tableau 12.25
DEBUT_NOTE_TROP_PETIT = "Espacement trop petit"
NOTE_SANS_DISPOSITION = note_sans_disposition(CLOU)


def disposition_applicable(clouage_en_fil_de_bout: bool = False) -> bool:
    """
    12.9.2.1 et figure 12.16 (p. 253-254) : dit si la disposition de disposition_des_clous() s'applique.

    L'article vise la « disposition des clous et des pointes sur la face » et la figure 12.16 montre des
    éléments posés l'un sur l'autre, cloués à travers leurs faces. En fil de bout (J_E = 0,67), le clou entre
    dans le bout de l'élément. Il n'y a donc pas de longueur de chevauchement : en proposer une serait trompeur.
    En biais (J_A = 0,83), les éléments sont superposés comme pour un clou droit (décision de Gabriel, issue #217) :
    la disposition s'applique, mesurée aux têtes des clous sur la face.

    Args:
        clouage_en_fil_de_bout (bool, optional): Condition de J_E. Default to False.

    Returns:
        bool: True si les clous sont posés sur la face d'éléments qui se chevauchent.
    """
    return not clouage_en_fil_de_bout


def verifier_l_angle_entre_les_pieces(attache: SorteDAttache, angle: float, longueur_de_chevauchement: float | None,
                                      plaque: Plaque | None) -> None:
    """
    12.9.2.1 et 12.11.2.2 (figure 12.16) : refuse (ValueError) un angle hors de 0 à 90°, un angle avec une longueur
    de chevauchement (pièces alignées seulement) ou un angle avec une plaque (elle n'a pas de fil).
    """
    article = attache.article_disposition
    if not 0 <= angle <= 90:
        raise ValueError(f"{article} : l'angle entre les pièces doit être de 0 à 90° ({angle:g}°).")
    if angle > 0 and longueur_de_chevauchement is not None:
        raise ValueError(
            f"{article} : la longueur de chevauchement vaut pour des pièces alignées (0°) ; à un angle, ce sont les "
            f"largeurs des deux pièces qui limitent les {attache.pluriel}."
        )
    if angle > 0 and plaque is not None:
        raise ValueError(
            f"{article} (figure 12.16) : l'angle est celui des fils de deux pièces de bois ; une plaque n'en a pas."
        )


def etapes_de_la_disposition(
    r: Resultat, attache: SorteDAttache, n_F: int, d_F: float, categorie_d_essences: str,
    largeur_de_la_face: float | None, longueur_de_chevauchement: float | None, angle_entre_les_pieces: float,
    largeur_de_l_element_continu: float | None, fil_de_bout: bool, biais_au_bout: bool,
    espacements_choisis: dict[str, float] | None = None, sans_depassement: bool = False,
) -> None:
    """
    Disposition proposée des attaches sur la face (12.9.2.1 ; 12.11.2.2 y renvoie pour les vis à bois), ajoutée à
    la trace après les espacements minimaux : pièces alignées, pièces à un angle, ou note qui dit pourquoi aucune
    disposition n'est proposée. Paramètres : ceux de verifier_resistance_laterale() ; largeur_de_la_face à None :
    rien n'est ajouté.

    espacements_choisis (mm) remplace les minimums du tableau 12.25 dans la disposition, jamais dans N_r : chaque valeur
    est notée dans les données et une valeur plus petite que le minimum ajoute une note (DEBUT_NOTE_TROP_PETIT), qui
    empêche l'assemblage d'être jugé possible (les_clous_entrent()).

    sans_depassement : pièces à un angle seulement, l'élément incliné s'arrête à la rive de l'autre
    (disposition_des_clous_a_angle()) ; sans effet pour des pièces alignées.
    """
    if espacements_choisis:
        if biais_au_bout or largeur_de_la_face is None or not disposition_applicable(fil_de_bout):
            raise ValueError(f"{attache.article_disposition} : des espacements choisis demandent une disposition sur la face.")
        for symbole, valeur in espacements_choisis.items():
            description = "Espacement choisi" if symbole.startswith("S") else "Distance choisie"
            if symbole == "e_continu":  # même symbole e de la norme, dans l'autre pièce
                symbole, description = "e", description + " dans l'élément continu"
            r.ajouter_donnee(Donnee(symbole, description, valeur, "mm", "dimension", "Choix de l'utilisateur"))
        for symbole, minimum in espacements_trop_petits(d_F, categorie_d_essences, espacements_choisis).items():
            r.ajouter_note(
                f"{DEBUT_NOTE_TROP_PETIT} ({attache.article_disposition}) : "
                f"{'e dans l\'élément continu' if symbole == 'e_continu' else symbole} = "
                f"{espacements_choisis[symbole]:.1f} mm est plus petit que le minimum de {minimum:.1f} mm du tableau 12.25."
            )
    if biais_au_bout:
        r.ajouter_note(note_sans_disposition(attache, au_bout=True))
    elif largeur_de_la_face is None:
        return
    elif not disposition_applicable(fil_de_bout):
        r.ajouter_note(note_sans_disposition(attache))
    elif angle_entre_les_pieces > 0:
        _ajouter_la_disposition_a_angle(
            r, attache, n_F, largeur_de_la_face, largeur_de_l_element_continu or largeur_de_la_face,
            angle_entre_les_pieces, d_F, categorie_d_essences, espacements_choisis, sans_depassement,
        )
    else:
        _ajouter_la_disposition(r, attache, n_F, largeur_de_la_face, d_F, categorie_d_essences,
                                longueur_de_chevauchement, espacements_choisis)


def _ajouter_la_disposition(r: Resultat, attache: SorteDAttache, n_F: int, largeur_de_la_face: float, d_F: float,
                            categorie_d_essences: str, longueur_de_chevauchement: float | None,
                            espacements_choisis: dict[str, float] | None = None) -> None:
    """
    Disposition proposée des clous ou des vis sur la face (12.9.2.1 ou 12.11.2.2, tableau 12.25, figure 12.16), ajoutée à la trace :
    données (largeur de la face, longueur de chevauchement), étapes (rangées, clous par rangée, distance
    de rive, longueur minimale, nombre maximal) et une note si les n_F clous n'entrent pas. Grandeurs sans
    symbole dans la norme : colonne Symbole vide. La figure de l'assemblage lit ces étapes.
    """
    disposition = disposition_des_clous(n_F, largeur_de_la_face, d_F, categorie_d_essences,
                                        longueur_de_chevauchement, espacements_choisis)
    # Espacements écrits dans les formules : ceux retenus, puis ceux de la disposition (S_Q et S_P ajustés si e ou a est
    # choisie). Sans choix de l'utilisateur : les minimums du tableau 12.25
    retenus = espacements_retenus(d_F, categorie_d_essences, espacements_choisis)
    places = retenus | {s: disposition.espacements[s] for s in ("S_P", "S_Q") if s in disposition.espacements}
    exigence = "avec les espacements choisis" if espacements_choisis else "en respectant le tableau 12.25"
    r.ajouter_donnee(Donnee("", "Largeur de la face" if attache is not CLOU else "Largeur de la face clouée", largeur_de_la_face, "mm", "dimension"))
    if longueur_de_chevauchement is not None:
        r.ajouter_donnee(Donnee("", "Longueur de chevauchement", longueur_de_chevauchement, "mm", "dimension"))
    if disposition.rangees_maximales == 0:
        r.ajouter_note(
            f"{DEBUT_NOTE_IMPOSSIBLE} ({attache.article_disposition}) : la face de {largeur_de_la_face:g} mm est plus "
            f"étroite que 2 e : aucune rangée de {attache.pluriel} ne respecte la distance de rive "
            f"{'choisie' if 'e' in (espacements_choisis or {}) else 'du tableau 12.25'}."
        )
        return
    r.ajouter_etape(Etape(
        attache.article_disposition, "Nombre maximal de rangées dans la face", "",
        r"\left\lfloor \frac{\text{largeur} - 2 e}{S_Q} \right\rfloor + 1",
        rf"\left\lfloor \frac{{{cs(largeur_de_la_face)} - 2 \times {cs(retenus['e'])}}}"
        rf"{{{cs(retenus['S_Q'])}}} \right\rfloor + 1",
        disposition.rangees_maximales,
    ))
    maximales = disposition.rangees_maximales
    _ajouter_la_grille(r, attache, n_F, disposition, "parallèles au fil")
    # Clous de chaque rangée, s'ils ne sont pas tous pareils (ex. 2, 1 et 2) : à lire pour poser les clous.
    # Au-delà de 11 rangées, la liste serait trop longue (la figure en dessine 11 aussi).
    de_chaque_rangee = clous_de_chaque_rangee(n_F - disposition.clous_decales, disposition.rangees)
    if len(set(de_chaque_rangee)) > 1 and len(de_chaque_rangee) <= 11:
        *premieres, derniere = map(str, de_chaque_rangee)
        r.ajouter_donnee(Donnee("", attache.de_chaque_rangee,
                                f"{', '.join(premieres)} et {derniere}"))
    r.ajouter_etape(Etape(
        attache.article_disposition, "Distance de rive des rangées centrées sur la face", "",
        r"\frac{\text{largeur} - (\text{rangées} - 1) \, S_Q}{2}",
        rf"\frac{{{cs(largeur_de_la_face)} - {disposition.rangees - 1} \times {cs(places['S_Q'])}}}{{2}}",
        disposition.distance_de_rive, "mm", "dimension",
    ))
    r.ajouter_etape(Etape(
        attache.article_disposition, "Longueur de chevauchement minimale", "",
        rf"2 \, a + (\text{{{attache.pluriel} par rangée}} - 1) \, S_P",
        rf"2 \times {cs(retenus['a'])} + {disposition.clous_par_rangee - 1} \times {cs(places['S_P'])}",
        disposition.longueur_minimale, "mm", "dimension",
    ))
    if disposition.nombre_maximal is not None:
        # Nombre maximal = R c + (R - 1) (c - 1), donc c = (nombre + R - 1) / (2 R - 1) (0 si rien n'entre)
        par_rangee_maximal = (
            (disposition.nombre_maximal + maximales - 1) // (2 * maximales - 1) if disposition.nombre_maximal else 0
        )
        r.ajouter_etape(Etape(
            attache.article_disposition, f"{attache.pluriel.capitalize()} par rangée, maximum dans la longueur de chevauchement", "",
            r"\left\lfloor \frac{\text{longueur} - 2 a}{S_P} \right\rfloor + 1",
            rf"\left\lfloor \frac{{{cs(longueur_de_chevauchement)} - 2 \times {cs(retenus['a'])}}}"
            rf"{{{cs(retenus['S_P'])}}} \right\rfloor + 1",
            par_rangee_maximal,
        ))
        _ajouter_le_nombre_maximal(r, attache, maximales, par_rangee_maximal, disposition.nombre_maximal,
                                   f"{attache.nombre_maximal} dans la longueur de chevauchement")
    if not disposition.possible:
        r.ajouter_note(
            f"{DEBUT_NOTE_IMPOSSIBLE} ({attache.article_disposition}) : {n_F} {attache.pluriel} n'entrent pas dans "
            f"l'assemblage {exigence} (au plus {disposition.nombre_maximal} {attache.pluriel} dans "
            f"{longueur_de_chevauchement:g} mm de chevauchement)."
        )
    elif not disposition.centree:
        r.ajouter_note(
            f"{DEBUT_NOTE_NON_CENTREE} : {n_F} {attache.pluriel} ne peuvent pas être centré{attache.accord}s sur l'axe "
            f"des éléments dans {longueur_de_chevauchement:g} mm de chevauchement. Prendre {n_F + 1} {attache.pluriel}, ou un chevauchement "
            f"d'au moins {disposition.longueur_minimale:.0f} mm (disposition proposée)."
        )


def _ajouter_la_grille(r: Resultat, attache: SorteDAttache, n_F: int, disposition: Disposition | DispositionAAngle,
                       direction: str) -> None:
    """
    Rangées, clous par rangée et clous décalés proposés, ajoutés à la trace. La grille est un choix qui respecte
    le tableau 12.25 et centre le groupe (aucune formule de la norme) : elle va dans les données, pas dans les
    étapes. La page et la figure lisent ces données.
    """
    r.ajouter_donnee(Donnee("", f"{attache.rangees_proposees}, {direction}", disposition.rangees,
                            source="Figure 12.16"))
    r.ajouter_donnee(Donnee("", attache.par_rangee_proposes, disposition.clous_par_rangee, source="Figure 12.16"))
    # Pièces alignées : la disposition compte toujours n_F clous, même si elle demande un chevauchement plus long
    # que celui entré ; ses clous décalés sont donc toujours notés. À un angle, un nombre de clous qui n'entre pas
    # n'a aucune disposition (la grille est la plus grande possible) : pas de clous décalés à noter.
    if disposition.clous_decales and (disposition.possible or isinstance(disposition, Disposition)):
        _ajouter_les_clous_decales(r, attache, n_F, disposition.rangees, disposition.clous_par_rangee,
                                   disposition.clous_decales)


def _ajouter_les_clous_decales(r: Resultat, attache: SorteDAttache, n_F: int, rangees: int, par_rangee: int,
                               clous_decales: int) -> None:
    """Étape des clous décalés entre les files (12.9.2.1, figure 12.16) : ceux qui n'entrent pas alignés."""
    r.ajouter_etape(Etape(
        attache.article_disposition, f"{attache.decales} entre les files (intersections des diagonales, figure 12.16)", "",
        rf"\text{{{attache.pluriel}}} - \text{{rangées}} \times \text{{{attache.pluriel} par rangée}}", rf"{n_F} - {rangees} \times {par_rangee}",
        clous_decales,
    ))


def _ajouter_le_nombre_maximal(r: Resultat, attache: SorteDAttache, rangees: int, par_rangee: int,
                               nombre_maximal: int, description: str) -> None:
    """Étape du nombre maximal de clous : la grille pleine et tous les clous décalés (12.9.2.1)."""
    r.ajouter_etape(Etape(
        attache.article_disposition, description, "",
        rf"\text{{rangées}} \times \text{{{attache.pluriel} par rangée}} + (\text{{rangées}} - 1)"
        rf"(\text{{{attache.pluriel} par rangée}} - 1)",
        rf"{rangees} \times {par_rangee} + {max(rangees - 1, 0)} \times {max(par_rangee - 1, 0)}", nombre_maximal,
    ))


def _ajouter_la_disposition_a_angle(r: Resultat, attache: SorteDAttache, n_F: int, largeur_incline: float,
                                    largeur_continu: float, angle: float, d_F: float, categorie_d_essences: str,
                                    espacements_choisis: dict[str, float] | None = None,
                                    sans_depassement: bool = False) -> None:
    """
    Disposition proposée des clous de pièces qui se croisent à un angle (12.9.2.1, tableau 12.25, figure
    12.16 : disposition_des_clous_a_angle()), ajoutée à la trace, comme _ajouter_la_disposition().
    """
    disposition = disposition_des_clous_a_angle(n_F, largeur_incline, largeur_continu, angle, d_F,
                                                categorie_d_essences, espacements_choisis, sans_depassement)
    retenus = espacements_retenus(d_F, categorie_d_essences, espacements_choisis)
    exigence = "avec les espacements choisis" if espacements_choisis else "en respectant le tableau 12.25"
    r.ajouter_donnee(Donnee("", "Angle entre les pièces", f"{angle:g}°"))
    r.ajouter_donnee(Donnee("", "Largeur de la face de l'élément incliné", largeur_incline, "mm", "dimension"))
    r.ajouter_donnee(Donnee("", "Largeur de la face de l'élément continu", largeur_continu, "mm", "dimension"))
    symbole = disposition.symbole_dans_l_element_continu
    espacement = retenus[symbole]
    # Rive de l'élément continu : e ou, si l'élément incliné s'y arrête, le plus grand de e et de a sin(angle)
    formule_rive, rive = "e", cs(retenus["e_continu"])
    if sans_depassement:
        formule_rive = r"\max(e ; a \sin(\text{angle}))"
        rive = rf"\max({rive} ; {cs(retenus['a'])} \times \sin({angle:g}°))"
        r.ajouter_donnee(Donnee("", "Bout de l'élément incliné", "Arrêté à la rive de l'élément continu"))
    if disposition.nombre_maximal == 0:
        r.ajouter_note(
            f"{DEBUT_NOTE_IMPOSSIBLE} ({attache.article_disposition}) : une des deux faces est "
            + (f"trop étroite : aucun{attache.accord} {attache.nom} ne respecte la distance de rive e et la distance "
               f"d'extrémité a {exigence}." if sans_depassement else
               f"plus étroite que 2 e : aucun{attache.accord} {attache.nom} ne respecte la distance de rive "
               f"{'choisie' if {'e', 'e_continu'} & set(espacements_choisis or {}) else 'du tableau 12.25'}.")
        )
        return
    for description, largeur, S, valeur_de_S, formule_e, e, valeur in (
        ("Nombre maximal de rangées dans l'élément incliné", largeur_incline, "S_Q", retenus["S_Q"],
         "e", cs(retenus["e"]), disposition.rangees_maximales),
        (f"{attache.pluriel.capitalize()} par rangée, maximum dans l'élément continu (angle {'>' if angle > ANGLE_LIMITE else '<='} "
         f"{ANGLE_LIMITE}°)", largeur_continu, symbole, espacement, formule_rive, rive,
         disposition.clous_par_rangee_maximal),
    ):
        r.ajouter_etape(Etape(
            attache.article_disposition, description, "",
            rf"\left\lfloor \frac{{\text{{largeur}} - 2 {formule_e}}}{{{S}}} \right\rfloor + 1",
            rf"\left\lfloor \frac{{{cs(largeur)} - 2 \times {e}}}{{{cs(valeur_de_S)}}} \right\rfloor + 1", valeur,
        ))
    _ajouter_le_nombre_maximal(r, attache, disposition.rangees_maximales, disposition.clous_par_rangee_maximal,
                               disposition.nombre_maximal, f"{attache.nombre_maximal} entre les deux pièces")
    # Clous non centrés : la disposition proposée a un clou de plus
    _ajouter_la_grille(r, attache, n_F if disposition.centree else n_F + 1, disposition,
                       "parallèles au fil de l'élément incliné")
    lignes = disposition.clous_par_rangee - 1
    if not sans_depassement:
        r.ajouter_etape(Etape(
            attache.article_disposition, "Dépassement minimal de l'élément incliné, le long de son fil", "",
            rf"\max\left(a - \frac{{\text{{largeur continue}} - (\text{{{attache.pluriel} par rangée}} - 1) \, {symbole}}}"
            r"{2 \sin(\text{angle})} ; 0\right)",
            rf"\max\left({cs(retenus['a'])} - \frac{{{cs(largeur_continu)} - {lignes} \times {cs(disposition.espacements['lignes'])}}}"
            rf"{{2 \sin({angle:g}°)}} ; 0\right)",
            disposition.depassement, "mm", "dimension",
        ))
    if not disposition.possible:
        r.ajouter_note(
            f"{DEBUT_NOTE_IMPOSSIBLE} ({attache.article_disposition}) : {n_F} {attache.pluriel} n'entrent pas dans "
            f"l'assemblage {exigence} (au plus {disposition.nombre_maximal} {attache.pluriel} à la "
            "rencontre des deux pièces)."
        )
    elif not disposition.centree:
        r.ajouter_note(
            f"{DEBUT_NOTE_NON_CENTREE} : {n_F} {attache.pluriel} ne peuvent pas être centré{attache.accord}s sur l'axe des "
            f"deux pièces. Prendre {n_F + 1} {attache.pluriel} (disposition proposée)."
        )


def les_clous_entrent(resultat: Resultat) -> bool:
    """
    Dit si les n_F clous de la trace entrent dans l'assemblage (12.9.2.1) et y sont centrés sur l'axe des
    éléments, d'après la disposition calculée.

    Args:
        resultat (Resultat): Trace de verifier_resistance_laterale().

    Returns:
        bool: True s'ils entrent, ou si aucune disposition n'est à vérifier (largeur non donnée, clouage en fil
            de bout ou en biais).
    """
    return not any(note.startswith((DEBUT_NOTE_IMPOSSIBLE, DEBUT_NOTE_NON_CENTREE, DEBUT_NOTE_TROP_PETIT))
                   for note in resultat.notes)


def premier_clou_accepte(clous: list[Clou], **entrees) -> tuple[Clou, Resultat] | None:
    """
    Premier clou d'une liste avec lequel verifier_resistance_laterale() accepte l'assemblage (exigences
    de 12.9.2.2 respectées). Aucun calcul de plus : chaque clou est simplement vérifié par la norme.

    Sert à l'application proactive (CLAUDE.md, section « Rapidité ») : un clou qui convient est proposé
    d'emblée, ou après un clou refusé (ex. trop court pour 3 éléments). La liste est vérifiée dans son
    ordre et la recherche s'arrête au premier clou accepté.

    Args:
        clous (list[Clou]): Clous à essayer, dans l'ordre voulu.
        **entrees: Les autres arguments de verifier_resistance_laterale() (tout sauf le clou).

    Returns:
        tuple[Clou, Resultat] | None: Le clou et sa trace, ou None si aucun clou ne convient.
    """
    for clou in clous:
        try:
            return clou, verifier_resistance_laterale(clou, **entrees)
        except ValueError:
            continue  # clou refusé (12.9.2.2 ou autre) : le suivant
    return None


# Source de n_F dans la note de calcul quand Datum propose le nombre de clous
SOURCE_N_F_PROPOSE = "Proposé : le plus petit n_F tel que N_f <= N_r (12.9.3.1)"
# La même, quand un clou de plus est nécessaire pour centrer le groupe sur l'axe des éléments
SOURCE_N_F_CENTRE = "Proposé : N_f <= N_r (12.9.3.1), avec un clou de plus pour centrer le groupe"
# Début de la note de la trace quand un autre clou que le clou préféré est proposé (affichée aussi à l'écran)
DEBUT_NOTE_AUTRE_CLOU = "Autre clou proposé"


def verifier_avec_le_nombre_requis(clou: Clou, N_f: float, **entrees) -> Resultat:
    """
    verifier_resistance_laterale() avec le nombre de clous proposé : le plus petit n_F tel que N_f <= N_r
    (nombre_de_clous_requis(), 12.9.3.1). Si ce nombre entre dans l'assemblage sans pouvoir être centré sur l'axe
    des éléments, un clou de plus est proposé (voir disposition_des_clous()).

    Args:
        clou (Clou): Clou à vérifier.
        N_f (float): Charge pondérée sur l'assemblage, kN (> 0).
        **entrees: Les autres arguments de verifier_resistance_laterale(), sauf n_F et source_n_F.

    Returns:
        Resultat: Trace du calcul avec le nombre de clous proposé.

    Raises:
        ValueError: Si verifier_resistance_laterale() refuse l'assemblage (ex. clou trop court).
    """
    # N_u, n_S et J_F ne dépendent pas du nombre de clous : ils sont lus dans la trace d'un seul clou
    un_clou = verifier_resistance_laterale(clou, n_F=1, **entrees)
    n_S = next(d.valeur for d in un_clou.donnees if d.symbole == "n_S")
    n_F = nombre_de_clous_requis(N_f, un_clou.etape("N_u").valeur, n_S, un_clou.etape("J_F").valeur)
    resultat = verifier_resistance_laterale(clou, n_F=n_F, N_f=N_f, source_n_F=SOURCE_N_F_PROPOSE, **entrees)
    if any(note.startswith(DEBUT_NOTE_NON_CENTREE) for note in resultat.notes):
        return verifier_resistance_laterale(clou, n_F=n_F + 1, N_f=N_f, source_n_F=SOURCE_N_F_CENTRE, **entrees)
    return resultat


def proposer_un_assemblage(clous: list[Clou], N_f: float, **entrees) -> tuple[Clou, Resultat] | None:
    """
    Clou et nombre de clous proposés pour une charge pondérée N_f (application proactive : l'utilisateur
    entre N_f et un assemblage qui fonctionne est déjà proposé, datum-retours #36).

    1. Le premier clou de la liste accepté par 12.9.2.2 (premier_clou_accepte()), avec le plus petit
       nombre de clous tel que N_f <= N_r (12.9.3.1).
    2. Si ces clous n'entrent pas dans la face ou dans la longueur de chevauchement (12.9.2.1, tableau
       12.25) : les clous de plus grand diamètre, du plus petit au plus gros, puis les autres clous, du
       plus gros au plus petit (un petit clou résiste moins, mais ses espacements sont plus petits),
       jusqu'au premier dont les clous requis entrent (une note de la trace le dit).
    3. Si aucun ne convient : la proposition de l'étape 1 est retournée. Sa trace dit que les clous
       n'entrent pas (note de 12.9.2.1) : à l'interface de l'afficher en erreur.

    Args:
        clous (list[Clou]): Clous à essayer ; le premier accepté est préféré.
        N_f (float): Charge pondérée sur l'assemblage, kN (> 0).
        **entrees: Les autres arguments de verifier_resistance_laterale(), sauf n_F et source_n_F.

    Returns:
        tuple[Clou, Resultat] | None: Le clou et sa trace, ou None si 12.9.2.2 refuse tous les clous.
    """
    premier = premier_clou_accepte(clous, n_F=1, **entrees)
    if premier is None:
        return None
    clou_prefere = premier[0]
    proposition = clou_prefere, verifier_avec_le_nombre_requis(clou_prefere, N_f, **entrees)
    if les_clous_entrent(proposition[1]):
        return proposition
    plus_gros = sorted((c for c in clous if c.d_F > clou_prefere.d_F), key=lambda c: (c.d_F, c.longueur))
    # Diamètre égal ou plus petit : le plus proche du clou préféré d'abord
    les_autres = sorted((c for c in clous if c.d_F <= clou_prefere.d_F and c is not clou_prefere),
                        key=lambda c: (-c.d_F, c.longueur))
    for clou in plus_gros + les_autres:
        try:
            resultat = verifier_avec_le_nombre_requis(clou, N_f, **entrees)
        except ValueError:
            continue  # clou refusé (12.9.2.2) : le suivant
        if les_clous_entrent(resultat):
            n_F_prefere = next(d.valeur for d in proposition[1].donnees if d.symbole == "n_F")
            resultat.ajouter_note(
                f"{DEBUT_NOTE_AUTRE_CLOU} : les {n_F_prefere} clous requis avec {clou_prefere.nom} n'entrent "
                "pas dans l'assemblage en respectant le tableau 12.25 (12.9.2.1)."
            )
            return clou, resultat
    return proposition
