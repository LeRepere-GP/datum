"""
CSA O86:19 - 12.4.3 Disposition des boulons et des goujons dans les assemblages (p. 195 à 199).

    12.4.3.1 Composante de charge parallèle au fil : espacements minimaux du tableau 12.15 (figure 12.5)
    12.4.3.2 Composante de charge perpendiculaire au fil : espacements minimaux du tableau 12.16 (figure 12.6)
    12.4.3.3 Disposition dans la rive d'un panneau en bois lamellé-croisé : tableau 12.17 (figure 12.7)
    12.4.3.4 Distance maximale perpendiculaire au fil : files extérieures d'une même plaque d'acier

Fonctions simples seulement (un tableau ou une limite chacune) ; la vérification avec trace viendra ensuite.
Les espacements d'un groupe entre deux pièces à un angle combinent les tableaux 12.15 et 12.16.

Symboles : d_F = diamètre nominal de l'attache ; S_P, S_Q, a, a_L, e_P et e_Q sont définis aux tableaux 12.15
et 12.16 ; S_R et S_C au tableau 12.17. Les deux colonnes françaises de e_P et de e_Q disent « distance de
l'extrémité [...] perpendiculaire au fil » ; le texte anglais dit « edge distance », donc la distance de
**rive**, comme le montrent les figures 12.5 et 12.6.
"""

import math

# Tableaux 12.15 à 12.17 : distance d'extrémité minimale, peu importe le diamètre (« Maximum {4 d_F, 50 mm} »)
DISTANCE_D_EXTREMITE_MINIMALE = 50.0  # mm

# 12.4.3.4 (p. 199) : espacement maximal des deux files extérieures dans une même plaque de jonction en acier
ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES = 125.0  # mm


def _verifier_d_F(d_F: float) -> None:
    """Refuse un diamètre nul ou négatif (calculs de base : valeurs positives seulement)."""
    if not d_F > 0:
        raise ValueError(f"12.4.3 : d_F doit être plus grand que 0 (valeur reçue : {d_F:g} mm).")


# FONCTIONS SIMPLES (dans l'ordre de la norme)

def espacements_minimaux_charge_parallele(d_F: float, S_Q: float | None = None) -> dict[str, float]:
    """
    12.4.3.1 Composante de charge parallèle au fil : tableau 12.15 (p. 196).

    - S_P (espacement parallèle au fil) : 4 d_F
    - S_Q (espacement perpendiculaire au fil) : 3 d_F
    - a (distance de l'extrémité non chargée, élément en compression) : maximum {4 d_F, 50 mm}
    - a_L (distance de l'extrémité chargée, élément en traction) : maximum {5 d_F, 50 mm}
    - e_P (distance de rive non chargée) : maximum {1,5 d_F, 1/2 S_Q}

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        S_Q (float | None, optional): Espacement perpendiculaire au fil **réel** entre les files, mm : e_P
            augmente avec lui. None pour une seule file, qui n'a pas de S_Q : e_P = 1,5 d_F. Default to None.

    Returns:
        dict[str, float]: "S_P", "S_Q", "a", "a_L" et "e_P" -> espacement ou distance minimum, mm.

    Raises:
        ValueError: Si d_F ou S_Q est nul ou négatif.
    """
    _verifier_d_F(d_F)
    if S_Q is not None and not S_Q > 0:
        raise ValueError(f"12.4.3.1 : S_Q doit être plus grand que 0 (valeur reçue : {S_Q:g} mm).")
    return {
        "S_P": 4 * d_F,
        "S_Q": 3 * d_F,
        "a": max(4 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "a_L": max(5 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "e_P": max(1.5 * d_F, (S_Q or 0) / 2),
    }


def espacements_minimaux_charge_perpendiculaire(d_F: float) -> dict[str, float]:
    """
    12.4.3.2 Composante de charge perpendiculaire au fil : tableau 12.16 (p. 197 et 198).

    - S_P (espacement parallèle au fil) : 3 d_F
    - S_Q (espacement perpendiculaire au fil) : 3 d_F
    - a (distance d'extrémité parallèle au fil) : maximum {4 d_F ou 50 mm}
    - e_P (distance de rive non chargée) : 1,5 d_F
    - e_Q (distance de rive chargée) : 4 d_F

    La figure 12.6 b) écrit S_C pour l'espacement que le tableau nomme S_P.

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        dict[str, float]: "S_P", "S_Q", "a", "e_P" et "e_Q" -> espacement ou distance minimum, mm.

    Raises:
        ValueError: Si d_F est nul ou négatif.
    """
    _verifier_d_F(d_F)
    return {
        "S_P": 3 * d_F,
        "S_Q": 3 * d_F,
        "a": max(4 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "e_P": 1.5 * d_F,
        "e_Q": 4 * d_F,
    }


def espacements_minimaux_dans_la_rive_du_clt(d_F: float) -> dict[str, float]:
    """
    12.4.3.3 Disposition dans la rive d'un panneau en bois lamellé-croisé : tableau 12.17 (p. 199).

    - S_R (espacement parallèle à la direction de la charge) : 4 d_F
    - S_C (espacement perpendiculaire à la direction de la charge) : 3 d_F
    - a (distance de l'extrémité non chargée) : maximum {4 d_F, 50 mm}
    - a_L (distance de l'extrémité chargée) : maximum {5 d_F, 50 mm}
    - e_P (distance de rive non chargée) : 1,5 d_F
    - e_Q (distance de rive chargée) : 5 d_F (4 d_F au tableau 12.16)

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.

    Returns:
        dict[str, float]: "S_R", "S_C", "a", "a_L", "e_P" et "e_Q" -> espacement ou distance minimum, mm.

    Raises:
        ValueError: Si d_F est nul ou négatif.
    """
    _verifier_d_F(d_F)
    return {
        "S_R": 4 * d_F,
        "S_C": 3 * d_F,
        "a": max(4 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "a_L": max(5 * d_F, DISTANCE_D_EXTREMITE_MINIMALE),
        "e_P": 1.5 * d_F,
        "e_Q": 5 * d_F,
    }


def une_seule_plaque_d_acier_permise(distance_entre_les_files_exterieures: float) -> bool:
    """
    12.4.3.4 Distance maximale perpendiculaire au fil (p. 199).

    « À l'exception des assemblages dans les panneaux en bois lamellé-croisé, les files de boulons ou de
    goujons ne doivent pas être posées dans une même plaque de jonction en acier lorsque l'espacement des
    deux files extérieures dépasse 125 mm. » Exactement 125 mm est donc permis. Ne pas appeler pour le bois
    lamellé-croisé ni pour des plaques de jonction en bois.

    Args:
        distance_entre_les_files_exterieures (float): Distance perpendiculaire au fil entre les deux files
            extérieures, mm (0 mm pour une seule file). Pas de symbole dans la norme.

    Returns:
        bool: True si toutes les files peuvent être posées dans une même plaque d'acier.

    Raises:
        ValueError: Si la distance est négative.
    """
    if distance_entre_les_files_exterieures < 0:
        raise ValueError("12.4.3.4 : la distance entre les files extérieures ne peut pas être négative.")
    return distance_entre_les_files_exterieures <= ESPACEMENT_MAXIMAL_DES_FILES_EXTERIEURES


def espacements_dans_l_autre_piece(
    S_P: float | None, S_Q: float | None, angle: float
) -> tuple[float | None, float | None]:
    """
    Groupe d'attaches de deux pièces à un angle : (S_P, S_Q) vus dans l'autre pièce, mm.

    Les attaches sont aux croisements de deux familles de lignes, chacune parallèle au fil d'une pièce (disposition
    approuvée par Gabriel, 31 déc. 2026, comme les clous de la figure 12.16). Une file d'une pièce est donc une
    rangée de l'autre :

    - S_P de l'autre pièce = S_Q / sin(angle) : écart des files de cette pièce, mesuré le long de l'autre fil ;
    - S_Q de l'autre pièce = S_P x sin(angle).

    À 90°, S_P et S_Q sont simplement échangés.

    Args:
        S_P, S_Q (float | None): Espacements parallèle et perpendiculaire au fil de la première pièce, mm (None :
            une seule attache par file ou une seule file).
        angle (float): Angle entre les fils des deux pièces, degrés (plus de 0, jusqu'à 90).

    Returns:
        tuple[float | None, float | None]: S_P et S_Q dans l'autre pièce, mm.

    Raises:
        ValueError: Si l'angle n'est pas de plus de 0° à 90°.
    """
    if not 0 < angle <= 90:
        raise ValueError(f"12.4.3 : l'angle entre les pièces doit être de plus de 0° à 90° ({angle:g}°).")
    sinus = math.sin(math.radians(angle))
    return None if S_Q is None else S_Q / sinus, None if S_P is None else S_P * sinus


def espacements_minimaux_a_un_angle(d_F: float, angle: float) -> dict[str, float]:
    """
    12.4.3.1 et 12.4.3.2 S_P et S_Q minimums d'un groupe entre deux pièces de bois à un angle, vus dans la pièce
    chargée parallèlement à son fil, pour que les tableaux soient respectés **dans les deux pièces**.

    - Pièce chargée dans son fil (tableau 12.15) : S_P >= 4 d_F et S_Q >= 3 d_F.
    - Autre pièce, charge oblique (tableaux 12.15 et 12.16) : S_P >= 4 d_F et S_Q >= 3 d_F ; à 90° (tableau 12.16
      seul) : S_P >= 3 d_F et S_Q >= 3 d_F. Ses espacements sont ceux de espacements_dans_l_autre_piece().

    Args:
        d_F (float): Diamètre nominal de l'attache, mm.
        angle (float): Angle entre les fils des deux pièces, degrés (0 à 90 ; 0 : pièces parallèles).

    Returns:
        dict[str, float]: "S_P" et "S_Q" -> espacement minimum, mm.
    """
    parallele = espacements_minimaux_charge_parallele(d_F)
    perpendiculaire = espacements_minimaux_charge_perpendiculaire(d_F)
    S_P, S_Q = parallele["S_P"], parallele["S_Q"]
    if angle > 0:
        # Minimums de l'autre pièce, ramenés dans celle-ci : S_P = S_Q de l'autre / sin et S_Q = S_P de l'autre x sin
        S_P_autre = perpendiculaire["S_P"] if angle == 90 else max(parallele["S_P"], perpendiculaire["S_P"])
        S_P_ramene, S_Q_ramene = espacements_dans_l_autre_piece(
            S_P_autre, max(parallele["S_Q"], perpendiculaire["S_Q"]), angle)
        S_P, S_Q = max(S_P, S_P_ramene), max(S_Q, S_Q_ramene)
    return {"S_P": S_P, "S_Q": S_Q}


def decalage_des_files_voisines(S_P: float | None, S_Q: float, nombre_d_attaches_par_file: int, angle: float) -> float:
    """
    12.2.2.3.3 (p. 176) « espacement entre les attaches les plus rapprochées de files voisines, mesuré parallèlement
    à l'axe de ces files », mm, pour un groupe qui suit l'angle de deux pièces.

    D'une file à la suivante, les attaches avancent de S_Q / tan(angle) le long du fil. Si ce décalage dépasse la
    moitié de S_P, c'est une autre attache de la file voisine qui est la plus proche.

    Args:
        S_P (float | None): Espacement parallèle au fil, mm (None : une seule attache par file).
        S_Q (float): Espacement entre les files, mm.
        nombre_d_attaches_par_file (int): Attaches par file.
        angle (float): Angle entre les deux familles de lignes, degrés (plus de 0, jusqu'à 90).

    Returns:
        float: Décalage, mm (0 à 90°).
    """
    avance = S_Q / math.tan(math.radians(angle))
    return min(abs(avance - rang * (S_P or 0)) for rang in range(nombre_d_attaches_par_file))


def files_voisines_distinctes(S_Q: float, decalage: float) -> bool:
    """
    12.2.2.3.3 (p. 176) Deux files voisines décalées comptent comme **une seule** si leur espacement « est inférieur au
    quart de l'espacement entre les attaches les plus rapprochées de files voisines, mesuré parallèlement à l'axe
    de ces files ». Exactement le quart : files distinctes.

    Args:
        S_Q (float): Espacement entre les files, mm.
        decalage (float): Voir decalage_des_files_voisines(), mm.

    Returns:
        bool: True si les files sont distinctes.
    """
    return S_Q >= decalage / 4 - 1e-9  # 1e-9 mm : arrondi des nombres à virgule


# Diamètres courants des boulons (po), ceux des tableaux de résistance du manuel CWC 2021 (vol. 1, p. 462)
DIAMETRES_COURANTS_PO = (0.5, 0.625, 0.75, 0.875, 1.0)
