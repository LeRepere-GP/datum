"""
Validation de 6.5.3 (moment de flexion, CSA O86:19) et 6.5.4 (cisaillement) avec les tableaux de
sélection de solive « Bois de sciage (Résistance et rigidité) » du Manuel de calcul des charpentes en
bois 2021 (CWC), vol. 1, p. 48 (38 mm), 49 (64 mm) et 50 (89 mm).

Les valeurs attendues viennent du manuel : elles sont indépendantes du code de Datum (CLAUDE.md). Le
manuel porte « Do not distribute » : ses tableaux ne sont pas recopiés dans ce dépôt public. Leur
transcription (576 valeurs de M_r et de V_r) est dans le dépôt privé datum-retours
(references/cwc-manuel-de-calcul-2021/transcriptions/solives-bois-de-sciage-vol1-p48-50.json) et lue
par ces tests ; sans elle (ex. tests automatiques de GitHub), les tests des tableaux sont sautés. Les
contrôles à la main (quelques cases seulement) roulent toujours.

Conditions des tableaux du manuel (vol. 1, p. 41, « Liste de contrôle : Solives (Résistance et
rigidité) ») : durée normale (K_D = 1.0), milieu sec (K_S = 1.0), bois non traité (K_T = 1.0), sans
entaille (K_N = 1.0, A_n = A_g) et stabilité latérale assurée (K_L = 1.0). Deux colonnes :
    « Élément simple »          : K_H = 1.00 (aucun cas de 6.4.4) ;
    « Système de cas N° 2 »     : K_H = 1.40 (tableau 6.12, cas 2, bois classé visuellement).
Le calcul de Datum passe par toute la chaîne du moteur :
    f_b et f_v : tableau 6.4 (resistances_prevues(), 6.3) ;
    K_H        : tableau 6.12 (K_H(), 6.4.4) ;
    K_Zb, K_Zv : tableau 6.13 (K_Z(), 6.4.5) ;
    M_r        : phi F_b S K_Zb K_L, phi = 0.9 (verifier_flexion(), 6.5.3.1) ;
    V_r        : phi F_v (2 A_n / 3) K_Zv, phi = 0.9 (verifier_cisaillement(), 6.5.4.3).

Le manuel arrondit à 3 chiffres significatifs (M_r en kN·m, V_r en kN) : la tolérance est la moitié du
dernier chiffre affiché (ex. 1.27 kN·m : +/- 0.005 kN·m ; 0.768 kN·m : +/- 0.0005 kN·m ;
11.0 kN : +/- 0.05 kN).

La colonne E_s I (rigidité) n'est pas reprise : elle ne fait pas partie de 6.5.3 ni de 6.5.4. Les
tableaux du bois MSR (vol. 1, p. 51) ne sont pas repris non plus (autre validation).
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
    CISAILLEMENT_LONGITUDINAL,
    FLEXION,
    K_H,
    K_Z,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_3_resistance_au_moment_de_flexion import (  # noqa: E501
    verifier_flexion,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances.art_6_5_4_resistance_au_cisaillement import (  # noqa: E501
    verifier_cisaillement,
)

HAUTEURS = (89, 114, 140, 184, 235, 286)  # mm, grande face d des tableaux du manuel

# Codes des groupes d'essences de la base de données (tableau 6.4)
ESSENCES = {
    "Douglas-mélèze": "df",
    "Pruche-sapin": "hf",
    "É-P-S": "spf",
    "Nordiques": "ns",
}
# Classes des tableaux du manuel : Select Structural et N° 1/N° 2
CLASSES = {"SS": "ss", "N°1/N°2": "n1-n2"}

ELEMENT_SIMPLE = None  # aucun cas de 6.4.4 : K_H = 1.00
SYSTEME_CAS_2 = CAS_2  # tableau 6.12, cas 2, bois classé visuellement : K_H = 1.40


def _M_r_du_moteur_en_kN_m(essence: str, classe: str, b: float, d: float, cas: str | None) -> float:
    """
    M_r (kN·m) calculé par le moteur, aux conditions des tableaux du manuel.

    Le manuel suppose K_L = 1.0 (stabilité latérale assurée, liste de contrôle, point 5). Les supports
    latéraux sont donc choisis pour que K_L = 1 (les deux rives maintenues, 6.5.3.2.3 : d/b <= 9.0),
    ce qui couvre la solive la plus élancée des tableaux (38 x 286 mm : d/b = 7.53).
    L'assertion sur r.etape("K_L") ci-dessous s'assure que K_L vaut bien 1.
    """
    f_b = resistances_prevues("Lumber", essence, classe).f_b  # MPa
    r = verifier_flexion(
        b=b,
        d=d,
        f_b=f_b,
        K_H=K_H(FLEXION, cas),
        K_Zb=K_Z(FLEXION, b, d, "Lumber"),
        support_lateral_aux_appuis=True,
        rive_comprimee_maintenue=True,
        rive_tendue_maintenue=True,
    )
    assert r.etape("K_L").valeur == 1
    return r.etape("M_r").valeur / 1e6  # N·mm -> kN·m


def _V_r_du_moteur_en_kN(essence: str, classe: str, b: float, d: float, cas: str | None) -> float:
    """V_r (kN) calculé par le moteur, aux conditions des tableaux du manuel (sans entaille : d_n = 0)."""
    f_v = resistances_prevues("Lumber", essence, classe).f_v  # MPa
    r = verifier_cisaillement(
        b=b,
        d=d,
        f_v=f_v,
        K_H=K_H(CISAILLEMENT_LONGITUDINAL, cas),
        K_Zv=K_Z(CISAILLEMENT_LONGITUDINAL, b, d, "Lumber"),
    )
    return r.etape("V_r").valeur / 1000  # N -> kN


def _tolerance_d_arrondi(valeur_du_manuel: float) -> float:
    """
    Moitié du dernier chiffre d'une valeur arrondie à 3 chiffres significatifs (même unité).

    Ex. 0.768 kN·m : 0.0005 kN·m ; 1.27 kN·m : 0.005 kN·m ; 11.0 kN : 0.05 kN ; 109 kN : 0.5 kN.
    """
    exposant = math.floor(math.log10(abs(valeur_du_manuel)))
    return 0.5 * 10 ** (exposant - 2)


# Transcription des tableaux du manuel : dans le dépôt privé datum-retours, jamais ici (le manuel porte
# « Do not distribute », CLAUDE.md). Le chemin est donné par la variable d'environnement DATUM_RETOURS,
# sinon le dépôt est cherché à côté de datum (../datum-retours). Sans ce fichier (ex. tests automatiques
# de GitHub), les tests des tableaux sont sautés ; les contrôles à la main plus bas roulent toujours.
# Même façon de faire que la validation de 6.5.5.2 (test_art_6_5_5_validation_manuel_cwc.py, PR #158).
RACINE_DE_DATUM = Path(__file__).parents[6]  # dossier du dépôt datum
FICHIER_DES_TABLEAUX = (
    Path(os.environ.get("DATUM_RETOURS", RACINE_DE_DATUM.parent / "datum-retours"))
    / "references" / "cwc-manuel-de-calcul-2021" / "transcriptions"
    / "solives-bois-de-sciage-vol1-p48-50.json"
)
TABLEAUX_ABSENTS = not FICHIER_DES_TABLEAUX.is_file()
RAISON_DU_SAUT = f"Transcription du manuel CWC absente (dépôt privé datum-retours) : {FICHIER_DES_TABLEAUX}"


def _tableaux_du_manuel() -> list[dict]:
    """
    Tableaux transcrits du manuel (fichier JSON de datum-retours), ou liste vide si le fichier est absent.

    Chaque tableau : b (mm ; 38 mm à la p. 48, 64 mm à la p. 49, 89 mm à la p. 50), classe (« SS » ou
    « N°1/N°2 »), essence (nom de ESSENCES) et lignes, une par hauteur d de HAUTEURS :
    (M_r élément simple en kN·m, V_r élément simple en kN, M_r cas 2 en kN·m, V_r cas 2 en kN).
    """
    if TABLEAUX_ABSENTS:
        return []
    return json.loads(FICHIER_DES_TABLEAUX.read_text(encoding="utf-8"))["tableaux"]


# Indices des colonnes dans chaque ligne du manuel
M_R_SIMPLE, V_R_SIMPLE, M_R_CAS_2, V_R_CAS_2 = 0, 1, 2, 3

# Écarts du manuel (pas de la norme ni du moteur) : ces cases sont vérifiées à part, avec la valeur de
# la norme (voir test_ecart_du_manuel_nordiques_n1_n2_64_x_89). (classe, essence, b, d, colonne)
ECARTS_DU_MANUEL = {
    ("N°1/N°2", "Nordiques", 64, 89, M_R_SIMPLE),
    ("N°1/N°2", "Nordiques", 64, 89, M_R_CAS_2),
}


def _cas(indice: int, cas: str | None) -> list:
    """
    Cas de test d'une colonne du manuel : (essence, classe, b, d, cas de système, valeur du manuel).

    Les cases de ECARTS_DU_MANUEL sont exclues (vérifiées à part).
    """
    return [
        pytest.param(
            ESSENCES[essence], CLASSES[classe], b, d, cas, ligne[indice],
            id=f"{essence}-{classe}-{b}x{d}",
        )
        for tableau in _tableaux_du_manuel()
        for b, classe, essence in [(tableau["b"], tableau["classe"], tableau["essence"])]
        for d, ligne in zip(HAUTEURS, tableau["lignes"])
        if (classe, essence, b, d, indice) not in ECARTS_DU_MANUEL
    ]


@pytest.mark.skipif(TABLEAUX_ABSENTS, reason=RAISON_DU_SAUT)
def test_nombre_de_cases_transcrites():
    # 3 largeurs (38, 64 et 89 mm) x 2 classes x 4 groupes d'essences = 24 tableaux ;
    # 24 tableaux x 6 hauteurs x 4 colonnes = 576 cases
    tableaux = _tableaux_du_manuel()
    assert len(tableaux) == 24
    assert sum(len(ligne) for tableau in tableaux for ligne in tableau["lignes"]) == 576


@pytest.mark.skipif(TABLEAUX_ABSENTS, reason=RAISON_DU_SAUT)
@pytest.mark.parametrize("essence, classe, b, d, cas, M_r_du_manuel", _cas(M_R_SIMPLE, ELEMENT_SIMPLE))
def test_M_r_element_simple(essence, classe, b, d, cas, M_r_du_manuel):
    M_r = _M_r_du_moteur_en_kN_m(essence, classe, b, d, cas)
    assert M_r == pytest.approx(M_r_du_manuel, abs=_tolerance_d_arrondi(M_r_du_manuel))


@pytest.mark.skipif(TABLEAUX_ABSENTS, reason=RAISON_DU_SAUT)
@pytest.mark.parametrize("essence, classe, b, d, cas, M_r_du_manuel", _cas(M_R_CAS_2, SYSTEME_CAS_2))
def test_M_r_systeme_cas_2(essence, classe, b, d, cas, M_r_du_manuel):
    M_r = _M_r_du_moteur_en_kN_m(essence, classe, b, d, cas)
    assert M_r == pytest.approx(M_r_du_manuel, abs=_tolerance_d_arrondi(M_r_du_manuel))


@pytest.mark.skipif(TABLEAUX_ABSENTS, reason=RAISON_DU_SAUT)
@pytest.mark.parametrize("essence, classe, b, d, cas, V_r_du_manuel", _cas(V_R_SIMPLE, ELEMENT_SIMPLE))
def test_V_r_element_simple(essence, classe, b, d, cas, V_r_du_manuel):
    V_r = _V_r_du_moteur_en_kN(essence, classe, b, d, cas)
    assert V_r == pytest.approx(V_r_du_manuel, abs=_tolerance_d_arrondi(V_r_du_manuel))


@pytest.mark.skipif(TABLEAUX_ABSENTS, reason=RAISON_DU_SAUT)
@pytest.mark.parametrize("essence, classe, b, d, cas, V_r_du_manuel", _cas(V_R_CAS_2, SYSTEME_CAS_2))
def test_V_r_systeme_cas_2(essence, classe, b, d, cas, V_r_du_manuel):
    V_r = _V_r_du_moteur_en_kN(essence, classe, b, d, cas)
    assert V_r == pytest.approx(V_r_du_manuel, abs=_tolerance_d_arrondi(V_r_du_manuel))


def test_M_r_calcul_a_la_main():
    # Contrôle à la main d'une ligne du manuel, Douglas-mélèze Select Structural 38 x 89 mm :
    # f_b = 16.5 MPa (tableau 6.4), K_Zb = 1.7 (tableau 6.13, d = 89 mm, face étroite 38 mm),
    # S = 38 mm x (89 mm)² / 6 = 50 166.33 mm³,
    # M_r = 0.9 x 16.5 MPa x 50 166.33 mm³ x 1.7 x 1.0 = 1 266 449 N·mm = 1.27 kN·m
    # (manuel, p. 48 : 1.27 kN·m). Système de cas N° 2 : x 1.40 = 1.773 kN·m (manuel : 1.77 kN·m).
    assert _M_r_du_moteur_en_kN_m("df", "ss", 38, 89, ELEMENT_SIMPLE) == pytest.approx(1.2664491, rel=1e-6)
    assert _M_r_du_moteur_en_kN_m("df", "ss", 38, 89, SYSTEME_CAS_2) == pytest.approx(1.7730287, rel=1e-6)


def test_V_r_calcul_a_la_main():
    # Contrôle à la main, Douglas-mélèze Select Structural 38 x 89 mm :
    # f_v = 1.9 MPa (tableau 6.4), K_Zv = 1.7 (tableau 6.13), A_n = 38 mm x 89 mm = 3382 mm²,
    # V_r = 0.9 x 1.9 MPa x (2 x 3382 mm² / 3) x 1.7 = 6554.32 N = 6.55 kN (manuel, p. 48 : 6.55 kN).
    # Système de cas N° 2 : x 1.40 = 9176.04 N = 9.18 kN (manuel : 9.18 kN).
    assert _V_r_du_moteur_en_kN("df", "ss", 38, 89, ELEMENT_SIMPLE) == pytest.approx(6.554316, rel=1e-6)
    assert _V_r_du_moteur_en_kN("df", "ss", 38, 89, SYSTEME_CAS_2) == pytest.approx(9.1760424, rel=1e-6)


def test_ecart_du_manuel_nordiques_n1_n2_64_x_89():
    # Le manuel (p. 49) donne M_r = 0.980 kN·m (élément simple) et 1.30 kN·m (système de cas N° 2) pour
    # les Nordiques N° 1/N° 2, 64 x 89 mm. La norme donne :
    # f_b = 7.6 MPa (tableau 6.4, p. 51 de CSA O86:19), K_Zb = 1.7 (tableau 6.13, d = 89 mm),
    # S = 64 mm x (89 mm)² / 6 = 84 490.67 mm³,
    # M_r = 0.9 x 7.6 MPa x 84 490.67 mm³ x 1.7 = 982 457 N·mm = 0.982 kN·m (manuel : 0.980 kN·m) ;
    # cas 2 : x 1.40 = 1 375 440 N·mm = 1.38 kN·m (manuel : 1.30 kN·m).
    # Contrôles : la ligne 38 x 89 mm du manuel (0.583 kN·m) donne bien 0.583 x 64 mm / 38 mm = 0.982 kN·m ;
    # dans toutes les autres lignes, le cas 2 vaut 1.40 fois l'élément simple, mais 1.30 / 0.980 = 1.33.
    # Le moteur garde la valeur de la norme.
    assert _M_r_du_moteur_en_kN_m("ns", "n1-n2", 64, 89, ELEMENT_SIMPLE) == pytest.approx(0.98245747, rel=1e-6)
    assert _M_r_du_moteur_en_kN_m("ns", "n1-n2", 64, 89, SYSTEME_CAS_2) == pytest.approx(1.37544046, rel=1e-6)
