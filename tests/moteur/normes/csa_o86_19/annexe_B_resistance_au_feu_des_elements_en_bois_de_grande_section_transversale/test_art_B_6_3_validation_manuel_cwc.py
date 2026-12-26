"""
Validation de B.6.3 (compression et cisaillement de la section effective, annexe B, CSA O86:19, p. 344 à 351)
avec le chapitre 10 du Manuel de calcul des charpentes en bois 2021 (CWC), vol. 1 :
    p. 840 et 841 : exemple 1, poteau de 241 x 241 mm exposé au feu sur quatre côtés pendant 45 min ;
    p. 852 et 860 : tableaux de sélection de poteau, Douglas-mélèze n° 1 et n° 2, 45 et 60 min (P_r) ;
    p. 820 : tableau de sélection de poutre, 60 min (V_r).

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel ne donne pas de tableau de traction au feu.

L'exemple 1 confirme aussi la décision de Gabriel (issue #30) :
K_C = [1 + F_c K_Zc C_c³ / (35 E K_SE K_T)]^-1, avec K_fi dans F_c, E moyen à la place de E_05 et K_SE et
K_T gardés.

Conditions des tableaux : milieu sec (K_S = 1.0), bois non traité (K_T = 1.0), K_e = 1.0 ; quatre faces
exposées pour un poteau, deux côtés et dessous pour une poutre. Le manuel arrondit à 3 chiffres
significatifs : la tolérance est la moitié du dernier chiffre (ex. 76.6 kN : +/- 0.05 kN).
"""

import json
import math
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as b6,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import art_6_4_coefficients_de_correction as art_6_4
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_2_materiaux import categorie_de_bois
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (
    resistances_prevues,
)

RACINE = next(d for d in Path(__file__).resolve().parents if (d / "moteur").is_dir() and (d / "tests").is_dir())
DONNEES = RACINE / "tests" / "donnees" / "cwc"
POTEAUX = json.loads((DONNEES / "poteaux-au-feu-gros-bois-vol1-p852-860.json").read_text(encoding="utf-8"))
POUTRES = json.loads((DONNEES / "poutres-au-feu-gros-bois-vol1-p820.json").read_text(encoding="utf-8"))

# Colonnes des tableaux de poteau : b (mm), d (mm) et axe (None : P_r, la plus petite ; "d" : P_rx,
# flambage selon d ; "b" : P_ry, flambage selon b)
COLONNES = (
    (191, 191, None), (241, 241, None), (292, 292, None),
    (191, 241, "d"), (191, 241, "b"), (241, 292, "d"), (241, 292, "b"),
)


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs, kN."""
    return 0.5 * 10 ** (math.floor(math.log10(valeur_du_manuel)) - 2)


def _P_r_au_feu_en_kN(essence, classe, duree, b, d, L, axe):
    """P_r (kN) au feu calculée par le moteur, quatre faces exposées. Longueurs en mm, durée en min."""
    resistances = resistances_prevues(categorie_de_bois(b, d), essence, classe)
    # Pour un seul axe, l'autre est appuyé sur toute sa longueur (entraxe égal à la dimension) : il ne
    # change pas P_r de l'axe vérifié et ne fait pas refuser le calcul pour un élancement de plus de 50
    r = b6.verifier_compression_au_feu(
        b, d, L, b if axe == "d" else L, d if axe == "b" else L, resistances.f_c, resistances.E, duree, 2, 2,
    )
    symbole = {None: "P_r", "b": "P_{r(b)}", "d": "P_{r(d)}"}[axe]
    return r.etape(symbole).valeur / 1000  # N -> kN


def _cases_des_poteaux():
    """Toutes les cases : essence, classe, durée (min), b, d, L (mm), axe, P_r du manuel (kN) ou None."""
    for tableau in POTEAUX["tableaux"]:
        for ligne in tableau["lignes"]:
            L_en_m, *valeurs = ligne.split()
            for (b, d, axe), valeur in zip(COLONNES, valeurs, strict=True):
                L = round(float(L_en_m) * 1000)  # m -> mm
                yield (tableau["essence"], tableau["classe"], tableau["duree_min"], b, d, L, axe,
                       None if valeur == "-" else float(valeur))


def test_exemple_1_poteau_45_min():
    # p. 840 et 841 : Douglas-mélèze n° 1, 241 x 241 mm, L = 3500 mm, quatre côtés, 45 min
    r = b6.verifier_compression_au_feu(
        241, 241, 3500, 3500, 3500, 12.2, 10500, 45, 2, 2, compression_due_aux_charges_specifiees=280,
    )
    assert r.etape("x_{c,n}").valeur == pytest.approx(36)  # 0.80 mm/min x 45 min = 36 mm
    assert r.etape("A").valeur == pytest.approx(155 * 155)  # 241 mm - 2 x (36 mm + 7 mm) = 155 mm
    assert r.etape("F_c").valeur == pytest.approx(21.0, abs=0.05)  # MPa
    assert r.etape("C_{C(b)}").valeur == pytest.approx(22.6, abs=0.05)
    assert r.etape("K_{Zc(b)}").valeur == pytest.approx(1.07, abs=0.005)
    assert r.etape("K_{C(b)}").valeur == pytest.approx(0.59, abs=0.005)
    # L'exemple donne 319 kN avec des valeurs intermédiaires arrondies (1.07 et 0.59) ; le tableau de la
    # p. 852, sans ces arrondis, donne 317 kN pour le même poteau : c'est la valeur vérifiée ici
    assert r.etape("P_r").valeur / 1000 == pytest.approx(317, abs=0.5)
    assert r.verification.respecte  # 280 kN : degré de 45 min attribué (B.7)


def test_nombre_de_cases_transcrites():
    # Poteaux : 4 tableaux x 15 longueurs x 7 colonnes = 420 cases ; poutres : 15 + 13 + 3 + 3 = 34 sections
    assert len(list(_cases_des_poteaux())) == 420
    assert sum(len(lignes) for lignes in POUTRES["V_r"].values()) == 34


def test_tableaux_de_poteau():
    ecarts = []
    for *cas, attendue in _cases_des_poteaux():
        if attendue is None:
            # Case vide (note 2 du manuel) : C_C de la section effective de plus de 50, calcul refusé
            with pytest.raises(ValueError, match="ne doit pas dépasser 50"):
                _P_r_au_feu_en_kN(*cas)
            continue
        calculee = _P_r_au_feu_en_kN(*cas)
        if calculee != pytest.approx(attendue, abs=_tolerance_d_arrondi(attendue)):
            ecarts.append((*cas, attendue, round(calculee, 3)))
    assert ecarts == []


@pytest.mark.parametrize("classe", ["ss", "n1", "n2"])  # même V_r au manuel pour les trois classes
def test_tableau_de_poutre_cisaillement(classe):
    ecarts = []
    for essence, lignes in POUTRES["V_r"].items():
        for ligne in lignes:
            b, d, attendue = (float(x) for x in ligne.split())
            categorie = categorie_de_bois(b, d)
            K_Zv = art_6_4.K_Z(art_6_4.CISAILLEMENT_LONGITUDINAL, b, d, categorie)  # section d'origine (B.3.5)
            r = b6.verifier_cisaillement_au_feu(
                b, d, resistances_prevues(categorie, essence, classe).f_v, POUTRES["duree_min"], 2, 1, K_Zv=K_Zv,
            )
            calculee = r.etape("V_r").valeur / 1000  # N -> kN
            if calculee != pytest.approx(attendue, abs=_tolerance_d_arrondi(attendue)):
                ecarts.append((essence, b, d, attendue, round(calculee, 3)))
    assert ecarts == []
