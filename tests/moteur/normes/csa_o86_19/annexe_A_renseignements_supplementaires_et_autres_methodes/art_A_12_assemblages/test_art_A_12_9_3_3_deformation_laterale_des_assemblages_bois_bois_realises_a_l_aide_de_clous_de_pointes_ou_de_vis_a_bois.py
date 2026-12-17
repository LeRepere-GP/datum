"""Tests de A.12.9.3.3 et du tableau A.23 (CSA O86:19, annexe A, p. 342). Valeurs lues dans le tableau
et calculées à la main."""

import pytest

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_12_assemblages.art_A_12_9_3_3_deformation_laterale_des_assemblages_bois_bois_realises_a_l_aide_de_clous_de_pointes_ou_de_vis_a_bois import (  # noqa: E501
    Delta,
    K_m,
)


@pytest.mark.parametrize(
    ("duree", "cloue_humide", "charge_humide", "attendu"),
    [
        # Tableau A.23, les 9 cases
        ("continue", False, False, 1.5),
        ("continue", True, False, 2.0),
        ("continue", True, True, 3.0),
        ("normale", False, False, 1.2),
        ("normale", True, False, 1.5),
        ("normale", True, True, 2.0),
        ("courte", False, False, 1.0),
        ("courte", True, False, 1.2),
        ("courte", True, True, 1.5),
    ],
)
def test_K_m_tableau_A_23(duree, cloue_humide, charge_humide, attendu):
    assert K_m(duree, cloue_humide, charge_humide) == attendu


def test_K_m_cloue_sec_charge_humide_refuse():
    with pytest.raises(ValueError, match="absent du tableau"):
        K_m("normale", cloue_a_l_etat_humide=False, charge_a_l_etat_humide=True)


def test_K_m_duree_inconnue():
    with pytest.raises(ValueError, match="durée"):
        K_m("permanente")


def test_Delta_au_seuil():
    # Clou de 3 po (d_F = 3.66 mm), n_u = 884.3 N (exemple de 12.9.3), P = n_u / 3 = 294.77 N, K_m = 1.0 :
    # (1/3)^1.7 = 0.15450 ; Delta = 0.5 x 3.66 mm x 1.0 x 0.15450 = 0.2827 mm
    assert Delta(3.66, 1.0, 884.3 / 3, 884.3) == pytest.approx(0.2827, abs=0.0001)


@pytest.mark.parametrize("n_u", [473.7, 884.3, 1000.0, 1234.5])
def test_Delta_seuil_exact_toujours_accepte(n_u):
    # P = n_u / 3 est permis (« non supérieures à n_u/3 ») ; 473.7 N : 3 x (473.7 / 3) > 473.7 en
    # virgule flottante, d'où la comparaison directe avec n_u / 3 dans Delta()
    # Delta = 0.5 x 3.66 mm x 1.0 x (1/3)^1.7 = 0.2827 mm, peu importe n_u
    assert Delta(3.66, 1.0, n_u / 3, n_u) == pytest.approx(0.2827, abs=0.0001)


def test_Delta_charge_normale_bois_humide():
    # K_m = 2.0, P = 200 N : 200 / 884.3 = 0.22617 ; 0.22617^1.7 = 0.079886
    # Delta = 0.5 x 3.66 mm x 2.0 x 0.079886 = 0.2924 mm
    assert Delta(3.66, 2.0, 200, 884.3) == pytest.approx(0.2924, abs=0.0001)


def test_Delta_au_dela_de_n_u_sur_3_refuse():
    with pytest.raises(ValueError, match="n_u / 3"):
        Delta(3.66, 1.0, 300, 884.3)  # 300 N > 884.3 N / 3 = 294.77 N


def test_Delta_valeur_nulle_refusee():
    with pytest.raises(ValueError, match="P doit"):
        Delta(3.66, 1.0, 0, 884.3)
