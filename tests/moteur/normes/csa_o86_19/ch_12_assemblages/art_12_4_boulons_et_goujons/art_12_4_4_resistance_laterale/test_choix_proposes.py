"""Tests des choix proposés de 12.4.4.2 : classes de bois, élément au complet et disposition des boulons."""

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale import (
    art_12_4_4_2_exigences as art,
)


def _classe(t, d, essence, nom, categorie=None):
    return next(c for c in art.classes_de_bois(t, d, essence)
                if c.classe == nom and categorie in (None, c.categorie))


@pytest.mark.parametrize("t, d, categories", [
    (38, 140, {"Lumber", "MSR", "MEL"}), (38, 89, {"Lumber", "Light", "MSR", "MEL"}), (89, 89, {"Lumber", "Light"}),
    (140, 140, {"Post"}), (140, 241, {"Beam"}),
])
def test_classes_selon_les_dimensions(t, d, categories):
    assert {c.categorie for c in art.classes_de_bois(t, d, "spf")} == categories


def test_element_du_tableau_6_4():
    # É-P-S n° 1/n° 2 (tableau 6.4) : f_v = 1.5 MPa, f_t = 5.5 MPa ; G = 0.42 ; 38 x 140 mm : K_Zt = 1.3 (tableau 6.13)
    e = art.element_en_bois_de_sciage(38, 140, "spf", _classe(38, 140, "spf", "n1-n2"), 0, 63.5)
    assert (e.f_v, e.f_t, e.G, e.K_Zt, e.K_Sv, e.K_St, e.K_H) == (1.5, 5.5, 0.42, 1.3, 1, 1, 1)
    # Milieu humide, 89 mm ou moins (tableau 6.10) : K_Sv = 0.96 et K_St = 0.84
    e = art.element_en_bois_de_sciage(38, 140, "spf", _classe(38, 140, "spf", "n1-n2"), 0, 63.5, milieu_humide=True)
    assert (e.K_Sv, e.K_St) == (0.96, 0.84)


def test_element_msr():
    # f_v du tableau 6.4 selon l'essence ; K_Zt = 1.00 (6.4.5.3) ; pruche-sapin : G du bois classé visuellement
    classe = _classe(38, 140, "hf", "2400-2.0", "MSR")  # E = 13 800 MPa
    e = art.element_en_bois_de_sciage(38, 140, "hf", classe, 0, 63.5)
    assert (e.f_v, e.G, e.K_Zt, e.categorie) == (1.6, 0.46, 1, "MSR")
    assert art.element_en_bois_de_sciage(38, 140, "spf", classe, 0, 63.5).G == 0.50


class _Trace:
    """Trace factice : ratio = N_f / résistance."""

    def __init__(self, ratio):
        self.verification = type("V", (), {"ratio": ratio, "respecte": ratio <= 1})()


def _verifier(resistances, N_f=10):
    def verifier(n_c, n_R):
        if (n_c, n_R) not in resistances:
            raise ValueError("refusé")
        return _Trace(N_f / resistances[n_c, n_R])
    return verifier


def test_disposition_le_moins_de_boulons_puis_la_plus_resistante():
    resistances = {(1, 1): 4, (2, 1): 10, (1, 2): 12, (2, 2): 50}
    assert art.disposition_proposee(_verifier(resistances), 10)[:2] == (1, 2)
    # Exactement au seuil : ratio de 1.00 accepté
    assert art.disposition_proposee(_verifier({(1, 1): 10, (2, 2): 50}), 10)[:2] == (1, 1)


def test_disposition_ajouter_un_boulon_peut_nuire():
    # 3 boulons moins résistants que 2 : aucune ne suffit, la plus résistante est gardée
    choix = art.disposition_proposee(_verifier({(2, 1): 8, (3, 1): 7}), 10)
    assert choix[:2] == (2, 1) and not choix[2].verification.respecte


def test_disposition_nombres_entres_respectes_et_aucune_permise():
    resistances = {(3, 1): 5, (3, 2): 20, (1, 1): 99}
    assert art.disposition_proposee(_verifier(resistances), 10, nombre_d_attaches_par_file=3)[:2] == (3, 2)
    assert art.disposition_proposee(_verifier({}), 10) is None
    assert art.disposition_proposee(_verifier({}), None) is None


@pytest.mark.parametrize("permises, attendue", [
    ({(2, 2), (1, 1)}, (2, 2)), ({(3, 1), (1, 2), (1, 1)}, (1, 2)), ({(1, 1)}, (1, 1)),
])
def test_disposition_sans_charge(permises, attendue):
    assert art.disposition_proposee(_verifier(dict.fromkeys(permises, 1)), None)[:2] == attendue


@pytest.mark.parametrize("humide, t, K_T", [(False, 38, 0.75), (True, 89, 0.85), (False, 140, 1.0)])
def test_K_T_du_bois_incise_sur_les_ruptures_fragiles(humide, t, K_T):
    """Tableau 6.11 : PR, PG et TN multipliées par K_T dans chaque élément ; N_r inchangée."""
    def trace(incise):
        classe = art.classes_de_bois(t, 184, "spf")[1]
        e = art.element_en_bois_de_sciage(t, 184, "spf", classe, 0, 63.5, True, humide, incise, incise)
        return e, art.verifier_bois_sur_bois(3, e, e, 12.7, 2, 2, 50.8, 38.1, milieu_humide=humide, bois_traite=incise)

    element, incise = trace(True)
    _, ordinaire = trace(False)
    assert element.K_T == K_T
    for symbole in ("PR_{r1}", "PG_{r1}", "TN_{r1}", "PR_{r2}", "PG_{r2}", "TN_{r2}"):
        assert incise.etape(symbole).valeur == pytest.approx(K_T * ordinaire.etape(symbole).valeur)
    assert incise.etape("N_r").valeur == ordinaire.etape("N_r").valeur
    assert any("Bois incisé" in n for n in incise.notes) == (K_T != 1)


def test_K_T_reduit_sans_bois_traite_refuse():
    e = art.element_en_bois_de_sciage(38, 184, "spf", art.classes_de_bois(38, 184, "spf")[1], 0, 63.5,
                                      traite=True, incise=True)
    with pytest.raises(ValueError, match="6.4.3.1"):
        art.verifier_bois_sur_bois(3, e, e, 12.7, 2, 2, 50.8, 38.1)
