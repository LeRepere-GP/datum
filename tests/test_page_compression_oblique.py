"""
Page Bois de sciage, onglet Compression oblique par rapport au fil (6.5.7, embrèvement, issue #122).

L'onglet, le Résumé et la note PDF affichent la même N_r (nouveau moteur seulement). Valeurs attendues
calculées à la main (CSA O86:19, 6.5.5.2.4, 6.5.6 et 6.5.7) pour une pièce principale 2x6 S-P-F
n° 1/n° 2 au sec : b = 38 mm, d = 140 mm, f_c = 11.5 MPa et f_cp = 5.3 MPa (tableau 6.4),
K_D = K_Sc = K_Scp = K_T = 1.00, K_H = 1.00 (conservateur, question de la PR).
"""

import math
import re

from tests.test_acces import _connecte


def _page(piece="2x6", L="3000 mm", profondeur="30 mm", L_b="60 mm", theta=45.0, charge=None,
          conditions=False):
    at = _connecte("admin", "mot-admin")
    if piece != "2x6":
        [t for t in at.text_input if t.key == "piece"][0].set_value(piece).run()
    if conditions:
        for cle in ("cob_loin_de_l_extremite", "cob_hors_fortes_contraintes"):
            [c for c in at.checkbox if c.key == cle][0].check().run()
    for cle, texte in (("cob_L", L), ("cob_profondeur", profondeur), ("cob_L_b", L_b), ("cob_charge", charge)):
        if texte is not None:
            [n for n in at.text_input if n.key == cle][0].set_value(texte)
    if theta is not None:
        [n for n in at.number_input if n.key == "cob_theta"][0].set_value(theta)
    at.run()
    assert not at.exception
    return at


def _N_r(at):
    """N_r affichée dans l'onglet, en kN."""
    m = next(m.value for m in at.markdown if m.value.startswith("$N_r = "))
    return float(re.search(r"\\text\{([\d.]+) kN", m).group(1))


def _ligne_du_resume(at):
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    return next(l for l in tableau.splitlines() if "6.5.7" in l)


def _messages(at):
    return [m.value for m in list(at.success) + list(at.error) + list(at.info)]


def test_cas_typique_theta_45():
    """
    K_Zc = 6.3 x (140 mm x 3000 mm)^-0.13 = 1.17054 (plus grande dimension d = 140 mm) ;
    P_r = 0.8 x 11.5 MPa x (38 mm x 30 mm) x 1.17054 = 12 276.6 N ;
    Q_r = 0.8 x 5.3 MPa x (38 mm x 60 mm) x K_B 1.00 x K_Zcp 1.00 = 9 667.2 N ;
    θ = 45° : sin² = cos² = 0.5, N_r = 2 P_r Q_r / (P_r + Q_r) = 10 816.7 N -> 10.8 kN.
    """
    k_zc = 6.3 * (140 * 3000) ** -0.13
    p_r = 0.8 * 11.5 * 38 * 30 * k_zc
    q_r = 0.8 * 5.3 * 38 * 60
    assert math.isclose(2 * p_r * q_r / (p_r + q_r), 10_816.7, rel_tol=1e-4)  # N
    at = _page(charge="5 kN")
    assert _N_r(at) == 10.8  # kN
    # 5 kN / 10.8167 kN = 46.23 %
    assert any("46.23%" in m for m in _messages(at))
    assert "46.23 %" in _ligne_du_resume(at)


def test_theta_90_egale_Q_r():
    # θ = 90° : N_r = Q_r = 9 667.2 N -> 9.67 kN
    assert _N_r(_page(theta=90.0)) == 9.67


def test_conditions_de_K_B():
    """
    Conditions a) et b) de 6.5.6.5 : K_B = (60 mm + 9.525 mm) / 60 mm = 1.15875 (tableau 6.16 :
    L_b = 60 mm, K_B = 1.16 ; formule de la note du tableau) ;
    Q_r = 9 667.2 N x 1.15875 = 11 201.9 N ; N_r = 2 x 12 276.6 x 11 201.9 / (12 276.6 + 11 201.9)
    = 11 714.9 N -> 11.7 kN.
    """
    assert _N_r(_page(conditions=True)) == 11.7


def test_champs_manquants():
    at = _page(L_b=None)
    assert not [m for m in at.markdown if m.value.startswith("$N_r = ")]
    assert any("pour calculer $N_r$" in m for m in _messages(at))
    assert "Non calculé" in _ligne_du_resume(at)


def test_entaille_trop_profonde_refusee():
    at = _page(profondeur="140 mm")  # = d : refusé par le moteur
    assert any("profondeur de l'entaille" in m for m in _messages(at))
    assert not [m for m in at.markdown if m.value.startswith("$N_r = ")]


def test_plusieurs_plis_non_calcules():
    at = _page(piece="2 2x6")
    assert any("un seul pli" in m for m in _messages(at))
    assert not [m for m in at.markdown if m.value.startswith("$N_r = ")]
