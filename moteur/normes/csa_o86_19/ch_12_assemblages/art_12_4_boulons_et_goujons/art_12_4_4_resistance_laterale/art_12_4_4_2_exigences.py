"""
CSA O86:19 - 12.4.4.2 Exigences pour la résistance latérale des boulons et des goujons (p. 201 et 202).

    a) N_f <= N_r (rupture ductile, 12.4.4.3)
    b) P_f <= P_r = la moindre de PR_rT, PG_rT et TN_rT (12.4.4.4 à 12.4.4.6)
    c) Q_f <= Q_r = QS_rT (fendage, 12.4.4.7)
    d) chargement à un angle theta par rapport au fil : N_f <= P_r Q_r / (P_r sin² theta + Q_r cos² theta)

Dans l'ordre : fonctions simples ; étapes de la trace communes aux deux vérifications ; vérification d'un
élément en bois fixé à une ou deux plaques d'acier (verifier_bois_sur_plaques_d_acier()) ; vérification d'un
assemblage bois sur bois à deux ou trois éléments (verifier_bois_sur_bois()) ; choix proposés à l'utilisateur
(classes de bois, élément en bois de sciage au complet et disposition des boulons).
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

from moteur.commun.nombres import cs
from moteur.commun.registre import enregistrer
from moteur.commun.resultat import Donnee, Etape, Resultat
from moteur.commun.unites import dimension_sans_arrondi_au_mm
from moteur.normes.csa_o86_19 import NORME
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_3_conditions_et_coefficients_influant_sur_la_resistance import (  # noqa: E501
    verifier_section_nette,
)
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (
    tableau_A_11_valeurs_de_densite as tableau_A_11,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import (
    art_6_2_materiaux as art_6_2,
    art_6_3_resistances_prevues_et_modules_d_elasticite as art_6_3,
    art_6_4_coefficients_de_correction as art_6_4,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_8_resistance_a_la_traction_parallele_au_fil import (  # noqa: E501
    F_t,
    T_r,
    verifier_hauteur_msr_en_traction,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_2_exigences_generales import (
    DETAIL_A,
    DETAIL_B,
    DETAIL_C,
    K_SF_boulons_goujons_et_tire_fond,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_3_disposition_des_boulons_et_des_goujons import (  # noqa: E501
    ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES,
    decalage_des_files_voisines,
    espacements_dans_l_autre_piece,
    espacements_minimaux_charge_parallele,
    espacements_minimaux_charge_perpendiculaire,
    files_voisines_distinctes,
    une_seule_plaque_d_acier_permise,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale import (
    art_12_4_4_3_resistance_a_la_rupture_ductile as art_12_4_4_3,
    art_12_4_4_4_resistance_au_cisaillement_de_file as art_12_4_4_4,
    art_12_4_4_5_resistance_au_dechirement_de_groupe as art_12_4_4_5,
    art_12_4_4_7_resistance_au_fendage as art_12_4_4_7,
)

EDITION = "csa_o86_19"

# 12.2.2.2.1 (p. 176) : les trous de boulons mesurent de 1,0 à 2,0 mm de plus que le boulon ; les trous de
# goujons ne dépassent pas le diamètre du goujon
JEU_MINIMAL_DU_TROU_DE_BOULON = 1.0  # mm
JEU_MAXIMAL_DU_TROU_DE_BOULON = 2.0  # mm

# Facteurs de 12.4.4.4 (p. 204) et de 12.4.4.5 (p. 206) sur les valeurs du tableau 6.5 (charpente légère)
FACTEUR_F_V_CHARPENTE_LEGERE = 0.6
FACTEUR_F_T_CHARPENTE_LEGERE = 0.65


def P_r(PR_rT: float, PG_rT: float | None, TN_rT: float | None) -> float:
    """
    12.4.4.2 b) Résistance pondérée parallèle au fil, P_r (p. 201).

    P_r = « moindre des valeurs entre PR_rT, PG_rT et TN_rT »

    Args:
        PR_rT (float): Résistance pondérée au cisaillement de file, N (12.4.4.4).
        PG_rT (float | None): Résistance pondérée au déchirement de groupe, N (12.4.4.5). None si elle ne
            s'applique pas (ex. élément en compression, 12.4.4.5, p. 206).
        TN_rT (float | None): Résistance pondérée à la traction nette, N (12.4.4.6.1). None si elle ne
            s'applique pas (aucun élément en traction).

    Returns:
        float: P_r, N.
    """
    resistances = [valeur for valeur in (PR_rT, PG_rT, TN_rT) if valeur is not None]
    if not all(valeur > 0 for valeur in resistances):
        raise ValueError("12.4.4.2 b) : les résistances doivent être plus grandes que 0 N.")
    return min(resistances)


def resistance_a_un_angle(P_r: float, Q_r: float, theta: float) -> float:
    """
    12.4.4.2 d) Résistance aux ruptures fragiles à un angle theta par rapport au fil (p. 201).

    N_f <= P_r Q_r / (P_r sin² theta + Q_r cos² theta)

    La norme ne donne pas de symbole à ce terme. Il s'ajoute à N_f <= N_r (alinéa a)), il ne le remplace pas.

    Args:
        P_r (float): Résistance pondérée parallèle au fil, N (fonction P_r()).
        Q_r (float): Résistance pondérée perpendiculaire au fil, N (Q_r = QS_rT, 12.4.4.7).
        theta (float): Angle entre la charge appliquée et la direction du fil, degrés (0 à 90).

    Returns:
        float: Charge pondérée maximale N_f, N.
    """
    if not (P_r > 0 and Q_r > 0):
        raise ValueError("12.4.4.2 d) : P_r et Q_r doivent être plus grandes que 0 N.")
    if not 0 <= theta <= 90:
        raise ValueError(f"12.4.4.2 d) : theta doit être entre 0° et 90° (valeur reçue : {theta:g}°).")
    angle = math.radians(theta)
    return P_r * Q_r / (P_r * math.sin(angle) ** 2 + Q_r * math.cos(angle) ** 2)


# Codes acceptés (art_6_2_materiaux). Un code inconnu ou oublié sauterait sans avertissement les facteurs 0,6 et
# 0,65 de la charpente légère, ce qui serait non conservateur : le calcul est refusé.
CATEGORIES = ("Light", "Lumber", "Beam", "Post", "MSR", "MEL")

# Formules des modes de rupture de 12.4.4.3.2 (p. 202), en LaTeX, pour la trace. Mêmes formules que
# 12.9.3.2, avec f_2 à la place de f_3 (voir art_12_4_4_3).
_RACINE_D_E = r"\sqrt{\frac{1}{6} \, \frac{f_2}{f_1 + f_2} \, \frac{f_y}{f_1}}"
_FORMULES_DES_MODES = {
    "a": r"f_1 \, d_F \, t_1",
    "b": r"f_2 \, d_F \, t_2",
    "c": r"\frac{1}{2} \, f_2 \, d_F \, t_2",
    "d": rf"f_1 \, d_F^2 \left( {_RACINE_D_E} + \frac{{1}}{{5}} \, \frac{{t_1}}{{d_F}} \right)",
    "e": rf"f_1 \, d_F^2 \left( {_RACINE_D_E} + \frac{{1}}{{5}} \, \frac{{t_2}}{{d_F}} \right)",
    "f": r"f_1 \, d_F^2 \, \frac{1}{5} \left( \frac{t_1}{d_F} + \frac{f_2}{f_1} \, \frac{t_2}{d_F} \right)",
    "g": r"f_1 \, d_F^2 \sqrt{\frac{2}{3} \, \frac{f_2}{f_1 + f_2} \, \frac{f_y}{f_1}}",
}


def _substitution_du_mode(
    lettre: str, d_F: float, t_1: float, t_2: float, f_1: float, f_2: float, f_y: float
) -> str:
    """Formule d'un mode de rupture avec les valeurs remplacées, en LaTeX (trace seulement)."""
    d, t1, t2, f1, f2, fy = (cs(valeur) for valeur in (d_F, t_1, t_2, f_1, f_2, f_y))
    sous_la_racine = rf"\frac{{{f2}}}{{{f1} + {f2}}} \times \frac{{{fy}}}{{{f1}}}"
    racine_d_e = rf"\sqrt{{\frac{{1}}{{6}} \times {sous_la_racine}}}"
    return {
        "a": rf"{f1} \times {d} \times {t1}",
        "b": rf"{f2} \times {d} \times {t2}",
        "c": rf"\frac{{1}}{{2}} \times {f2} \times {d} \times {t2}",
        "d": rf"{f1} \times {d}^2 \left( {racine_d_e} + \frac{{1}}{{5}} \times \frac{{{t1}}}{{{d}}} \right)",
        "e": rf"{f1} \times {d}^2 \left( {racine_d_e} + \frac{{1}}{{5}} \times \frac{{{t2}}}{{{d}}} \right)",
        "f": rf"{f1} \times {d}^2 \times \frac{{1}}{{5}} \left( \frac{{{t1}}}{{{d}}} + "
             rf"\frac{{{f2}}}{{{f1}}} \times \frac{{{t2}}}{{{d}}} \right)",
        "g": rf"{f1} \times {d}^2 \sqrt{{\frac{{2}}{{3}} \times {sous_la_racine}}}",
    }[lettre]


def _exiger_au_moins(article: str, description: str, valeur: float, minimum: float) -> None:
    """
    Refuse le calcul si une distance est sous son minimum (12.4.3 : « doivent être conformes »).

    Une valeur égale au minimum est acceptée : l'écart de 1e-9 mm couvre l'arrondi des nombres à virgule.
    """
    if valeur < minimum - 1e-9:
        raise ValueError(
            f"{article} : {description} doit être d'au moins {minimum:.1f} mm (valeur : {valeur:.1f} mm)."
        )


# ÉTAPES COMMUNES AUX DEUX VÉRIFICATIONS (bois sur plaques d'acier et bois sur bois)

# Symboles de la trace, en LaTeX : (un seul élément en bois, élément i d'un assemblage bois sur bois), où
# « # » est remplacé par 1 (élément latéral) ou 2 (élément principal). La norme met elle-même l'indice i à
# PR_ri, PG_ri, TN_ri, QS_ri, a_cri, f_vi, f_ti, A_PGi, f_iP et t_i ; pour les autres grandeurs, le numéro de
# l'élément est entre parenthèses, comme l'axe de flambage (CLAUDE.md, PR #87).
_SYMBOLES = {
    "theta": (r"\theta", r"\theta_{(#)}"), "t": ("t", "t_#"), "d": ("d", "d_{(#)}"), "G": ("G", "G_{(#)}"),
    "S_P": ("S_P", "S_{P(#)}"), "S_Q": ("S_Q", "S_{Q(#)}"), "a": ("a", "a_{(#)}"), "a_L": ("a_L", "a_{L(#)}"),
    "e_P": ("e_P", "e_{P(#)}"), "e_Q": ("e_Q", "e_{Q(#)}"), "A_n": ("A_n", "A_{n(#)}"),
    "f_P": ("f_{2P}", "f_{#P}"), "f_Q": ("f_{2Q}", "f_{#Q}"), "f_theta": (r"f_{2\theta}", r"f_{#\theta}"),
    "f_v": ("f_v", "f_{v#}"), "f_t": ("f_t", "f_{t#}"), "F_t": ("F_t", "F_{t(#)}"),
    "a_cri": ("a_{cri}", "a_{cr#}"), "K_ls": ("K_{ls}", "K_{ls(#)}"), "K_SF": ("K_{SF}", "K_{SF(#)}"),
    "K_Sv": ("K_{Sv}", "K_{Sv(#)}"), "K_St": ("K_{St}", "K_{St(#)}"), "K_H": ("K_H", "K_{H(#)}"),
    "K_Zt": ("K_{Zt}", "K_{Zt(#)}"), "K_T": ("K_T", "K_{T(#)}"), "PR_ij": ("PR_{ij}", "PR_{#j}"), "PR_r": ("PR_{rT}", "PR_{r#}"),
    "PR_1": ("PR_1", "PR_{#1}"), "PR_nR": ("PR_{nR}", "PR_{#nR}"), "A_PG": ("A_{PG}", "A_{PG#}"),
    "PG_r": ("PG_{rT}", "PG_{r#}"), "TN_r": ("TN_{rT}", "TN_{r#}"), "d_e": ("d_e", "d_{e(#)}"),
    "QS": ("QS_i", "QS_#"), "P_r": ("P_r", "P_{r(#)}"), "Q_r": ("Q_r", "Q_{r(#)}"),
}


def _symboles(numero: int | None) -> dict[str, str]:
    """Symboles LaTeX de l'élément : sans numéro s'il est le seul en bois (None), sinon 1 ou 2."""
    if numero is None:
        return {nom: seul for nom, (seul, _) in _SYMBOLES.items()}
    return {nom: modele.replace("#", str(numero)) for nom, (_, modele) in _SYMBOLES.items()}


@dataclass(frozen=True)
class ElementEnBois:
    """
    Un élément en bois de sciage d'un assemblage boulonné ou goujonné.

    À trois éléments, l'élément latéral décrit **chacun** des deux éléments latéraux, qui sont identiques.

    Args:
        t (float): Épaisseur, parallèle aux attaches, mm.
        d (float): Hauteur, perpendiculaire au fil et aux attaches, mm.
        G (float): Densité relative moyenne (tableau A.11).
        theta (float): Angle entre la charge et le fil de **cet** élément, degrés (0 à 90).
        distance_d_extremite (float): Distance d'extrémité parallèle au fil, mm : a_L si la composante
            parallèle met l'élément en traction, a sinon.
        e_P (float | None, optional): Distance de la rive non chargée, mm. L'autre rive (e_Q, chargée) prend
            le reste de la hauteur d. Default to None : groupe centré dans la hauteur.
        f_v, f_t (float | None, optional): Résistances prévues en cisaillement et en traction parallèle au
            fil, MPa, **telles que données au tableau** : les facteurs 0,6 et 0,65 de la charpente légère sont
            appliqués par la vérification. f_v est exigée si theta < 90° ; f_t aussi, si l'élément est en
            traction.
        categorie (str, optional): Code de la catégorie (CATEGORIES), ex. "Light". Exigée si theta < 90°.
        en_traction (bool, optional): La composante parallèle met l'élément en traction. Default to True.
        K_Sv, K_St (float, optional): Conditions d'utilisation (tableau 6.10). Default to 1.
        K_H, K_Zt (float, optional): Coefficients de système et de dimensions, pour la traction nette
            seulement (6.5.8). Default to 1.
        K_T (float, optional): Coefficient de traitement du bois incisé (tableau 6.11), sur f_v et f_t dans les
            ruptures fragiles seulement (décision de Gabriel, 31 déc. 2026, issue #61). Default to 1.
        source_G, source_resistances (str, optional): Sources pour la note de calcul.
    """

    t: float
    d: float
    G: float
    theta: float
    distance_d_extremite: float
    e_P: float | None = None
    f_v: float | None = None
    f_t: float | None = None
    categorie: str = ""
    en_traction: bool = True
    K_Sv: float = 1
    K_St: float = 1
    K_H: float = 1
    K_Zt: float = 1
    K_T: float = 1
    source_G: str = "Tableau A.11"
    source_resistances: str = "Tableaux 6.4 à 6.7"

    @property
    def composante_parallele(self) -> bool:
        """La charge a une composante parallèle au fil (P_f)."""
        return self.theta < 90

    @property
    def composante_perpendiculaire(self) -> bool:
        """La charge a une composante perpendiculaire au fil (Q_f)."""
        return self.theta > 0

    @property
    def tendu(self) -> bool:
        """
        L'élément est réellement en traction parallèle au fil. À 90°, il ne l'est jamais. Le déchirement de
        groupe et la traction nette visent l'élément en traction seulement (12.4.4.5, p. 206).
        """
        return self.composante_parallele and self.en_traction

    @property
    def classe_mecaniquement(self) -> bool:
        """Bois MSR ou MEL."""
        return self.categorie in ("MSR", "MEL")

    @property
    def extremite(self) -> str:
        """Nom de la distance d'extrémité dans _SYMBOLES : a_L (extrémité chargée) ou a."""
        return "a_L" if self.tendu else "a"

    @property
    def source_f_v(self) -> str:
        """Source de f_v : tableau 6.4 pour le MSR et le MEL (6.3.2, p. 50 ; 12.4.4.4, p. 204)."""
        return "Tableau 6.4 (6.3.2)" if self.classe_mecaniquement else self.source_resistances

    @property
    def source_f_t(self) -> str:
        """Source de f_t : tableau 6.8 (MSR) ou 6.9 (MEL), choix de Gabriel (issue #61, 26 déc. 2026)."""
        return {"MSR": "Tableau 6.8", "MEL": "Tableau 6.9"}.get(self.categorie, self.source_resistances)


@dataclass(frozen=True)
class _Disposition:
    """
    Groupe d'attaches vu dans **un** élément : les files sont les rangées parallèles au fil de cet élément
    (figure 12.5). Le même groupe n'a donc pas la même disposition dans deux éléments à un angle.

    Args:
        n_c (int): Nombre d'attaches par file.
        n_R (int): Nombre de files.
        S_P, S_Q (float | None): Espacements parallèle et perpendiculaire au fil, mm (None : sans objet).
        e_P, e_Q (float): Distances de la rive non chargée et de la rive opposée, mm.
    """

    n_c: int
    n_R: int
    S_P: float | None
    S_Q: float | None
    e_P: float
    e_Q: float


def _disposition_dans_l_element(
    element: ElementEnBois, n_c: int, n_R: int, S_P: float | None, S_Q: float | None
) -> _Disposition:
    """Place le groupe dans la hauteur de l'élément : centré si e_P n'est pas donnée."""
    distance_entre_les_files_exterieures = (n_R - 1) * (S_Q or 0)
    e_P = element.e_P
    if e_P is None:
        e_P = (element.d - distance_entre_les_files_exterieures) / 2
    # Rive opposée, chargée si theta > 0°
    return _Disposition(n_c, n_R, S_P, S_Q, e_P, element.d - distance_entre_les_files_exterieures - e_P)


def _groupe_d_attaches(
    nombre_d_attaches_par_file: int, nombre_de_files: int, S_P: float | None, S_Q: float | None
) -> tuple[int, int, float | None, float | None]:
    """
    Vérifie le groupe d'attaches et retourne (attaches par file, files, S_P, S_Q).

    Un nombre entier reçu en décimal (ex. 2.0, d'un champ numérique) est accepté, puis converti. Une file
    d'une attache n'a pas de S_P et une file unique n'a pas de S_Q : la valeur est alors ignorée (None).
    """
    for nom, nombre in (("d'attaches par file", nombre_d_attaches_par_file), ("de files", nombre_de_files)):
        if nombre < 1 or nombre != int(nombre):
            raise ValueError(f"12.4.4 : le nombre {nom} doit être un entier de 1 ou plus (reçu : {nombre:g}).")
    if nombre_d_attaches_par_file == 1:
        S_P = None
    elif S_P is None:
        raise ValueError("12.4.3 : entrer S_P (plus d'une attache par file).")
    if nombre_de_files == 1:
        S_Q = None
    elif S_Q is None:
        raise ValueError("12.4.3 : entrer S_Q (plus d'une file).")
    return int(nombre_d_attaches_par_file), int(nombre_de_files), S_P, S_Q


def _diametre_du_trou(d_F: float, goujons: bool, diametre_du_trou: float | None) -> float:
    """12.2.2.2.1 (p. 176) Diamètre du trou dans le bois, mm : vérifié, ou le plus grand permis si None."""
    if diametre_du_trou is None:
        return d_F if goujons else d_F + JEU_MAXIMAL_DU_TROU_DE_BOULON
    if goujons and not 0 < diametre_du_trou <= d_F + 1e-9:
        raise ValueError("12.2.2.2.1 : le trou d'un goujon ne doit pas être plus grand que le goujon.")
    if not goujons and not (
        JEU_MINIMAL_DU_TROU_DE_BOULON - 1e-9 <= diametre_du_trou - d_F <= JEU_MAXIMAL_DU_TROU_DE_BOULON + 1e-9
    ):
        raise ValueError("12.2.2.2.1 : le trou d'un boulon doit mesurer de 1.0 à 2.0 mm de plus que le boulon.")
    return diametre_du_trou


def _verifier_positives(valeurs: tuple[tuple[str, float], ...], precision: str = "") -> None:
    """Refuse une valeur nulle ou négative (calculs de base : valeurs positives seulement)."""
    for nom, valeur in valeurs:
        if not valeur > 0:
            raise ValueError(
                f"12.4.4 : {nom}{precision} doit être plus grand que 0 (valeur reçue : {valeur:g})."
            )


def _verifier_element(element: ElementEnBois, precision: str = "") -> None:
    """
    Refuse les entrées d'un élément en bois qui manquent ou qui sont hors de la portée.

    Args:
        element (ElementEnBois): Élément à vérifier.
        precision (str, optional): Ajoutée aux messages pour nommer l'élément (bois sur bois),
            ex. " (élément latéral)". Default to "".
    """
    if not 0 <= element.theta <= 90:
        raise ValueError(
            f"12.4.4.2 d) : theta{precision} doit être entre 0° et 90° (valeur reçue : {element.theta:g}°)."
        )
    _verifier_positives((
        ("t", element.t), ("d", element.d), ("G", element.G),
        ("la distance d'extrémité", element.distance_d_extremite), ("K_Sv", element.K_Sv),
        ("K_St", element.K_St), ("K_H", element.K_H), ("K_Zt", element.K_Zt), ("K_T", element.K_T),
    ), precision)
    if element.categorie not in CATEGORIES and (element.categorie or element.composante_parallele):
        raise ValueError(
            f"12.4.4.4 et 12.4.4.5 : entrer la catégorie du bois{precision} ({', '.join(CATEGORIES)} ; reçue : "
            f"{element.categorie!r})."
        )
    if element.composante_parallele and (element.f_v is None or not element.f_v > 0):
        raise ValueError(
            f"12.4.4.4 : entrer f_v{precision}, plus grande que 0 MPa (charge parallèle au fil)."
        )
    if element.tendu and (element.f_t is None or not element.f_t > 0):
        raise ValueError(f"12.4.4.5 : entrer f_t{precision}, plus grande que 0 MPa (élément en traction).")
    if element.classe_mecaniquement and element.tendu:
        # f_t sert au déchirement de groupe et à la traction nette : mêmes limites qu'en 6.5.8
        verifier_hauteur_msr_en_traction(element.categorie, element.d)
        if element.K_Zt != 1:
            raise ValueError(
                f"6.4.5.3 : K_Zt = 1.00 pour le bois {element.categorie}{precision} (valeur reçue : "
                f"{element.K_Zt:g})."
            )


def _ajouter_note(r: Resultat, note: str) -> None:
    """Ajoute une note une seule fois, même si elle vaut pour les deux éléments en bois."""
    if note not in r.notes:
        r.ajouter_note(note)


def _etapes_de_la_disposition(
    r: Resultat, element: ElementEnBois, groupe: _Disposition, d_F: float, numero: int | None = None,
    precision: str = "",
) -> None:
    """
    12.4.3 (p. 195 à 199) Espacements et distances minimums dans un élément : une étape par minimum
    respecté ; une distance trop petite refuse le calcul. Une charge oblique suit les deux tableaux (12.15 et
    12.16).
    """
    s = _symboles(numero)
    S_P, S_Q, e_P, e_Q = groupe.S_P, groupe.S_Q, groupe.e_P, groupe.e_Q
    # Pour chaque article applicable : (article, symbole, description, distance réelle, minimum, formule)
    exigences = []
    if element.composante_parallele:
        minimums = espacements_minimaux_charge_parallele(d_F, S_Q)
        exigences += [
            ("12.4.3.1", "S_P", "l'espacement parallèle au fil", S_P, minimums["S_P"], r"4 \, d_F"),
            ("12.4.3.1", "S_Q", "l'espacement perpendiculaire au fil", S_Q, minimums["S_Q"], r"3 \, d_F"),
            ("12.4.3.1", element.extremite, "la distance d'extrémité", element.distance_d_extremite,
             minimums[element.extremite],
             r"\max(5 \, d_F ; 50)" if element.tendu else r"\max(4 \, d_F ; 50)"),
            ("12.4.3.1", "e_P", "la distance de rive", min(e_P, e_Q), minimums["e_P"],
             rf"\max(1.5 \, d_F ; {s['S_Q']} / 2)" if S_Q else r"1.5 \, d_F"),
        ]
    if element.composante_perpendiculaire:
        minimums = espacements_minimaux_charge_perpendiculaire(d_F)
        exigences += [
            ("12.4.3.2", "S_P", "l'espacement parallèle au fil", S_P, minimums["S_P"], r"3 \, d_F"),
            ("12.4.3.2", "S_Q", "l'espacement perpendiculaire au fil", S_Q, minimums["S_Q"], r"3 \, d_F"),
            ("12.4.3.2", "a", "la distance d'extrémité", element.distance_d_extremite, minimums["a"],
             r"\max(4 \, d_F ; 50)"),
            ("12.4.3.2", "e_P", "la distance de la rive non chargée", e_P, minimums["e_P"], r"1.5 \, d_F"),
            ("12.4.3.2", "e_Q", "la distance de la rive chargée", e_Q, minimums["e_Q"], r"4 \, d_F"),
        ]
    for article, symbole, description, valeur, minimum, formule in exigences:
        if valeur is None:  # S_P ou S_Q sans objet
            continue
        _exiger_au_moins(article, f"{description} ({symbole}){precision}", valeur, minimum)
        r.ajouter_etape(Etape(
            article, f"Minimum pour {description}, respecté{precision}", "", formule,
            formule.replace(s["S_Q"], cs(S_Q) if S_Q else "").replace(r"\, d_F", rf"\times {cs(d_F)}"),
            minimum, "mm", "dimension",
        ))


def _etapes_des_files_decalees(
    r: Resultat, groupe: _Disposition, angle: float, numero: int | None = None, precision: str = "",
) -> None:
    """
    12.2.2.3.3 (p. 176) Files voisines décalées d'un groupe qui suit l'angle de deux pièces (disposition approuvée par
    Gabriel, 31 déc. 2026). Des files trop rapprochées par rapport à leur décalage compteraient comme une seule file :
    le calcul est alors refusé, car les résistances supposent des files distinctes.

    angle : angle entre les deux familles de lignes d'attaches, degrés. À 0° (groupe aligné) et à 90°, les files ne
    sont pas décalées.
    """
    if groupe.n_R == 1 or not 0 < angle < 90:
        return
    s = _symboles(numero)
    decalage = decalage_des_files_voisines(groupe.S_P, groupe.S_Q, groupe.n_c, angle)
    if not files_voisines_distinctes(groupe.S_Q, decalage):
        raise ValueError(
            f"12.2.2.3.3 : files voisines décalées trop rapprochées{precision}. L'espacement entre les files "
            f"({groupe.S_Q:.1f} mm) doit être d'au moins le quart du décalage de leurs attaches le long du fil "
            f"({decalage:.1f} mm / 4 = {decalage / 4:.1f} mm), sinon elles comptent comme une seule file."
        )
    r.ajouter_etape(Etape(
        "12.2.2.3.3", f"Minimum pour l'espacement entre files décalées, respecté{precision}", "",
        rf"\frac{{1}}{{4}} \times \text{{décalage le long du fil}} \leq {s['S_Q']}", rf"\frac{{{cs(decalage)}}}{{4}}",
        decalage / 4, "mm", "dimension",
    ))
    _ajouter_note(
        r,
        "Groupe d'attaches disposé selon l'angle des pièces : files parallèles au fil de chaque pièce en bois, "
        "décalées l'une par rapport à l'autre. Interprétation : la norme ne décrit pas ce groupe en détail ; chaque "
        "pièce est vérifiée avec ses propres files, S_P et S_Q. La distance d'extrémité est celle de l'attache la "
        "plus près du bout et toutes les files comptent dans la même section nette, choix prudent (12.2.2.5.2, "
        "p. 177)."
    )


def _etapes_de_la_section_nette(
    r: Resultat, element: ElementEnBois, groupe: _Disposition, diametre_du_trou: float,
    numero: int | None = None, precision: str = "",
) -> float:
    """
    12.2.2.5.1, 12.4.4.6.2 et 5.3.8 Aire nette de l'élément, mm² : un trou par file dans une même section
    transversale. Le calcul est refusé si elle est sous 75 % de l'aire brute.
    """
    s = _symboles(numero)
    t, d = element.t, element.d
    A_n = t * (d - groupe.n_R * diametre_du_trou)
    verifier_section_nette(A_n, t * d)
    r.ajouter_etape(Etape(
        "5.3.8.1", f"Aire de la section transversale nette{precision}", s["A_n"],
        rf"{s['A_n']} = {s['t']} \, ({s['d']} - \text{{nombre de files}} \times \text{{diamètre du trou}})",
        rf"{cs(t)} \times ({cs(d)} - {groupe.n_R} \times {cs(diametre_du_trou)})", A_n, "mm²", "aire",
    ))
    r.ajouter_etape(Etape(
        "5.3.8.2", f"Section nette par rapport à la section brute (au moins 0.75){precision}", "",
        rf"\frac{{{s['A_n']}}}{{{s['t']} \, {s['d']}}} \geq 0.75",
        rf"\frac{{{cs(A_n)}}}{{{cs(t)} \times {cs(d)}}}", A_n / (t * d),
    ))
    return A_n


def _etapes_de_l_enfoncement(
    r: Resultat, element: ElementEnBois, d_F: float, K_D: float, K_SF_parallele: float,
    K_SF_perpendiculaire: float, numero: int | None = None, precision: str = "",
) -> float:
    """12.4.4.3.3.1 (p. 203) Résistance à l'enfoncement d'un élément en bois à l'angle de la charge, MPa."""
    s = _symboles(numero)
    f_P, f_Q = s["f_P"], s["f_Q"]
    G, theta = element.G, element.theta
    # Sans numéro, le bois est l'élément 2 de 12.4.4.3.2 (l'élément 1 est la plaque d'acier)
    f_i = f"f_{numero or 2}"
    f_iP = r.ajouter_etape(Etape(
        "12.4.4.3.3.1", f"Résistance à l'enfoncement du bois parallèle au fil{precision}", f_P,
        rf"{f_P} = 50 \, {s['G']} \, (1 - 0.01 \, d_F) \, J_X",
        rf"50 \times {cs(G)} \times (1 - 0.01 \times {cs(d_F)}) \times 1.0",
        art_12_4_4_3.f_iP(G, d_F), "MPa", "contrainte",
    ))
    f_iQ = r.ajouter_etape(Etape(
        "12.4.4.3.3.1", f"Résistance à l'enfoncement du bois perpendiculaire au fil{precision}", f_Q,
        rf"{f_Q} = 22 \, {s['G']} \, (1 - 0.01 \, d_F)",
        rf"22 \times {cs(G)} \times (1 - 0.01 \times {cs(d_F)})",
        art_12_4_4_3.f_iQ(G, d_F), "MPa", "contrainte",
    ))
    f_i_theta = art_12_4_4_3.f_i_theta(f_iP, f_iQ, theta, K_D, K_SF_parallele, K_SF_perpendiculaire)
    sinus, cosinus = rf"\sin^2 {s['theta']}", rf"\cos^2 {s['theta']}"
    if K_SF_parallele == K_SF_perpendiculaire or not (
        element.composante_parallele and element.composante_perpendiculaire
    ):
        # Formule de la norme telle quelle : un seul K_SF (à 0° ou à 90°, celui de la ligne du tableau)
        K_SF = K_SF_parallele if element.composante_parallele else K_SF_perpendiculaire
        formule = (
            rf"{s['f_theta']} = \frac{{{f_P} \, {f_Q}}}{{{f_P} {sinus} + {f_Q} {cosinus}}}"
            rf" \, (K_D \, {s['K_SF']} \, K_T)"
        )
        P, Q = cs(f_iP), cs(f_iQ)
        coefficients = rf"({cs(K_D)} \times {cs(K_SF)} \times 1.00)"
    else:
        # Détail B en bois vert, entre 0° et 90° : K_SF de chaque direction (Gabriel, issue #61)
        formule = (
            rf"{s['f_theta']} = \frac{{{f_P} K_{{SF}}(0) \, {f_Q} K_{{SF}}(90)}}"
            rf"{{{f_P} K_{{SF}}(0) {sinus} + {f_Q} K_{{SF}}(90) {cosinus}}} \, (K_D \, K_T)"
        )
        P, Q = cs(f_iP * K_SF_parallele), cs(f_iQ * K_SF_perpendiculaire)
        coefficients = rf"({cs(K_D)} \times 1.00)"
        _ajouter_note(
            r,
            "K_SF entre 0° et 90° (détail B, bois vert) : le tableau 12.1 (p. 175) ne donne que 0° et 90°. "
            "Interprétation : chaque direction prend le K_SF de sa ligne, puis la formule de 12.4.4.3.3.1 "
            "combine les deux."
        )
    return r.ajouter_etape(Etape(
        "12.4.4.3.3.1", f"Résistance à l'enfoncement du bois à l'angle de la charge ({f_i}){precision}",
        s["f_theta"], formule,
        rf"\frac{{{P} \times {Q}}}{{{P} \sin^2 {theta:g}° + {Q} \cos^2 {theta:g}°}} \times {coefficients}",
        f_i_theta, "MPa", "contrainte",
    ))


def _etapes_de_la_rupture_ductile(
    r: Resultat, nombre_d_elements: int, d_F: float, t_1: float, t_2: float, f_1: float, f_2: float,
    f_y: float, n_F: int, description_t_1: str, description_t_2: str,
) -> float:
    """12.4.4.3.1 et 12.4.4.3.2 (p. 202) Modes a) à g), n_u et N_r. Retourne N_r, N."""
    for symbole, description, valeur in (("t_1", description_t_1, t_1), ("t_2", description_t_2, t_2)):
        r.ajouter_etape(Etape(
            "12.4.2.1", description, symbole, rf"{symbole} = \text{{épaisseur}}", cs(valeur), valeur, "mm",
            "dimension",
        ))
    modes = art_12_4_4_3.modes_de_rupture(nombre_d_elements, d_F, t_1, t_2, f_1, f_2, f_y)
    for lettre, valeur in modes.items():
        r.ajouter_etape(Etape(
            f"12.4.4.3.2 {lettre})", f"Mode de rupture {lettre})", "", _FORMULES_DES_MODES[lettre],
            _substitution_du_mode(lettre, d_F, t_1, t_2, f_1, f_2, f_y), valeur, "N",
        ))
    lettres = " ; ".join(f"{lettre})" for lettre in modes)
    n_u = r.ajouter_etape(Etape(
        "12.4.4.3.2", "Résistance latérale ductile unitaire, par plan de cisaillement (moindre valeur)", "n_u",
        rf"n_u = \min(\text{{{lettres}}})", rf"\min({' ; '.join(cs(v) for v in modes.values())})",
        min(modes.values()), "N",
    ))
    n_s = nombre_d_elements - 1  # un plan de cisaillement entre deux éléments voisins
    return r.ajouter_etape(Etape(
        "12.4.4.3.1", "Résistance latérale ductile pondérée", "N_r", r"N_r = \phi_y \, n_u \, n_s \, n_F",
        rf"{art_12_4_4_3.PHI_Y:g} \times {cs(n_u)} \times {n_s} \times {n_F}",
        art_12_4_4_3.N_r(n_u, n_s, n_F), "N",
    ))


def _etapes_des_ruptures_paralleles(
    r: Resultat, element: ElementEnBois, groupe: _Disposition, A_n: float, diametre_du_trou: float,
    element_interieur: bool, K_D: float, numero: int | None = None, precision: str = "",
    nombre_d_elements_semblables: int = 1,
) -> float:
    """
    12.4.4.4 à 12.4.4.6 (p. 204 à 206) Ruptures fragiles parallèles au fil : cisaillement de file, puis, si
    l'élément est en traction, déchirement de groupe et traction nette. Retourne P_r, N (12.4.4.2 b)).

    nombre_d_elements_semblables = 2 pour les deux éléments latéraux identiques d'un assemblage à trois
    éléments : P_r est alors la somme de leurs résistances (« somme des [...] éléments en bois qui résistent
    à la charge »).
    """
    s = _symboles(numero)
    t, f_v, f_t = element.t, element.f_v, element.f_t
    a_extremite = element.distance_d_extremite
    symbole_de_l_extremite = s[element.extremite]
    n_c, n_R, S_P, S_Q = groupe.n_c, groupe.n_R, groupe.S_P, groupe.S_Q
    charpente_legere = element.categorie == "Light"
    f_v_de_12_4_4_4 = f_v
    if charpente_legere:
        f_v_de_12_4_4_4 = r.ajouter_etape(Etape(
            "12.4.4.4", f"Résistance prévue en cisaillement à utiliser, charpente légère{precision}", "",
            rf"0.6 \, {s['f_v']}", rf"0.6 \times {cs(f_v)}", FACTEUR_F_V_CHARPENTE_LEGERE * f_v, "MPa",
            "contrainte",
        ))
    a_cri = r.ajouter_etape(Etape(
        "12.4.4.4", f"Distance critique de cisaillement{precision}", s["a_cri"],
        rf"{s['a_cri']} = \min({symbole_de_l_extremite} ; {s['S_P']})" if S_P
        else rf"{s['a_cri']} = {symbole_de_l_extremite}",
        rf"\min({cs(a_extremite)} ; {cs(S_P)})" if S_P else cs(a_extremite),
        art_12_4_4_4.a_cri(a_extremite, S_P), "mm", "dimension",
    ))
    if not element.en_traction:
        _ajouter_note(
            r,
            "a_cri d'un élément en compression : la norme définit a_cri avec la distance de l'extrémité "
            "chargée a_L (12.4.4.4, p. 205), que cet élément n'a pas (figure 12.5 b), p. 197). "
            "Interprétation prudente : la moindre de S_P et de la distance d'extrémité a."
        )
    # Élément intérieur : chargé par ses deux faces (entre deux plaques d'acier ou deux éléments en bois)
    K_ls = r.ajouter_etape(Etape(
        "12.4.4.4", f"Coefficient relatif aux faces chargées (figure 12.9){precision}", s["K_ls"],
        r"\text{élément intérieur : } 1.0 \text{ ; élément latéral : } 0.65",
        r"\text{élément intérieur}" if element_interieur else r"\text{élément latéral}",
        art_12_4_4_4.K_ls(element_interieur),
    ))
    # Toutes les files ont le même nombre d'attaches et le même espacement : PR_ij est la même
    PR_ij = r.ajouter_etape(Etape(
        "12.4.4.4", f"Résistance au cisaillement d'une file{precision}", s["PR_ij"],
        rf"{s['PR_ij']} = 1.2 \, {s['f_v']} \, (K_D \, {s['K_Sv']} \, {s['K_T']}) \, {s['K_ls']} \, {s['t']} \, n_c \, "
        rf"{s['a_cri']}",
        rf"1.2 \times {cs(f_v_de_12_4_4_4)} \times ({cs(K_D)} \times "
        rf"{cs(element.K_Sv)} \times {cs(element.K_T)}) \times {cs(K_ls)} \times {cs(t)} \times {n_c} \times {cs(a_cri)}",
        art_12_4_4_4.PR_ij(f_v_de_12_4_4_4, K_ls, t, n_c, a_cri, K_D, element.K_Sv, element.K_T), "N",
    ))
    PR_r = r.ajouter_etape(Etape(
        "12.4.4.4", f"Résistance pondérée au cisaillement de file{precision}", s["PR_r"],
        rf"{s['PR_r']} = \phi_w \, PR_{{ij \, min}} \, n_R", rf"0.7 \times {cs(PR_ij)} \times {n_R}",
        art_12_4_4_4.PR_ri([PR_ij] * n_R), "N",
    ))
    PG_r = TN_r = None
    if element.tendu:
        if n_R > 1:  # une seule file : pas de groupe à déchirer entre deux files
            f_t_de_12_4_4_5 = f_t
            if charpente_legere:
                f_t_de_12_4_4_5 = r.ajouter_etape(Etape(
                    "12.4.4.5", f"Résistance prévue en traction à utiliser, charpente légère{precision}", "",
                    rf"0.65 \, {s['f_t']}", rf"0.65 \times {cs(f_t)}", FACTEUR_F_T_CHARPENTE_LEGERE * f_t,
                    "MPa", "contrainte",
                ))
            # Entre les axes des files 1 et n_R : (n_R - 1) trous (deux demi-trous aux extrémités)
            A_PG = r.ajouter_etape(Etape(
                "12.4.4.5", f"Aire nette critique entre les files extérieures{precision}", s["A_PG"],
                rf"{s['A_PG']} = (n_R - 1) \, ({s['S_Q']} - \text{{diamètre du trou}}) \, {s['t']}",
                rf"({n_R} - 1) \times ({cs(S_Q)} - {cs(diametre_du_trou)}) \times {cs(t)}",
                (n_R - 1) * (S_Q - diametre_du_trou) * t, "mm²", "aire",
            ))
            if element.classe_mecaniquement:
                # Choix de Gabriel (26 déc. 2026, issue #61) : la norme ne nomme pas ces tableaux ici
                _ajouter_note(
                    r,
                    f"f_t du bois {element.categorie} au déchirement de groupe : valeur du "
                    f"{element.source_f_t.lower()}, sans facteur. Interprétation : 12.4.4.5 (p. 206) nomme "
                    "seulement les tableaux 6.4 à 6.7 et 7.2."
                )
            PG_r = r.ajouter_etape(Etape(
                "12.4.4.5", f"Résistance pondérée au déchirement de groupe{precision}", s["PG_r"],
                rf"{s['PG_r']} = \phi_w \left[ \frac{{{s['PR_1']} + {s['PR_nR']}}}{{2}} + {s['f_t']} \, (K_D \, "
                rf"{s['K_St']} \, {s['K_T']}) \, {s['A_PG']} \right]",
                rf"0.7 \left[ \frac{{{cs(PR_ij)} + {cs(PR_ij)}}}{{2}} + "
                rf"{cs(f_t_de_12_4_4_5)} \times ({cs(K_D)} \times "
                rf"{cs(element.K_St)} \times {cs(element.K_T)}) \times {cs(A_PG)} \right]",
                art_12_4_4_5.PG_ri(PR_ij, PR_ij, f_t_de_12_4_4_5, A_PG, K_D, element.K_St, element.K_T), "N",
            ))
        # Traction nette : T_r de 6.5.8, avec f_t du tableau sans facteur (12.4.4.6.1)
        f_t_corrige = r.ajouter_etape(Etape(
            "6.5.8", f"Résistance corrigée en traction parallèle au fil{precision}", s["F_t"],
            rf"{s['F_t']} = {s['f_t']} \, (K_D \, {s['K_H']} \, {s['K_St']} \, {s['K_T']})",
            rf"{cs(f_t)} \times ({cs(K_D)} \times {cs(element.K_H)} \times {cs(element.K_St)} \times {cs(element.K_T)})",
            F_t(f_t, K_D, element.K_H, element.K_St, element.K_T), "MPa", "contrainte",
        ))
        TN_r = r.ajouter_etape(Etape(
            "12.4.4.6.1", f"Résistance pondérée à la traction nette (T_r de 6.5.8){precision}", s["TN_r"],
            rf"{s['TN_r']} = \phi \, {s['F_t']} \, {s['A_n']} \, {s['K_Zt']}",
            rf"0.9 \times {cs(f_t_corrige)} \times {cs(A_n)} \times {cs(element.K_Zt)}",
            T_r(f_t_corrige, A_n, element.K_Zt), "N",
        ))
    retenues = [
        (symbole, valeur)
        for symbole, valeur in ((s["PR_r"], PR_r), (s["PG_r"], PG_r), (s["TN_r"], TN_r))
        if valeur is not None
    ]
    # Somme des éléments latéraux identiques : deux fois la résistance d'un seul
    facteur = "" if nombre_d_elements_semblables == 1 else rf"{nombre_d_elements_semblables} \times "
    return r.ajouter_etape(Etape(
        "12.4.4.2 b)",
        "Résistance pondérée parallèle au fil" + (precision if facteur == "" else " (deux éléments latéraux)"),
        s["P_r"], rf"{s['P_r']} = {facteur}\min({' ; '.join(symbole for symbole, _ in retenues)})",
        rf"{facteur}\min({' ; '.join(cs(valeur) for _, valeur in retenues)})",
        nombre_d_elements_semblables * P_r(PR_r, PG_r, TN_r), "N",
    ))


def _etapes_du_fendage(
    r: Resultat, element: ElementEnBois, groupe: _Disposition, K_D: float, K_SF_perpendiculaire: float,
    numero: int | None = None, precision: str = "", nombre_d_elements_semblables: int = 1,
) -> float:
    """
    12.4.4.7 (p. 206 et 207) Fendage perpendiculaire au fil. Retourne Q_r, N (12.4.4.2 c)) : la somme des
    résistances des éléments semblables (2 pour les deux éléments latéraux).
    """
    s = _symboles(numero)
    t, d = element.t, element.d
    d_e = r.ajouter_etape(Etape(
        "12.4.4.7", f"Hauteur effective de l'élément{precision}", s["d_e"],
        rf"{s['d_e']} = {s['d']} - {s['e_P']}", rf"{cs(d)} - {cs(groupe.e_P)}",
        art_12_4_4_7.d_e(d, groupe.e_P), "mm", "dimension",
    ))
    QS_i = r.ajouter_etape(Etape(
        "12.4.4.7", f"Résistance au fendage{precision}", s["QS"],
        rf"{s['QS']} = 14 \, {s['t']} \sqrt{{\frac{{{s['d_e']}}}{{1 - {s['d_e']} / {s['d']}}}}}",
        rf"14 \times {cs(t)} \sqrt{{\frac{{{cs(d_e)}}}{{1 - {cs(d_e)} / {cs(d)}}}}}",
        art_12_4_4_7.QS_i(t, d_e, d), "N",
    ))
    facteur = "" if nombre_d_elements_semblables == 1 else rf"{nombre_d_elements_semblables} \times "
    egalite = rf"{s['Q_r']} = QS_{{rT}}" if numero is None else s["Q_r"]
    return r.ajouter_etape(Etape(
        "12.4.4.2 c)",
        "Résistance pondérée perpendiculaire au fil (fendage, 12.4.4.7)"
        + (precision if facteur == "" else " (deux éléments latéraux)"),
        s["Q_r"],
        rf"{egalite} = {facteur}\phi_w \, {s['QS']} \, (K_D \, {s['K_SF']} \, K_T)",
        rf"{facteur}0.7 \times {cs(QS_i)} \times ({cs(K_D)} \times {cs(K_SF_perpendiculaire)} \times 1.00)",
        nombre_d_elements_semblables * art_12_4_4_7.QS_ri(QS_i, K_D, K_SF_perpendiculaire), "N",
    ))


def _exigences_fragiles(
    r: Resultat, theta: float, p_r: float | None, q_r: float | None, numero: int | None = None,
    precision: str = "",
) -> list[tuple[str, float, str, float]]:
    """
    12.4.4.2 b), c) et d) (p. 201) Exigences des ruptures fragiles pour un élément (ou pour les deux éléments
    latéraux ensemble).

    Chaque exigence : (symbole de la charge, part de N_f, symbole de la résistance, résistance en N) ; part
    de N_f : P_f = N_f cos theta et Q_f = N_f sin theta.
    """
    s = _symboles(numero)
    symbole_p, symbole_q = s["P_r"], s["Q_r"]
    # Le numéro de l'élément suit la charge aussi : P_f et Q_f dépendent de l'angle de chaque élément
    P_f, Q_f = ("P_f", "Q_f") if numero is None else (f"P_{{f({numero})}}", f"Q_{{f({numero})}}")
    exigences = []
    if p_r is not None:
        exigences.append((P_f, math.cos(math.radians(theta)), symbole_p, p_r))
    if q_r is not None:
        exigences.append((Q_f, math.sin(math.radians(theta)), symbole_q, q_r))
    if p_r is not None and q_r is not None:
        terme_de_d = (
            rf"\frac{{{symbole_p} \, {symbole_q}}}{{{symbole_p} \sin^2 {s['theta']} + {symbole_q} \cos^2 "
            rf"{s['theta']}}}"
        )
        a_l_angle = r.ajouter_etape(Etape(
            "12.4.4.2 d)", f"Résistance aux ruptures fragiles à l'angle de la charge{precision}", "",
            terme_de_d,
            rf"\frac{{{cs(p_r)} \times {cs(q_r)}}}{{{cs(p_r)} \sin^2 {theta:g}° + {cs(q_r)} \cos^2 "
            rf"{theta:g}°}}",
            resistance_a_un_angle(p_r, q_r, theta), "N",
        ))
        exigences.append(("N_f", 1.0, terme_de_d, a_l_angle))
    return exigences


def _charge_maximale(exigence: tuple[str, float, str, float]) -> float:
    """Plus grande N_f permise par une exigence, N : la résistance divisée par la part de N_f."""
    _, part_de_N_f, _, resistance = exigence
    return resistance / part_de_N_f


def _terme(charge: str, symbole: str) -> str:
    """Résistance ramenée à N_f, en LaTeX : divisée par cos theta (P_f) ou par sin theta (Q_f)."""
    if charge == "N_f":
        return symbole
    # « P_{f(1)} » : charge de l'élément 1, donc angle de l'élément 1
    numero = int(charge.split("(")[1][0]) if "(" in charge else None
    fonction = r"\cos" if charge.startswith("P") else r"\sin"
    return f"{symbole} / {fonction} {_symboles(numero)['theta']}"


def _etape_de_la_charge_maximale(
    r: Resultat, exigences: list[tuple[str, float, str, float]], precision: str
) -> None:
    """
    Plus grande N_f permise par les ruptures fragiles d'un élément (bois sur bois). Sans cette étape, la
    formule finale aurait jusqu'à sept termes et dépasserait la page de la note de calcul.
    """
    # Le terme de l'alinéa d) a déjà son étape : il est nommé, pas recopié
    termes = [r"\text{valeur de d)}" if charge == "N_f" else _terme(charge, symbole)
              for charge, _, symbole, _ in exigences]
    valeurs = [cs(_charge_maximale(exigence)) for exigence in exigences]
    r.ajouter_etape(Etape(
        "12.4.4.2", f"Charge pondérée N_f maximale, ruptures fragiles{precision}", "",
        rf"\min({' ; '.join(termes)})" if len(termes) > 1 else termes[0],
        rf"\min({' ; '.join(valeurs)})" if len(termes) > 1 else valeurs[0],
        min(map(_charge_maximale, exigences)), "N",
    ))


# Étape finale de 12.4.4.2 : la charge permise par les quatre exigences a) à d). Sans symbole dans la norme, elle
# est trouvée par sa description (page Assemblages et Résumé).
DESCRIPTION_DE_N_F_MAXIMALE = "Charge pondérée N_f maximale, selon toutes les exigences a) à d)"


def _conclure(
    r: Resultat, exigences: list[tuple[str, float, str, float]], N_f: float | None,
    formule: str, valeurs: list[float],
) -> None:
    """
    12.4.4.2 (p. 201) N_f maximale selon toutes les exigences, puis vérification finale si N_f est donnée :
    l'exigence au ratio le plus élevé, donc celle qui permet la plus petite N_f.

    Args:
        r (Resultat): Trace à compléter.
        exigences (list): Toutes les exigences, voir _exigences_fragiles().
        N_f (float | None): Charge pondérée sur l'assemblage, kN.
        formule (str): Termes comparés, en LaTeX.
        valeurs (list[float]): Valeur de chaque terme, N, dans le même ordre.
    """
    symbole_charge, part_de_N_f, symbole_resistance, resistance = min(exigences, key=_charge_maximale)
    r.ajouter_etape(Etape(
        "12.4.4.2", DESCRIPTION_DE_N_F_MAXIMALE, "",
        rf"\min({formule})", rf"\min({' ; '.join(cs(valeur) for valeur in valeurs)})",
        resistance / part_de_N_f, "N",
    ))
    if N_f is not None:
        r.verification = verifier_etat_limite_ultime(
            N_f * part_de_N_f, resistance / 1000, symbole_charge, symbole_resistance, "kN", "force"
        )


def _notes_de_l_element(
    r: Resultat, element: ElementEnBois, groupe: _Disposition, precision: str = "",
) -> None:
    """Exigences de la norme que Datum ne vérifie pas pour l'élément : cisaillement et excentricité."""
    if element.composante_perpendiculaire:
        _ajouter_note(
            r,
            f"Cisaillement de l'élément non vérifié{precision} : si l'assemblage exerce un effort tranchant sur "
            "l'élément, sa résistance (6.5.4) est à calculer avec la hauteur de cisaillement d_e de la figure "
            "12.1, mesurée à partir de la rive chargée (12.2.1.6, p. 174)."
        )
    # Groupe décalé de l'axe de l'élément : la composante parallèle au fil crée aussi une flexion. L'écart entre
    # l'axe du groupe et celui de l'élément est la moitié de la différence des deux distances de rive.
    excentricite = abs(groupe.e_Q - groupe.e_P) / 2
    if element.composante_parallele and excentricite > 0.01:  # mm : au-dessous, simple arrondi des entrées
        _ajouter_note(
            r,
            f"Groupe d'attaches non centré{precision} : son axe est à {excentricite:.1f} mm de celui de "
            "l'élément. La flexion que cette excentricité cause dans l'élément n'est pas vérifiée (flexion et "
            "charge axiale combinées, 6.5.9)."
        )


NOTE_DU_BOIS_NON_TRAITE = (
    "Bois non traité : pour un élément traité par ignifugation ou avec un produit qui réduit la "
    "résistance, la norme demande des essais documentés (12.2.1.7.3, p. 174)."
)
# Bois traité : avertissement sans refus (décision de Gabriel, 17 déc. 2026, PR #190)
NOTE_DU_BOIS_TRAITE = (
    "Bois traité : 12.2.1.7.3 (p. 174) ne donne pas de K_T pour les assemblages. Si le traitement est ignifuge ou "
    "réduit la résistance, la résistance doit venir d'essais documentés (4.3.2) : les résistances affichées ne "
    "s'appliquent pas."
)


def _donnee_de_K_T(bois_traite: bool) -> Donnee:
    """K_T de l'assemblage = 1.00 (12.2.1.7.3), avec l'état réel du bois dans la note de calcul."""
    return Donnee("K_T", f"Coefficient de traitement de l'assemblage (bois {'' if bois_traite else 'non '}traité)",
                  1.0, source="12.2.1.7.3")


def _donnees_du_K_T_du_bois(
    element: ElementEnBois, bois_traite: bool, numero: int | None = None, precision: str = "",
) -> list[Donnee]:
    """K_T de f_v et de f_t (tableau 6.11), affiché si le bois est traité et si une rupture fragile l'utilise."""
    if element.K_T != 1 and not bois_traite:
        raise ValueError(f"6.4.3.1 : K_T{precision} différent de 1.00 seulement pour du bois traité (tableau 6.11).")
    if not (bois_traite and element.composante_parallele):
        return []
    return [Donnee(_symboles(numero)["K_T"], f"Coefficient de traitement du bois, sur f_v et f_t{precision}",
                   element.K_T, source="Tableau 6.11")]


def _note_du_traitement(r: Resultat, bois_traite: bool, *elements: ElementEnBois) -> None:
    """Note sur le traitement du bois et, s'il est incisé, sur l'usage du K_T du tableau 6.11."""
    r.ajouter_note(NOTE_DU_BOIS_TRAITE if bois_traite else NOTE_DU_BOIS_NON_TRAITE)
    if any(element.K_T != 1 and element.composante_parallele for element in elements):
        r.ajouter_note(
            "Bois incisé : K_T du tableau 6.11 appliqué à f_v et à f_t (12.4.4.4 à 12.4.4.6). Interprétation : ces "
            "articles demandent K_T sans nommer de tableau et 12.2.1.7.3 n'en donne pas de valeur. K_T = 1.00 dans "
            "la rupture ductile et le fendage, qui ne dépendent pas des résistances du chapitre 6."
        )


# VÉRIFICATIONS

@enregistrer(EDITION, "12.4.4", "Résistance latérale des boulons et des goujons (bois et plaques d'acier)")
def verifier_bois_sur_plaques_d_acier(
    nombre_de_plaques_d_acier: int,
    epaisseur_d_une_plaque: float,
    f_u: float,
    t: float,
    d: float,
    G: float,
    d_F: float,
    theta: float,
    nombre_d_attaches_par_file: int,
    nombre_de_files: int,
    distance_d_extremite: float,
    S_P: float | None = None,
    S_Q: float | None = None,
    e_P: float | None = None,
    f_v: float | None = None,
    f_t: float | None = None,
    categorie: str = "",
    element_en_traction: bool = True,
    goujons: bool = False,
    diametre_du_trou: float | None = None,
    plaque_distincte_par_file: bool = False,
    acier: str = art_12_4_4_3.ACIER_DOUX_CSA_S16,
    f_y: float = art_12_4_4_3.F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
    K_D: float = 1,
    K_Sv: float = 1,
    K_St: float = 1,
    K_H: float = 1,
    K_Zt: float = 1,
    N_f: float | None = None,
    source_G: str = "Tableau A.11",
    source_K_D: str = "Tableau 5.1",
    source_resistances: str = "Tableaux 6.4 à 6.7",
    bois_traite: bool = False,
    K_T: float = 1,
) -> Resultat:
    """
    12.4.4.2 Résistance latérale d'un élément en bois de sciage fixé par des boulons ou des goujons à une
    plaque d'acier (cisaillement simple) ou entre deux plaques d'acier (cisaillement double).

    Étapes :

    1. Disposition (12.4.3, p. 195 à 199) : une distance sous le minimum **refuse le calcul**.
       12.4.3.1 vise un groupe où « the load component is acting parallel to the grain » (tableau 12.15) et
       12.4.3.2, où « the load component is acting perpendicular to the grain » (tableau 12.16). Une charge
       oblique a les deux composantes : les deux articles s'appliquent (« Suit la norme », Gabriel, issue
       #61, 25 déc. 2026).
    2. Section nette d'au moins 75 % de la section brute (12.2.2.5.1, 12.4.4.6.2 et 5.3.8).
    3. Rupture ductile, N_r (12.4.4.3). La plaque est l'élément 1 (latéral), le bois l'élément 2.
    4. Composante parallèle au fil (theta < 90°), P_r = la moindre de PR_rT (12.4.4.4), PG_rT (12.4.4.5) et
       TN_rT (12.4.4.6). En compression : PR_rT seule.
    5. Composante perpendiculaire au fil (theta > 0°), Q_r = QS_rT (12.4.4.7).
    6. 12.4.4.2 a) à d) : l'exigence qui a le ratio le plus élevé est la vérification finale.

    Un seul élément est en bois : les sommes « des éléments en bois qui résistent à la charge » n'ont qu'un
    terme. Les **files** sont ici les rangées d'attaches parallèles au fil (figure 12.5).

    Bois MSR et MEL :

    - f_t (12.4.4.5) : tableau 6.8 (MSR) ou 6.9 (MEL), sans facteur. **Choix de Gabriel** (26 déc. 2026,
      issue #61) : 12.4.4.5 (p. 206) nomme seulement les tableaux 6.4 à 6.7 et 7.2. Une note le dit dans la
      trace.
    - f_v (12.4.4.4) : tableau 6.4, sans facteur. C'est la norme : 6.3.2 (p. 50) y renvoie pour le cisaillement
      du bois MSR et MEL et 12.4.4.4 (p. 204) nomme ce tableau.
    - K_Zt = 1,00 (6.4.5.3) et, en traction, hauteur d'au moins 64 mm pour le MSR (tableau 6.8).

    **Charge oblique** : le groupe suit l'angle de la plaque et du bois (approuvé par Gabriel, 31 déc. 2026). Ses
    files sont parallèles au fil et ses rangées, à la charge ; S_P et S_Q sont ceux du bois et les files voisines
    sont décalées de S_Q / tan(theta) (12.2.2.3.3).

    Non couvert : bois lamellé-collé ou lamellé-croisé, éléments composés, bois ignifugé et autres files
    décalées. La plaque d'acier elle-même n'est pas vérifiée (12.4.2.2, CSA S16 ou S136).

    Args:
        nombre_de_plaques_d_acier (int): 1 (deux éléments) ou 2 (trois éléments, bois au centre).
        epaisseur_d_une_plaque (float): Épaisseur d'une plaque d'acier (t_1), mm. Deux plaques identiques.
        f_u (float): Résistance ultime en traction de l'acier, MPa (12.4.4.3.3.2 a)).
        t (float): Épaisseur de l'élément en bois, parallèle aux attaches, mm.
        d (float): Hauteur de l'élément en bois, perpendiculaire au fil et aux attaches, mm.
        G (float): Densité relative moyenne du bois (tableau A.11).
        d_F (float): Diamètre nominal de l'attache, mm.
        theta (float): Angle entre la charge et le fil de l'élément, degrés (0 à 90).
        nombre_d_attaches_par_file (int): Attaches dans une file parallèle au fil.
        nombre_de_files (int): Files parallèles au fil.
        distance_d_extremite (float): Distance d'extrémité parallèle au fil, mm : a_L si la composante
            parallèle met l'élément en traction, a sinon.
        S_P (float | None, optional): Espacement parallèle au fil, mm. Exigé à partir de 2 attaches par file.
        S_Q (float | None, optional): Espacement perpendiculaire au fil, mm. Exigé à partir de 2 files.
        e_P (float | None, optional): Distance de la rive non chargée, mm. L'autre rive (e_Q, chargée) prend
            le reste de la hauteur d. Default to None : groupe centré dans la hauteur.
        f_v, f_t (float | None, optional): Résistances prévues en cisaillement et en traction parallèle au
            fil, MPa, **telles que données au tableau** : les facteurs 0,6 et 0,65 de la charpente légère
            sont appliqués ici. f_v est exigée si theta < 90° ; f_t aussi, si l'élément est en traction.
        categorie (str, optional): Code de la catégorie (CATEGORIES, voir art_6_2_materiaux), ex. "Light".
            Exigée si theta < 90° : elle décide des facteurs 0,6 et 0,65. Default to "" (non précisée).
        element_en_traction (bool, optional): La composante parallèle met l'élément en traction. Default to
            True.
        goujons (bool, optional): Goujons au lieu de boulons. Default to False.
        diametre_du_trou (float | None, optional): Diamètre du trou dans le bois, mm. Default to None : le
            plus grand permis par 12.2.2.2.1, choix prudent (boulon : d_F + 2 mm ; goujon : d_F).
        plaque_distincte_par_file (bool, optional): Une plaque d'acier distincte pour chaque file (détail B
            du tableau 12.1). Default to False : plaque commune.
        acier (str, optional): Sorte d'acier des plaques (art_12_4_4_3). Default to ACIER_DOUX_CSA_S16.
        f_y (float, optional): Limite d'élasticité de l'attache, MPa (12.4.4.3.3.3). Default to 310 MPa.
        bois_vert_a_la_fabrication, milieu_humide (bool, optional): Colonne du tableau 12.1 (K_SF). Default
            to False.
        K_D (float, optional): Durée d'application de la charge (5.3.2). Default to 1.
        K_Sv, K_St (float, optional): Conditions d'utilisation (tableau 6.10). Default to 1.
        K_H, K_Zt (float, optional): Coefficients de système et de dimensions, pour la traction nette
            seulement (6.5.8). Default to 1.
        N_f (float | None, optional): Charge pondérée sur l'assemblage, kN. Default to None.
        source_G, source_K_D, source_resistances (str, optional): Sources pour la note de calcul.
        bois_traite (bool, optional): Bois traité : change la note et les données, pas le calcul (12.2.1.7.3).
            Default to False.
        K_T (float, optional): K_T du bois incisé (tableau 6.11), voir ElementEnBois. Default to 1.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN.

    Raises:
        ValueError: Si une entrée est hors de la portée, manquante, nulle ou négative, ou si la disposition,
            le trou ou la section nette ne respecte pas la norme.
    """
    # --- Entrées
    if nombre_de_plaques_d_acier not in (1, 2):
        raise ValueError(
            f"12.4.4.3.2 : une ou deux plaques d'acier (valeur reçue : {nombre_de_plaques_d_acier})."
        )
    _verifier_positives((
        ("l'épaisseur d'une plaque", epaisseur_d_une_plaque), ("f_u", f_u), ("d_F", d_F), ("f_y", f_y),
        ("K_D", K_D),
    ))
    nombre_d_attaches_par_file, nombre_de_files, S_P, S_Q = _groupe_d_attaches(
        nombre_d_attaches_par_file, nombre_de_files, S_P, S_Q
    )
    element = ElementEnBois(
        t=t, d=d, G=G, theta=theta, distance_d_extremite=distance_d_extremite, e_P=e_P, f_v=f_v, f_t=f_t,
        categorie=categorie, en_traction=element_en_traction, K_Sv=K_Sv, K_St=K_St, K_H=K_H, K_Zt=K_Zt, K_T=K_T,
        source_G=source_G, source_resistances=source_resistances,
    )
    _verifier_element(element)
    composante_parallele = element.composante_parallele
    composante_perpendiculaire = element.composante_perpendiculaire
    en_traction = element.tendu
    symbole_de_l_extremite = element.extremite
    diametre_du_trou = _diametre_du_trou(d_F, goujons, diametre_du_trou)

    n_F = nombre_d_attaches_par_file * nombre_de_files
    distance_entre_les_files_exterieures = (nombre_de_files - 1) * (S_Q or 0)
    groupe = _disposition_dans_l_element(element, nombre_d_attaches_par_file, nombre_de_files, S_P, S_Q)
    e_P, e_Q = groupe.e_P, groupe.e_Q

    # K_SF : détail d'assemblage du tableau 12.1 (légende, p. 175), plaques de jonction en acier
    if nombre_de_files == 1:
        detail = DETAIL_A
    else:
        detail = DETAIL_B if plaque_distincte_par_file else DETAIL_C
    K_SF_parallele, K_SF_perpendiculaire = (
        K_SF_boulons_goujons_et_tire_fond(detail, ligne, bois_vert_a_la_fabrication, milieu_humide)
        for ligne in (0, 90)
    )

    r = Resultat(NORME, "12.4.4", "Résistance latérale des boulons et des goujons")
    for donnee in (
        Donnee("", "Attaches", "Goujons" if goujons else "Boulons"),
        # Diamètres sans arrondi au mm : un boulon de 1/2 po (12.7 mm) serait écrit « 13 mm »
        Donnee("d_F", "Diamètre nominal de l'attache", dimension_sans_arrondi_au_mm(d_F)),
        Donnee("f_y", "Limite d'élasticité de l'attache en flexion", f_y, "MPa", "contrainte", "12.4.4.3.3.3"),
        Donnee("", "Nombre de plaques d'acier", nombre_de_plaques_d_acier),
        Donnee("", "Acier des plaques", acier),
        Donnee("", "Épaisseur d'une plaque d'acier", dimension_sans_arrondi_au_mm(epaisseur_d_une_plaque)),
        Donnee("f_u", "Résistance ultime en traction de l'acier", f_u, "MPa", "contrainte"),
        Donnee("t", "Épaisseur de l'élément en bois", t, "mm", "dimension"),
        Donnee("d", "Hauteur de l'élément en bois", d, "mm", "dimension"),
        Donnee("G", "Densité relative moyenne", G, source=source_G),
        Donnee(r"\theta", "Angle entre la charge et le fil, degrés", theta),
        Donnee("", "Sens de la charge", "Traction" if element_en_traction else "Compression"),
        Donnee("", "Nombre d'attaches par file (files parallèles au fil)", nombre_d_attaches_par_file),
        Donnee("", "Nombre de files", nombre_de_files),
        *([Donnee("S_P", "Espacement parallèle au fil", S_P, "mm", "dimension")] if S_P else []),
        *([Donnee("S_Q", "Espacement perpendiculaire au fil", S_Q, "mm", "dimension")] if S_Q else []),
        Donnee(symbole_de_l_extremite, "Distance de l'extrémité chargée" if en_traction
               else "Distance d'extrémité", distance_d_extremite, "mm", "dimension"),
        # À 0°, les deux rives sont non chargées (figure 12.5) : pas de e_Q
        *([Donnee("e_P", "Distance de la rive non chargée", e_P, "mm", "dimension"),
           Donnee("e_Q", "Distance de la rive chargée", e_Q, "mm", "dimension")]
          if composante_perpendiculaire else
          [Donnee("e_P", "Distance de rive non chargée, la plus petite", min(e_P, e_Q), "mm", "dimension")]),
        Donnee("", "Diamètre du trou dans le bois", dimension_sans_arrondi_au_mm(diametre_du_trou),
               source="12.2.2.2.1"),
        *([Donnee("f_v", "Résistance prévue en cisaillement longitudinal", f_v, "MPa", "contrainte",
                  element.source_f_v)] if composante_parallele else []),
        *([Donnee("f_t", "Résistance prévue en traction parallèle au fil", f_t, "MPa", "contrainte",
                  element.source_f_t)] if en_traction else []),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        Donnee("", "Détail d'assemblage", detail, source="Tableau 12.1"),
        *([Donnee("K_{SF}", "Coefficient de conditions d'utilisation, à 0°", K_SF_parallele,
                  source="Tableau 12.1")] if composante_parallele else []),
        *([Donnee("K_{SF}", "Coefficient de conditions d'utilisation, à 90°", K_SF_perpendiculaire,
                  source="Tableau 12.1")] if composante_perpendiculaire else []),
        *([Donnee("K_{Sv}", "Coefficient de conditions d'utilisation (cisaillement)", K_Sv,
                  source="Tableau 6.10")] if composante_parallele else []),
        *([Donnee("K_{St}", "Coefficient de conditions d'utilisation (traction)", K_St,
                  source="Tableau 6.10"),
           Donnee("K_H", "Coefficient de système (traction nette)", K_H, source="Tableau 6.12"),
           Donnee("K_{Zt}", "Coefficient de dimensions (traction nette)", K_Zt, source="Tableau 6.13")]
          if en_traction else []),
        _donnee_de_K_T(bois_traite),
        *_donnees_du_K_T_du_bois(element, bois_traite),
    ):
        r.ajouter_donnee(donnee)

    # --- 1. 12.4.3 : disposition
    _etapes_de_la_disposition(r, element, groupe, d_F)
    _etapes_des_files_decalees(r, groupe, theta)
    if not plaque_distincte_par_file and not une_seule_plaque_d_acier_permise(
        round(distance_entre_les_files_exterieures, 9)
    ):
        raise ValueError(
            f"12.4.3.4 : une même plaque d'acier ne peut pas recevoir des files extérieures espacées de plus "
            f"de {ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES:g} mm (espacement : "
            f"{distance_entre_les_files_exterieures:.1f} mm)."
        )

    # --- 2. 12.2.2.5.1 et 5.3.8 : section nette
    A_n = _etapes_de_la_section_nette(r, element, groupe, diametre_du_trou)

    # --- 3. 12.4.4.3 : rupture ductile
    k_sp, phi_acier = art_12_4_4_3.K_sp(acier), art_12_4_4_3.phi_acier(acier)
    f_1 = r.ajouter_etape(Etape(
        "12.4.4.3.3.2", "Résistance à l'enfoncement de la plaque d'acier", "f_1",
        r"f_1 = K_{sp} \, (\phi_{acier} / \phi_y) \, f_u",
        rf"{k_sp:g} \times ({phi_acier:g} / {art_12_4_4_3.PHI_Y:g}) \times {cs(f_u)}",
        art_12_4_4_3.f_i_acier(k_sp, phi_acier, f_u), "MPa", "contrainte",
    ))
    f_2 = _etapes_de_l_enfoncement(r, element, d_F, K_D, K_SF_parallele, K_SF_perpendiculaire)
    n_r = _etapes_de_la_rupture_ductile(
        r, nombre_de_plaques_d_acier + 1, d_F, epaisseur_d_une_plaque, t, f_1, f_2, f_y, n_F,
        "Longueur d'appui dans la plaque d'acier (épaisseur)",
        "Longueur d'appui dans le bois (épaisseur traversée)",
    )

    # --- 4. et 5. 12.4.4.4 à 12.4.4.7 : ruptures fragiles parallèles, puis perpendiculaires au fil
    p_r = q_r = None
    if element.composante_parallele:
        # Le bois est l'élément intérieur entre deux plaques, un élément latéral avec une seule plaque
        p_r = _etapes_des_ruptures_paralleles(
            r, element, groupe, A_n, diametre_du_trou, nombre_de_plaques_d_acier == 2, K_D
        )
    if element.composante_perpendiculaire:
        q_r = _etapes_du_fendage(r, element, groupe, K_D, K_SF_perpendiculaire)

    # --- 6. 12.4.4.2 a) à d)
    exigences = [("N_f", 1.0, "N_r", n_r), *_exigences_fragiles(r, theta, p_r, q_r)]
    _conclure(
        r, exigences, N_f, " ; ".join(_terme(charge, symbole) for charge, _, symbole, _ in exigences),
        [_charge_maximale(exigence) for exigence in exigences],
    )

    # Exigences de la norme que Datum ne vérifie pas ici
    r.ajouter_note(
        "Plaques d'acier non vérifiées : leur résistance est à vérifier selon la norme de l'acier (12.4.2.2, "
        "p. 195). Leurs trous ont au plus 2 mm de plus que l'attache (12.2.2.2.2, p. 176)."
    )
    _notes_de_l_element(r, element, groupe)
    _note_du_traitement(r, bois_traite, element)
    return r


# Tableau 12.1, détail B (p. 175) : espacement maximal de deux files dans une plaque de jonction commune en bois
ESPACEMENT_MAXIMAL_DE_DEUX_FILES_DETAIL_B = 127.0  # mm


def _detail_bois_sur_bois(groupe: _Disposition) -> str:
    """
    Tableau 12.1 (légende, p. 175) Détail d'assemblage d'un élément fixé à du bois. Lecture demandée par Gabriel :
    « Suivre la norme » (27 déc. 2026).

    - Détail B : « une seule file d'attaches parallèle au fil avec plaques de jonction en bois, deux files
      d'attaches parallèles au fil avec plaque de jonction commune en bois et espacées de 127 mm au maximum ».
    - Détail C : « tout autre agencement ».

    Le détail est celui des files vues **dans chaque élément**, parallèles à son propre fil.

    **Éléments perpendiculaires** : la légende ne parle pas de la position des plaques, donc les mêmes critères
    s'appliquent. La note du tableau 12.1 renvoie au Commentaire du CCB, dont la figure du détail B (manuel CWC
    2021, vol. 2, p. 1151) montre des plaques de bois fixées à une pièce perpendiculaire, « charge
    perpendiculaire au fil ».

    **Une seule attache** : c'est une file d'une attache, avec des pièces en bois, donc le détail B. Le détail A
    (« une seule attache ou une seule file d'attaches parallèle au fil avec plaques de jonction en acier ») n'est
    pas pris sans plaque d'acier : le Commentaire ne montre le détail A qu'avec de l'acier. C'est aussi le choix
    prudent (0.40 au lieu de 1.00 à 90° en bois vert).

    Le détail B avec une plaque de bois distincte pour chaque file n'est pas offert : ElementEnBois décrit un
    seul élément pour toutes les files.

    Args:
        groupe (_Disposition): Groupe d'attaches vu dans l'élément (files parallèles à son fil).

    Returns:
        str: DETAIL_B ou DETAIL_C.
    """
    if groupe.n_R == 1:
        return DETAIL_B
    if groupe.n_R == 2 and groupe.S_Q <= ESPACEMENT_MAXIMAL_DE_DEUX_FILES_DETAIL_B + 1e-9:
        return DETAIL_B
    return DETAIL_C


@enregistrer(
    EDITION, "12.4.4", "Résistance latérale des boulons et des goujons (bois sur bois)",
    identifiant="12.4.4-bois-sur-bois",
)
def verifier_bois_sur_bois(
    nombre_d_elements: int,
    element_lateral: ElementEnBois,
    element_principal: ElementEnBois,
    d_F: float,
    nombre_d_attaches_par_file: int,
    nombre_de_files: int,
    S_P: float | None = None,
    S_Q: float | None = None,
    angle_entre_les_elements: float = 0,
    goujons: bool = False,
    diametre_du_trou: float | None = None,
    f_y: float = art_12_4_4_3.F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    bois_vert_a_la_fabrication: bool = False,
    milieu_humide: bool = False,
    K_D: float = 1,
    N_f: float | None = None,
    source_K_D: str = "Tableau 5.1",
    bois_traite: bool = False,
) -> Resultat:
    """
    12.4.4.2 Résistance latérale d'un assemblage boulonné ou goujonné entre éléments en bois de sciage :
    deux éléments (cisaillement simple) ou trois (cisaillement double, deux éléments latéraux identiques).

    Mêmes étapes que verifier_bois_sur_plaques_d_acier(), mais chaque élément en bois a sa disposition, sa
    section nette, son enfoncement et ses ruptures fragiles, avec **son propre angle** theta entre la charge
    et le fil.

    **Quels éléments résistent ensemble ?** PR_rT, PG_rT, TN_rT et QS_rT sont la « somme des résistances
    [...] des éléments en bois qui résistent à la charge » (12.4.4.4 à 12.4.4.7, p. 204 à 206). La charge N_f
    passe au complet dans l'élément principal, puis au complet dans l'élément latéral (ou dans les deux
    ensemble). Elle est donc comparée séparément :

    - à la résistance de l'élément principal seul ;
    - à celle de l'élément latéral ou, à trois éléments, à la **somme** des deux éléments latéraux.

    Additionner aussi l'élément principal compterait la résistance en double (non conservateur). Décision de
    Gabriel (issue #61, 26 déc. 2026), conforme au Commentaire du manuel CWC 2021 (vol. 2, p. 1162 et 1163) :
    « la plus petite des valeurs suivantes : la somme des résistances des plaques latérales ou la résistance
    de l'élément principal ».

    **Un même groupe d'attaches, deux dispositions.** Une file est une rangée parallèle au fil **de
    l'élément** (figure 12.5). Le groupe est donné comme il est vu dans l'élément latéral. Dans un élément
    principal parallèle, il est pareil. À un angle, les attaches sont aux croisements de deux familles de lignes,
    parallèles au fil de chaque élément (approuvé par Gabriel, 31 déc. 2026) : les files deviennent les rangées,
    S_P(2) = S_Q(1) / sin(angle) et S_Q(2) = S_P(1) x sin(angle). À 90°, S_P et S_Q sont donc inversés.

    **Charge dans chaque élément** (Gabriel, 31 déc. 2026, conforme à 12.4.4.2) : la composante parallèle au fil
    s'applique aux deux éléments, chacun selon **son propre fil** ; la composante perpendiculaire, seulement à
    l'élément qui la subit. Un élément latéral chargé dans son fil porte donc N_f au complet parallèlement au fil.

    Non couvert : éléments latéraux différents (12.4.2.1, note : ils « devraient tous avoir la même
    épaisseur »), quatre éléments et plus, plaque de bois distincte pour chaque file, bois lamellé-collé ou
    lamellé-croisé, bois ignifugé et autres files décalées.

    Args:
        nombre_d_elements (int): 2 ou 3 (deux éléments latéraux identiques et l'élément principal au centre).
        element_lateral (ElementEnBois): Élément 1 de 12.4.4.3.2. À trois éléments, **un seul** des deux.
        element_principal (ElementEnBois): Élément 2 de 12.4.4.3.2 (au centre à trois éléments).
        d_F (float): Diamètre nominal de l'attache, mm.
        nombre_d_attaches_par_file (int): Attaches dans une file parallèle au fil de l'élément **latéral**.
        nombre_de_files (int): Files parallèles au fil de l'élément **latéral**.
        S_P, S_Q (float | None, optional): Espacements parallèle et perpendiculaire au fil de l'élément
            **latéral**, mm. S_P est exigé à partir de 2 attaches par file ; S_Q, à partir de 2 files.
        angle_entre_les_elements (float, optional): Angle entre les fils des deux éléments, degrés (0 à 90). Les
            deux angles theta doivent concorder avec lui. Sans objet pour une attache seule. Default to 0.
        goujons (bool, optional): Goujons au lieu de boulons. Default to False.
        diametre_du_trou (float | None, optional): Diamètre du trou dans le bois, mm. Default to None : le
            plus grand permis par 12.2.2.2.1, choix prudent (boulon : d_F + 2 mm ; goujon : d_F).
        f_y (float, optional): Limite d'élasticité de l'attache, MPa (12.4.4.3.3.3). Default to 310 MPa.
        bois_vert_a_la_fabrication, milieu_humide (bool, optional): Colonne du tableau 12.1 (K_SF), pour tous
            les éléments. Default to False.
        K_D (float, optional): Durée d'application de la charge (5.3.2). Default to 1.
        N_f (float | None, optional): Charge pondérée totale sur l'assemblage, kN. Default to None.
        source_K_D (str, optional): Source de K_D pour la note de calcul.
        bois_traite (bool, optional): Bois traité : change la note et les données, pas le calcul (12.2.1.7.3) ;
            le K_T du bois incisé est dans chaque ElementEnBois. Default to False.

    Returns:
        Resultat: Trace du calcul. Forces en N ; vérification en kN. Dans les symboles, 1 désigne l'élément
            latéral et 2 l'élément principal.

    Raises:
        ValueError: Si une entrée est hors de la portée, manquante, nulle ou négative, si les angles ne
            concordent pas avec la position des éléments, ou si la disposition, le trou ou la section nette
            ne respecte pas la norme.
    """
    # --- Entrées
    if nombre_d_elements not in (2, 3):
        raise ValueError(
            f"12.4.4.3.2 : seuls les assemblages à deux ou à trois éléments sont calculés (valeur reçue : "
            f"{nombre_d_elements})."
        )
    _verifier_positives((("d_F", d_F), ("f_y", f_y), ("K_D", K_D)))
    n_c, n_R, S_P, S_Q = _groupe_d_attaches(nombre_d_attaches_par_file, nombre_de_files, S_P, S_Q)
    n_F = n_c * n_R
    elements = {1: element_lateral, 2: element_principal}
    precisions = {1: " (élément latéral)", 2: " (élément principal)"}
    for numero, element in elements.items():
        _verifier_element(element, precisions[numero])
    if n_F > 1:
        # Le groupe suit le fil des deux éléments : leurs angles ne sont pas indépendants. La charge peut être entre
        # les deux fils (différence des angles) ou d'un même côté (somme, ramenée entre 0° et 90°).
        angle, theta_1 = angle_entre_les_elements, element_lateral.theta
        if not 0 <= angle <= 90:
            raise ValueError(f"12.4.3 : l'angle entre les éléments doit être de 0° à 90° (valeur reçue : {angle:g}°).")
        angles_attendus = sorted({round(abs(angle - theta_1), 6), round(min(angle + theta_1, 180 - angle - theta_1), 6)})
        if all(abs(element_principal.theta - attendu) > 1e-5 for attendu in angles_attendus):
            raise ValueError(
                f"12.4.3 : éléments à {angle:g}° l'un de l'autre et charge à {theta_1:g}° du fil de l'élément "
                "latéral : theta de l'élément principal doit être de "
                + " ou de ".join(f"{attendu:g}°" for attendu in angles_attendus)
                + f" (valeur reçue : {element_principal.theta:g}°)."
            )
    diametre_du_trou = _diametre_du_trou(d_F, goujons, diametre_du_trou)

    # Le même groupe vu dans chaque élément : à un angle, les files de l'un sont les rangées de l'autre
    a_un_angle = n_F > 1 and angle_entre_les_elements > 0
    groupe_dans_le_principal = (n_c, n_R, S_P, S_Q)
    if a_un_angle:
        groupe_dans_le_principal = (n_R, n_c, *espacements_dans_l_autre_piece(S_P, S_Q, angle_entre_les_elements))
    groupes = {
        1: _disposition_dans_l_element(element_lateral, n_c, n_R, S_P, S_Q),
        2: _disposition_dans_l_element(element_principal, *groupe_dans_le_principal),
    }

    # K_SF de chaque élément, à 0° et à 90° (tableau 12.1), selon le détail vu dans cet élément
    details = {numero: _detail_bois_sur_bois(groupe) for numero, groupe in groupes.items()}
    K_SF = {
        numero: tuple(
            K_SF_boulons_goujons_et_tire_fond(detail, ligne, bois_vert_a_la_fabrication, milieu_humide)
            for ligne in (0, 90)
        )
        for numero, detail in details.items()
    }

    r = Resultat(NORME, "12.4.4", "Résistance latérale des boulons et des goujons, bois sur bois")
    for donnee in (
        Donnee("", "Attaches", "Goujons" if goujons else "Boulons"),
        # Diamètres sans arrondi au mm : un boulon de 1/2 po (12.7 mm) serait écrit « 13 mm »
        Donnee("d_F", "Diamètre nominal de l'attache", dimension_sans_arrondi_au_mm(d_F)),
        Donnee("f_y", "Limite d'élasticité de l'attache en flexion", f_y, "MPa", "contrainte", "12.4.4.3.3.3"),
        Donnee("", "Nombre d'éléments", "2 (cisaillement simple)" if nombre_d_elements == 2
               else "3 (cisaillement double, deux éléments latéraux identiques)"),
        *([Donnee("", "Position des éléments", {0: "Parallèles", 90: "Perpendiculaires"}.get(
            angle_entre_les_elements, f"À un angle de {angle_entre_les_elements:g}°"))] if n_F > 1 else []),
        Donnee("n_F", "Nombre d'attaches", n_F),
        Donnee("", "Diamètre du trou dans le bois", dimension_sans_arrondi_au_mm(diametre_du_trou),
               source="12.2.2.2.1"),
        Donnee("K_D", "Coefficient de durée d'application de la charge", K_D, source=source_K_D),
        _donnee_de_K_T(bois_traite),
    ):
        r.ajouter_donnee(donnee)
    for numero, element in elements.items():
        s, precision, groupe = _symboles(numero), precisions[numero], groupes[numero]
        K_SF_parallele, K_SF_perpendiculaire = K_SF[numero]
        for donnee in (
            Donnee(s["t"], f"Épaisseur{precision}", element.t, "mm", "dimension"),
            Donnee(s["d"], f"Hauteur{precision}", element.d, "mm", "dimension"),
            Donnee(s["G"], f"Densité relative moyenne{precision}", element.G, source=element.source_G),
            Donnee(s["theta"], f"Angle entre la charge et le fil, degrés{precision}", element.theta),
            Donnee("", f"Nombre d'attaches par file, parallèle au fil{precision}", groupe.n_c),
            Donnee("", f"Nombre de files{precision}", groupe.n_R),
            *([Donnee(s["S_P"], f"Espacement parallèle au fil{precision}", groupe.S_P, "mm", "dimension")]
              if groupe.S_P else []),
            *([Donnee(s["S_Q"], f"Espacement perpendiculaire au fil{precision}", groupe.S_Q, "mm",
                      "dimension")] if groupe.S_Q else []),
            Donnee(s[element.extremite], ("Distance de l'extrémité chargée" if element.tendu
                                          else "Distance d'extrémité") + precision,
                   element.distance_d_extremite, "mm", "dimension"),
            # À 0°, les deux rives sont non chargées (figure 12.5) : pas de e_Q
            *([Donnee(s["e_P"], f"Distance de la rive non chargée{precision}", groupe.e_P, "mm", "dimension"),
               Donnee(s["e_Q"], f"Distance de la rive chargée{precision}", groupe.e_Q, "mm", "dimension")]
              if element.composante_perpendiculaire else
              [Donnee(s["e_P"], f"Distance de rive non chargée, la plus petite{precision}",
                      min(groupe.e_P, groupe.e_Q), "mm", "dimension")]),
            *([Donnee(s["f_v"], f"Résistance prévue en cisaillement longitudinal{precision}", element.f_v,
                      "MPa", "contrainte", element.source_f_v)] if element.composante_parallele else []),
            *([Donnee(s["f_t"], f"Résistance prévue en traction parallèle au fil{precision}", element.f_t,
                      "MPa", "contrainte", element.source_f_t)] if element.tendu else []),
            Donnee("", f"Détail d'assemblage{precision}", details[numero], source="Tableau 12.1"),
            *([Donnee(s["K_SF"], f"Coefficient de conditions d'utilisation, à 0°{precision}", K_SF_parallele,
                      source="Tableau 12.1")] if element.composante_parallele else []),
            *([Donnee(s["K_SF"], f"Coefficient de conditions d'utilisation, à 90°{precision}",
                      K_SF_perpendiculaire, source="Tableau 12.1")]
              if element.composante_perpendiculaire else []),
            *([Donnee(s["K_Sv"], f"Coefficient de conditions d'utilisation (cisaillement){precision}",
                      element.K_Sv, source="Tableau 6.10")] if element.composante_parallele else []),
            *([Donnee(s["K_St"], f"Coefficient de conditions d'utilisation (traction){precision}",
                      element.K_St, source="Tableau 6.10"),
               Donnee(s["K_H"], f"Coefficient de système (traction nette){precision}", element.K_H,
                      source="Tableau 6.12"),
               Donnee(s["K_Zt"], f"Coefficient de dimensions (traction nette){precision}", element.K_Zt,
                      source="Tableau 6.13")] if element.tendu else []),
            *_donnees_du_K_T_du_bois(element, bois_traite, numero, precision),
        ):
            r.ajouter_donnee(donnee)

    # --- 1. à 3. Disposition (12.4.3), section nette (5.3.8) et enfoncement (12.4.4.3.3.1) de chaque élément.
    #        12.4.3.4 (125 mm entre les files extérieures) vise une plaque de jonction en acier : sans objet
    A_n, f = {}, {}
    for numero, element in elements.items():
        precision, groupe = precisions[numero], groupes[numero]
        _etapes_de_la_disposition(r, element, groupe, d_F, numero, precision)
        if a_un_angle:
            _etapes_des_files_decalees(r, groupe, angle_entre_les_elements, numero, precision)
        A_n[numero] = _etapes_de_la_section_nette(r, element, groupe, diametre_du_trou, numero, precision)
        f[numero] = _etapes_de_l_enfoncement(r, element, d_F, K_D, *K_SF[numero], numero, precision)

    # --- Rupture ductile (12.4.4.3) : une seule pour l'assemblage
    n_r = _etapes_de_la_rupture_ductile(
        r, nombre_d_elements, d_F, element_lateral.t, element_principal.t, f[1], f[2], f_y, n_F,
        "Longueur d'appui dans l'élément latéral (épaisseur)",
        "Longueur d'appui dans l'élément principal (épaisseur)",
    )

    # --- 4. et 5. Ruptures fragiles (12.4.4.4 à 12.4.4.7) : l'élément latéral (ou les deux ensemble), puis
    #        l'élément principal seul, chacun contre la charge N_f au complet (voir la docstring)
    exigences = [("N_f", 1.0, "N_r", n_r)]
    termes, valeurs = ["N_r"], [n_r]  # N_r, puis la plus petite valeur de chaque élément
    for numero, element in elements.items():
        precision, groupe = precisions[numero], groupes[numero]
        semblables = 2 if numero == 1 and nombre_d_elements == 3 else 1
        # K_ls = 1.0 pour l'élément du centre seulement ; à deux éléments, les deux sont latéraux (figure 12.9)
        interieur = numero == 2 and nombre_d_elements == 3
        p_r = q_r = None
        if element.composante_parallele:
            p_r = _etapes_des_ruptures_paralleles(
                r, element, groupe, A_n[numero], diametre_du_trou, interieur, K_D, numero, precision, semblables
            )
        if element.composante_perpendiculaire:
            q_r = _etapes_du_fendage(r, element, groupe, K_D, K_SF[numero][1], numero, precision, semblables)
        qui_resiste = " (deux éléments latéraux)" if semblables == 2 else precision
        exigences_de_l_element = _exigences_fragiles(r, element.theta, p_r, q_r, numero, qui_resiste)
        _etape_de_la_charge_maximale(r, exigences_de_l_element, qui_resiste)
        exigences += exigences_de_l_element
        termes.append(rf"\text{{{qui_resiste.strip(' ()')}}}")
        valeurs.append(min(map(_charge_maximale, exigences_de_l_element)))

    # --- 6. 12.4.4.2 a) à d)
    _conclure(r, exigences, N_f, " ; ".join(termes), valeurs)

    # Interprétations et exigences de la norme que Datum ne vérifie pas ici
    r.ajouter_note(
        "Ruptures fragiles : la charge N_f passe au complet dans l'élément principal, puis au complet dans "
        + ("les deux éléments latéraux ensemble. Elle est comparée à la résistance de l'élément principal seul et "
           "à la somme des deux éléments latéraux" if nombre_d_elements == 3 else
           "l'élément latéral. Elle est comparée à la résistance de chaque élément seul")
        + ", sans additionner le tout (« éléments en bois qui résistent à la charge », 12.4.4.4 à "
          "12.4.4.7, p. 204 à 206)."
    )
    if n_F == 1 and bois_vert_a_la_fabrication and (
        element_lateral.composante_perpendiculaire or element_principal.composante_perpendiculaire
    ):
        r.ajouter_note(
            "K_SF d'une seule attache entre éléments en bois verts : détail B du tableau 12.1 (p. 175), une file avec "
            "plaques de jonction en bois. Le détail A n'est pris qu'avec des plaques de jonction en acier."
        )
    for numero, element in elements.items():
        _notes_de_l_element(r, element, groupes[numero], precisions[numero])
    _note_du_traitement(r, bois_traite, element_lateral, element_principal)
    return r


# CHOIX PROPOSÉS À L'UTILISATEUR (application proactive, CLAUDE.md, section « Rapidité »)

@dataclass(frozen=True)
class ClasseDeBois:
    """
    Une classe de bois de sciage offerte pour un élément.

    Args:
        categorie (str): Code de la catégorie (CATEGORIES), qui dit le tableau des résistances (6.4 à 6.9).
        groupe (str): Groupe du tableau (art_6_3.classes()) : le groupe d'essences pour le bois classé
            visuellement ; "courant", "normal" ou "rare" pour le MSR et le MEL.
        classe (str): Code de la classe, ex. "n1-n2".
    """

    categorie: str
    groupe: str
    classe: str


def classes_de_bois(t: float, d: float, essence: str) -> list[ClasseDeBois]:
    """
    6.2 et 6.3 Classes offertes pour une pièce de bois de sciage, selon ses dimensions (tableau 6.3).

    Dans l'ordre : tableau 6.4, 6.6 ou 6.7 ; charpente légère (tableau 6.5) si la pièce l'admet ; MSR et MEL si
    la pièce a 38 mm de largeur (tableaux 6.8 et 6.9 ; issue #214).

    Args:
        t, d (float): Épaisseur et hauteur de l'élément, mm.
        essence (str): Groupe d'essences ("df", "hf", "spf" ou "ns").

    Returns:
        list[ClasseDeBois]: Les classes offertes.

    Raises:
        ValueError: Si les dimensions sont hors des tableaux (moins de 38 mm ou plus de 412 mm).
    """
    categorie = art_6_2.categorie_de_bois(t, d)
    offertes = [(categorie, essence)]
    if art_6_2.admet_charpente_legere(t, d):
        offertes.append(("Light", essence))
    if art_6_3.largeur_des_tableaux_6_8_et_6_9(t, d):
        offertes += [("MSR", "courant"), ("MSR", "normal"), ("MSR", "rare"), ("MEL", "normal")]
    return [ClasseDeBois(c, groupe, classe) for c, groupe in offertes for classe in art_6_3.classes(c, groupe)]


def element_en_bois_de_sciage(
    t: float, d: float, essence: str, classe: ClasseDeBois, theta: float, distance_d_extremite: float,
    en_traction: bool = True, milieu_humide: bool = False, traite: bool = False, incise: bool = False,
) -> ElementEnBois:
    """
    Élément en bois de sciage au complet, à partir de sa pièce et de sa classe : G (tableau A.11), f_v et f_t
    (tableaux 6.4 à 6.9), K_Sv et K_St (tableau 6.10) et K_Zt (tableau 6.13).

    K_H = 1.00 : aucun système (6.4.4) n'est supposé pour l'assemblage (conservateur). Bois incisé : K_T du
    tableau 6.11 sur f_v et f_t (décision de Gabriel, 31 déc. 2026).

    Args:
        t, d (float): Épaisseur (parallèle aux boulons) et hauteur de l'élément, mm.
        essence (str): Groupe d'essences ("df", "hf", "spf" ou "ns").
        classe (ClasseDeBois): Classe du bois (voir classes_de_bois()).
        theta (float): Angle entre la charge et le fil de l'élément, degrés.
        distance_d_extremite (float): a_L (élément en traction) ou a, mm.
        en_traction (bool, optional): La composante parallèle met l'élément en traction. Default to True.
        milieu_humide (bool, optional): Utilisation en milieu humide (tableaux 6.10 et 6.11). Default to False.
        traite, incise (bool, optional): Bois traité, bois incisé (tableau 6.11). Default to False.

    Returns:
        ElementEnBois: L'élément, groupe de boulons centré dans sa hauteur.
    """
    categorie = classe.categorie
    resistances = art_6_3.resistances_prevues(categorie, classe.groupe, classe.classe, groupe_d_essences=essence)
    mecanique = categorie in ("MSR", "MEL")
    return ElementEnBois(
        t=t, d=d, theta=theta, distance_d_extremite=distance_d_extremite, en_traction=en_traction,
        G=tableau_A_11.G_du_bois_classe_mecaniquement(essence, resistances.E) if mecanique else tableau_A_11.G(essence),
        f_v=resistances.f_v, f_t=resistances.f_t, categorie=categorie,
        K_Sv=art_6_4.K_S(art_6_4.CISAILLEMENT_LONGITUDINAL, milieu_humide, min(t, d)),
        K_St=art_6_4.K_S(art_6_4.TRACTION_PARALLELE, milieu_humide, min(t, d)),
        K_Zt=art_6_4.K_Z(art_6_4.TRACTION_PARALLELE, t, d, categorie),
        K_T=art_6_4.K_T(art_6_4.CISAILLEMENT_LONGITUDINAL, traite, incise, min(t, d), milieu_humide),
        source_resistances=art_6_3.tableau_des_resistances(categorie),
    )


# Boulons essayés par disposition_proposee() : au plus 4 files de 8 boulons
NOMBRE_MAXIMAL_DE_FILES_PROPOSEES = 4
NOMBRE_MAXIMAL_DE_BOULONS_PAR_FILE_PROPOSES = 8
# Sans charge N_f : 2 files de 2 boulons, sinon la disposition permise la plus proche
_BOULONS_PAR_FILE_COURANTS = _FILES_COURANTES = 2


def disposition_proposee(
    verifier: Callable[[int, int], Resultat], N_f: float | None,
    nombre_d_attaches_par_file: int | None = None, nombre_de_files: int | None = None,
) -> tuple[int, int, Resultat] | None:
    """
    Disposition des boulons proposée : le plus petit nombre de boulons qui suffit pour N_f ; à nombre égal, la
    disposition la plus résistante. Chaque essai est la vérification complète (12.4.3 et 12.4.4) : ajouter un
    boulon n'augmente pas toujours la résistance (ruptures fragiles).

    Args:
        verifier (Callable): Vérification de l'assemblage, qui reçoit (attaches par file, files) ; elle lève
            ValueError si la disposition n'est pas permise.
        N_f (float | None): Charge pondérée, kN. None ou 0 : disposition courante, sans calcul du nombre.
        nombre_d_attaches_par_file, nombre_de_files (int | None, optional): Nombres choisis par l'utilisateur,
            respectés. Default to None : proposés.

    Returns:
        tuple[int, int, Resultat] | None: Attaches par file, files et trace. Si aucune disposition essayée ne
            suffit, la plus résistante (vérification non conforme). None si aucune n'est permise.
    """
    par_file = ([nombre_d_attaches_par_file] if nombre_d_attaches_par_file
                else range(1, NOMBRE_MAXIMAL_DE_BOULONS_PAR_FILE_PROPOSES + 1))
    files = [nombre_de_files] if nombre_de_files else range(1, NOMBRE_MAXIMAL_DE_FILES_PROPOSEES + 1)
    choix = [(n_c, n_R) for n_R in files for n_c in par_file]
    if not N_f:
        # La plus proche de 2 files de 2 boulons d'abord ; à distance égale, le moins de boulons
        choix.sort(key=lambda c: (abs(c[0] - _BOULONS_PAR_FILE_COURANTS) + abs(c[1] - _FILES_COURANTES),
                                  c[0] * c[1]))
        for n_c, n_R in choix:
            try:
                return n_c, n_R, verifier(n_c, n_R)
            except ValueError:
                continue
        return None
    meilleure = None
    choix.sort(key=lambda c: c[0] * c[1])
    for n_c, n_R in choix:
        if (meilleure is not None and meilleure[2].verification.respecte
                and n_c * n_R > meilleure[0] * meilleure[1]):
            break  # un nombre de boulons plus petit suffit déjà
        try:
            trace = verifier(n_c, n_R)
        except ValueError:
            continue
        if meilleure is None or trace.verification.ratio < meilleure[2].verification.ratio:
            meilleure = (n_c, n_R, trace)
    return meilleure
