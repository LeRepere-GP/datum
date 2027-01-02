"""
Page Assemblages, onglet Tire-fond (12.6, issue #61) : résultat affiché d'emblée, proposition, refus et figures.

Valeurs à la main, page à l'ouverture : plaque d'acier de 6 mm (f_u = 450 MPa), 6x6 S-P-F (G = 0.42), 4 tire-fond de
1/2 x 5 po, pointe de 7.9 mm, K_D = K_SF = 1.0, 2 par file et 2 files donc J_G = 1.0.
- t_2 = 127 - 6 - 7.9 = 113.1 mm > 8 d_F = 101.6 mm : J_PL = 1.0.
- f_2 = 50 x 0.42 x (1 - 0.127) = 18.33 MPa ; f_1 = 3.0 x (0.8 / 0.6) x 450 = 1800 MPa.
- Valeur f), la plus faible : p_u = 1800 x 12.7² x racine(2/3 x 18.33 / 1818.3 x 310 / 1800) = 9878 N ;
  P_r = 0.6 x 9878 x 4 = 23.7 kN.
- Arrachement : y_w = 59 x 12.7^0.82 x 0.42^1.77 = 102.2 N/mm ; filet de 127 / 2 + 12.7 = 76.2 mm, moins la pointe :
  L_t = 68.3 mm ; P_rw = 0.6 x 102.2 x 68.3 x 4 = 16.7 kN.
"""

import re

import pytest

from tests.test_page_vis import _lignes
from tests.test_page_vis import _page as _page_des_attaches

P_R_A_LA_MAIN = 23.7  # kN


def _page(at=None, **valeurs):
    return _page_des_attaches(at, attache="tirefond", **valeurs)


def _onglet(at):
    return next(t for t in at.tabs if t.label == "Tire-fond")


def _kN(at, symbole):
    texte = next(m.value for m in _onglet(at).markdown if m.value.startswith(f"${symbole} = "))
    return float(re.search(r"\\text\{([\d.]+) kN", texte).group(1))


def _nombre(at):
    return tuple(int(next(n for n in at.number_input if n.key == cle).placeholder.split(" : ")[1])
                 for cle in ("tirefond_par_file", "tirefond_files"))


def _champ(at, cle):
    return next(c for c in [*at.text_input, *at.selectbox] if c.key == cle)


def _erreurs(at):
    return " ".join(e.value for e in _onglet(at).error)


def test_resultat_deja_affiche_a_l_ouverture():
    at = _page()
    assert _kN(at, "P_r") == pytest.approx(P_R_A_LA_MAIN, rel=0.005)
    assert _nombre(at) == (2, 2)
    assert "Charge manquante" in _lignes(at, "12.6.5")[0]
    assert not _lignes(at, "12.6.6")  # arrachement pas demandé
    assert not _erreurs(at)


def test_arrachement():
    at = _page(tirefond_arrachement=True)
    assert _kN(at, "P_{rw}") == pytest.approx(16.7, rel=0.005)
    assert "16.7 kN" in _lignes(at, "12.6.6")[0]


def test_symbole_de_la_resistance_selon_l_angle():
    at = _page(tirefond_angle=90)
    Q_r = _kN(at, "Q_r")
    at = _page(at, tirefond_angle=45)
    # 12.6.5.1.1 (Hankinson) à 45° : N_r = 2 P_r Q_r / (P_r + Q_r)
    assert _kN(at, "N_r") == pytest.approx(2 * P_R_A_LA_MAIN * Q_r / (P_R_A_LA_MAIN + Q_r), rel=0.01)
    assert not any(c.key == "tirefond_sens" for c in _page(at, tirefond_angle=90).button_group)


def test_nombre_propose_selon_les_deux_charges():
    # P_r d'un tire-fond = 23.7 / 4 = 5.9 kN : 2 pour 10 kN. Arrachement : 16.7 / 4 = 4.2 kN chacun, 3 pour 12 kN
    at = _page(tirefond_nf="10 kN")
    assert _nombre(at)[0] * _nombre(at)[1] == 2
    at = _page(at, tirefond_arrachement=True, tirefond_pfw="12 kN")
    assert _nombre(at)[0] * _nombre(at)[1] == 3
    assert all("Conforme" in _lignes(at, article)[0] for article in ("12.6.5", "12.6.6"))
    assert any("pas d'équation d'interaction" in w.value for w in _onglet(at).warning)


def test_nombre_entre_a_la_main_respecte():
    at = _page(tirefond_nf="60 kN", tirefond_par_file=2, tirefond_files=2)
    assert "Non conforme" in _lignes(at, "12.6.5")[0]


def test_aucune_disposition_ne_suffit():
    at = _page(tirefond_nf="900 kN")
    assert "Aucune disposition essayée ne suffit" in _erreurs(at)
    assert "Non conforme" in _lignes(at, "12.6.5")[0]


@pytest.mark.parametrize("angle", [0, 45, 90])
def test_bois_sur_bois(angle):
    at = _page(tirefond_assemblage="Bois sur bois", tirefond_angle=angle, tirefond_arrachement=True)
    assert not _erreurs(at)
    assert _lignes(at, "12.6.5") and _lignes(at, "12.6.6")


def test_arrachement_refuse_jamais_ignore():
    """Rondelle trop mince (12.2.2.4.3) : l'arrachement est refusé avec sa raison et la charge latérale reste donnée."""
    at = _page(tirefond_assemblage="Bois sur bois", tirefond_arrachement=True, tirefond_epaisseur_rondelle="5 mm")
    assert "Arrachement (12.6.6) : calcul refusé. 12.2.2.4.3" in _erreurs(at)
    assert "Non calculé" in _lignes(at, "12.6.6")[0]
    assert _kN(at, "P_r") > 0


def test_lateral_refuse_arrachement_donne():
    """3 po traverse la plaque et pénètre de 62.3 mm < 5 d_F = 63.5 mm : 12.6.3.3 vise la charge latérale seulement."""
    at = _page(tirefond_longueur="3 po (76 mm)", tirefond_arrachement=True, tirefond_pfw="5 kN")
    assert "Résistance latérale (12.6.5) : calcul refusé. 12.6.3.3" in _erreurs(at)
    assert "Conforme" in _lignes(at, "12.6.6")[0] and "Non calculé" in _lignes(at, "12.6.5")[0]


@pytest.mark.parametrize("entrees, message", [
    (dict(tirefond_principal_piece="2-2x6"), "un seul pli"),
    (dict(tirefond_principal_piece="abc"), "abc"),
    (dict(tirefond_longueur="Autre longueur", tirefond_longueur_entree="5 mm"), "pointe effilée"),
    (dict(tirefond_principal_piece="2x6"), "12.6.3.3"),
    (dict(tirefond_assemblage="Bois sur bois", tirefond_lateral_piece="1x6", tirefond_angle=90), "12.6.4.1"),
])
def test_entrees_refusees(entrees, message):
    at = _page(**entrees)
    assert message in _erreurs(at) + " ".join(e.value for e in at.error)
    assert "Non calculé" in _lignes(at, "12.6.5")[0]


def test_longueur_manquante_et_dimension_illisible():
    at = _page(tirefond_longueur="Autre longueur")
    assert any("Entrez la longueur" in i.value for i in at.info)
    at = _page(at, tirefond_longueur="Proposée", tirefond_S_P="abc")
    assert any("Corrigez l'entrée" in i.value for i in at.info)


def test_bois_incise_sous_la_rondelle():
    """Q_r sous les rondelles gouverne avec un gros filet ; K_T = 0.75 (tableau 6.11) la réduit d'autant."""
    at = _page(tirefond_assemblage="Bois sur bois", tirefond_arrachement=True, tirefond_rondelle="35 mm",
               tirefond_epaisseur_rondelle="4 mm", tirefond_par_file=2, tirefond_files=2)
    sans = _kN(at, "Q_r")
    # 0.8 x 5.3 x 4 x pi / 4 x (35² - 12.7²) = 14 170 N
    assert sans == pytest.approx(14.17, rel=0.005)
    assert _kN(_page(at, tirefond_bois_incise=True), "Q_r") == pytest.approx(0.75 * sans, rel=0.005)


def test_plus_de_deux_par_file_largeur_de_la_plaque():
    # Plaque de 6 x 100 mm : A_m / A_s = 19 600 / 600 = 32.7, hors du tableau 12.3, donc refusé
    at = _page(tirefond_par_file=3, tirefond_files=1)
    assert "pas de J_G" in _erreurs(at)
    at = _page(at, tirefond_t_plaque_acier_doux="18 mm")  # 19 600 / 1800 = 10.9 : J_G = 0.94
    assert not _erreurs(at)
    assert _kN(at, "P_r") == pytest.approx(16.7, rel=0.005)  # 23.7 x 3 / 4 x 0.94
    assert any("Largeur de la plaque d'acier" in c.value for c in at.caption)
    at = _page(at, tirefond_largeur_plaque="10 mm")
    assert "assez large" in _erreurs(at)


def test_pointe_plus_longue_que_les_tire_fond():
    at = _page(tirefond_pointe="400 mm")
    assert "12.6.3.1" in _erreurs(at)


def test_rondelles_qui_ne_se_chevauchent_pas_en_lateral():
    """Rondelle proposée de 65 mm : S_P et S_Q proposés d'au moins 65 mm, même sans arrachement (12.2.2.4.1)."""
    def chevauchement(at):
        return any("rondelles se chevauchent" in w.value for w in _onglet(at).warning)

    at = _page(tirefond_assemblage="Bois sur bois")
    assert all("65" in _champ(at, f"tirefond_{s}").placeholder for s in ("S_P", "S_Q"))
    assert not chevauchement(at)
    assert chevauchement(_page(at, tirefond_S_Q="40 mm"))


def test_rondelle_a_entrer_sous_un_demi_pouce():
    """Le tableau 12.4 commence à 1/2 po : aucune rondelle par défaut, qui gonflerait Q_r."""
    quart = next(nom for nom in _champ(_page(), "tirefond_diametre").options if nom.startswith("1/4"))
    at = _page(tirefond_assemblage="Bois sur bois", tirefond_diametre=quart, tirefond_arrachement=True)
    assert any("Entrez le diamètre de la rondelle" in i.value for i in at.info)
    at = _page(at, tirefond_rondelle="19 mm", tirefond_par_file=1, tirefond_files=1)
    # 0.8 x 5.3 x pi / 4 x (19² - 6.35²) = 1068 N
    assert _kN(at, "Q_r") == pytest.approx(1.07, abs=0.01)


def test_plaque_par_defaut_assez_large_pour_trois_files():
    """5/8 po à 90° : S_Q = 3 d_F = 47.6 mm ; 3 files : 2 x 47.6 + 3 x 15.9 = 143 mm, donc 150 mm et non 100 mm."""
    cinq_huitiemes = next(nom for nom in _champ(_page(), "tirefond_diametre").options if nom.startswith("5/8"))
    at = _page(tirefond_diametre=cinq_huitiemes, tirefond_angle=90, tirefond_principal_piece="8x10",
               tirefond_par_file=3, tirefond_files=3, tirefond_t_plaque_acier_doux="18 mm")
    assert "assez large" not in _erreurs(at)
    assert any("Largeur de la plaque d'acier : 150 mm" in c.value for c in at.caption)


def test_note_du_nombre_propose_sans_la_charge_refusee():
    at = _page(tirefond_assemblage="Bois sur bois", tirefond_nf="2 kN", tirefond_arrachement=True, tirefond_pfw="5 kN",
               tirefond_epaisseur_rondelle="5 mm")
    assert "calcul refusé" in _erreurs(at)
    textes = " ".join(e.value for k in ("markdown", "caption", "warning") for e in getattr(at, k))
    assert "pas d'équation d'interaction" not in textes and "P_fw, avec ces espacements" not in textes


def test_arrachement_dans_une_piece_trop_mince_pour_la_charge_laterale():
    """
    1/2 po dans 38 mm < 5 d_F : latéral refusé (12.6.3.3), arrachement donné avec 3 po. Filet de 38.1 + 12.7 = 50.8 mm,
    de 25.4 à 76.2 mm sous la tête, donc dans tout le bois (6 à 44 mm) à partir de 25.4 mm : L_t = 44 - 25.4 = 18.6 mm.
    P_rw d'un tire-fond = 0.6 x 102.2 x 18.6 = 1.14 kN.
    """
    at = _page(tirefond_principal_piece="2x6", tirefond_arrachement=True, tirefond_par_file=1, tirefond_files=1)
    assert "12.6.3.3" in _erreurs(at)
    assert _kN(at, "P_{rw}") == pytest.approx(1.14, rel=0.01)
