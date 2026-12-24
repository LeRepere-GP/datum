"""
CSA O86:19 - Tableau A.1 Propriétés des panneaux de sous-plancher et tableau A.2 Propriétés des
matériaux de revêtement (annexe A, p. 300).

Les deux tableaux servent au calcul de la portée pour le contrôle des vibrations des planchers en
solives en bois (A.5.4.5.1.1 et A.5.4.5.1.2). Ils sont dans le même module parce que le tableau A.2
renvoie au tableau A.1 pour le panneau de revêtement en bois.

Unités : celles des tableaux (t_s en mm ; EI en N•m²/m ; EA en N/m ; densité en kg/m³ ; E_c en N/m²).
Les équations de A.5.4.5 utilisent le mètre : t_s est converti en mètres par l'appelant (t_s / 1000).

Notes du tableau A.1 (p. 300) :
- « ∥ » désigne un angle de 0° entre l'effort et le fil extérieur (direction horizontale
  perpendiculaire à la portée des solives) ; « ⊥ » un angle de 90° (direction de la portée).
- « * Les propriétés relatives au calcul sont fondées sur les valeurs des tableaux 9.1 à 9.3. »

Les valeurs du tableau A.1 sont dans la base de données (table panneaux_de_sous_plancher), vérifiées
ligne par ligne avec la norme. Une ligne est cherchée par son type de panneau et son épaisseur t_s, mm ;
l'épaisseur nominale en pouces (ex. « 5/8 ») n'est pas au tableau A.1 et ne sert pas au calcul.
"""

from dataclasses import dataclass

from moteur.normes.csa_o86_19 import base_de_donnees

# Types de panneaux du tableau A.1 : OSB (panneau de grandes particules orientées), DFP (contreplaqué
# de sapin de Douglas) et CSP (contreplaqué de résineux canadiens)
TYPES_DE_PANNEAUX = ("OSB", "DFP", "CSP")

# Tableau A.2 : béton de masse normale
E_c_BETON = 22e9  # N/m², module d'élasticité du revêtement de béton
rho_c_BETON = 2300.0  # kg/m³, densité du revêtement de béton


@dataclass(frozen=True)
class ProprietesDuPanneau:
    """
    Une ligne du tableau A.1 (p. 300).

    Args:
        type_de_panneau (str): "OSB", "DFP" ou "CSP".
        t_s (float): Épaisseur du sous-plancher, mm.
        EI_s_parallele (float): EI_s∥, rigidité en flexion unitaire du sous-plancher dans la
            direction horizontale perpendiculaire à la portée, N•m²/m.
        EI_s_perpendiculaire (float): EI_s⊥, rigidité en flexion d'un panneau de sous-plancher de
            1 m de largeur dans la direction de la portée, N•m²/m.
        EA_s_parallele (float): EA_s∥, rigidité axiale unitaire du sous-plancher dans la direction
            horizontale perpendiculaire à la portée, N/m.
        EA_s_perpendiculaire (float): EA_s⊥, rigidité axiale d'un panneau de sous-plancher de 1 m
            de largeur dans la direction de la portée, N/m.
        rho_s (float): ρ_s, densité du sous-plancher, kg/m³.
    """

    type_de_panneau: str
    t_s: float
    EI_s_parallele: float
    EI_s_perpendiculaire: float
    EA_s_parallele: float
    EA_s_perpendiculaire: float
    rho_s: float


def _verifier_type(type_de_panneau: str) -> None:
    """Refuse un type de panneau absent du tableau A.1."""
    if type_de_panneau not in TYPES_DE_PANNEAUX:
        raise ValueError(
            f"Type de panneau « {type_de_panneau} » absent du tableau A.1 "
            f"(types offerts : {', '.join(TYPES_DE_PANNEAUX)})."
        )


def epaisseurs_offertes(type_de_panneau: str) -> list[float]:
    """
    Tableau A.1 : épaisseurs t_s offertes pour un type de panneau.

    Args:
        type_de_panneau (str): "OSB", "DFP" ou "CSP".

    Returns:
        list[float]: Épaisseurs t_s du tableau, mm, en ordre croissant.

    Raises:
        ValueError: Si le type de panneau n'est pas au tableau A.1.
    """
    _verifier_type(type_de_panneau)
    lignes = base_de_donnees.lire(
        "SELECT t_s_mm FROM panneaux_de_sous_plancher WHERE type_de_panneau = ? ORDER BY t_s_mm",
        (type_de_panneau,),
    )
    return [ligne["t_s_mm"] for ligne in lignes]


def tableau_A_1(type_de_panneau: str, t_s: float) -> ProprietesDuPanneau:
    """
    Tableau A.1 Propriétés des panneaux de sous-plancher (p. 300).

    Seules les épaisseurs du tableau sont acceptées : une autre épaisseur est refusée (pas
    d'interpolation, la norme n'en prévoit pas).

    Args:
        type_de_panneau (str): "OSB", "DFP" ou "CSP".
        t_s (float): Épaisseur du sous-plancher, mm (ex. 15.5).

    Returns:
        ProprietesDuPanneau: EI_s∥, EI_s⊥ (N•m²/m), EA_s∥, EA_s⊥ (N/m) et ρ_s (kg/m³).

    Raises:
        ValueError: Si le type de panneau ou l'épaisseur n'est pas au tableau A.1.
    """
    _verifier_type(type_de_panneau)
    lignes = base_de_donnees.lire(
        "SELECT * FROM panneaux_de_sous_plancher WHERE type_de_panneau = ? AND t_s_mm = ?",
        (type_de_panneau, t_s),
    )
    if not lignes:
        raise ValueError(
            f"Épaisseur t_s = {t_s} mm absente du tableau A.1 pour le {type_de_panneau} "
            f"(épaisseurs offertes : {epaisseurs_offertes(type_de_panneau)} mm)."
        )
    ligne = lignes[0]
    return ProprietesDuPanneau(
        type_de_panneau=type_de_panneau,
        t_s=ligne["t_s_mm"],
        EI_s_parallele=ligne["EI_s_parallele_N_m2_par_m"],
        EI_s_perpendiculaire=ligne["EI_s_perpendiculaire_N_m2_par_m"],
        EA_s_parallele=ligne["EA_s_parallele_N_par_m"],
        EA_s_perpendiculaire=ligne["EA_s_perpendiculaire_N_par_m"],
        rho_s=ligne["rho_s_kg_par_m3"],
    )


def E_c_panneau_de_bois(EI_s_perpendiculaire: float, t_c: float) -> float:
    """
    Tableau A.2 : module d'élasticité d'un panneau de revêtement en bois, E_c = 12 EI_s⊥ / t_c³
    (p. 300). « * Voir le tableau A.1 pour la valeur de EI_s⊥. »

    C'est l'inverse de EI_c = E_c t_c³ / 12 (A.5.4.5.1.1) : le panneau de revêtement en bois garde
    la rigidité en flexion EI_s⊥ du tableau A.1.

    Args:
        EI_s_perpendiculaire (float): EI_s⊥ du panneau de revêtement (tableau A.1), N•m²/m.
        t_c (float): Épaisseur du revêtement, m (comme les formules de A.5.4.5). Attention :
            tableau_A_1() donne t_s en mm ; convertir avant l'appel (ex. 15 mm = 0.015 m).

    Returns:
        float: E_c, N/m².

    Raises:
        ValueError: Si t_c n'est pas positif, si t_c dépasse 1 m (épaisseur entrée en mm par
            erreur) ou si EI_s⊥ est négatif.
    """
    if t_c <= 0:
        raise ValueError("L'épaisseur du revêtement t_c doit être positive (tableau A.2).")
    # Garde-fou d'unités : un revêtement de plus de 1 m d'épaisseur n'existe pas. Une telle valeur
    # vient presque sûrement d'une épaisseur en mm (ex. t_s = 15 mm du tableau A.1) passée sans
    # conversion : E_c serait alors faux d'un facteur 10⁹ (1000³), sans autre erreur.
    if t_c > 1:
        raise ValueError(
            f"L'épaisseur du revêtement t_c doit être en m : t_c = {t_c:g} m semble être en mm "
            f"(ex. 15 mm = 0.015 m) (tableau A.2)."
        )
    if EI_s_perpendiculaire < 0:
        raise ValueError("EI_s⊥ doit être positif ou nul (tableau A.1).")
    return 12 * EI_s_perpendiculaire / t_c**3
