"""
CSA O86:19 - A.5.4.5 Tenue aux vibrations des planchers en solives en bois (annexe A, informative,
p. 296 à 300).

5.4.5.2 (p. 45) : « Dans le cas des systèmes de plancher en solives constitués d'un sous-plancher en
bois fixé à un ensemble de solives également reparties, les calculs doivent tenir compte des vibrations
découlant des activités humaines normales, comme la marche. Les méthodes de calcul recommandées sont
décrites à l'article A.5.4.5. » 5.4.5 n'a pas de formule : les formules sont codées ici, dans
l'annexe, où la norme les donne.

Contenu (fonctions simples, une équation chacune, dans l'ordre de la norme) :
    A.5.4.5.1     Portée pour le contrôle des vibrations : méthode générale, l_v (p. 296)
    A.5.4.5.1.1   Rigidité composite en flexion EI_eff, figure A.1 (p. 297 et 298)
    A.5.4.5.1.2   Masse linéaire du plancher m_L (p. 298 et 299)
    A.5.4.5.1.3   Coefficient de rigidité transversale du système K_tss (p. 299)

Les tableaux A.1 et A.2 sont dans tableaux/tableau_A_1_et_A_2_....py.

Pas encore codé (questions à l'utilisateur dans la PR #148) : les notes 1 à 3 de A.5.4.5.1
(augmentations de EI_eff de 20 % et de l_v de 5 %), EA_c d'un revêtement en bois, la fonction de
vérification et A.5.4.5.2 (solives en I préfabriquées).

L_1 d'un plancher sans revêtement (décision de l'utilisateur, PR #148) : L_1 est une entrée, avec
1.22 m (4 pi) par défaut (L_1_PAR_DEFAUT_SANS_REVETEMENT), au lieu des 1.2192 m fixes de l'ancien code.

Unités : celles de la norme dans cet article, en mètres (m, N, N•m², kg/m). L'équation de l_v est
empirique : ses coefficients (0,122 ; 0,284 ; 0,14 ; 0,15) ne valent qu'avec EI_eff en N•m², m_L en
kg/m et l_v en m. Les épaisseurs du tableau A.1 (mm) sont donc converties en m avant l'appel.

Symboles : tous sont définis dans l'article (pas à 3.2). Dans le code, ⊥ s'écrit `perpendiculaire`,
∥ `parallele`, le trait au-dessus (EA̅_1, Ā, ȳ) `barre` et ℓ `l` (ℓ_v = `l_v`).
"""

# A.5.4.5.1.1 : module de glissement S_1 de l'assemblage sous-plancher à solives, N/m/m
S_1_JOINTS_MECANIQUES_OU_REVETEMENT = 5e6
S_1_JOINTS_COLLES = 1e8

# A.5.4.5.1.1 : L_1 = « largeur des panneaux de sous-plancher dans la direction de la portée lorsque
# le plancher est sans revêtement ». La norme ne donne pas de valeur : c'est une entrée. Valeur par
# défaut proposée à l'utilisateur (décision de l'utilisateur, PR #148) : panneau de 4 pi, arrondi à
# 1.22 m (4 pi x 0.3048 m/pi = 1.2192 m).
L_1_PAR_DEFAUT_SANS_REVETEMENT = 1.22


def _verifier_positif(nom: str, valeur: float, article: str) -> None:
    """Refuse une valeur négative (calculs de base en valeurs positives seulement, CLAUDE.md)."""
    if valeur < 0:
        raise ValueError(f"{nom} doit être positif ou nul ({article}).")


def _verifier_strictement_positif(nom: str, valeur: float, article: str) -> None:
    """Refuse une valeur nulle ou négative (dénominateur ou grandeur physique non nulle)."""
    if valeur <= 0:
        raise ValueError(f"{nom} doit être positif ({article}).")


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1 Portée pour le contrôle des vibrations : méthode générale (p. 296)
# --------------------------------------------------------------------------------------------------


def l_v(EI_eff: float, K_tss: float, m_L: float) -> float:
    """
    A.5.4.5.1 Portée pour le contrôle des vibrations (p. 296) :

        ℓ_v = 0,122 (EI_eff)^0,284 / (K_tss^0,14 m_L^0,15)

    « Dans le cas des planchers à simple portée [...] la portée maximale pour le contrôle des
    vibrations sur les systèmes de plancher en bois comprenant des solives de plancher et un
    sous-plancher fait de panneaux structuraux en bois peut être calculée à l'aide de l'équation qui
    suit ». Les augmentations des notes 1 à 3 ne sont pas appliquées ici.

    Args:
        EI_eff (float): Rigidité composite en flexion du système de plancher dans la direction de la
            portée des solives, N•m² (A.5.4.5.1.1).
        K_tss (float): Coefficient de rigidité transversale du système (A.5.4.5.1.3).
        m_L (float): Masse linéaire de la section transversale composite du plancher, kg/m
            (A.5.4.5.1.2).

    Returns:
        float: ℓ_v, portée pour le contrôle des vibrations, m.

    Raises:
        ValueError: Si EI_eff est négatif, ou si K_tss ou m_L n'est pas positif.
    """
    _verifier_positif("EI_eff", EI_eff, "A.5.4.5.1")
    # K_tss et m_L sont au dénominateur
    _verifier_strictement_positif("K_tss", K_tss, "A.5.4.5.1")
    _verifier_strictement_positif("m_L", m_L, "A.5.4.5.1")
    return 0.122 * EI_eff**0.284 / (K_tss**0.14 * m_L**0.15)


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1.1 Rigidité composite en flexion du système de plancher (p. 297 et 298, figure A.1)
# --------------------------------------------------------------------------------------------------


def EI_c(E_c: float, t_c: float) -> float:
    """
    A.5.4.5.1.1 Rigidité en flexion d'un panneau de revêtement de 1 m de largeur (p. 297) :

        EI_c = E_c t_c³ / 12

    Args:
        E_c (float): Module d'élasticité du revêtement, N/m² (tableau A.2).
        t_c (float): Épaisseur du revêtement, m. 0 m sans revêtement.

    Returns:
        float: EI_c, N•m (par mètre de largeur). 0 sans revêtement.

    Raises:
        ValueError: Si E_c ou t_c est négatif.
    """
    _verifier_positif("E_c", E_c, "A.5.4.5.1.1")
    _verifier_positif("t_c", t_c, "A.5.4.5.1.1")
    return E_c * t_c**3 / 12


def EI_u(EI_joist: float, b_1: float, EI_s_perpendiculaire: float, EI_c: float) -> float:
    """
    A.5.4.5.1.1 (p. 297) : EI_u = EI_joist + b_1 (EI_s⊥ + EI_c)

    Args:
        EI_joist (float): Rigidité apparente en flexion de la solive, N•m² (note 1 : tient compte
            du cisaillement et du glissement des joints mécaniques).
        b_1 (float): Espacement des solives, m.
        EI_s_perpendiculaire (float): EI_s⊥, rigidité en flexion d'un panneau de sous-plancher de
            1 m de largeur dans la direction de la portée, N•m²/m (tableau A.1).
        EI_c (float): Rigidité en flexion d'un panneau de revêtement de 1 m de largeur, N•m (EI_c()).

    Returns:
        float: EI_u, N•m².

    Raises:
        ValueError: Si une valeur est négative.
    """
    for nom, valeur in (
        ("EI_joist", EI_joist),
        ("b_1", b_1),
        ("EI_s⊥", EI_s_perpendiculaire),
        ("EI_c", EI_c),
    ):
        _verifier_positif(nom, valeur, "A.5.4.5.1.1")
    # EI_s⊥ et EI_c sont pour 1 m de largeur : multipliés par b_1, ils donnent la part d'une solive
    return EI_joist + b_1 * (EI_s_perpendiculaire + EI_c)


def EA_1(EA_s_perpendiculaire: float, EA_c: float) -> float:
    """
    A.5.4.5.1.1 (p. 297) : EA_1 = EA_s⊥ + EA_c

    Args:
        EA_s_perpendiculaire (float): EA_s⊥, rigidité axiale d'un panneau de sous-plancher de 1 m
            de largeur dans la direction de la portée, N/m (tableau A.1).
        EA_c (float): Rigidité axiale d'un panneau de revêtement de 1 m de largeur, N/m. 0 sans
            revêtement.

    Returns:
        float: EA_1, N/m.

    Raises:
        ValueError: Si une valeur est négative.
    """
    _verifier_positif("EA_s⊥", EA_s_perpendiculaire, "A.5.4.5.1.1")
    _verifier_positif("EA_c", EA_c, "A.5.4.5.1.1")
    return EA_s_perpendiculaire + EA_c


def S_1(joints_colles: bool, avec_revetement: bool) -> float:
    """
    A.5.4.5.1.1 Module de glissement de la charge par unité d'espacement pour l'assemblage
    sous-plancher à solives (p. 297) :

        S_1 = 5 × 10⁶ N/m/m pour les joints mécaniques ou lorsqu'il y a un revêtement
            = 1 × 10⁸ N/m/m pour les joints collés

    Avec un revêtement, S_1 = 5 × 10⁶ N/m/m même si le sous-plancher est collé : le texte place
    « lorsqu'il y a un revêtement » avec les joints mécaniques. C'est aussi la valeur conservatrice
    (S_1 plus petit, donc EA̅_1, EI_eff et ℓ_v plus petits).

    Args:
        joints_colles (bool): True si le sous-plancher est collé aux solives.
        avec_revetement (bool): True si le plancher a un revêtement (béton ou panneau de bois).

    Returns:
        float: S_1, N/m/m.
    """
    if joints_colles and not avec_revetement:
        return S_1_JOINTS_COLLES
    return S_1_JOINTS_MECANIQUES_OU_REVETEMENT


def EA_1_barre(b_1: float, EA_1: float, S_1: float, L_1: float) -> float:
    """
    A.5.4.5.1.1 (p. 297) :

        EA̅_1 = b_1 EA_1 / (1 + 10 b_1 EA_1 / (S_1 L_1²))

    Le dénominateur réduit la rigidité axiale du sous-plancher (et du revêtement) selon le glissement
    de l'assemblage aux solives : plus S_1 L_1² est petit, plus la réduction est grande.

    Args:
        b_1 (float): Espacement des solives, m.
        EA_1 (float): EA_s⊥ + EA_c, N/m (EA_1()).
        S_1 (float): Module de glissement, N/m/m (S_1()).
        L_1 (float): Largeur des panneaux de sous-plancher dans la direction de la portée lorsque
            le plancher est sans revêtement, ou portée du plancher revêtu, m.

    Returns:
        float: EA̅_1, N.

    Raises:
        ValueError: Si b_1 ou EA_1 est négatif, ou si S_1 ou L_1 n'est pas positif.
    """
    _verifier_positif("b_1", b_1, "A.5.4.5.1.1")
    _verifier_positif("EA_1", EA_1, "A.5.4.5.1.1")
    # S_1 et L_1 sont au dénominateur
    _verifier_strictement_positif("S_1", S_1, "A.5.4.5.1.1")
    _verifier_strictement_positif("L_1", L_1, "A.5.4.5.1.1")
    return b_1 * EA_1 / (1 + 10 * b_1 * EA_1 / (S_1 * L_1**2))


def A_barre(EA_joist: float, EA_1_barre: float) -> float:
    """
    A.5.4.5.1.1 (p. 297) : Ā = EA_joist + EA̅_1

    Args:
        EA_joist (float): Rigidité axiale de la solive, N.
        EA_1_barre (float): EA̅_1, N (EA_1_barre()).

    Returns:
        float: Ā, N.

    Raises:
        ValueError: Si une valeur est négative.
    """
    _verifier_positif("EA_joist", EA_joist, "A.5.4.5.1.1")
    _verifier_positif("EA̅_1", EA_1_barre, "A.5.4.5.1.1")
    return EA_joist + EA_1_barre


def h_1(d: float, EA_s_perpendiculaire: float, t_s: float, EA_c: float, t_c: float) -> float:
    """
    A.5.4.5.1.1 (p. 298) :

        h_1 = d / 2 + (EA_s⊥ t_s / 2 + EA_c (t_s + t_c / 2)) / (EA_s⊥ + EA_c)

    Distance entre le centre de la solive et le centre de rigidité axiale du sous-plancher et du
    revêtement (figure A.1 : revêtement t_c sur le sous-plancher t_s, sur la solive de hauteur d).

    Args:
        d (float): Hauteur de la solive, m (figure A.1).
        EA_s_perpendiculaire (float): EA_s⊥, N/m (tableau A.1).
        t_s (float): Épaisseur du sous-plancher, m.
        EA_c (float): Rigidité axiale d'un panneau de revêtement de 1 m de largeur, N/m. 0 sans
            revêtement.
        t_c (float): Épaisseur du revêtement, m. 0 sans revêtement.

    Returns:
        float: h_1, m.

    Raises:
        ValueError: Si une valeur est négative ou si EA_s⊥ + EA_c est nul.
    """
    for nom, valeur in (
        ("d", d),
        ("EA_s⊥", EA_s_perpendiculaire),
        ("t_s", t_s),
        ("EA_c", EA_c),
        ("t_c", t_c),
    ):
        _verifier_positif(nom, valeur, "A.5.4.5.1.1")
    # EA_s⊥ + EA_c est au dénominateur
    _verifier_strictement_positif("EA_s⊥ + EA_c", EA_s_perpendiculaire + EA_c, "A.5.4.5.1.1")
    # Moyenne des distances au-dessus de la solive (centre du sous-plancher : t_s / 2 ; centre du
    # revêtement : t_s + t_c / 2), pondérée par les rigidités axiales
    return d / 2 + (EA_s_perpendiculaire * t_s / 2 + EA_c * (t_s + t_c / 2)) / (
        EA_s_perpendiculaire + EA_c
    )


def y_barre(h_1: float, EA_1_barre: float, A_barre: float) -> float:
    """
    A.5.4.5.1.1 (p. 298) : ȳ = h_1 EA̅_1 / Ā

    Args:
        h_1 (float): h_1, m (h_1()).
        EA_1_barre (float): EA̅_1, N (EA_1_barre()).
        A_barre (float): Ā, N (A_barre()).

    Returns:
        float: ȳ, m.

    Raises:
        ValueError: Si h_1 ou EA̅_1 est négatif ou si Ā n'est pas positif.
    """
    _verifier_positif("h_1", h_1, "A.5.4.5.1.1")
    _verifier_positif("EA̅_1", EA_1_barre, "A.5.4.5.1.1")
    _verifier_strictement_positif("Ā", A_barre, "A.5.4.5.1.1")
    return h_1 * EA_1_barre / A_barre


def EI_eff(EI_u: float, EA_1_barre: float, h_1: float, A_barre: float, y_barre: float) -> float:
    """
    A.5.4.5.1.1 Rigidité composite en flexion du système de plancher dans la direction de la portée
    des solives (p. 297) :

        EI_eff = EI_u + EA̅_1 h_1² - Ā ȳ²

    Args:
        EI_u (float): EI_u, N•m² (EI_u()).
        EA_1_barre (float): EA̅_1, N (EA_1_barre()).
        h_1 (float): h_1, m (h_1()).
        A_barre (float): Ā, N (A_barre()).
        y_barre (float): ȳ, m (y_barre()).

    Returns:
        float: EI_eff, N•m².

    Raises:
        ValueError: Si une valeur est négative.
    """
    for nom, valeur in (
        ("EI_u", EI_u),
        ("EA̅_1", EA_1_barre),
        ("h_1", h_1),
        ("Ā", A_barre),
        ("ȳ", y_barre),
    ):
        _verifier_positif(nom, valeur, "A.5.4.5.1.1")
    # Théorème des axes parallèles : EA̅_1 h_1² - Ā ȳ² = EA̅_1 EA_joist h_1² / Ā >= 0, donc
    # EI_eff >= EI_u quand ȳ vient de y_barre()
    return EI_u + EA_1_barre * h_1**2 - A_barre * y_barre**2


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1.2 Masse linéaire du plancher dans la direction de la portée des solives (p. 298 et 299)
# --------------------------------------------------------------------------------------------------


def m_L(m_J: float, rho_s: float, t_s: float, b_1: float, rho_c: float = 0.0, t_c: float = 0.0) -> float:
    """
    A.5.4.5.1.2 Masse linéaire du plancher dans la direction de la portée des solives (p. 298) :

        m_L = m_J + ρ_s t_s b_1 + ρ_c t_c b_1

    Note (p. 299) : « Il n'est pas nécessaire de tenir compte de la masse de la plaque de plâtre
    dans le calcul de m_L. »

    Args:
        m_J (float): Masse par unité de longueur de solive, kg/m.
        rho_s (float): ρ_s, densité du sous-plancher, kg/m³ (tableau A.1).
        t_s (float): Épaisseur du sous-plancher, m.
        b_1 (float): Espacement des solives, m.
        rho_c (float, optional): ρ_c, densité du revêtement, s'il y a lieu, kg/m³ (tableau A.2).
            Defaults to 0 kg/m³ (sans revêtement).
        t_c (float, optional): Épaisseur du revêtement, m. Defaults to 0 m (sans revêtement).

    Returns:
        float: m_L, kg/m.

    Raises:
        ValueError: Si une valeur est négative.
    """
    for nom, valeur in (
        ("m_J", m_J),
        ("ρ_s", rho_s),
        ("t_s", t_s),
        ("b_1", b_1),
        ("ρ_c", rho_c),
        ("t_c", t_c),
    ):
        _verifier_positif(nom, valeur, "A.5.4.5.1.2")
    # ρ t b_1 : masse du panneau (kg/m³ × m × m = kg/m) sur la largeur portée par une solive
    return m_J + rho_s * t_s * b_1 + rho_c * t_c * b_1


# --------------------------------------------------------------------------------------------------
# A.5.4.5.1.3 Coefficient de rigidité transversale du système (p. 299)
# --------------------------------------------------------------------------------------------------


def K_j(EI_eff: float, l: float) -> float:
    """
    A.5.4.5.1.3 (p. 299) : K_j = EI_eff / ℓ³

    Args:
        EI_eff (float): EI_eff, N•m² (A.5.4.5.1.1).
        l (float): ℓ, portée du plancher, m.

    Returns:
        float: K_j, N/m.

    Raises:
        ValueError: Si EI_eff est négatif ou si ℓ n'est pas positif.
    """
    _verifier_positif("EI_eff", EI_eff, "A.5.4.5.1.3")
    _verifier_strictement_positif("ℓ", l, "A.5.4.5.1.3")
    return EI_eff / l**3


def h_3(t_s: float, t_c: float) -> float:
    """
    A.5.4.5.1.3 (p. 299) : h_3 = (t_s + t_c) / 2

    Args:
        t_s (float): Épaisseur du sous-plancher, m.
        t_c (float): Épaisseur du revêtement, m.

    Returns:
        float: h_3, m.

    Raises:
        ValueError: Si une valeur est négative.
    """
    _verifier_positif("t_s", t_s, "A.5.4.5.1.3")
    _verifier_positif("t_c", t_c, "A.5.4.5.1.3")
    return (t_s + t_c) / 2


def K_L_sous_plancher_seulement(l: float, EI_s_parallele: float, b_1: float) -> float:
    """
    A.5.4.5.1.3 (p. 299), planchers comportant un sous-plancher seulement :

        K_L = 0,585 × ℓ × EI_s∥ / b_1³

    Args:
        l (float): ℓ, portée du plancher, m.
        EI_s_parallele (float): EI_s∥, rigidité en flexion unitaire du sous-plancher dans la
            direction horizontale perpendiculaire à la portée, N•m²/m (tableau A.1).
        b_1 (float): Espacement des solives, m.

    Returns:
        float: K_L, N/m.

    Raises:
        ValueError: Si ℓ ou EI_s∥ est négatif ou si b_1 n'est pas positif.
    """
    _verifier_positif("ℓ", l, "A.5.4.5.1.3")
    _verifier_positif("EI_s∥", EI_s_parallele, "A.5.4.5.1.3")
    _verifier_strictement_positif("b_1", b_1, "A.5.4.5.1.3")
    return 0.585 * l * EI_s_parallele / b_1**3


def K_L_sous_plancher_et_revetement(
    l: float,
    EI_s_parallele: float,
    EI_c: float,
    EA_c: float,
    EA_s_parallele: float,
    h_3: float,
    b_1: float,
) -> float:
    """
    A.5.4.5.1.3 (p. 299), planchers comportant un sous-plancher et un revêtement :

        K_L = 0,585 × ℓ × (EI_s∥ + EI_c + EA_c × EA_s∥ / (EA_c + EA_s∥) × h_3²) / b_1³

    Args:
        l (float): ℓ, portée du plancher, m.
        EI_s_parallele (float): EI_s∥, N•m²/m (tableau A.1).
        EI_c (float): Rigidité en flexion d'un panneau de revêtement de 1 m de largeur, N•m (EI_c()).
        EA_c (float): Rigidité axiale d'un panneau de revêtement de 1 m de largeur, N/m.
        EA_s_parallele (float): EA_s∥, rigidité axiale unitaire du sous-plancher dans la direction
            horizontale perpendiculaire à la portée, N/m (tableau A.1).
        h_3 (float): h_3 = (t_s + t_c) / 2, m (h_3()).
        b_1 (float): Espacement des solives, m.

    Returns:
        float: K_L, N/m.

    Raises:
        ValueError: Si une valeur est négative, si b_1 n'est pas positif ou si EA_c + EA_s∥ est nul.
    """
    for nom, valeur in (
        ("ℓ", l),
        ("EI_s∥", EI_s_parallele),
        ("EI_c", EI_c),
        ("EA_c", EA_c),
        ("EA_s∥", EA_s_parallele),
        ("h_3", h_3),
    ):
        _verifier_positif(nom, valeur, "A.5.4.5.1.3")
    _verifier_strictement_positif("b_1", b_1, "A.5.4.5.1.3")
    _verifier_strictement_positif("EA_c + EA_s∥", EA_c + EA_s_parallele, "A.5.4.5.1.3")
    # Rigidité composite du sous-plancher et du revêtement dans le sens perpendiculaire à la portée
    rigidite_en_flexion_transversale = (
        EI_s_parallele + EI_c + EA_c * EA_s_parallele / (EA_c + EA_s_parallele) * h_3**2
    )
    return 0.585 * l * rigidite_en_flexion_transversale / b_1**3


def K_1(K_j: float, K_L: float) -> float:
    """
    A.5.4.5.1.3 (p. 299) : K_1 = K_j / (K_j + K_L)

    Args:
        K_j (float): K_j = EI_eff / ℓ³, N/m (K_j()).
        K_L (float): K_L, N/m (K_L_sous_plancher_seulement() ou K_L_sous_plancher_et_revetement()).

    Returns:
        float: K_1, entre 0 et 1.

    Raises:
        ValueError: Si une valeur est négative ou si K_j + K_L est nul.
    """
    _verifier_positif("K_j", K_j, "A.5.4.5.1.3")
    _verifier_positif("K_L", K_L, "A.5.4.5.1.3")
    _verifier_strictement_positif("K_j + K_L", K_j + K_L, "A.5.4.5.1.3")
    return K_j / (K_j + K_L)


def K_tss(K_1: float) -> float:
    """
    A.5.4.5.1.3 Coefficient de rigidité transversale du système (p. 299) :

        K_tss = 0,0294 + 0,536 K_1^0,25 + 0,516 K_1^0,5 + 0,31 K_1^0,75

    « tient compte de l'influence du sous-plancher et du revêtement sur la réduction de la flèche
    statique du plancher soumis à une charge appliquée en un point donné ».

    Args:
        K_1 (float): K_1 = K_j / (K_j + K_L), entre 0 et 1 (K_1()).

    Returns:
        float: K_tss, entre 0,0294 (K_1 = 0) et 1,3914 (K_1 = 1).

    Raises:
        ValueError: Si K_1 n'est pas entre 0 et 1.
    """
    # K_1 = K_j / (K_j + K_L) avec K_j et K_L positifs : toujours entre 0 et 1
    if not 0 <= K_1 <= 1:
        raise ValueError("K_1 doit être entre 0 et 1 (A.5.4.5.1.3).")
    return 0.0294 + 0.536 * K_1**0.25 + 0.516 * K_1**0.5 + 0.31 * K_1**0.75
