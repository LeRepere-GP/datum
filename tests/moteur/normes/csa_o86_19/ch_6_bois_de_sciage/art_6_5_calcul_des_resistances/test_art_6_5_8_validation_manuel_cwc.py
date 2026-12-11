"""
Validation de 6.5.8 (traction parallèle au fil, CSA O86:19, p. 74) avec les tableaux de sélection
d'élément tendu du Manuel de calcul des charpentes en bois 2021 (CWC), vol. 1, p. 240 et 241.

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Leur
transcription à la main (112 valeurs de T_r) est dans ce dépôt
(tests/donnees/cwc/elements-tendus-vol1-p240-241.json) : seul le PDF original du manuel (« Do not
distribute ») reste dans le dépôt privé datum-retours.

Conditions des tableaux du manuel (vol. 1, p. 235) : durée normale (K_D = 1.0), élément seul (K_H = 1.0),
milieu sec (K_St = 1.0), bois non traité (K_T = 1.0) et T_r de l'aire brute (A_n = A_g). Le calcul
de Datum passe par toute la chaîne du moteur :
    f_t     : tableaux 6.4 et 6.8 (resistances_prevues(), 6.3) ;
    K_Zt    : tableau 6.13 (K_Z(), 6.4.5) ; 1.00 pour le MSR (6.4.5.3) ;
    T_r     : phi F_t A_n K_Zt, phi = 0.9 (verifier_traction(), 6.5.8).

Le manuel arrondit T_r à 3 chiffres significatifs (en kN) : la tolérance est la moitié du dernier
chiffre affiché (ex. 48.4 kN : +/- 0.05 kN ; 104 kN : +/- 0.5 kN).
"""

import json
import math
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_4_coefficients_de_correction import (
    TRACTION_PARALLELE,
    K_Z,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_8_resistance_a_la_traction_parallele_au_fil import (  # noqa: E501
    verifier_traction,
)

HAUTEURS = (89, 140, 184, 235, 286)  # mm, grande face d des tableaux du manuel

# Transcription à la main des tableaux du manuel, dans ce dépôt (tests/donnees/cwc/, voir son README.md).
# Seul le PDF original du manuel reste dans le dépôt privé datum-retours : une transcription faite à la
# main peut être publique (décision de Gabriel, 10 déc. 2026). Les tests des tableaux roulent donc
# partout, y compris dans les tests automatiques de GitHub (aucun test sauté).
RACINE_DE_DATUM = Path(__file__).parents[6]  # dossier du dépôt datum
FICHIER_DES_TABLEAUX = (
    RACINE_DE_DATUM / "tests" / "donnees" / "cwc" / "elements-tendus-vol1-p240-241.json"
)


def _tableaux_du_manuel() -> dict:
    """
    Tableaux transcrits du manuel (fichier JSON de tests/donnees/cwc).

    Clés : bois_38_mm et bois_64_mm (par groupe d'essences, une ligne de T_r en kN par hauteur d de
    HAUTEURS) et msr_38_mm (groupe d'essences et classe de la base de données, T_r en kN pour d = 89,
    140 et 184 mm).
    """
    return json.loads(FICHIER_DES_TABLEAUX.read_text(encoding="utf-8"))

# Codes des groupes d'essences de la base de données (tableau 6.4)
ESSENCES = {
    "Douglas-mélèze": "df",
    "Pruche-sapin": "hf",
    "É-P-S": "spf",
    "Nordiques": "ns",
}


def _T_r_du_moteur_en_kN(categorie: str, essence: str, classe: str, b: float, d: float) -> float:
    """T_r (kN) calculée par le moteur, aux conditions des tableaux du manuel (K = 1.0, A_n = A_g)."""
    f_t = resistances_prevues(categorie, essence, classe).f_t  # MPa
    K_Zt = K_Z(TRACTION_PARALLELE, b, d, categorie)
    r = verifier_traction(b=b, d=d, f_t=f_t, K_Zt=K_Zt, categorie=categorie)
    return r.etape("T_r").valeur / 1000  # N -> kN


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs, kN.

    Ex. 9.59 kN : 0.005 kN ; 48.4 kN : 0.05 kN ; 104 kN : 0.5 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


# --- 38 mm, bois classé visuellement (manuel, vol. 1, p. 240)
# Valeurs du manuel (transcription de tests/donnees/cwc, clé bois_38_mm), kN : (Select Structural,
# N° 1/N° 2, N° 3/Stud) pour d = 89, 140, 184, 235 et 286 mm
CLASSES_VISUELLES = ("ss", "n1-n2", "n3-stud")

CAS_38_MM = [
    pytest.param(ESSENCES[essence], classe, d, valeur, id=f"{essence}-{classe}-38x{d}")
    for essence, lignes in _tableaux_du_manuel().get("bois_38_mm", {}).items()
    for d, ligne in zip(HAUTEURS, lignes)
    for classe, valeur in zip(CLASSES_VISUELLES, ligne)
]


def test_nombre_de_cases_transcrites():
    # 38 mm : 4 groupes d'essences x 5 hauteurs x 3 classes = 60 cases ;
    # 64 mm : 4 groupes d'essences x 5 hauteurs x 2 classes = 40 cases ;
    # MSR 38 mm : 4 classes x 3 hauteurs = 12 cases ; total : 60 + 40 + 12 = 112 cases
    assert (len(CAS_38_MM), len(CAS_64_MM), len(CAS_MSR)) == (60, 40, 12)


@pytest.mark.parametrize("essence, classe, d, T_r_du_manuel", CAS_38_MM)
def test_38_mm_classe_visuellement(essence, classe, d, T_r_du_manuel):
    T_r = _T_r_du_moteur_en_kN("Lumber", essence, classe, 38, d)
    assert T_r == pytest.approx(T_r_du_manuel, abs=_tolerance_d_arrondi(T_r_du_manuel))


def test_38_mm_calcul_a_la_main():
    # Contrôle à la main d'une ligne du manuel, Douglas-mélèze Select Structural 38 x 89 mm :
    # f_t = 10.6 MPa (tableau 6.4, p. 51), K_Zt = 1.5 (tableau 6.13, d = 89 mm),
    # T_r = 0.9 x 10.6 MPa x 38 mm x 89 mm x 1.5 = 0.9 x 10.6 MPa x 3382 mm² x 1.5 = 48 396.42 N
    # = 48.4 kN (manuel, p. 240 : 48.4 kN)
    assert _T_r_du_moteur_en_kN("Lumber", "df", "ss", 38, 89) == pytest.approx(48.39642)


# --- 64 mm, bois classé visuellement, T_r de l'aire brute (manuel, vol. 1, p. 241)
# Valeurs du manuel, kN : (Select Structural, N° 1/N° 2) pour d = 89, 140, 184, 235 et 286 mm.
# Les colonnes T_rN (aire nette avec disques de cisaillement ou anneaux fendus) ne sont pas reprises :
# elles dépendent des assemblages (chapitre 12), pas encore dans le moteur. Transcription : clé bois_64_mm.

CAS_64_MM = [
    pytest.param(ESSENCES[essence], classe, d, valeur, id=f"{essence}-{classe}-64x{d}")
    for essence, lignes in _tableaux_du_manuel().get("bois_64_mm", {}).items()
    for d, ligne in zip(HAUTEURS, lignes)
    for classe, valeur in zip(("ss", "n1-n2"), ligne)
]


@pytest.mark.parametrize("essence, classe, d, T_r_du_manuel", CAS_64_MM)
def test_64_mm_classe_visuellement(essence, classe, d, T_r_du_manuel):
    T_r = _T_r_du_moteur_en_kN("Lumber", essence, classe, 64, d)
    assert T_r == pytest.approx(T_r_du_manuel, abs=_tolerance_d_arrondi(T_r_du_manuel))


# --- 38 mm, MSR (manuel, vol. 1, p. 240), K_Zt = 1.00 (6.4.5.3)
# Le manuel ne donne pas de valeur pour d = 235 et 286 mm en MSR.
# Groupes d'essences du tableau 6.8 dans la base de données : 1450F_b-1.3E est dans le groupe
# « normal » ; 1650F_b-1.5E à 2400F_b-2.0E dans le groupe « courant ». Transcription : clé msr_38_mm
# (1450F_b-1.3E, 1650F_b-1.5E, 1800F_b-1.6E et 2100F_b-1.8E).

CAS_MSR = [
    pytest.param(essence, classe, d, valeur, id=f"MSR-{classe}-38x{d}")
    for tableau in _tableaux_du_manuel().get("msr_38_mm", [])
    for essence, classe in [(tableau["groupe"], tableau["classe"])]
    for d, valeur in zip(HAUTEURS[:3], tableau["T_r"])
]


@pytest.mark.parametrize("essence, classe, d, T_r_du_manuel", CAS_MSR)
def test_38_mm_msr(essence, classe, d, T_r_du_manuel):
    T_r = _T_r_du_moteur_en_kN("MSR", essence, classe, 38, d)
    assert T_r == pytest.approx(T_r_du_manuel, abs=_tolerance_d_arrondi(T_r_du_manuel))


@pytest.mark.parametrize("d, T_r_selon_la_norme, T_r_du_manuel", [
    # 0.9 x 21.6 MPa x 38 mm x 89 mm = 0.9 x 21.6 MPa x 3382 mm² = 65 746.08 N
    (89, 65746.08, 66.1),
    # 0.9 x 21.6 MPa x 38 mm x 140 mm = 0.9 x 21.6 MPa x 5320 mm² = 103 420.8 N
    (140, 103420.8, 104),
    # 0.9 x 21.6 MPa x 38 mm x 184 mm = 0.9 x 21.6 MPa x 6992 mm² = 135 924.48 N
    (184, 135924.48, 137),
])
def test_38_mm_msr_2400_ecart_du_manuel(d, T_r_selon_la_norme, T_r_du_manuel):
    # MSR 2400F_b-2.0E : la norme donne f_t = 21.6 MPa (tableau 6.8, p. 58). Les valeurs du manuel
    # (66.1, 104 et 137 kN) correspondent à f_t = 21.7 MPa (ex. 0.9 x 21.7 MPa x 3382 mm² = 66 050 N).
    # La norme est la référence (CLAUDE.md) : le moteur garde 21.6 MPa. L'écart est de moins de 1 % et
    # le moteur donne la valeur la plus faible (conservateur).
    T_r = _T_r_du_moteur_en_kN("MSR", "courant", "2400-2.0", 38, d)
    assert T_r * 1000 == pytest.approx(T_r_selon_la_norme)
    assert T_r < T_r_du_manuel
    assert (T_r_du_manuel - T_r) / T_r_du_manuel < 0.01
