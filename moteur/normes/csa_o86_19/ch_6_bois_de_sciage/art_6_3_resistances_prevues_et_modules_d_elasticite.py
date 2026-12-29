"""
CSA O86:19 - 6.3 Résistances prévues et modules d'élasticité (p. 49-59).

    6.3.1 Bois de charpente classé visuellement (tableaux 6.4 à 6.7)
    6.3.2 Bois MSR et MEL (tableaux 6.8 et 6.9)

Les valeurs des tableaux sont dans la base de données de l'édition : une table par tableau de la norme,
avec les mêmes colonnes et les mêmes libellés (issue #189 ; valeurs vérifiées une par une avec la norme,
PR #14 et #15 et issue #180). Ce module fait le lien entre ces libellés (ex. « Épinette-pin-sapin »,
« n° 1/n° 2 ») et les codes du moteur (ex. "spf", "n1-n2"). Les valeurs sont pour une durée normale et
des conditions sèches.

MSR et MEL : les tableaux 6.8 et 6.9 donnent les mêmes f_b, f_c, f_t et E pour toutes les essences, mais f_v
et f_cp dépendent du groupe d'essences (6.3.2, note † du tableau 6.8 et note * du tableau 6.9). Le groupe
d'essences du bois classé mécaniquement est donc un choix (décision de Gabriel, 26 déc. 2026, issue #180).
"""

from dataclasses import dataclass
from functools import cache

from moteur.normes.csa_o86_19.base_de_donnees import lire


@dataclass(frozen=True)
class ResistancesPrevues:
    """
    Résistances prévues et modules d'élasticité d'une classe de bois, MPa.

    Args:
        f_b (float): Résistance prévue en flexion, MPa.
        f_v (float): Résistance prévue en cisaillement, MPa.
        f_c (float): Résistance prévue en compression parallèle au fil, MPa.
        f_cp (float): Résistance prévue en compression perpendiculaire au fil, MPa.
        f_t (float): Résistance prévue en traction parallèle au fil, MPa.
        E (float): Module d'élasticité prévu, MPa.
        E_05 (float): Module d'élasticité pour les calculs des éléments en compression, MPa.
    """

    f_b: float
    f_v: float
    f_c: float
    f_cp: float
    f_t: float
    E: float
    E_05: float


TABLEAUX_DES_RESISTANCES = {
    "Lumber": "Tableau 6.4",
    "Light": "Tableau 6.5",
    "Beam": "Tableau 6.6",
    "Post": "Tableau 6.7",
    "MSR": "Tableau 6.8",
    "MEL": "Tableau 6.9",
}


# Table de la base de données de chaque catégorie (un tableau de la norme = une table)
_TABLES = {
    "Lumber": "tableau_6_4_solives_madriers_et_montants",
    "Light": "tableau_6_5_charpente_legere",
    "Beam": "tableau_6_6_poutres_et_longerons",
    "Post": "tableau_6_7_poteaux_et_bois_carres",
    "MSR": "tableau_6_8_bois_msr",
    "MEL": "tableau_6_9_bois_mel",
}

# Groupes d'essences des tableaux 6.4 à 6.7 : code du moteur -> libellé de la norme
_GROUPES_D_ESSENCES = {
    "df": "Sapin de Douglas-mélèze",
    "hf": "Pruche-sapin",
    "spf": "Épinette-pin-sapin",
    "ns": "Essences nordiques",
}

# Classes des tableaux 6.4 à 6.7 : code du moteur -> libellé de la norme
_CLASSES_VISUELLES = {
    "ss": "SS",
    "n1-n2": "n° 1/n° 2",
    "n3-stud": "n° 3/Stud",
    "cst": "Const.",
    "std": "Stand.",
    "n1": "n° 1",
    "n2": "n° 2",
}
_CODES_DES_CLASSES_VISUELLES = {libelle: code for code, libelle in _CLASSES_VISUELLES.items()}

# A.6.2.1.2 (p. 302) : « Les classes les plus courantes de bois de charpente classé mécaniquement par
# résistance sont les classes 1650f-1.5E, 1800f-1.6E, 2100f-1.8E, et 2400f-2.0E ».
_CLASSES_MSR_COURANTES = ("1650-1.5", "1800-1.6", "2100-1.8", "2400-2.0")

# 6.5.5.2.5 (p. 69) : E_05 = 0,82 E (MSR) et 0,75 E (MEL), en centièmes. Les E des tableaux sont des
# multiples de 100 MPa : E x centièmes / 100 donne la valeur exacte, sans erreur d'arrondi.
_CENTIEMES_DE_E_05 = {"MSR": 82, "MEL": 75}

# Tableau 6.8, note † (p. 58) et tableau 6.9, note * (p. 59) : les f_cp de ces tableaux s'appliquent au
# pruche-sapin seulement « avec une classe E de 10 300 MPa ou plus ».
_E_MINIMAL_DU_PRUCHE_SAPIN = 10_300  # MPa

# Tableaux 6.8 et 6.9 (p. 57 et 59) : « 38 mm de largeur et toutes hauteurs »
LARGEUR_DU_BOIS_MSR_ET_MEL = 38  # mm


def _code_de_la_classe(categorie: str, libelle: str) -> str:
    """
    Code du moteur d'une classe, à partir de son libellé dans la norme.

    Bois classé visuellement : « n° 1/n° 2 » -> "n1-n2". MSR : « 1650Fb-1,5E » -> "1650-1.5".
    MEL : « M-10 » -> "m-10".
    """
    if categorie == "MSR":
        return libelle.replace("Fb-", "-").removesuffix("E").replace(",", ".")
    if categorie == "MEL":
        return libelle.lower()
    return _CODES_DES_CLASSES_VISUELLES[libelle]


def _groupe_msr(classe: str, f_t_plus_de_184_mm: float | None) -> str:
    """
    Groupe d'une classe MSR offert dans la page : "courant", "rare" ou "normal".

    - "courant" : les classes les plus courantes selon A.6.2.1.2 ;
    - "rare" : les classes de la deuxième partie du tableau 6.8 (p. 57-58), qui demandent une
      homologation et un contrôle quotidien. Ce sont les seules qui ont un f_t pour plus de 184 mm ;
    - "normal" : les autres classes.
    """
    if classe in _CLASSES_MSR_COURANTES:
        return "courant"
    return "normal" if f_t_plus_de_184_mm is None else "rare"


def tableau_des_resistances(categorie: str) -> str:
    """
    6.3.1.1 et 6.3.2 : tableau des résistances prévues d'une catégorie (référence pour la note de calcul).

    Args:
        categorie (str): Code de la catégorie (voir art_6_2_materiaux).

    Returns:
        str: Ex. « Tableau 6.4 ».

    Raises:
        ValueError: Si la catégorie est inconnue.
    """
    try:
        return TABLEAUX_DES_RESISTANCES[categorie]
    except KeyError:
        raise ValueError(f"Catégorie inconnue : {categorie!r}.") from None


@cache
def _codes_des_classes(categorie: str, essence: str) -> tuple[str, ...]:
    """
    Codes des classes d'une catégorie et d'un groupe d'essences, dans l'ordre du tableau (voir classes()).

    Gardés en mémoire après la première lecture : la norme ne change pas pendant que l'application roule
    (après un merge, rechargement.py recharge ce module, donc vide aussi cette mémoire).
    """
    if categorie not in _TABLES:
        return ()
    table = _TABLES[categorie]
    # ORDER BY rowid : ordre des lignes du CSV, donc celui du tableau de la norme
    if categorie == "MSR":
        lignes = lire(f"SELECT classe, f_t_plus_de_184_mm_MPa FROM {table} ORDER BY rowid")
        f_t_plus_de_184_mm = {
            _code_de_la_classe(categorie, ligne["classe"]): ligne["f_t_plus_de_184_mm_MPa"]
            for ligne in lignes
        }
        return tuple(code for code, f_t in f_t_plus_de_184_mm.items() if _groupe_msr(code, f_t) == essence)
    if categorie == "MEL":
        # Le tableau 6.9 n'a pas de groupes : toutes les classes sont dans le groupe "normal"
        lignes = lire(f"SELECT classe FROM {table} ORDER BY rowid") if essence == "normal" else []
    else:
        lignes = lire(
            f"SELECT classe FROM {table} WHERE groupe_d_essences = ? ORDER BY rowid",
            (_GROUPES_D_ESSENCES.get(essence),),
        )
    return tuple(_code_de_la_classe(categorie, ligne["classe"]) for ligne in lignes)


def classes(categorie: str, essence: str) -> list[str]:
    """
    Classes offertes pour une catégorie et un groupe d'essences, dans l'ordre des tableaux.

    Args:
        categorie (str): Code de la catégorie (voir art_6_2_materiaux).
        essence (str): Groupe d'essences ("df", "hf", "spf", "ns") ; pour le MSR et le MEL :
            "courant", "normal" ou "rare".

    Returns:
        list[str]: Codes des classes (ex. "ss", "n1-n2", "n3-stud").
    """
    return list(_codes_des_classes(categorie, essence))


def coefficients_charges_sur_grande_face(classe: str) -> tuple[float, float]:
    """
    Tableau 6.6 (fin, p. 54) : coefficients des poutres et longerons chargés sur leur grande face.

    « Structure choisie » : f_b x 0,88 ; E et E_05 x 1,00.
    « n° 1 ou n° 2 » : f_b x 0,77 ; E et E_05 x 0,90.

    Args:
        classe (str): Code de la classe ("ss", "n1" ou "n2").

    Returns:
        tuple[float, float]: Coefficient pour f_b, coefficient pour E et E_05.
    """
    return (0.88, 1.0) if classe == "ss" else (0.77, 0.9)


def flexion_sur_la_grande_face(largeur: float, hauteur: float, a_plat: bool = False) -> bool:
    """
    Tableau 6.6, note * (p. 53) : la flexion vient-elle de charges appliquées sur la grande face de la pièce ?

    « Les résistances prévues des poutres et des longerons sont fondées sur des charges appliquées sur leur
    face étroite. Si les charges sont appliquées sur leur grande face », f_b et E sont à corriger
    (coefficients_charges_sur_grande_face()).

    - Flexion normale (S = b d² / 6) : la charge est sur la face de dimension b, la grande face si b > d
      (ex. 12x6 : 286 mm x 140 mm).
    - Flexion à plat (S = d b² / 6) : la charge est sur la face de dimension d, la grande face si d > b
      (ex. 6x12 : 140 mm x 286 mm).
    - Section carrée (b = d) : aucune face n'est plus grande que l'autre ; à plat, True (choix prudent).

    Args:
        largeur (float): Largeur de la pièce, ou d'un seul pli d'un élément composé, mm.
        hauteur (float): Hauteur d de la pièce, mm.
        a_plat (bool, optional): Flexion à plat (axe faible, S = d b² / 6). Default to False.

    Returns:
        bool: True si les charges sont sur la grande face.
    """
    return hauteur >= largeur if a_plat else largeur > hauteur


def _ligne_du_tableau(categorie: str, essence: str, classe: str):
    """
    Ligne du tableau de la norme pour une catégorie, un groupe d'essences et une classe (codes du moteur).

    Raises:
        ValueError: Si la combinaison n'existe pas dans les tableaux 6.4 à 6.9.
    """
    # Vérifie d'un coup la catégorie, le groupe et la classe (ex. pas de n1 au tableau 6.4)
    if classe not in _codes_des_classes(categorie, essence):
        raise ValueError(f"Classe introuvable : {categorie}, {essence}, {classe} (tableaux 6.4 à 6.9).")
    table = _TABLES[categorie]
    if categorie in _CENTIEMES_DE_E_05:
        lignes = lire(f"SELECT * FROM {table}")
    else:
        lignes = lire(
            f"SELECT * FROM {table} WHERE groupe_d_essences = ?",
            (_GROUPES_D_ESSENCES[essence],),
        )
    return next(ligne for ligne in lignes if _code_de_la_classe(categorie, ligne["classe"]) == classe)


def f_cp_des_tableaux_6_8_et_6_9_permis(groupe_d_essences: str, E: float) -> bool:
    """
    Tableau 6.8, note † (p. 58) et tableau 6.9, note * (p. 59) : bois visé par les f_cp de ces tableaux.

    « Les valeurs de compression perpendiculaire au fil s'appliquent aux groupes d'essences É-P-S MSR
    (toutes classes) et pruche-sapin MSR avec une classe E de 10 300 MPa ou plus. Dans le cas d'autres
    classes ou d'autres essences, utiliser les valeurs correspondantes pour le groupe approprié de bois de
    charpente classé visuellement, présentées au tableau 6.4. » La note du MEL dit la même chose.

    Args:
        groupe_d_essences (str): Groupe d'essences du bois MSR ou MEL ("df", "hf", "spf" ou "ns").
        E (float): Module d'élasticité de la classe MSR ou MEL, MPa.

    Returns:
        bool: True si f_cp vient du tableau 6.8 ou 6.9, False si f_cp vient du tableau 6.4.

    Raises:
        ValueError: Si le groupe d'essences est inconnu.
    """
    if groupe_d_essences not in _GROUPES_D_ESSENCES:
        raise ValueError(
            f"Groupe d'essences inconnu : {groupe_d_essences!r} (6.3.2). Choix : {list(_GROUPES_D_ESSENCES)}."
        )
    if groupe_d_essences == "hf":
        return E >= _E_MINIMAL_DU_PRUCHE_SAPIN  # 10 300 MPa inclus (« ou plus »)
    return groupe_d_essences == "spf"


def largeur_des_tableaux_6_8_et_6_9(largeur: float, hauteur: float) -> bool:
    """
    Tableaux 6.8 (MSR, p. 57) et 6.9 (MEL, p. 59) : la pièce a-t-elle la largeur visée ?

    Titre des deux tableaux : « (38 mm de largeur et toutes hauteurs) ». Au-delà, la norme ne donne aucune
    résistance prévue de bois MSR ou MEL.

    Args:
        largeur, hauteur (float): Dimensions de la pièce, mm. La plus petite est la largeur du tableau, même si
            la pièce est entrée à plat.

    Returns:
        bool: True si la petite face est de 38 mm au plus, au mm près (« 1.5 po » = 38.1 mm est accepté).
    """
    return round(min(largeur, hauteur)) <= LARGEUR_DU_BOIS_MSR_ET_MEL


def source_de_f_v(categorie: str, groupe_d_essences: str = "spf") -> str:
    """
    Tableau d'où vient f_v, pour la note de calcul : toujours le tableau 6.4 pour le MSR et le MEL (6.3.2).

    Args:
        categorie (str): Code de la catégorie (voir art_6_2_materiaux).
        groupe_d_essences (str, optional): Groupe d'essences du bois MSR ou MEL (sans objet pour le bois
            classé visuellement). Default to "spf".

    Returns:
        str: Ex. « Tableau 6.5 », ou « Tableau 6.4 (Pruche-sapin) » pour le MSR et le MEL.
    """
    if categorie not in _CENTIEMES_DE_E_05:
        return tableau_des_resistances(categorie)
    return f"{TABLEAUX_DES_RESISTANCES['Lumber']} ({_GROUPES_D_ESSENCES[groupe_d_essences]})"


def source_de_f_cp(categorie: str, E: float, groupe_d_essences: str = "spf") -> str:
    """
    Tableau d'où vient f_cp, pour la note de calcul (note † du tableau 6.8 et note * du tableau 6.9).

    Args:
        categorie (str): Code de la catégorie (voir art_6_2_materiaux).
        E (float): Module d'élasticité de la classe, MPa (sert au pruche-sapin MSR ou MEL).
        groupe_d_essences (str, optional): Groupe d'essences du bois MSR ou MEL (sans objet pour le bois
            classé visuellement). Default to "spf".

    Returns:
        str: Ex. « Tableau 6.8 (Épinette-pin-sapin) » ou « Tableau 6.4 (Essences nordiques) ».
    """
    if categorie not in _CENTIEMES_DE_E_05:
        return tableau_des_resistances(categorie)
    permis = f_cp_des_tableaux_6_8_et_6_9_permis(groupe_d_essences, E)
    tableau = tableau_des_resistances(categorie if permis else "Lumber")
    return f"{tableau} ({_GROUPES_D_ESSENCES[groupe_d_essences]})"


@cache
def resistances_prevues(
    categorie: str,
    essence: str,
    classe: str,
    charges_sur_grande_face: bool = False,
    groupe_d_essences: str = "spf",
) -> ResistancesPrevues:
    """
    6.3 Résistances prévues et modules d'élasticité (tableaux 6.4 à 6.9).

    Args:
        categorie (str): Code de la catégorie (voir art_6_2_materiaux).
        essence (str): Groupe de classes du tableau (voir classes()) : le groupe d'essences pour le bois
            classé visuellement ; "courant", "normal" ou "rare" pour le MSR et le MEL.
        classe (str): Code de la classe (voir classes()).
        charges_sur_grande_face (bool, optional): Poutres et longerons chargés sur leur grande face
            (tableau 6.6, note *). Default to False.
        groupe_d_essences (str, optional): Groupe d'essences du bois MSR ou MEL ("df", "hf", "spf" ou
            "ns"), dont dépendent f_v et f_cp (6.3.2). Sans objet pour le bois classé visuellement, où
            « essence » le donne déjà. Default to "spf".

    Le résultat (non modifiable) est gardé en mémoire : un calcul répété ne relit pas la base de données.

    Returns:
        ResistancesPrevues: f_b, f_v, f_c, f_cp, f_t, E et E_05, MPa.

    Raises:
        ValueError: Si la combinaison catégorie, essence et classe n'existe pas, ou si le groupe
            d'essences du bois MSR ou MEL est inconnu.
    """
    ligne = _ligne_du_tableau(categorie, essence, classe)
    f_b, f_cp, E = ligne["f_b_MPa"], ligne["f_cp_MPa"], ligne["E_MPa"]
    if categorie in _CENTIEMES_DE_E_05:
        # Notes † (tableau 6.8) et * (tableau 6.9) : f_cp de ces tableaux ou celui du tableau 6.4. Vérifie
        # aussi que le groupe d'essences est connu.
        f_cp_du_tableau = f_cp_des_tableaux_6_8_et_6_9_permis(groupe_d_essences, E)
        # Au tableau 6.4, f_v et f_cp ne dépendent que du groupe d'essences (mêmes valeurs pour toutes les
        # classes, p. 51) : la ligne « SS » les donne.
        ligne_6_4 = _ligne_du_tableau("Lumber", groupe_d_essences, "ss")
        if not f_cp_du_tableau:
            f_cp = ligne_6_4["f_cp_MPa"]
        # MSR et MEL : les tableaux 6.8 et 6.9 ne donnent ni f_v ni E_05.
        # 6.3.2 (p. 50) : les résistances en cisaillement « ne sont pas fonction de la classe et doivent
        # être tirées du tableau 6.4 suivant les essences appropriées ».
        f_v = ligne_6_4["f_v_MPa"]
        E_05 = E * _CENTIEMES_DE_E_05[categorie] / 100
    else:
        f_v, E_05 = ligne["f_v_MPa"], ligne["E_05_MPa"]
    # MSR : f_t de la colonne « 64 à 184 mm », aussi pour plus de 184 mm (décision de Gabriel, issue #31)
    f_t = ligne["f_t_64_a_184_mm_MPa"] if categorie == "MSR" else ligne["f_t_MPa"]
    if charges_sur_grande_face and categorie == "Beam":
        coefficient_f_b, coefficient_E = coefficients_charges_sur_grande_face(classe)
        f_b *= coefficient_f_b
        if coefficient_E != 1.0:
            E *= coefficient_E
            E_05 *= coefficient_E

    return ResistancesPrevues(
        f_b=f_b,
        f_v=f_v,
        f_c=ligne["f_c_MPa"],
        f_cp=f_cp,
        f_t=f_t,
        E=E,
        E_05=E_05,
    )
