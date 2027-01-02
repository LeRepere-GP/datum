"""
CSA O86:19 - 12.11.3 Résistance latérale (p. 263 à 265).

    12.11.3.1 Résistance latérale pondérée : N_r = phi N_u n_F n_s J_A J_E, phi = 0,8,
              N_u = n_u (K_D K_SF K_T)
    12.11.3.2 Résistance latérale unitaire : n_u = la valeur moindre des modes de rupture a) à g)
    12.11.3.3 Déformation des assemblages : renvoie à A.12.9.3.3 (annexe A), sans formule ici

Fonctions simples, puis la vérification avec trace d'un assemblage à deux ou à trois éléments
(verifier_resistance_laterale()) et la disposition proposée des vis sur la face (12.11.2.2, qui renvoie à 12.9.2.1).

Ce qui est pareil aux clous : les formules de 12.11.3.2 (modes a) à g), f_1, f_2 et f_3 du bois, des
panneaux structuraux et de l'acier, J_x, K_sp, phi_acier et phi_bois) ont été comparées une à une à celles
de 12.9.3.2 (p. 257 à 259) : elles sont identiques. Elles sont donc importées de 12.9.3, sans être
recopiées. N_u, J_A et J_E aussi (mêmes formules et mêmes valeurs en 12.9.3.1). La trace des étapes communes est écrite
une seule fois, dans 12.9.3 (etapes_...()), avec les articles des vis à bois (VIS_A_BOIS).

Ce qui diffère des clous :
    - f_y vient du tableau 12.27 (art_12_11_1_generalites.f_y()), pas de 50 (16 - d_F) ;
    - N_r a seulement J_A et J_E : ni J_B (rivetage) ni J_D (diaphragmes et murs de refend).

Symboles : n_s = nombre de plans de cisaillement par attache (s minuscule en 12.11.3.1 ; n_S en 12.9.3.1).
"""

from collections.abc import Callable

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_1_generalites import (
    SOURCE_N_F_CENTREE,
    d_F as d_F_du_calibre,
    f_y as f_y_de_la_vis,
    nombre_de_vis_requis,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_2_configuration_des_assemblages import (  # noqa: E501
    avant_trous_exiges,
    espacements_minimaux_sur_la_face,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    DEBUT_NOTE_NON_CENTREE,
    DESCRIPTIONS_DES_ESPACEMENTS,
    NOTE_PLAQUE_NON_VERIFIEE,
    POSE_AU_BOUT,
    J_A,
    J_E,
    J_x,
    K_sp,
    N_u,
    Plaque,
    SorteDAttache,
    donnees_de_la_plaque,
    etape_d_un_espacement,
    etapes_de_l_enfoncement,
    etapes_de_la_configuration,
    etapes_de_la_disposition,
    etapes_des_modes_de_rupture,
    f_1_acier,
    f_1_bois,
    f_1_panneau_structural,
    f_3,
    les_clous_entrent as les_vis_entrent,
    modes_de_rupture as _modes_de_rupture_12_9_3_2,
    note_de_la_pose_en_biais,
    phi_acier,
    verifier_l_angle_entre_les_pieces,
)

EDITION = "csa_o86_19"
PHI = 0.8  # 12.11.3.1 (p. 263)

# Articles et mots des vis à bois dans la trace et les messages des étapes communes avec les clous
VIS_A_BOIS = SorteDAttache("12.11.2.4", "12.11.3.2", "12.11.3.1", "la vis", "de la vis", "une vis plus longue",
                           "12.11.2.2", "vis", "vis", "e")

__all__ = [
    "PHI", "VIS_A_BOIS", "J_A", "J_E", "J_x", "K_sp", "N_r", "N_u", "Plaque", "f_1_acier",
    "f_1_bois", "f_1_panneau_structural", "f_3", "les_vis_entrent", "modes_de_rupture", "n_u", "nombre_requis",
    "phi_acier", "premiere_vis_acceptee", "proposer_une_vis", "verifier_avec_le_nombre_propose",
    "verifier_resistance_laterale",
]


def _verifier_positif(**valeurs: float) -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs.items():
        if not valeur > 0:
            raise ValueError(f"12.11.3 : {nom} doit être plus grand que 0 (valeur reçue : {valeur:g}).")


# --- 12.11.3.1 Résistance latérale pondérée

def N_r(N_u: float, n_F: int, n_s: int, J_A: float = 1, J_E: float = 1) -> float:
    """
    12.11.3.1 Résistance latérale pondérée d'un assemblage réalisé au moyen de vis à bois, N_r (p. 263).

    N_r = phi N_u n_F n_s J_A J_E, phi = 0,8

    Args:
        N_u (float): Résistance latérale de l'assemblage, N : n_u (K_D K_SF K_T), fonction N_u().
        n_F (int): Nombre d'attaches dans l'assemblage.
        n_s (int): Nombre de plans de cisaillement par attache.
        J_A (float, optional): Coefficient relatif au vissage en biais : 0,83 pour les vis amorcées au
            tiers environ de leur longueur et vissées à 30° environ par rapport au fil, 1,0 sinon
            (fonction J_A()). Default to 1.
        J_E (float, optional): Coefficient relatif à l'attache en bout : 0,67 pour le bois de bout, 1,0
            sinon (fonction J_E()). Default to 1.

    Returns:
        float: N_r, N.
    """
    _verifier_positif(N_u=N_u, n_F=n_F, n_s=n_s)
    return PHI * N_u * n_F * n_s * J_A * J_E


# --- 12.11.3.2 Résistance latérale unitaire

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
    12.11.3.2 Résistance latérale unitaire : valeurs des modes de rupture à considérer (p. 263 et 264).

    « Pour les assemblages à deux éléments, seuls les alinéas a), b) et d) à f) et g) sont valides. Pour
    les assemblages à trois éléments, seules les formules a), c), d) et g) sont valides. »

    Mêmes formules et même sens de t_1, t_2, f_2 et f_3 qu'en 12.9.3.2 : voir modes_de_rupture() de
    art_12_9_3_resistance_laterale.py.

    Args:
        nombre_d_elements (int): 2 ou 3 (pas de symbole dans la norme).
        d_F (float): Diamètre nominal de la vis, mm (tableau 12.27).
        t_1 (float): Épaisseur de l'élément côté tête, mm ; à trois éléments, la moindre de cette
            épaisseur et de la profondeur de pénétration dans l'élément côté pointe.
        t_2 (float): Profondeur de pénétration dans l'élément côté pointe (deux éléments) ou épaisseur
            de l'élément central (trois éléments), mm.
        f_1, f_2, f_3 (float): Résistances à l'enfoncement, MPa.
        f_y (float): Limite d'élasticité de la vis en flexion, MPa (tableau 12.27,
            art_12_11_1_generalites.f_y()).

    Returns:
        dict[str, float]: Lettre du mode (« a » à « g ») -> valeur, N, dans l'ordre de la norme.

    Raises:
        ValueError: Si nombre_d_elements n'est pas 2 ou 3, ou si une valeur est nulle ou négative.
    """
    # Vérifié ici aussi, pour que le message cite l'article des vis à bois et non celui des clous
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.11.3.2 : la norme donne les modes de rupture des assemblages à deux ou à trois éléments "
            f"seulement (valeur reçue : {nombre_d_elements})."
        )
    _verifier_positif(d_F=d_F, t_1=t_1, t_2=t_2, f_1=f_1, f_2=f_2, f_3=f_3, f_y=f_y)
    return _modes_de_rupture_12_9_3_2(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y)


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
    12.11.3.2 Résistance latérale unitaire, n_u, par plan de cisaillement (p. 263).

    « La résistance latérale unitaire, n_u par plan de cisaillement, doit être la valeur moindre calculée
    à l'aide des alinéas a) à g). »

    Args:
        nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y: Voir modes_de_rupture() (mm et MPa).

    Returns:
        float: n_u, N.
    """
    return min(modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3, f_y).values())


# --- Vérification d'un assemblage à deux ou à trois éléments (12.11.2 et 12.11.3)

@enregistrer(EDITION, "12.11.3", "Résistance latérale des vis à bois")
def verifier_resistance_laterale(
    calibre: int,
    longueur_de_la_vis: float,
    nombre_d_elements: int,
    epaisseur_de_l_element_cote_tete: float,
    epaisseur_de_l_element_principal: float,
    G: float,
    n_F: int,
    categorie_d_essences: str,
    epaisseur_de_l_element_cote_pointe: float | None = None,
    K_D: float = 1,
    K_SF: float = 1,
    vis_posees_dans_le_bois_de_bout: bool = False,
    vissage_en_biais: bool = False,
    N_f: float | None = None,
    G_de_l_element_principal: float | None = None,
    plaque: Plaque | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
    biais_au_bout: bool = False,
    source_n_F: str = "",
    largeur_de_la_face: float | None = None,
    longueur_de_chevauchement: float | None = None,
    angle_entre_les_pieces: float = 0,
    largeur_de_l_element_continu: float | None = None,
    espacements_choisis: dict[str, float] | None = None,
    sans_depassement: bool = False,
) -> Resultat:
    """
    12.11.3 Résistance latérale pondérée d'un assemblage réalisé au moyen de vis à bois (p. 263 à 265), avec
    les exigences de configuration de 12.11.2 : bois sur bois à deux ou à trois éléments, ou plaque (acier ou
    panneau structural) côté tête sur un élément en bois.

    Étapes :

    1. 12.11.2.4 et figure 12.17 (p. 256) : épaisseurs et profondeur de pénétration minimales. Une exigence
       non respectée refuse le calcul (« doivent être telles que précisées »).
    2. 12.11.3.2 : t_1, t_2, f_1, f_2, f_3, les modes de rupture à considérer et n_u, la valeur moindre. f_y
       vient du tableau 12.27.
    3. 12.11.3.1 : N_u = n_u (K_D K_SF K_T) et N_r = phi N_u n_F n_s J_A J_E, phi = 0,8.
    4. 12.11.2.2 (tableau 12.25) : espacements minimaux S_P, S_Q, a et e, affichés pour la pose. Si la
       largeur de la face est donnée : disposition proposée des n_F vis et vérification qu'elles entrent, comme pour
       les clous (figure 12.16 ; même calcul, avec d_F de la vis). Sinon, une note dit qu'elle n'est pas vérifiée.
    5. Vérification : N_f <= N_r. 12.11.3.1 ne donne pas de symbole à la charge : N_f est celui de 12.4.4.2,
       comme pour les clous (décision de Gabriel, 17 déc. 2026).

    Le sens de t_1, t_2, f_2 et f_3 selon le nombre d'éléments et la densité de chaque élément sont ceux des
    clous : 12.11.3.2 (p. 264) reprend les définitions de 12.9.3.2. À trois éléments, la vis a deux plans de
    cisaillement (n_s = 2) et les deux éléments latéraux ont la même densité G (un seul f_1 dans la norme).

    d_F est le diamètre extérieur des filets (tableau 12.27, note †) sur toute la longueur de la vis : la norme
    ne demande pas de réduction dans la partie filetée.

    Portée : bois de sciage (J_x = 1,0). K_T = 1,00 : 12.2.1.7.3 ne donne aucune valeur (note de la trace).

    Args:
        calibre (int): Calibre de la vis (tableau 12.27) : 6, 8, 10 ou 12.
        longueur_de_la_vis (float): Longueur de la vis, mm.
        nombre_d_elements (int): 2 ou 3 (12.11.3.2 ; autre nombre : calcul refusé).
        epaisseur_de_l_element_cote_tete (float): Épaisseur de l'élément côté tête, mm.
        epaisseur_de_l_element_principal (float): Épaisseur de l'élément côté pointe (deux éléments) ou de
            l'élément central (trois éléments), mm.
        G (float): Densité relative moyenne de l'élément latéral (deux éléments : côté tête ; trois éléments :
            côté tête et côté pointe), tableau A.11. Avec une plaque : voir plaque.
        n_F (int): Nombre d'attaches dans l'assemblage.
        categorie_d_essences (str): Colonne du tableau 12.25 (CATEGORIES_D_ESSENCES de 12.9.2).
        epaisseur_de_l_element_cote_pointe (float | None, optional): Trois éléments seulement, mm.
            Default to None.
        K_D (float, optional): Coefficient de durée d'application de la charge (12.2.1.7.1). Default to 1.
        K_SF (float, optional): Coefficient de conditions d'utilisation, ligne « Charges latérales » du
            tableau 12.1. Default to 1.
        vis_posees_dans_le_bois_de_bout (bool, optional): Condition de J_E = 0,67. Default to False.
        vissage_en_biais (bool, optional): Condition de J_A = 0,83. La pénétration est calculée avec
            longueur x cos 30° (profondeur_en_biais(), issue #217) ; deux éléments en bois seulement. Default to
            False.
        N_f (float | None, optional): Charge pondérée sur l'assemblage, kN. Default to None (pas de
            vérification).
        G_de_l_element_principal (float | None, optional): Densité relative moyenne de l'élément principal ou
            central, tableau A.11. Default to None (même densité G que l'élément latéral).
        plaque (Plaque | None, optional): Élément côté tête en acier ou en panneau structural, à deux éléments
            seulement (figure 12.17). L'élément principal reste en bois : sa densité est
            G_de_l_element_principal, ou G si elle n'est pas donnée. La résistance de la plaque elle-même n'est
            pas vérifiée (note de la trace). Default to None (élément côté tête en bois).
        source_G (str, optional): Source de G pour la note. Default to "Tableau A.11".
        source_K_D (str, optional): Source de K_D pour la note. Default to "Tableau 5.1".
        biais_au_bout (bool, optional): Avec vissage_en_biais : bout d'une pièce (élément côté tête) sur l'autre
            (issue #221) : t_1 = a x tan 30° et t_2 = longueur x cos 30° - a. Default to False.
        source_n_F (str, optional): Source de n_F pour la note (nombre proposé). Default to "" (entré).
        largeur_de_la_face (float | None, optional): Largeur de la face, perpendiculaire au fil (la plus petite des
            éléments), mm. Default to None (aucune disposition proposée).
        longueur_de_chevauchement (float | None, optional): Longueur où les éléments se chevauchent, mm. Default to
            None (seule la longueur minimale est proposée).
        angle_entre_les_pieces (float, optional): Angle entre les fils des deux pièces, degrés, de 0 à 90 (figure
            12.16). Change seulement la disposition, jamais N_r (12.11.3.2 : f_1, f_2 et f_3 n'en dépendent pas).
            Plus de 0° : largeur_de_la_face est celle de l'élément incliné. Default to 0 (pièces alignées).
        largeur_de_l_element_continu (float | None, optional): Avec un angle seulement : largeur de l'élément qui
            passe tout droit, mm. Default to None (même largeur que l'élément incliné).
        espacements_choisis (dict[str, float] | None, optional): "S_P", "S_Q", "a", "e" ou, avec un angle,
            "e_continu" (voir espacements_retenus()) -> valeur voulue par l'utilisateur, mm, au lieu du minimum du tableau 12.25. Change seulement la disposition, jamais N_r ; une
            valeur plus petite que le minimum est notée dans la trace (les_vis_entrent() : False). Default to None.
        sans_depassement (bool, optional): Avec un angle seulement : l'élément incliné s'arrête à la rive de l'autre, au
            lieu de le dépasser (disposition_des_clous_a_angle()). Change seulement la disposition. Default to False.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si le calibre est absent du tableau 12.27, si le nombre d'éléments n'est pas 2 ou 3, si une
            valeur est nulle, négative ou manquante, si une exigence de la figure 12.17 n'est pas respectée, si
            une plaque est donnée avec trois éléments ou avec un angle, si l'angle n'est pas entre 0 et 90° ou si
            une longueur de chevauchement est donnée avec un angle.
    """
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.11.3.2 : la norme donne la résistance des assemblages à deux ou à trois éléments seulement "
            f"(nombre d'éléments reçu : {nombre_d_elements})."
        )
    verifier_l_angle_entre_les_pieces(VIS_A_BOIS, angle_entre_les_pieces, longueur_de_chevauchement, plaque)
    if biais_au_bout and not vissage_en_biais:
        raise ValueError("12.11.3.1 : le bout d'une pièce sur l'autre est une pose en biais (vissage en biais).")
    trois_elements = nombre_d_elements == 3
    if plaque is not None and trois_elements:
        # Même limite que pour les clous : la figure 12.17 montre l'acier côté tête de deux éléments seulement
        raise ValueError(
            "12.11.2.4 (figure 12.17) : une plaque se calcule côté tête d'un assemblage à deux éléments seulement."
        )
    if not trois_elements:
        epaisseur_de_l_element_cote_pointe = None  # à deux éléments, l'élément principal est côté pointe
    elif epaisseur_de_l_element_cote_pointe is None:
        raise ValueError("12.11.3.2 : entrer l'épaisseur de l'élément côté pointe (trois éléments).")
    else:
        _verifier_positif(epaisseur_de_l_element_cote_pointe=epaisseur_de_l_element_cote_pointe)
    if G_de_l_element_principal is None:
        G_de_l_element_principal = G  # tous les éléments du même bois
    _verifier_positif(
        longueur_de_la_vis=longueur_de_la_vis, epaisseur_de_l_element_cote_tete=epaisseur_de_l_element_cote_tete,
        epaisseur_de_l_element_principal=epaisseur_de_l_element_principal, G=G,
        G_de_l_element_principal=G_de_l_element_principal, n_F=n_F, K_D=K_D, K_SF=K_SF,
    )
    d_F = d_F_du_calibre(calibre)  # refuse un calibre absent du tableau 12.27
    f_y = f_y_de_la_vis(d_F)
    valeur_J_A, valeur_J_E = J_A(vissage_en_biais), J_E(vis_posees_dans_le_bois_de_bout)
    n_s = 2 if trois_elements else 1  # un plan de cisaillement par élément ajouté
    # Densités des éléments en bois, sans répétition : avec une plaque, seul l'élément principal est en bois
    if plaque is not None or G == G_de_l_element_principal:
        densites = [("élément principal en bois" if plaque is not None else "", G_de_l_element_principal)]
    else:
        densites = [("éléments latéraux" if trois_elements else "élément côté tête", G),
                    ("élément central" if trois_elements else "élément principal", G_de_l_element_principal)]

    r = Resultat(NORME, "12.11.3", "Résistance latérale des vis à bois")
    # Données : symboles de la norme seulement ; les épaisseurs et la longueur de la vis n'en ont pas
    for donnee in (
        Donnee("", "Calibre de la vis à bois", str(calibre), source="Tableau 12.27"),
        Donnee("d_F", "Diamètre nominal de l'attache", d_F, "mm", "dimension", "Tableau 12.27"),
        Donnee("f_y", "Limite d'élasticité de l'attache en flexion", f_y, "MPa", "contrainte", "Tableau 12.27"),
        Donnee("", "Longueur de la vis", longueur_de_la_vis, "mm", "dimension"),
        Donnee("", "Nombre d'éléments", nombre_d_elements),
        # Plaque : épaisseur sans arrondi au mm (ex. 12.5 mm), comme pour les clous (12.9.3)
        Donnee("", "Épaisseur de l'élément côté tête", epaisseur_de_l_element_cote_tete, "mm", "dimension")
        if plaque is None else
        Donnee("", "Épaisseur de l'élément côté tête",
               dimension_sans_arrondi_au_mm(epaisseur_de_l_element_cote_tete)),
        Donnee("", "Épaisseur de l'élément central" if trois_elements
               else "Épaisseur de l'élément principal (côté pointe)", epaisseur_de_l_element_principal, "mm",
               "dimension"),
        *([Donnee("", "Épaisseur de l'élément côté pointe", epaisseur_de_l_element_cote_pointe, "mm",
                  "dimension")] if trois_elements else []),
        *(donnees_de_la_plaque(plaque, "12.11.3.2") if plaque is not None else []),
        *(Donnee("G", "Densité relative moyenne" + (f", {element}" if element else ""), densite, source=source_G)
          for element, densite in densites),
        Donnee("n_F", "Nombre d'attaches dans l'assemblage", n_F, source=source_n_F),
        Donnee("n_s", "Nombre de plans de cisaillement par attache", n_s, source="12.11.3.1"),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("K_{SF}", "Coefficient de conditions d'utilisation", K_SF, source="Tableau 12.1"),
        Donnee("K_T", "Coefficient de traitement", 1.0, source="12.2.1.7.3"),
        Donnee("J_A", "Coefficient relatif au vissage en biais", valeur_J_A, source="12.11.3.1"),
        Donnee("J_E", "Coefficient relatif à l'attache en bout", valeur_J_E, source="12.11.3.1"),
        Donnee("", "Catégorie d'essences (espacements)", categorie_d_essences, source="Tableau 12.25"),
    ):
        r.ajouter_donnee(donnee)

    espacements = espacements_minimaux_sur_la_face(d_F, categorie_d_essences)
    distance_de_bout = None
    if biais_au_bout:
        # a fixe la position de la vis, donc t_1 et t_2 (issue #221)
        r.ajouter_donnee(Donnee("", "Pose en biais", POSE_AU_BOUT))
        distance_de_bout = etape_d_un_espacement(r, "12.11.2.2", "a", d_F, espacements)

    # --- 1. 12.11.2.4 et figure 12.17, puis 2. 12.11.3.2 : étapes communes avec les clous
    penetration = etapes_de_la_configuration(
        r, VIS_A_BOIS, d_F, longueur_de_la_vis, epaisseur_de_l_element_cote_tete, epaisseur_de_l_element_principal,
        epaisseur_de_l_element_cote_pointe, plaque, vissage_en_biais, distance_de_bout,
    )
    t_1, t_2, f_1, f_2, f_3_bois = etapes_de_l_enfoncement(
        r, VIS_A_BOIS, d_F, trois_elements, epaisseur_de_l_element_cote_tete, epaisseur_de_l_element_principal,
        penetration, G, G_de_l_element_principal, plaque, distance_de_bout,
    )
    valeur_n_u = etapes_des_modes_de_rupture(
        r, VIS_A_BOIS, nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_3_bois, f_y,
    )

    # --- 3. 12.11.3.1 : N_u, puis N_r avec J_A et J_E (ni rivetage ni diaphragme)
    valeur_N_u = r.ajouter_etape(Etape(
        "12.11.3.1", "Résistance latérale de l'assemblage", "N_u",
        r"N_u = n_u \, (K_D \, K_{SF} \, K_T)",
        rf"{cs(valeur_n_u)} \times ({cs(K_D)} \times {cs(K_SF)} \times 1.00)",
        N_u(valeur_n_u, K_D, K_SF, 1.0), "N",
    ))
    valeur_N_r = r.ajouter_etape(Etape(
        "12.11.3.1", "Résistance latérale pondérée de l'assemblage", "N_r",
        r"N_r = \phi \, N_u \, n_F \, n_s \, J_A \, J_E",
        rf"{cs(PHI)} \times {cs(valeur_N_u)} \times {n_F} \times {n_s} \times {cs(valeur_J_A)} "
        rf"\times {cs(valeur_J_E)}",
        N_r(valeur_N_u, n_F, n_s, valeur_J_A, valeur_J_E), "N",
    ))

    # --- 4. 12.11.2.2, qui renvoie à 12.9.2.1 (tableau 12.25) : espacements minimaux pour la pose
    for symbole in DESCRIPTIONS_DES_ESPACEMENTS:
        if not (biais_au_bout and symbole == "a"):  # a : déjà dans la trace
            etape_d_un_espacement(r, "12.11.2.2", symbole, d_F, espacements)
    etapes_de_la_disposition(
        r, VIS_A_BOIS, n_F, d_F, categorie_d_essences, largeur_de_la_face, longueur_de_chevauchement,
        angle_entre_les_pieces, largeur_de_l_element_continu, vis_posees_dans_le_bois_de_bout, biais_au_bout,
        espacements_choisis, sans_depassement,
    )

    # --- Notes de la norme, sans valeur calculée
    if plaque is not None:
        r.ajouter_note(NOTE_PLAQUE_NON_VERIFIEE)
        if largeur_de_la_face is not None:
            r.ajouter_note(
                "12.11.2.2 : le tableau 12.25 vise le bois. Les espacements sont ceux de l'élément en bois, selon son "
                "fil. La disposition proposée garde aussi a et e jusqu'aux bords de la plaque."
            )
    if vissage_en_biais:
        r.ajouter_note(note_de_la_pose_en_biais(VIS_A_BOIS, biais_au_bout))
    r.ajouter_note(
        "12.2.1.7.3 : K_T = 1.00. Les assemblages d'éléments traités par ignifugation ou avec d'autres "
        "produits chimiques qui réduisent la résistance doivent être calculés à partir de résultats d'essais "
        "documentés (4.3.2) : ce calcul ne les couvre pas."
    )
    # Un seul élément en bois de G >= 0,50 suffit. Un panneau n'y change rien (G de 0,42 ou 0,49)
    if any(avant_trous_exiges(densite) for _, densite in densites):
        r.ajouter_note(
            "12.11.2.1 : G >= 0.50, des avant-trous au moins aussi profonds que la longueur de la partie filetée "
            "sont exigés (diamètre au tableau 12.28)."
        )
    r.ajouter_note(
        "12.11.2.2 : " + ("la disposition des vis dans les éléments n'est pas vérifiée. "
                          if largeur_de_la_face is None else "") + "Les espacements du tableau 12.25 "
        "valent pour une teneur en humidité de 10 % ou plus lors du vissage. Sous 10 %, l'espacement devrait être "
        "augmenté et les trous pré-percés (note de 12.9.2.1)."
    )
    r.ajouter_note("12.11.1 : vis à bois conformes à ASME B18.6.1 seulement.")

    if N_f is not None:
        r.verification = verifier_etat_limite_ultime(N_f, valeur_N_r / 1000, "N_f", "N_r", "kN", "force")
    return r


# --- Propositions pour l'interface (application proactive, CLAUDE.md, « Rapidité »)

def nombre_requis(N_f: float, **entrees) -> int:
    """
    12.11.3.1 : plus petit nombre de vis n_F tel que N_f <= N_r.

    Args:
        N_f (float): Charge pondérée sur l'assemblage, kN (> 0).
        **entrees: Les autres arguments de verifier_resistance_laterale(), sauf n_F.

    Returns:
        int: Nombre de vis (au moins 1).

    Raises:
        ValueError: Si verifier_resistance_laterale() refuse l'assemblage (ex. vis trop courte).
    """
    # N_u, n_s, J_A et J_E ne dépendent pas du nombre de vis : ils sont lus dans la trace d'une seule vis
    une_vis = verifier_resistance_laterale(n_F=1, **entrees)
    valeur_N_u = une_vis.etape("N_u").valeur
    n_s, valeur_J_A, valeur_J_E = (
        next(d.valeur for d in une_vis.donnees if d.symbole == symbole) for symbole in ("n_s", "J_A", "J_E")
    )
    return nombre_de_vis_requis(N_f, lambda n_F: N_r(valeur_N_u, n_F, n_s, valeur_J_A, valeur_J_E))


def premiere_vis_acceptee(vis: list[tuple[int, float]], **entrees) -> tuple[int, float] | None:
    """
    Première vis acceptée par 12.11.2.4 pour l'assemblage (épaisseurs et pénétration minimales).

    Args:
        vis (list[tuple[int, float]]): Vis à essayer, dans l'ordre voulu : (calibre, longueur en mm).
        **entrees: Les autres arguments de verifier_resistance_laterale(), sauf n_F, calibre et longueur_de_la_vis.

    Returns:
        tuple[int, float] | None: (calibre, longueur en mm), ou None si aucune ne convient.
    """
    for calibre, longueur in vis:
        try:
            verifier_resistance_laterale(calibre=calibre, longueur_de_la_vis=longueur, n_F=1, **entrees)
        except ValueError:
            continue  # vis refusée (12.11.2.4 ou autre) : la suivante
        return calibre, longueur
    return None


def verifier_avec_le_nombre_propose(n_F: int, source_n_F: str, **entrees) -> Resultat:
    """
    verifier_resistance_laterale() avec un nombre de vis proposé par Datum. Si ce nombre entre dans l'assemblage
    sans pouvoir être centré sur l'axe des éléments (règle de Gabriel, 24 déc. 2026), une vis de plus est proposée.

    Args:
        n_F (int): Nombre de vis proposé (ex. nombre_requis()).
        source_n_F (str): Source de n_F pour la note de calcul.
        **entrees: Les autres arguments de verifier_resistance_laterale().

    Returns:
        Resultat: Trace du calcul avec n_F ou n_F + 1 vis.
    """
    resultat = verifier_resistance_laterale(n_F=n_F, source_n_F=source_n_F, **entrees)
    if any(note.startswith(DEBUT_NOTE_NON_CENTREE) for note in resultat.notes):
        return verifier_resistance_laterale(n_F=n_F + 1, source_n_F=SOURCE_N_F_CENTREE, **entrees)
    return resultat


def proposer_une_vis(
    vis: list[tuple[int, float]], N_f: float | None, nombre_pour_l_arrachement: Callable[[int, float], int] | None = None,
    **entrees,
) -> tuple[tuple[int, float], str] | None:
    """
    Vis proposée pour une charge latérale pondérée N_f, une charge d'arrachement ou les deux, comme pour les clous (proposer_un_assemblage() de 12.9.3) :

    1. la première vis de la liste acceptée par 12.11.2.4 (premiere_vis_acceptee()), si le nombre requis pour les
       charges entre dans l'assemblage (12.11.2.2, tableau 12.25) ;
    2. sinon, les calibres plus gros, du plus petit au plus gros, puis les autres, du plus gros au plus petit
       (une petite vis résiste moins, mais ses espacements sont plus petits), jusqu'à la première dont les vis
       requises entrent ;
    3. si aucune ne convient, la vis de l'étape 1 : sa trace dit que les vis n'entrent pas.

    Args:
        vis (list[tuple[int, float]]): Vis à essayer, dans l'ordre voulu : (calibre, longueur en mm).
        N_f (float | None): Charge latérale pondérée sur l'assemblage, kN (> 0), ou None.
        nombre_pour_l_arrachement (Callable[[int, float], int] | None, optional): Nombre de vis requis pour la charge
            d'arrachement (nombre_requis() de 12.11.4), selon le calibre et la longueur. S'il refuse la première vis
            (ValueError), l'arrachement ne compte pas dans le choix : à l'interface de dire qu'il est refusé.
            Default to None (aucune charge d'arrachement).
        **entrees: Les autres arguments de verifier_resistance_laterale(), sauf n_F, N_f, calibre et
            longueur_de_la_vis.

    Returns:
        tuple[tuple[int, float], str] | None: (calibre, longueur en mm) et la raison d'une autre vis que la
            première (« » sinon), ou None si 12.11.2.4 refuse toutes les vis.
    """
    preferee = premiere_vis_acceptee(vis, **entrees)
    if preferee is None:
        return None

    def essayer(calibre: int, longueur: float) -> tuple[int, bool]:
        """Nombre de vis requis et True si elles entrent dans l'assemblage (ValueError : vis refusée)."""
        choix = dict(calibre=calibre, longueur_de_la_vis=longueur, **entrees)
        n_F = max(nombre_requis(N_f, **choix) if N_f else 1,
                  nombre_pour_l_arrachement(calibre, longueur) if nombre_pour_l_arrachement else 1)
        return n_F, les_vis_entrent(verifier_avec_le_nombre_propose(n_F, "", **choix))

    if nombre_pour_l_arrachement is not None:
        try:
            nombre_pour_l_arrachement(*preferee)
        except ValueError:
            nombre_pour_l_arrachement = None  # essayer() le lit au moment de l'appel
    n_F_prefere, entrent = essayer(*preferee)
    if entrent:
        return preferee, ""
    # sorted() garde l'ordre de la liste pour les longueurs d'un même calibre
    plus_grosses = sorted((v for v in vis if v[0] > preferee[0]), key=lambda v: v[0])
    les_autres = sorted((v for v in vis if v[0] <= preferee[0] and v != preferee), key=lambda v: -v[0])
    for autre in plus_grosses + les_autres:
        try:
            if essayer(*autre)[1]:
                return autre, (
                    f"Autre vis proposée : les {n_F_prefere} vis requises de calibre {preferee[0]} n'entrent pas dans "
                    "l'assemblage en respectant le tableau 12.25 (12.11.2.2)."
                )
        except ValueError:
            continue  # vis refusée (12.11.2.4) : la suivante
    return preferee, ""
