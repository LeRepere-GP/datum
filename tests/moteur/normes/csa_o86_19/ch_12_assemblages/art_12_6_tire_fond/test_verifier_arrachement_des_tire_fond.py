"""
Vérification de l'arrachement des tire-fond avec trace (CSA O86:19, 12.6.6, p. 216 ; rondelles, 12.2.2.4.3, p. 177).

Les valeurs attendues sont calculées à la main (calcul en commentaire) ou viennent du manuel CWC 2021, vol. 1.
"""

import json
import math
from pathlib import Path

import pytest

from moteur.commun.registre import calcul
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_3_profondeur_de_penetration_des_tire_fond as penetration,
    art_12_6_6_resistance_a_l_arrachement as art,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
CWC = json.loads((RACINE / "tests/donnees/cwc/tire-fond-arrachement-vol1-p494-499.json").read_text(encoding="utf-8"))
D_F = (6.35, 9.525, 12.7, 15.875, 19.05)  # mm : 1/4, 3/8, 1/2, 5/8 et 3/4 po

RONDELLE = art.Rondelle(dimension_exterieure=50, epaisseur=5)
BOIS = art.ElementLateralEnBois(epaisseur=38, hauteur=140, f_cp=5.3)


def verifier(**changements):
    """Cas de base : 2 tire-fond de 1/2 x 6 po (152,4 mm), plaque d'acier de 6 mm sur une pièce É-P-S de 140 x 140 mm."""
    entrees = {
        "d_F": 12.7, "longueur_du_tire_fond": 152.4, "longueur_filetee": 88.9, "longueur_de_la_pointe": 7.9,
        "element_lateral": art.PlaqueDAcier(6), "epaisseur_de_l_element_principal": 140,
        "hauteur_de_l_element_principal": 140, "essence": penetration.EPINETTE_PIN_SAPIN, "G": 0.42,
        "nombre_d_attaches_par_file": 2, "nombre_de_files": 1, "S_P": 100,
    }
    return art.verifier_resistance_a_l_arrachement(**(entrees | changements))


def en_bois(**changements):
    return verifier(**({"element_lateral": BOIS, "rondelle": RONDELLE} | changements))


def test_plaque_d_acier():
    r = verifier(P_fw=9)
    # Filet : de 152,4 - 88,9 = 63,5 mm à 152,4 - 7,9 = 144,5 mm, tout dans le bois (6 à 146 mm) : 81,0 mm
    assert r.etape("L_t").valeur == pytest.approx(81.0)
    # 59 x 12,7^0,82 x 0,42^1,77 = 102,1 N/mm ; 0,6 x 102,1 x 81,0 mm x 2 = 9926 N
    assert r.etape("P_{rw}").valeur == pytest.approx(9926, rel=1e-3)
    assert r.verification.symbole_charge == "P_{fw}"
    assert r.verification.symbole_resistance == "P_{rw}"
    assert r.verification.ratio == pytest.approx(9 / 9.926, rel=1e-3)
    assert r.verification.respecte
    assert any("12.6.4.2" in note for note in r.notes)
    assert calcul("csa_o86_19", "12.6.6").fonction is art.verifier_resistance_a_l_arrachement


def test_sans_charge_et_ratio_de_1():
    r = verifier()
    assert r.verification is None
    assert verifier(P_fw=r.etape("P_{rw}").valeur / 1000).verification.respecte
    assert not verifier(P_fw=r.etape("P_{rw}").valeur / 1000 * 1.001).verification.respecte


def test_penetration_limitee():
    # Filet de 190 mm, sans la pointe : 250 - 200 = 50 mm à 242,1 mm, soit 192,1 mm ; maximum É-P-S : 11 x 12,7 = 139,7 mm
    long = {"longueur_du_tire_fond": 250, "longueur_filetee": 200, "epaisseur_de_l_element_principal": 300}
    assert verifier(**long).etape("L_t").valeur == pytest.approx(139.7)
    # Douglas-mélèze : 9 x 12,7 = 114,3 mm
    assert verifier(**long, essence=penetration.SAPIN_DE_DOUGLAS_MELEZE).etape("L_t").valeur == pytest.approx(114.3)


def test_tire_fond_qui_ressort():
    # Élément principal de 89 mm : le filet compte de 63,5 mm à 6 + 89 = 95 mm, soit 31,5 mm
    assert verifier(epaisseur_de_l_element_principal=89).etape("L_t").valeur == pytest.approx(31.5)


@pytest.mark.parametrize(
    ("changements", "K_SF"),
    [  # bois vert, milieu sec (tableau 12.1, p. 175) : A = 1,00 ; B à 90° = 0,40 ; C = 0,40
        ({}, 1.00),  # plaque d'acier, une file : A
        ({"nombre_de_files": 2, "S_Q": 60}, 0.40),  # plaque d'acier, deux files : C
        ({"element_lateral": BOIS, "rondelle": RONDELLE}, 0.40),  # bois, une file : B, 90°
        ({"position": art.BOIS_DE_BOUT, "nombre_d_attaches_par_file": 1}, 1.00),  # un seul en bout : A
        ({"position": art.BOIS_DE_BOUT, "nombre_d_attaches_par_file": 1, "element_lateral": BOIS,
          "rondelle": RONDELLE}, 1.00),  # un seul en bout, bois : B à 0°
        ({"position": art.BOIS_DE_BOUT}, 0.40),  # deux en bout : aucune file parallèle au fil, C
    ],
)
def test_K_SF_du_detail_reel(changements, K_SF):
    sec, vert = verifier(**changements), verifier(**changements, bois_vert_a_la_fabrication=True)
    assert vert.etape("P_{rw}").valeur == pytest.approx(K_SF * sec.etape("P_{rw}").valeur)
    # Milieu humide : 0,67 x pour A, 0,27 au lieu de 0,40 pour B à 90° et C
    humide = verifier(**changements, bois_vert_a_la_fabrication=True, milieu_humide=True)
    assert humide.etape("P_{rw}").valeur == pytest.approx({1.00: 0.67, 0.40: 0.27}[K_SF] * sec.etape("P_{rw}").valeur)


def test_bois_de_bout():
    face = verifier(epaisseur_de_l_element_principal=1000)
    bout = verifier(epaisseur_de_l_element_principal=1000, position=art.BOIS_DE_BOUT)
    assert bout.etape("P_{rw}").valeur == pytest.approx(0.75 * face.etape("P_{rw}").valeur)
    assert any("devrait être évitée" in note for note in bout.notes)


def test_rondelle_qui_gouverne():
    r = en_bois(P_fw=10, rondelle=art.Rondelle(35, 3.5))
    # Filet : max(63,5 ; 38 + 3,5) = 63,5 à 144,5 mm : 81,0 mm, P_rw = 9926 N comme avec la plaque d'acier
    assert r.etape("P_{rw}").valeur == pytest.approx(9926, rel=1e-3)
    # A_b = 2 x pi/4 x (35² - 12,7²) = 1670,9 mm² ; Q_r = 0,8 x 5,3 MPa x 1670,9 mm² = 7084 N
    assert r.etape("A_b").valeur == pytest.approx(1670.9, abs=0.1)
    assert r.etape("Q_r").valeur == pytest.approx(7084, abs=1)
    assert r.verification.symbole_resistance == "Q_r"
    assert r.verification.resistance == pytest.approx(7.084, abs=0.001)


def test_rondelle_plus_resistante_et_coefficients():
    r = en_bois(P_fw=5)
    # A_b = 2 x pi/4 x (50² - 12,7²) = 3673,6 mm² ; Q_r = 0,8 x 5,3 x 3673,6 = 15 576 N > P_rw = 9926 N
    assert r.etape("Q_r").valeur == pytest.approx(15576, abs=2)
    assert r.verification.symbole_resistance == "P_{rw}"
    # K_D = 1,15, K_Scp = 0,67 (tableau 6.10) et K_T = 0,85 (tableau 6.11, incisé, milieu humide)
    traite = art.ElementLateralEnBois(38, 140, 5.3, K_T=0.85)
    humide = en_bois(element_lateral=traite, K_D=1.15, milieu_humide=True)
    assert humide.etape("Q_r").valeur == pytest.approx(15576 * 1.15 * 0.67 * 0.85, abs=2)


def test_surface_et_epaisseur_de_la_rondelle():
    # Plaquette carrée de 65 mm : 65² - pi/4 x 12,7² = 4225 - 126,7 = 4098,3 mm²
    carree = art.Rondelle(65, 6.5, carree=True)
    assert art.surface_d_appui_de_la_rondelle(carree, 12.7) == pytest.approx(4098.3, abs=0.1)
    assert en_bois(rondelle=carree).etape("A_b").valeur == pytest.approx(2 * 4098.3, abs=0.2)
    assert art.epaisseur_minimale_de_la_rondelle(65) == 6.5
    with pytest.raises(ValueError, match="1/10"):
        en_bois(rondelle=art.Rondelle(65, 6.4))


def test_trois_quarts_de_po_dans_38_mm():
    r = en_bois(d_F=19.05)
    assert any("38 mm est acceptée" in note for note in r.notes)
    with pytest.raises(ValueError, match="12.6.4.1"):
        en_bois(d_F=19.05, element_lateral=art.ElementLateralEnBois(37, 140, 5.3))


@pytest.mark.parametrize(
    ("changements", "message"),
    [
        ({"element_lateral": BOIS}, "12.2.2.4.1"),  # bois sans rondelle
        ({"element_lateral": BOIS, "rondelle": art.Rondelle(12, 5)}, "plus large"),
        ({"nombre_de_files": 2}, "S_Q"),
        ({"nombre_de_files": 2, "S_Q": 0}, "plus grand que 0"),
        ({"nombre_de_files": 2, "S_Q": 126}, "12.6.2.4"),  # plaque d'acier : 125 mm au plus
        ({"nombre_de_files": 2, "S_Q": 130}, "dépassent la hauteur de l'élément principal"),  # 130 + 12,7 mm > 140 mm
        ({"nombre_de_files": 3, "S_Q": 40, "hauteur_de_l_element_principal": 100}, "75"),  # 38,1 mm de trous sur 100 mm
        ({"S_P": None}, "S_P"),
        ({"rondelle": art.Rondelle(65, 2)}, "1/10"),  # rondelle trop mince, aussi sur une plaque d'acier
        ({"rondelle": art.Rondelle(10, 2)}, "plus large"),
        ({"position": art.BOIS_DE_BOUT, "S_P": 126}, "12.6.2.4"),  # en bout, tout espacement est perpendiculaire au fil
        ({"element_lateral": BOIS, "rondelle": art.Rondelle(101, 11)}, "chevauchent"),  # S_P = 100 mm
        ({"element_lateral": BOIS, "rondelle": RONDELLE, "nombre_de_files": 2, "S_Q": 49}, "chevauchent"),
        ({"element_lateral": BOIS, "rondelle": art.Rondelle(141, 15), "S_P": 200}, "rondelles de 141 mm dépassent"),
        ({"nombre_d_attaches_par_file": 1.5}, "entier"),
        ({"nombre_d_attaches_par_file": 0}, "entier"),
        ({"essence": "Chêne"}, "12.6.3.2"),  # essence plus dense : aucune profondeur maximale
        ({"position": art.RIVE_DU_CLT}, "non couvert"),
        ({"longueur_du_tire_fond": 300, "longueur_filetee": 100}, "aucune partie filetée"),  # filet de 200 mm à 292 mm
        ({"longueur_filetee": 5}, "pointe"),
        ({"d_F": 0}, "plus grand que 0"),
        ({"G": -1}, "plus grand que 0"),
        ({"element_lateral": art.PlaqueDAcier(0)}, "plus grand que 0"),
        ({"element_lateral": art.ElementLateralEnBois(38, 140, 0), "rondelle": RONDELLE}, "f_cp"),
    ],
)
def test_refus(changements, message):
    with pytest.raises(ValueError, match=message):
        verifier(**changements)


def test_place_exacte_des_rondelles():
    # S_P = 100 mm et rondelles de 100 mm : elles se touchent sans se chevaucher ; 2 files à 90 mm : 90 + 50 = 140 mm
    assert en_bois(rondelle=art.Rondelle(100, 10)).etape("A_b").valeur > 0
    assert en_bois(nombre_de_files=2, S_Q=90).etape("A_b").valeur > 0
    with pytest.raises(ValueError, match="dépassent la hauteur de l'élément latéral"):
        en_bois(nombre_de_files=2, S_Q=91)


def test_element_lateral_en_travers():
    """Fil de l'élément latéral perpendiculaire aux files : sa section est coupée par les tire-fond d'une file."""
    def travers(hauteur, n):
        lateral = art.ElementLateralEnBois(38, hauteur, 5.3, fil_perpendiculaire_aux_files=True)
        return en_bois(element_lateral=lateral, nombre_d_attaches_par_file=n, S_P=50)

    # 2 trous de 12,7 mm dans 140 mm : 1 - 25,4 / 140 = 0,819 ; en long, 1 trou : 1 - 12,7 / 140 = 0,909
    nette = [e.valeur for e in travers(140, 2).etapes if e.article == "5.3.8.2"]
    assert nette[0] == pytest.approx(0.819, abs=0.001)
    assert [e.valeur for e in en_bois().etapes if e.article == "5.3.8.2"][0] == pytest.approx(0.909, abs=0.001)
    # 4 trous dans 200 mm : 1 - 50,8 / 200 = 0,746 < 0,75
    with pytest.raises(ValueError, match="75"):
        travers(200, 4)


@pytest.mark.parametrize("essence", CWC["penetration_maximale_mm"])
def test_manuel_cwc_penetration_maximale(essence):
    for d_F, attendue in zip(D_F, CWC["penetration_maximale_mm"][essence], strict=True):
        assert abs(penetration.profondeur_maximale_de_penetration(d_F, essence) - attendue) <= 0.51


def test_manuel_cwc_exemple_1():
    """Quatre tire-fond de 3/8 x 4 po suffisent pour 16 kN ; le manuel arrondit P'_rw à 64,0 N/mm."""
    exemple = CWC["exemple_1"]
    longueur = 4 * 25.4  # mm
    r = verifier(
        d_F=9.525, longueur_du_tire_fond=longueur, longueur_filetee=min(longueur / 2 + 12.7, 152),
        longueur_de_la_pointe=CWC["pointe_mm"][1], element_lateral=art.PlaqueDAcier(6.4),
        epaisseur_de_l_element_principal=300, hauteur_de_l_element_principal=130,
        essence=penetration.SAPIN_DE_DOUGLAS_MELEZE, G=0.49, nombre_de_files=2, S_Q=80, K_D=1.15,
        P_fw=exemple["charge_kN"],
    )
    par_mm = art.PHI * r.etape("y_w").valeur
    assert par_mm == pytest.approx(exemple["P_rw_par_mm_N"], rel=0.01)
    assert 16_000 / (par_mm * 4 * 1.15) == pytest.approx(exemple["L_t_requise_mm"], rel=0.01)
    assert r.etape("L_t").valeur > exemple["L_t_requise_mm"]
    assert math.isclose(r.verification.charge, 16)
    assert r.verification.respecte
