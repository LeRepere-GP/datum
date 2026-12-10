"""
Validation de 6.5.9 (flexion et compression combinées, CSA O86:19, p. 74) avec les tableaux de
sélection de mur d'ossature (charges combinées) du Manuel de calcul des charpentes en bois 2021 (CWC),
vol. 1, p. 263 et 270.

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel porte « Do not distribute » : ses tableaux ne sont pas recopiés dans ce dépôt public. Leur
transcription (192 lignes de P'_r et de w'_r) est dans le dépôt privé datum-retours
(references/cwc-manuel-de-calcul-2021/transcriptions/murs-d-ossature-vol1-p263-270.json) et lue par ces
tests ; sans elle (ex. tests automatiques de GitHub), les tests des tableaux sont sautés. Les contrôles
à la main (exemple du manuel) roulent toujours.

Ce que donnent les tableaux du manuel (vol. 1, p. 259) : pour chaque montant de mur, des paires
(P'_r, w'_r), symboles du manuel (pas de la norme), qui satisfont l'équation d'interaction de 6.5.9 à 1.0 :
    (P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)] = 1
    - P'_r du manuel : la charge axiale pondérée P_f, de 0.1 P_r à 0.8 P_r (une ligne par dixième), kN ;
    - w'_r du manuel : la charge latérale uniforme pondérée maximale concomitante, kN/m (sans symbole
      dans la norme), avec M_f à mi-hauteur :
        e = 0   : M_f = w L² / 8 ;
        e = d/6 : M_f = w L² / 8 + P_f e / 2 (charge excentrique en haut et concentrique en bas,
                  manuel, p. 263, note 3 : le moment P_f e varie de P_f e en haut à 0 en bas).

Conditions des tableaux (liste de contrôle du manuel, p. 261) : courte durée d'application de la charge
(K_D = 1.15, tableau 5.1, p. 42), milieu sec (K_S = 1.0), bois non traité (K_T = 1.0), montants articulés
aux deux extrémités (K_e = 1.0, L_e = L) et système de cas 2 (K_H du tableau 6.12, p. 62 : 1.40 en flexion
et 1.10 en compression parallèle au fil). Le revêtement retient le montant de deux façons :
    - en compression, il empêche le flambage selon b : seul C_C selon d est calculé (6.5.5.2) ;
    - en flexion, il retient la face comprimée : K_L = 1.0 (stabilité latérale, 6.5.3.2).
Le calcul passe par toute la chaîne du moteur :
    f_c, f_b, E_05 : tableau 6.4 (resistances_prevues(), 6.3) ;
    K_H            : tableau 6.12 (K_H(), 6.4.4) ;
    K_Zb           : tableau 6.13 (K_Z(), 6.4.5) ;
    P_r            : phi F_c A K_Zc K_C (6.5.5.2) ;
    M_r            : phi F_b S K_Zb K_L (6.5.3.2) ;
    P_E            : pi² E_05 K_SE K_T I / L_e² (6.5.9) ;
    équation       : equation_d_interaction_en_compression() (6.5.9) pour les tableaux, et
                     verifier_flexion_et_compression() (6.5.9, Resultat de la note de calcul) pour
                     l'exemple du manuel.

Tolérance : le manuel arrondit à 3 chiffres significatifs. La tolérance est 0.6 fois le dernier chiffre
affiché (ex. 1.65 kN/m : +/- 0.006 kN/m ; 0.815 kN/m : +/- 0.0006 kN/m) : la moitié du chiffre (l'arrondi)
plus une petite marge de 0.1 chiffre, pour qu'un arrondi intermédiaire du manuel ou un ordre d'opérations
différent ne fasse pas échouer un cas sans erreur réelle (certains cas sont à 0.999 fois la demi-unité).

Cases « < 0.1 » et cases vides : une case « < 0.1 » est vérifiée comme w < 0.1 kN/m. Une case vide de la
colonne e = d/6 (combinaison au-delà de la capacité, p. 263, note 4) est vérifiée de la même façon : le
moteur doit y donner w < 0.1 kN/m (ou négative). Deux cases font exception, marquées xfail (strict) :
38 x 184 mm, L = 3.0 m, ligne 0.7 P_r des deux tableaux, où le moteur donne 0.595 kN/m (D-M Sel) et
0.632 kN/m (É-P-S N° 1/N° 2). Le manuel n'explique pas ces deux cases (issue #164).
Les 38 x 89 mm de 5.0 m et plus, absents du manuel (C_C > 50, 6.5.5.2.2, p. 68), sont refusés par C_C().
"""

import json
import math
import os
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_4_coefficients_de_correction import (
    CAS_2,
    COMPRESSION_PARALLELE,
    FLEXION,
    K_H,
    K_Z,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_3_resistance_au_moment_de_flexion import (  # noqa: E501
    F_b,
    M_r,
    S,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_5_resistance_a_la_compression_parallele_au_fil import (  # noqa: E501
    C_C,
    F_c,
    K_C,
    K_Zc,
    L_e,
    P_r,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees import (  # noqa: E501
    AXE_FORT,
    I,
    P_E,
    equation_d_interaction_en_compression,
    verifier_flexion_et_compression,
)

# Transcription des tableaux du manuel : dans le dépôt privé datum-retours, jamais ici (le manuel porte
# « Do not distribute », CLAUDE.md). Le chemin est donné par la variable d'environnement DATUM_RETOURS,
# sinon le dépôt est cherché à côté de datum (../datum-retours). Sans ce fichier (ex. tests automatiques
# de GitHub), les tests des tableaux sont sautés ; les contrôles à la main plus bas roulent toujours.
# Même façon de faire que la validation de 6.5.5.2 (test_art_6_5_5_validation_manuel_cwc.py, PR #158).
RACINE_DE_DATUM = Path(__file__).parents[6]  # dossier du dépôt datum
FICHIER_DES_TABLEAUX = (
    Path(os.environ.get("DATUM_RETOURS", RACINE_DE_DATUM.parent / "datum-retours"))
    / "references" / "cwc-manuel-de-calcul-2021" / "transcriptions"
    / "murs-d-ossature-vol1-p263-270.json"
)
TABLEAUX_ABSENTS = not FICHIER_DES_TABLEAUX.is_file()
RAISON_DU_SAUT = f"Transcription du manuel CWC absente (dépôt privé datum-retours) : {FICHIER_DES_TABLEAUX}"
SAUTER_SANS_TABLEAUX = pytest.mark.skipif(TABLEAUX_ABSENTS, reason=RAISON_DU_SAUT)


def _tableaux_du_manuel() -> dict:
    """Transcription du manuel (fichier JSON de datum-retours), ou dictionnaire vide si le fichier est absent."""
    if TABLEAUX_ABSENTS:
        return {}
    return json.loads(FICHIER_DES_TABLEAUX.read_text(encoding="utf-8"))


b = 38  # mm, épaisseur des montants des tableaux du manuel
K_D_COURTE_DUREE = 1.15  # tableau 5.1 (p. 42) : durée d'application « courte » (liste de contrôle, p. 261)
K_e = 1.0  # montants articulés aux deux extrémités (liste de contrôle du manuel, p. 261)

# Case « < 0.1 » du manuel (w'_r inférieure à 0.1 kN/m)
MOINS_DE_0_1 = "< 0.1"


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Tolérance d'une valeur arrondie à 3 chiffres significatifs (même unité) : 0.6 fois le dernier
    chiffre, soit la moitié du chiffre (l'arrondi) plus une marge de 0.1 chiffre (voir la docstring).

    Ex. 1.65 kN/m : 0.006 kN/m ; 0.815 kN/m : 0.0006 kN/m ; 10.9 kN : 0.06 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.6 * 10 ** (exposant - 2)


def _montant_du_moteur(essence: str, classe: str, d: float, L: float) -> tuple[float, float, float]:
    """
    P_r, M_r et P_E d'un montant de 38 mm x d, calculés par le moteur aux conditions du manuel.

    Args:
        essence (str): Code du groupe d'essences de la base de données (tableau 6.4).
        classe (str): Code de la classe.
        d (float): Grande face du montant, mm (flambage et flexion selon cette dimension).
        L (float): Hauteur du montant, mm.

    Returns:
        tuple[float, float, float]: P_r (N), M_r (N·mm) et P_E (N).
    """
    r = resistances_prevues("Lumber", essence, classe)

    # 6.5.5.2 : compression parallèle au fil, flambage selon d (axe faible retenu par le revêtement)
    F_c_corrigee = F_c(r.f_c, K_D=K_D_COURTE_DUREE, K_H=K_H(COMPRESSION_PARALLELE, CAS_2))  # MPa
    K_Zc_du_montant = K_Zc(d, L)
    longueur_effective = L_e(K_e, L)  # mm
    K_C_du_montant = K_C(F_c_corrigee, K_Zc_du_montant, C_C(longueur_effective, d), r.E_05)
    P_r_du_montant = P_r(F_c_corrigee, b * d, K_Zc_du_montant, K_C_du_montant)  # N

    # 6.5.3.2 : flexion selon d, K_L = 1.0 (revêtement fixé à la face comprimée)
    F_b_corrigee = F_b(r.f_b, K_D=K_D_COURTE_DUREE, K_H=K_H(FLEXION, CAS_2))  # MPa
    M_r_du_montant = M_r(F_b_corrigee, S(b, d), K_Z(FLEXION, b, d, "Lumber"))  # N·mm

    # 6.5.9 : P_E dans le plan du moment (selon d), K_SE = K_T = 1.0
    P_E_du_montant = P_E(r.E_05, K_SE=1, K_T=1, I=I(b, d, AXE_FORT), L_e=longueur_effective)  # N
    return P_r_du_montant, M_r_du_montant, P_E_du_montant


def _charge_laterale_maximale(P_f: float, e: float, L: float, P_r_: float, M_r_: float, P_E_: float) -> float:
    """
    Charge latérale uniforme pondérée maximale (kN/m) qui amène l'équation de 6.5.9 à 1.0 sous P_f.

    C'est la grandeur que le manuel appelle w'_r ; elle n'a pas de symbole dans la norme. L'équation est
    linéaire en M_f : on obtient le terme de compression (M_f = 0 N·mm) et le coefficient
    d'amplification (M_f = M_r) avec equation_d_interaction_en_compression() du moteur, puis
        M_f maximal = M_r (1 - terme de compression) / amplification ;
        charge latérale = 8 (M_f maximal - P_f e / 2) / L² (moment à mi-hauteur ; P_f e / 2 nul si
        e = 0 mm).

    Args:
        P_f (float): Charge axiale pondérée en compression, N (P'_r du manuel).
        e (float): Excentricité de P_f en haut du montant, mm.
        L (float): Hauteur du montant, mm.
        P_r_ (float): P_r, N.
        M_r_ (float): M_r, N·mm.
        P_E_ (float): P_E, N.

    Returns:
        float: Charge latérale uniforme maximale, kN/m (N/mm = kN/m) ; négative si P_f e / 2 dépasse
            déjà le moment permis.
    """
    terme_de_compression = equation_d_interaction_en_compression(P_f, P_r_, 0, M_r_, P_E_)
    amplification = equation_d_interaction_en_compression(P_f, P_r_, M_r_, M_r_, P_E_) - terme_de_compression
    M_f_maximal = M_r_ * (1 - terme_de_compression) / amplification  # N·mm
    return 8 * (M_f_maximal - P_f * e / 2) / L**2  # N/mm = kN/m


# Valeurs du manuel (transcription de datum-retours, clé tableaux) : Douglas-mélèze Select Structural
# (p. 263, nom « D-M-Sel ») et É-P-S N° 1/N° 2 (p. 270, nom « EPS-N1N2 » ; tableau de l'exemple de mur
# d'ossature, p. 259 à 262). Pour chaque montant (d en mm, L en m) : 8 lignes (P'_r en kN, w'_r en kN/m à
# e = 0, w'_r en kN/m à e = d/6), de 0.1 P_r à 0.8 P_r. null (None) : case vide ; « < 0.1 » : MOINS_DE_0_1.

# Deux cases vides du manuel (e = d/6) où le moteur donne plus de 0.1 kN/m : (tableau, d, L, ligne)
CASES_VIDES_NON_EXPLIQUEES = {("D-M-Sel", 184, 3.0, 7), ("EPS-N1N2", 184, 3.0, 7)}
RAISON_DES_CASES_VIDES = (
    "Case vide du manuel (combinaison au-delà de la capacité, p. 263, note 4), mais le moteur donne "
    "0.595 kN/m (D-M Sel) ou 0.632 kN/m (É-P-S) à mi-hauteur. Écart non expliqué, issue #164."
)


def _marques(nom: str, d: int, L_en_m: float, ligne: int) -> list:
    if (nom, d, L_en_m, ligne) in CASES_VIDES_NON_EXPLIQUEES:
        return [pytest.mark.xfail(strict=True, reason=RAISON_DES_CASES_VIDES)]
    return []


CAS = [
    pytest.param(essence, classe, d, L_en_m, ligne, valeurs, id=f"{nom}-38x{d}-{L_en_m}m-{ligne}P_r",
                 marks=_marques(nom, d, L_en_m, ligne))
    for tableau in _tableaux_du_manuel().get("tableaux", [])
    for essence, classe, nom in [(tableau["essence"], tableau["classe"], tableau["nom"])]
    for montant in tableau["montants"]
    for d, L_en_m in [(montant["d"], montant["L"])]
    for ligne, valeurs in enumerate(montant["lignes"], start=1)
]


def _comparer_au_manuel(charge_laterale_du_moteur: float, case_du_manuel) -> None:
    """
    Compare la charge latérale maximale du moteur (kN/m) à une case w'_r du manuel.

    Valeur : égale à la tolérance d'arrondi près. « < 0.1 » ou case vide (combinaison au-delà de la
    capacité, p. 263, note 4) : le moteur doit donner moins de 0.1 kN/m (ou une valeur négative).
    """
    if case_du_manuel is None or case_du_manuel == MOINS_DE_0_1:
        assert charge_laterale_du_moteur < 0.1  # kN/m
        return
    assert charge_laterale_du_moteur == pytest.approx(case_du_manuel, abs=_tolerance_d_arrondi(case_du_manuel))


@SAUTER_SANS_TABLEAUX
@pytest.mark.parametrize("essence, classe, d, L_en_m, ligne, valeurs", CAS)
def test_tableaux_de_mur_d_ossature(essence, classe, d, L_en_m, ligne, valeurs):
    P_r_du_manuel, w_r_du_manuel_e_nulle, w_r_du_manuel_e_d_sur_6 = valeurs
    L = L_en_m * 1000  # m -> mm
    P_r_, M_r_, P_E_ = _montant_du_moteur(essence, classe, d, L)

    # P_f (P'_r du manuel) : ligne n du tableau = n/10 de P_r (de 0.1 P_r à 0.8 P_r, manuel, p. 259)
    P_f = ligne / 10 * P_r_  # N
    assert P_f / 1000 == pytest.approx(P_r_du_manuel, abs=_tolerance_d_arrondi(P_r_du_manuel))

    _comparer_au_manuel(_charge_laterale_maximale(P_f, 0, L, P_r_, M_r_, P_E_), w_r_du_manuel_e_nulle)
    _comparer_au_manuel(_charge_laterale_maximale(P_f, d / 6, L, P_r_, M_r_, P_E_), w_r_du_manuel_e_d_sur_6)


@SAUTER_SANS_TABLEAUX
def test_nombre_de_cas():
    # 2 tableaux x 12 combinaisons (d, L) x 8 lignes = 192 cas, chacun avec P_f et deux charges latérales
    assert len(CAS) == 192


@pytest.mark.parametrize("L", [5000, 6000, 7000])  # mm
def test_38_x_89_mm_absent_du_manuel_de_5_m_et_plus(L):
    # Le manuel n'a pas de 38 x 89 mm de 5.0 m et plus : C_C = L_e / d dépasse 50 (ex. 5000 mm / 89 mm
    # = 56.2) et 6.5.5.2.2 (p. 68) exige que C_C « ne doit pas dépasser 50 ». Le moteur refuse le calcul.
    with pytest.raises(ValueError, match="50"):
        C_C(L_e(K_e, L), 89)


def test_exemple_du_manuel_a_la_main():
    # Exemple de mur d'ossature du manuel (p. 259 à 262) : É-P-S N° 1/N° 2, 38 x 140 mm, L = 3.0 m,
    # cas de charge N° 1, P'_r = 29.2 kN et w'_r = 0.712 kN/m du manuel (e = 0). Contrôle à la main :
    #   Tableau 6.4 (p. 51) : f_c = 11.5 MPa, f_b = 11.8 MPa, E_05 = 6500 MPa
    #   F_c = 11.5 MPa x 1.15 x 1.10 = 14.5475 MPa
    #   K_Zc = 6.3 (140 mm x 3000 mm)^-0.13 = 1.1704 ; C_C = 3000 mm / 140 mm = 21.429
    #   K_C = [1 + 14.5475 MPa x 1.1704 x 21.429³ / (35 x 6500 MPa)]^-1 = [1 + 0.73638]^-1 = 0.57591
    #   P_r = 0.8 x 14.5475 MPa x 5320 mm² x 1.1704 x 0.57591 = 41 731 N
    #   P_f = 0.7 P_r = 29 212 N = 29.2 kN (manuel : 29.2 kN)
    #   F_b = 11.8 MPa x 1.15 x 1.40 = 18.998 MPa ; S = 38 mm x (140 mm)² / 6 = 124 133 mm³
    #   M_r = 0.9 x 18.998 MPa x 124 133 mm³ x 1.4 (K_Zb, tableau 6.13) = 2 971 439 N·mm
    #   P_E = pi² x 6500 MPa x 8 689 333 mm⁴ / (3000 mm)² = 61 938 N
    #   w = 8 x 2 971 439 N·mm x (1 - 0.7²) x (1 - 29 212 N / 61 938 N) / (3000 mm)²
    #        = 8 x 2 971 439 N·mm x 0.51 x 0.52837 / 9 000 000 mm² = 0.7117 N/mm = 0.712 kN/m
    #        (manuel : 0.712 kN/m)
    P_r_, M_r_, P_E_ = _montant_du_moteur("spf", "n1-n2", 140, 3000)
    assert P_r_ == pytest.approx(41_731, abs=1)  # N
    assert M_r_ == pytest.approx(2_971_439, abs=1)  # N·mm
    assert P_E_ == pytest.approx(61_938, abs=1)  # N
    assert _charge_laterale_maximale(0.7 * P_r_, 0, 3000, P_r_, M_r_, P_E_) == pytest.approx(0.7117, abs=0.0001)  # kN/m


def test_exemple_du_manuel_par_la_fonction_de_verification():
    # Même exemple, par verifier_flexion_et_compression() (Resultat de l'interface et de la note de
    # calcul), avec les valeurs arrondies du manuel : P_f = 29.2 kN et w = 0.712 kN/m.
    #   M_f = 0.712 kN/m x (3.0 m)² / 8 = 0.801 kN·m
    #   (29 200 N / 41 731 N)² + 801 000 N·mm / 2 971 439 N·mm x 1 / (1 - 29 200 N / 61 938 N)
    #   = 0.48961 + 0.26957 x 1.89194 = 0.48961 + 0.50999 = 0.9996 (1.00 aux arrondis du manuel près)
    P_r_, M_r_, _ = _montant_du_moteur("spf", "n1-n2", 140, 3000)
    r = verifier_flexion_et_compression(
        b=b, d=140, axe=AXE_FORT, L=3000, K_e=K_e, E_05=6500, P_f=29.2, P_r=P_r_,
        M_f=0.712 * 3.0**2 / 8, M_r=M_r_,
    )
    assert r.etape("L_{e(d)}").valeur == pytest.approx(3000)  # mm
    assert r.etape("P_E").valeur == pytest.approx(61_938, abs=1)  # N
    assert r.verification.ratio == pytest.approx(0.9996, abs=0.0001)
    assert r.verification.respecte
