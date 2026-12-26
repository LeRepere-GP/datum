"""
Validation de 12.4.4.2 à 12.4.4.6 avec le manuel CWC 2021 (vol. 1, p. 454, notes p. 456) : 180 valeurs.

Boulons A307 de 1/2 po, une plaque d'acier A36 de 6 mm sur un élément É-P-S en traction parallèle au fil. La
plaque et le bois sont deux éléments latéraux (cisaillement simple) : K_ls = 0,65 pour le bois.
"""

import json
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_2_exigences import (  # noqa: E501
    P_r,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_3_resistance_a_la_rupture_ductile import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2,
    K_sp,
    N_r,
    f_i_acier,
    f_iP,
    modes_de_rupture,
    phi_acier,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_4_resistance_au_cisaillement_de_file import (  # noqa: E501
    K_ls,
    PR_ij,
    PR_ri,
    a_cri,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_5_resistance_au_dechirement_de_groupe import (  # noqa: E501
    PG_ri,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_7_resistance_au_fendage import (  # noqa: E501
    QS_i,
    QS_ri,
    d_e,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_8_resistance_a_la_traction_parallele_au_fil import (  # noqa: E501
    F_t,
    T_r,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
FICHIER = RACINE / "tests" / "donnees" / "cwc" / "boulons-paralleles-bois-sur-plaque-d-acier-vol1-p454.json"
DONNEES = json.loads(FICHIER.read_text(encoding="utf-8"))

D_F = 12.7  # mm, boulon de 1/2 po
TROU = D_F + 2  # mm, note 4 de la p. 456
# (f_v, f_t) É-P-S, MPa : tableau 6.4, n° 1/n° 2 (38 et 89 mm) ; tableau 6.7, poteaux n° 2 (140 mm)
F_V_ET_F_T = {38: (1.5, 5.5), 89: (1.5, 5.5), 140: (1.2, 2.6)}
# K_Zt, tableau 6.13 : (t, d) -> valeur
K_ZT = {89: 1.5, 140: 1.3, 184: 1.2, 191: 1.2, 235: 1.1}
# Espacement des files, mm : 1 1/2, 2 1/2 et 3 1/2 po. Le « 63 » des lignes à 3 files est 125 / 2 = 62.5 mm :
# 12.4.3.4 (p. 199) limite à 125 mm la distance entre les files extérieures d'une même plaque d'acier. Déduit
# des valeurs du tableau : 63.5 mm donnerait jusqu'à 1.5% de trop, 62.5 mm les redonne toutes.
S_Q_MM = {38: 38.1, 63: 62.5, 64: 63.5, 89: 88.9}

CAS = [
    (t, d, n_R, S_Q, n_c, espacement_po, case)
    for t, d, n_R, S_Q, deux, trois in DONNEES["lignes"]
    for n_c, cases in ((2, deux), (3, trois))
    for espacement_po, case in zip(DONNEES["espacements_po"], cases, strict=True)
]


def test_nombre_de_cas():
    assert len(CAS) == 180


@pytest.mark.parametrize(("t", "d", "n_R", "S_Q", "n_c", "espacement_po", "case"), CAS)
def test_P_r_du_manuel(t, d, n_R, S_Q, n_c, espacement_po, case):
    f_v, f_t = F_V_ET_F_T[t]
    espacement = espacement_po * 25.4  # mm : a_L = S_P

    # Rupture ductile : plaque de 6 mm = élément 1, bois = élément 2
    acier = f_i_acier(K_sp(ACIER_DOUX_CSA_S16), phi_acier(ACIER_DOUX_CSA_S16), 400)
    modes = modes_de_rupture(2, D_F, 6, t, acier, f_iP(0.42, D_F), F_Y_ASTM_A307_ET_SAE_J429_NUANCE_2)
    resistances = {mode: N_r(valeur, n_s=1, n_F=n_c * n_R) for mode, valeur in modes.items()}

    # Ruptures fragiles
    file = PR_ij(f_v, K_ls(element_interieur=False), t, n_c, a_cri(espacement, espacement))
    resistances["R"] = PR_ri([file] * n_R)
    groupe = None
    if n_R > 1:
        aire = ((n_R - 1) * S_Q_MM[S_Q] - (n_R - 1) * TROU) * t  # deux demi-trous aux files extérieures
        groupe = resistances["G"] = PG_ri(file, file, f_t, aire)
    resistances["T"] = T_r(F_t(f_t), t * (d - n_R * TROU), K_ZT[d])

    attendue, mode_attendu = float(case[:-1]), case[-1]
    gouverne = min(resistances, key=resistances.get)
    assert gouverne == mode_attendu
    assert resistances[gouverne] / 1000 == pytest.approx(attendue, rel=0.006)
    if mode_attendu in "RGT":
        assert P_r(resistances["R"], groupe, resistances["T"]) == resistances[gouverne]


# --- 12.4.4.7 Fendage : tableau 7.9 du manuel (vol. 1, p. 483)

FENDAGE = json.loads((FICHIER.parent / "fendage-bois-de-sciage-vol1-p483.json").read_text(encoding="utf-8"))
# e_P est arrondi au mm dans le tableau : 1.5 d_F pour les 5 diamètres, sinon mi-hauteur
E_P_EXACT = {19: 19.05, 24: 23.8125, 29: 28.575, 33: 33.3375, 38: 38.1}


def test_nombre_de_valeurs_du_fendage():
    assert len(FENDAGE["lignes"]) == 48


@pytest.mark.parametrize(("d", "e_P", "attendue"), FENDAGE["lignes"])
def test_fendage_du_manuel(d, e_P, attendue):
    e_P_exact = E_P_EXACT.get(e_P, d / 2)
    par_mm = QS_ri(QS_i(1, d_e(d, e_P_exact), d)) / 1000  # kN pour t = 1 mm
    assert par_mm == pytest.approx(attendue, abs=0.0011)  # 3 décimales au manuel
