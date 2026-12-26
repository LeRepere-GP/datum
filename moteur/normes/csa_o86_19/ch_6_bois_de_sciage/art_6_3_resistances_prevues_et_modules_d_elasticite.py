"""
CSA O86:19 - 6.3 Résistances prévues et modules d'élasticité (p. 49-59).

    6.3.1 Bois de charpente classé visuellement (tableaux 6.4 à 6.7)
    6.3.2 Bois MSR et MEL (tableaux 6.8 et 6.9)

Les valeurs des tableaux sont dans la base de données de l'édition : une table par tableau de la norme,
avec les mêmes colonnes et les mêmes libellés (issue #189 ; valeurs vérifiées une par une avec la norme,
PR #14 et #15 et issue #180). Ce module fait le lien entre ces libellés (ex. « Épinette-pin-sapin »,
« n° 1/n° 2 ») et les codes du moteur (ex. "spf", "n1-n2"). Les valeurs sont pour une durée normale et
des conditions sèches.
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


@cache
def resistances_prevues(
    categorie: str,
    essence: str,
    classe: str,
    charges_sur_grande_face: bool = False,
) -> ResistancesPrevues:
    """
    6.3 Résistances prévues et modules d'élasticité (tableaux 6.4 à 6.9).

    Args:
        categorie (str): Code de la catégorie (voir art_6_2_materiaux).
        essence (str): Groupe d'essences (voir classes()).
        classe (str): Code de la classe (voir classes()).
        charges_sur_grande_face (bool, optional): Poutres et longerons chargés sur leur grande face
            (tableau 6.6, note *). Default to False.

    Le résultat (non modifiable) est gardé en mémoire : un calcul répété ne relit pas la base de données.

    Returns:
        ResistancesPrevues: f_b, f_v, f_c, f_cp, f_t, E et E_05, MPa.

    Raises:
        ValueError: Si la combinaison catégorie, essence et classe n'existe pas.
    """
    ligne = _ligne_du_tableau(categorie, essence, classe)
    f_b, E = ligne["f_b_MPa"], ligne["E_MPa"]
    if categorie in _CENTIEMES_DE_E_05:
        # MSR et MEL : les tableaux 6.8 et 6.9 ne donnent ni f_v ni E_05.
        # 6.3.2 (p. 50) : les résistances en cisaillement « ne sont pas fonction de la classe et doivent
        # être tirées du tableau 6.4 suivant les essences appropriées » : É-P-S, l'essence que la page
        # utilise pour le bois classé mécaniquement (même f_v pour toutes ses classes).
        f_v = _ligne_du_tableau("Lumber", "spf", "ss")["f_v_MPa"]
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
        f_cp=ligne["f_cp_MPa"],
        f_t=f_t,
        E=E,
        E_05=E_05,
    )
