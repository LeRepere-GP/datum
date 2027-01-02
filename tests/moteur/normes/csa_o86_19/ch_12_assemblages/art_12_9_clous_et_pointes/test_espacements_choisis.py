"""
Espacements choisis par l'utilisateur dans la disposition (12.9.2.1, tableau 12.25 ; Gabriel, 2 janv. 2027).

Valeurs calculées à la main avec d_F = 4 mm en É-P-S : S_P = 16 x 4 = 64 mm, S_Q = 8 x 4 = 32 mm, a = 12 x 4 = 48 mm,
e = 4 x 4 = 16 mm.
"""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois import art_12_11_3_resistance_laterale as art_12_11_3
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art,
)

EPS = art.ESSENCES_EPS_ET_NORDIQUES


def test_sans_choix_rien_ne_change():
    for n_F in range(1, 20):
        assert art.disposition_des_clous(n_F, 140, 4, EPS, 300) == art.disposition_des_clous(n_F, 140, 4, EPS, 300, {})


def test_s_q_choisi():
    """140 mm : (140 - 2 x 16) / 50 = 2.16, donc 3 rangées au plus ; 4 clous : 2 rangées de 2."""
    d = art.disposition_des_clous(4, 140, 4, EPS, espacements_choisis={"S_Q": 50})
    assert (d.rangees_maximales, d.rangees, d.clous_par_rangee) == (3, 2, 2)
    assert d.espacements == {"S_P": 64, "S_Q": 50, "a": 48, "e": 45}  # e = (140 - 50) / 2
    assert d.longueur_minimale == 2 * 48 + 64


def test_e_choisi_ajuste_s_q():
    """e = 20 mm : 1 + plancher(100 / 32) = 4 rangées ; 4 clous : 4 rangées de 1, S_Q = (140 - 40) / 3 = 33.3 mm."""
    d = art.disposition_des_clous(4, 140, 4, EPS, espacements_choisis={"e": 20})
    assert d.rangees == 4 and d.distance_de_rive == pytest.approx(20)
    assert d.espacements["S_Q"] == pytest.approx(100 / 3)


def test_a_choisie_ajuste_s_p_dans_le_chevauchement():
    """8 clous, 4 rangées de 2 dans 300 mm : a = 60 mm, donc S_P = 300 - 2 x 60 = 180 mm."""
    d = art.disposition_des_clous(8, 140, 4, EPS, 300, {"a": 60})
    assert d.clous_par_rangee == 2 and d.espacements["S_P"] == 180 and d.espacements["a"] == 60


def test_chevauchement_plus_long_que_necessaire():
    """Groupe centré dans 300 mm : a réelle = (300 - 64) / 2 = 118 mm."""
    assert art.disposition_des_clous(8, 140, 4, EPS, 300).espacements["a"] == 118


def test_s_p_choisi_a_90_degres():
    """235 mm : (235 - 32) / 100 = 2.03, donc 3 lignes au plus ; 4 clous en 2 x 2 ; rive = (235 - 100) / 2 = 67.5 mm > a."""
    d = art.disposition_des_clous_a_angle(4, 140, 235, 90, 4, EPS, {"S_P": 100})
    assert (d.clous_par_rangee_maximal, d.rangees, d.clous_par_rangee, d.depassement) == (3, 2, 2, 0)
    assert d.espacements == {"S_Q": 32, "e": 54, "lignes": 100, "e_continu": 67.5, "a": 67.5}


def test_e_choisi_dans_chaque_piece_a_90_degres():
    """e = 30 mm dans les deux pièces : S_Q = 140 - 60 = 80 mm, S_P = 235 - 60 = 175 mm ; dépassement = 48 - 30 = 18 mm."""
    d = art.disposition_des_clous_a_angle(4, 140, 235, 90, 4, EPS, {"e": 30, "e_continu": 30})
    assert d.espacements == pytest.approx({"S_Q": 80, "e": 30, "lignes": 175, "e_continu": 30, "a": 48})
    assert d.depassement == pytest.approx(18)


def test_e_choisi_dans_une_seule_piece():
    """e = 30 mm dans l'élément incliné seulement : S_Q = 80 mm ; l'élément continu garde S_P = 64 mm, rive de 85.5 mm."""
    d = art.disposition_des_clous_a_angle(4, 140, 235, 90, 4, EPS, {"e": 30})
    assert d.espacements == {"S_Q": 80, "e": 30, "lignes": 64, "e_continu": 85.5, "a": 85.5}


def test_sans_depassement_la_rive_respecte_a():
    """
    140 x 140 mm à 90° : a = 48 mm > e = 16 mm, donc la rive de l'élément continu a au moins 48 mm et
    1 + plancher((140 - 96) / 64) = 1 ligne. Avec dépassement : 1 + plancher((140 - 32) / 64) = 2 lignes.
    Dans la largeur de l'élément incliné : 1 + plancher((140 - 32) / 32) = 4 rangées, donc 4 clous au plus.
    """
    avec = art.disposition_des_clous_a_angle(4, 140, 140, 90, 4, EPS)
    sans = art.disposition_des_clous_a_angle(4, 140, 140, 90, 4, EPS, sans_depassement=True)
    assert (avec.clous_par_rangee_maximal, avec.depassement) == (2, 48 - (140 - 64) / 2)
    assert (sans.clous_par_rangee_maximal, sans.nombre_maximal, sans.depassement) == (1, 4, 0)
    assert sans.possible and not art.disposition_des_clous_a_angle(5, 140, 140, 90, 4, EPS, sans_depassement=True).possible
    # Cas limite : 2 x 48 + 64 = 160 mm, juste assez pour 2 lignes
    assert [art.disposition_des_clous_a_angle(4, 140, largeur, 90, 4, EPS, sans_depassement=True).clous_par_rangee_maximal
            for largeur in (159.9, 160)] == [1, 2]


def test_sans_depassement_a_45_degres():
    """a le long du fil : a sin 45° = 33.9 mm > e = 16 mm ; 1 + plancher((140 - 67.9) / 64) = 2 lignes."""
    d = art.disposition_des_clous_a_angle(4, 140, 140, 45, 4, EPS, sans_depassement=True)
    assert d.clous_par_rangee_maximal == 2 and d.depassement == 0
    assert d.espacements["a"] == pytest.approx(38 * 2 ** 0.5)  # rive de (140 - 64) / 2 = 38 mm, le long du fil : 53.7 mm >= a


def test_sans_depassement_petit_angle():
    """a sin(angle) < e : e gouverne. 10° : 48 x sin 10° = 8.3 mm < 16 mm, même nombre de lignes qu'avec dépassement."""
    avec, sans = (art.disposition_des_clous_a_angle(4, 140, 140, 10, 4, EPS, sans_depassement=s) for s in (False, True))
    assert sans.clous_par_rangee_maximal == avec.clous_par_rangee_maximal == 4


@pytest.mark.parametrize("angle", [5, 30, 31, 60, 90])
@pytest.mark.parametrize("n_F", range(1, 9))
def test_sans_depassement_respecte_toujours_le_tableau(angle, n_F):
    d = art.disposition_des_clous_a_angle(n_F, 140, 235, angle, 4, EPS, sans_depassement=True)
    if d.possible:
        assert d.depassement == 0 and d.espacements["a"] >= 48 - 1e-9 and d.espacements["e_continu"] >= 16 - 1e-9


def test_a_choisie_sans_depassement():
    """a = e de l'autre pièce = 60 mm : S_P = 235 - 120 = 115 mm."""
    d = art.disposition_des_clous_a_angle(4, 140, 235, 90, 4, EPS, {"a": 60}, sans_depassement=True)
    assert d.espacements == pytest.approx({"S_Q": 32, "e": 54, "lignes": 115, "e_continu": 60, "a": 60})


def test_espacements_trop_petits():
    assert art.espacements_trop_petits(4, EPS, {"e": 16, "e_continu": 15}) == {"e_continu": 16}
    assert art.espacements_trop_petits(4, EPS, {"S_P": 64, "S_Q": 31.9, "a": 50}) == {"S_Q": 32}
    assert art.espacements_trop_petits(4, EPS, None) == {}


@pytest.mark.parametrize("choisis", [{"S_P": 0}, {"a": -1}, {"S_R": 50}])
def test_espacements_refuses(choisis):
    with pytest.raises(ValueError):
        art.espacements_retenus(4, EPS, choisis)


VIS = dict(calibre=10, longueur_de_la_vis=76.2, nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38,
           epaisseur_de_l_element_principal=38, G=0.42, n_F=4, categorie_d_essences=EPS, N_f=3)


@pytest.mark.parametrize("angle", [0, 90])
def test_vis_resistance_inchangee(angle):
    entrees = VIS | dict(largeur_de_la_face=140, angle_entre_les_pieces=angle)
    sans = art_12_11_3.verifier_resistance_laterale(**entrees)
    avec = art_12_11_3.verifier_resistance_laterale(**entrees, espacements_choisis={"S_P": 90, "a": 70})
    petit = art_12_11_3.verifier_resistance_laterale(**entrees, espacements_choisis={"S_P": 60})
    assert sans.etape("N_r").valeur == avec.etape("N_r").valeur == petit.etape("N_r").valeur
    assert art_12_11_3.les_vis_entrent(avec) and not art_12_11_3.les_vis_entrent(petit)
    if not angle:  # 2 rangées de 2 : 2 x 70 + 90 = 230 mm
        longueur = next(e for e in avec.etapes if e.description.startswith("Longueur de chevauchement minimale"))
        assert longueur.valeur == 230


def test_vis_sans_depassement():
    """Même N_r ; la trace n'a plus de dépassement et la rive de la formule est max(e ; a sin(angle))."""
    entrees = VIS | dict(largeur_de_la_face=140, angle_entre_les_pieces=90)
    avec = art_12_11_3.verifier_resistance_laterale(**entrees)
    sans = art_12_11_3.verifier_resistance_laterale(**entrees, sans_depassement=True)
    assert sans.etape("N_r").valeur == avec.etape("N_r").valeur
    assert any(e.description.startswith("Dépassement") for e in avec.etapes)
    assert not any(e.description.startswith("Dépassement") for e in sans.etapes)
    assert any(r"\max(e ; a" in e.formule for e in sans.etapes)
    # d_F = 4.83 mm : a = 58 mm ; une ligne de 4 rangées au plus (140 - 2 x 19.3 = 101 mm ; 101 / 38.6 = 2.6 : 3 rangées)
    assert art_12_11_3.les_vis_entrent(avec) and not art_12_11_3.les_vis_entrent(sans)


def test_vis_sans_disposition_refusee():
    with pytest.raises(ValueError, match="disposition sur la face"):
        art_12_11_3.verifier_resistance_laterale(**VIS, espacements_choisis={"S_P": 90})
