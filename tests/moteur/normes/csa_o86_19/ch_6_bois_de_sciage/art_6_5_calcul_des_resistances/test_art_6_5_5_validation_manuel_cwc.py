"""
Validation de 6.5.5.2 (compression parallèle au fil d'un élément simple, CSA O86:19, p. 68 et 69) avec les
tableaux de sélection de poteau en gros bois d'oeuvre du Manuel de calcul des charpentes en bois 2021
(CWC), vol. 1, p. 190 à 201.

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Leur
transcription à la main (2568 cases) est dans ce dépôt
(tests/donnees/cwc/poteaux-gros-bois-vol1-p190-201.json) : seul le PDF original du manuel (« Do not
distribute ») reste dans le dépôt privé datum-retours.

Conditions des tableaux du manuel (note 3 de chaque tableau) : durée normale (K_D = 1.0), milieu sec
(K_S = 1.0), bois non traité (K_T = 1.0), K_e = 1.0 ou K_e = 2.0 et charge concentrique. Élément seul :
K_H = 1.0. Le calcul de Datum passe par toute la chaîne du moteur :
    catégorie : poteaux et bois carrés (categorie_de_bois(), 6.2, tableau 6.3) ;
    f_c, E_05 : tableau 6.7, p. 55 (resistances_prevues(), 6.3) ;
    P_r       : phi F_c A K_Zc K_C, phi = 0.8 (verifier_compression_parallele_au_fil(), 6.5.5.2).

Ces tableaux valident aussi l'interprétation de K_Zc (6.5.5.2.4) validée avec l'utilisateur : L est la
longueur de l'élément, pas la longueur effective. Avec K_e = 2.0, K_Zc calculé avec L_e = 2 L donnerait
des valeurs plus petites que celles du manuel (ex. D-M SS 140 x 140 mm, L = 2.0 m : 110 kN au manuel).

Le manuel arrondit P_r à 3 chiffres significatifs (en kN) : la tolérance est la moitié du dernier
chiffre affiché (ex. 85.3 kN : +/- 0.05 kN ; 1040 kN : +/- 5 kN).

Deux cases (D-M SS, K_e = 2.0, 292 x 292 mm) ne concordent pas à cette tolérance : ce sont des écarts du
manuel, vérifiés à part (ECARTS_DU_MANUEL et test_ecarts_du_manuel_d_m_ss_292_mm).

Une case vide du manuel veut dire que l'élancement dépasse 50 (note 2) : le moteur doit alors refuser le
calcul (6.5.5.2.2).

Format des tableaux transcrits : une ligne par longueur L (m, première colonne), puis les valeurs de
P_r (kN) dans l'ordre des colonnes du manuel ; « - » = case vide.
    Douglas-mélèze et pruche-sapin (10 colonnes) : 140 x 140 mm, 191 x 191 mm, 241 x 241 mm,
        292 x 292 mm (P_r), 140 x 191 mm, 191 x 241 mm, 241 x 292 mm (P_rx puis P_ry pour chacune) ;
    É-P-S et nordiques (7 colonnes) : 140 x 140 mm, 191 x 191 mm, 241 x 241 mm (P_r), 140 x 191 mm et
        191 x 241 mm (P_rx puis P_ry).
P_rx est la résistance au flambage autour de l'axe X-X, donc selon d : P_r(d) dans Datum ; P_ry est
selon b : P_r(b).
"""

import json
import math
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_2_materiaux import categorie_de_bois
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    resistances_prevues,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_5_resistance_a_la_compression_parallele_au_fil import (  # noqa: E501
    verifier_compression_parallele_au_fil,
)

# Colonnes des tableaux : (b, d, axe), b et d en mm ; axe = None pour une pièce carrée (P_r), "d" pour
# P_rx (flambage selon d) et "b" pour P_ry (flambage selon b)
COLONNES_10 = (
    (140, 140, None), (191, 191, None), (241, 241, None), (292, 292, None),
    (140, 191, "d"), (140, 191, "b"),
    (191, 241, "d"), (191, 241, "b"),
    (241, 292, "d"), (241, 292, "b"),
)
COLONNES_7 = (
    (140, 140, None), (191, 191, None), (241, 241, None),
    (140, 191, "d"), (140, 191, "b"),
    (191, 241, "d"), (191, 241, "b"),
)

# Transcription à la main des tableaux du manuel, dans ce dépôt (tests/donnees/cwc/, voir son README.md).
# Seul le PDF original du manuel reste dans le dépôt privé datum-retours : une transcription faite à la
# main peut être publique (décision de l'utilisateur, 10 déc. 2026). Les tests des tableaux roulent donc
# partout, y compris dans les tests automatiques de GitHub (aucun test sauté).
RACINE_DE_DATUM = Path(__file__).parents[6]  # dossier du dépôt datum
FICHIER_DES_TABLEAUX = (
    RACINE_DE_DATUM / "tests" / "donnees" / "cwc" / "poteaux-gros-bois-vol1-p190-201.json"
)


def _tableaux_du_manuel() -> list[dict]:
    """
    Tableaux transcrits du manuel (fichier JSON de tests/donnees/cwc).

    Chaque tableau : essence (code de la base de données : df = Douglas-mélèze, hf = pruche-sapin,
    spf = É-P-S, ns = nordiques), classe (ss = Select Structural, n1 = No 1, n2 = No 2), K_e, page du
    manuel (vol. 1, page imprimée) et lignes (L en m, puis P_r en kN ; « - » = case vide).
    """
    return json.loads(FICHIER_DES_TABLEAUX.read_text(encoding="utf-8"))["tableaux"]


# Écarts du manuel : deux cases du tableau D-M SS, K_e = 2.0, 292 x 292 mm (p. 190). Le calcul selon la
# norme donne 924 kN (L = 2.0 m, manuel : 920 kN) et 808 kN (L = 2.5 m, manuel : 810 kN). Décision de
# l'utilisateur (PR #167) : garder la tolérance normale (moitié du 3e chiffre significatif), sans supposer
# que le manuel arrondit ces deux cases à 2 chiffres. Elles sont donc retirées de test_poteaux_en_gros_bois
# et vérifiées à part dans test_ecarts_du_manuel_d_m_ss_292_mm, qui garde la valeur de la norme et note le
# sens de chaque écart. Clé : (essence, classe, K_e, L en mm, b en mm, d en mm, axe) ; valeur : P_r du
# manuel, kN.
ECARTS_DU_MANUEL = {
    ("df", "ss", 2, 2000, 292, 292, None): 920,  # kN ; norme : 924 kN, plus haute de 4 kN (non conservateur)
    ("df", "ss", 2, 2500, 292, 292, None): 810,  # kN ; norme : 808 kN, plus basse de 2 kN (conservateur)
}


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs, kN.

    Ex. 85.3 kN : 0.05 kN ; 227 kN : 0.5 kN ; 1040 kN : 5 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


def _P_r_du_moteur_en_kN(essence: str, classe: str, b: float, d: float, L: float, K_e: float,
                         axe: str | None) -> float:
    """
    P_r (kN) calculée par le moteur, aux conditions des tableaux du manuel.

    Args:
        essence (str): Code du groupe d'essences (base de données).
        classe (str): Code de la classe (base de données).
        b, d (float): Largeur et hauteur de l'élément, mm.
        L (float): Longueur de l'élément, mm (aussi l'entraxe des appuis latéraux).
        K_e (float): Coefficient de longueur effective (1.0 ou 2.0).
        axe (str | None): None pour P_r (plus petite des deux), "d" pour P_rx, "b" pour P_ry.

    Returns:
        float: P_r, kN.
    """
    categorie = categorie_de_bois(b, d)
    assert categorie == "Post"  # toutes les sections des tableaux sont des poteaux et bois carrés
    resistances = resistances_prevues(categorie, essence, classe)

    # Pour P_rx ou P_ry seule, l'autre axe est considéré comme appuyé latéralement sur toute sa longueur
    # (entraxe égal à la dimension, donc C_C = 1) : il ne change pas P_r de l'axe vérifié et le moteur
    # ne refuse pas le calcul quand l'élancement de l'autre axe dépasse 50 (case vide du manuel).
    L_selon_b, K_e_selon_b = (L, K_e) if axe in (None, "b") else (b, 1)
    L_selon_d, K_e_selon_d = (L, K_e) if axe in (None, "d") else (d, 1)

    r = verifier_compression_parallele_au_fil(
        b=b, d=d, L=L, L_selon_b=L_selon_b, L_selon_d=L_selon_d,
        f_c=resistances.f_c, E_05=resistances.E_05,
        K_e_selon_b=K_e_selon_b, K_e_selon_d=K_e_selon_d,
    )
    symbole = {None: "P_r", "b": "P_{r(b)}", "d": "P_{r(d)}"}[axe]
    return r.etape(symbole).valeur / 1000  # N -> kN


def _cases():
    """Toutes les cases des tableaux du manuel : (essence, classe, K_e, L (mm), b, d, axe, valeur)."""
    for tableau in _tableaux_du_manuel():
        essence, classe, K_e = tableau["essence"], tableau["classe"], tableau["K_e"]
        for ligne in tableau["lignes"]:
            L_en_m, *valeurs = ligne.split()
            colonnes = COLONNES_10 if len(valeurs) == len(COLONNES_10) else COLONNES_7
            assert len(valeurs) == len(colonnes), ligne
            for (b, d, axe), valeur in zip(colonnes, valeurs):
                L = round(float(L_en_m) * 1000)  # m -> mm
                yield essence, classe, K_e, L, b, d, axe, None if valeur == "-" else float(valeur)


def _identifiant(essence, classe, K_e, L, b, d, axe):
    nom_de_l_axe = {None: "P_r", "b": "P_ry", "d": "P_rx"}[axe]
    return f"{essence}-{classe}-Ke{K_e}-{b}x{d}-L{L}-{nom_de_l_axe}"


CAS_AVEC_VALEUR = [
    pytest.param(*cas, id=_identifiant(*cas[:7]))
    for cas in _cases()
    if cas[7] is not None and tuple(cas[:7]) not in ECARTS_DU_MANUEL  # écarts du manuel : test à part
]
CAS_VIDES = [pytest.param(*cas[:7], id=_identifiant(*cas[:7])) for cas in _cases() if cas[7] is None]


def test_nombre_de_cases_transcrites():
    # 4 tableaux de 10 colonnes x 2 (K_e = 1.0 : 15 lignes ; K_e = 2.0 : 11 lignes), puis 4 tableaux de
    # 7 colonnes x 2 (K_e = 1.0 : 15 lignes ; K_e = 2.0 : 9 lignes), pour 3 classes chacun :
    # 3 x (2 x 10 x (15 + 11) + 2 x 7 x (15 + 9)) = 3 x (520 + 336) = 2568 cases
    assert len(list(_cases())) == 2568


@pytest.mark.parametrize("essence, classe, K_e, L, b, d, axe, P_r_du_manuel", CAS_AVEC_VALEUR)
def test_poteaux_en_gros_bois(essence, classe, K_e, L, b, d, axe, P_r_du_manuel):
    P_r = _P_r_du_moteur_en_kN(essence, classe, b, d, L, K_e, axe)
    assert P_r == pytest.approx(P_r_du_manuel, abs=_tolerance_d_arrondi(P_r_du_manuel))


@pytest.mark.parametrize("essence, classe, K_e, L, b, d, axe", CAS_VIDES)
def test_case_vide_du_manuel_elancement_superieur_a_50(essence, classe, K_e, L, b, d, axe):
    # Case vide (note 2 du manuel) : C_C = K_e L / dimension > 50 ; le calcul complet du moteur
    # (verifier_compression_parallele_au_fil()) doit le refuser (6.5.5.2.2)
    with pytest.raises(ValueError, match="ne doit pas dépasser 50"):
        _P_r_du_moteur_en_kN(essence, classe, b, d, L, K_e, axe)


def test_calcul_a_la_main_nordiques_n1_140_mm():
    # Contrôle à la main d'une case du manuel (p. 200), nordiques No 1, 140 x 140 mm, L = 2.0 m,
    # K_e = 1.0 : f_c = 6.7 MPa, E_05 = 5000 MPa (tableau 6.7, p. 55)
    # K_Zc = 6.3 x (140 mm x 2000 mm)^-0.13 = 6.3 x 280 000^-0.13 = 6.3 x 0.195 83 = 1.2337 (<= 1.3)
    # C_C = 1.0 x 2000 mm / 140 mm = 14.286
    # K_C = [1 + 6.7 MPa x 1.2337 x 14.286³ / (35 x 5000 MPa)]^-1 = [1 + 24 099 / 175 000]^-1 = 0.878 96
    # P_r = 0.8 x 6.7 MPa x 19 600 mm² x 1.2337 x 0.878 96 = 113 920 N = 114 kN (manuel : 114 kN)
    assert _P_r_du_moteur_en_kN("ns", "n1", 140, 140, 2000, 1, None) == pytest.approx(113.920, abs=0.001)


def test_calcul_a_la_main_k_zc_avec_la_longueur_de_l_element():
    # Nordiques No 1, 140 x 140 mm, L = 2.0 m, K_e = 2.0 (manuel, p. 200 : 61.7 kN)
    # K_Zc = 1.2337 avec L = 2000 mm (longueur de l'élément, pas L_e = 4000 mm)
    # C_C = 2.0 x 2000 mm / 140 mm = 28.571
    # K_C = [1 + 6.7 MPa x 1.2337 x 28.571³ / (35 x 5000 MPa)]^-1 = [1 + 192 788 / 175 000]^-1 = 0.475 82
    # P_r = 0.8 x 6.7 MPa x 19 600 mm² x 1.2337 x 0.475 82 = 61 670 N = 61.7 kN (manuel : 61.7 kN)
    # Avec L_e = 4000 mm dans K_Zc, K_Zc serait 1.1274 et P_r plus petite : le manuel prend bien L.
    assert _P_r_du_moteur_en_kN("ns", "n1", 140, 140, 2000, 2, None) == pytest.approx(61.670, abs=0.001)


def test_calcul_a_la_main_d_m_ss_292_mm():
    # Douglas-mélèze SS, 292 x 292 mm, L = 2.0 m, K_e = 2.0 (manuel, p. 190 : 920 kN)
    # f_c = 13.8 MPa, E_05 = 8000 MPa (tableau 6.7, p. 55)
    # K_Zc = 6.3 x (292 mm x 2000 mm)^-0.13 = 6.3 x 584 000^-0.13 = 1.1213
    # C_C = 2.0 x 2000 mm / 292 mm = 13.699
    # K_C = [1 + 13.8 MPa x 1.1213 x 13.699³ / (35 x 8000 MPa)]^-1 = [1 + 39 776 / 280 000]^-1 = 0.875 61
    # P_r = 0.8 x 13.8 MPa x 85 264 mm² x 1.1213 x 0.875 61 = 924 175 N = 924 kN (manuel : 920 kN)
    assert _P_r_du_moteur_en_kN("df", "ss", 292, 292, 2000, 2, None) == pytest.approx(924.175, abs=0.001)
    # L = 2.5 m : K_Zc = 1.0892, C_C = 17.123, K_C = 0.787 70 ; P_r = 807 614 N = 808 kN (manuel : 810 kN)
    assert _P_r_du_moteur_en_kN("df", "ss", 292, 292, 2500, 2, None) == pytest.approx(807.614, abs=0.001)


def test_ecarts_du_manuel_d_m_ss_292_mm():
    # Les deux écarts du manuel (ECARTS_DU_MANUEL) sont bien dans la transcription, avec ces valeurs
    cases_du_manuel = {tuple(cas[:7]): cas[7] for cas in _cases()}
    for cle, P_r_du_manuel in ECARTS_DU_MANUEL.items():
        assert cases_du_manuel[cle] == P_r_du_manuel
    # Le moteur garde la valeur de la norme (calcul à la main : test_calcul_a_la_main_d_m_ss_292_mm),
    # en dehors de la tolérance normale (moitié du 3e chiffre significatif : 0.5 kN) :
    # L = 2.0 m : 924.175 kN - 920 kN = 4.175 kN, norme plus haute que le manuel (non conservateur) ;
    # L = 2.5 m : 807.614 kN - 810 kN = -2.386 kN, norme plus basse que le manuel (conservateur)
    P_r_a_2_0_m = _P_r_du_moteur_en_kN("df", "ss", 292, 292, 2000, 2, None)  # kN
    P_r_a_2_5_m = _P_r_du_moteur_en_kN("df", "ss", 292, 292, 2500, 2, None)  # kN
    assert P_r_a_2_0_m - 920 == pytest.approx(4.175, abs=0.001)
    assert P_r_a_2_5_m - 810 == pytest.approx(-2.386, abs=0.001)
