"""
Page Bois de sciage, onglet Compression oblique par rapport au fil (6.5.7, embrèvement, issue #122).

L'onglet, le Résumé et la note PDF affichent la même N_r (nouveau moteur seulement). Valeurs attendues
calculées à la main (CSA O86:19, 6.5.5.2.4, 6.5.6 et 6.5.7) pour une pièce principale 2x6 S-P-F
n° 1/n° 2 au sec : b = 38 mm, d = 140 mm, f_c = 11.5 MPa et f_cp = 5.3 MPa (tableau 6.4),
K_D = K_Sc = K_Scp = K_T = 1.00. K_H du tableau 6.12, compression parallèle (réponse de l'utilisateur,
2 décembre, PR #144) : 1.00 sans cas de système, 1.10 au cas 1, 1.00 pour plusieurs plis (« Poutres
composées »).
"""

import math
import re

from tests.test_acces import _connecte_2x6


def _page(piece="2x6", L="3000 mm", profondeur="30 mm", L_b="60 mm", theta=45.0, charge=None,
          conditions=False, cas_1=False):
    at = _connecte_2x6("admin", "mot-admin")
    if piece != "2x6":  # déjà entrée par _connecte_2x6()
        [t for t in at.text_input if t.key == "piece"][0].set_value(piece).run()
    if cas_1:
        # Cas 1 de 6.4.4.1 : K_H = 1.10 en compression parallèle (tableau 6.12)
        [c for c in at.checkbox if c.key == "coef_cas_1"][0].check().run()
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


def _onglet(at):
    """
    Onglet Compression oblique : N_r y est cherchée seulement, car l'onglet Clous affiche aussi un N_r
    (même symbole en 3.2 pour 6.5.7 et 12.9.3.1).
    """
    return next(t for t in at.tabs if t.label == "Compression oblique par rapport au fil")


def _N_r(at):
    """N_r affichée dans l'onglet, en kN."""
    m = next(m.value for m in _onglet(at).markdown if m.value.startswith("$N_r = "))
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
    # Résumé : la charge avec son symbole, P_f (3.2 ; retour de Gabriel, 11 déc. 2026), comme N_r
    assert "$P_f$ = 5.00 kN" in _ligne_du_resume(at)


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
    assert not [m for m in _onglet(at).markdown if m.value.startswith("$N_r = ")]
    assert any("pour calculer $N_r$" in m for m in _messages(at))
    assert "Non calculé" in _ligne_du_resume(at)


def test_entaille_trop_profonde_refusee():
    at = _page(profondeur="140 mm")  # = d : refusé par le moteur
    assert any("profondeur de l'entaille" in m for m in _messages(at))
    assert not [m for m in _onglet(at).markdown if m.value.startswith("$N_r = ")]


def test_K_H_du_cas_1():
    """
    Cas 1 : K_H = 1.10 (tableau 6.12, compression parallèle) dans F_c de P_r seulement ;
    P_r = 0.8 x 11.5 MPa x 1140 mm² x 1.17036 x 1.10 = 13 502.2 N ; Q_r = 9 667.2 N (sans K_H) ;
    θ = 45° : N_r = 2 x 13 502.2 N x 9 667.2 N / (13 502.2 N + 9 667.2 N) = 11 267.3 N -> 11.3 kN ;
    5 kN / 11.2673 kN = 44.38 %.
    """
    k_zc = 6.3 * (140 * 3000) ** -0.13
    p_r = 0.8 * 11.5 * 38 * 30 * k_zc * 1.10
    q_r = 0.8 * 5.3 * 38 * 60
    assert math.isclose(2 * p_r * q_r / (p_r + q_r), 11_267.3, rel_tol=1e-4)  # N
    at = _page(charge="5 kN", cas_1=True)
    assert _N_r(at) == 11.3  # kN
    assert any("44.38%" in m for m in _messages(at))
    assert any("$K_H = 1.1$" in m.value for m in at.markdown)


def test_plusieurs_plis_b_largeur_totale():
    """
    2-2x6 (réponse de l'utilisateur, 2 décembre, PR #144) : b = 2 x 38 mm = 76 mm (largeur totale,
    issue #95) ; K_H = 1.00 (« Poutres composées », tableau 6.12) ; K_Zcp = 1.00 (76 mm / 140 mm < 1) ;
    P_r = 0.8 x 11.5 MPa x (76 mm x 30 mm) x 1.17036 = 24 549.4 N ;
    Q_r = 0.8 x 5.3 MPa x (76 mm x 60 mm) = 19 334.4 N ;
    θ = 45° : N_r = 2 x 24 549.4 N x 19 334.4 N / (24 549.4 N + 19 334.4 N) = 21 632.0 N -> 21.6 kN ;
    5 kN / 21.632 kN = 23.11 %. La note sur l'assemblage des plis est affichée.
    """
    k_zc = 6.3 * (140 * 3000) ** -0.13
    p_r = 0.8 * 11.5 * 76 * 30 * k_zc
    q_r = 0.8 * 5.3 * 76 * 60
    assert math.isclose(2 * p_r * q_r / (p_r + q_r), 21_632.0, rel_tol=1e-4)  # N
    at = _page(piece="2 2x6", charge="5 kN")
    assert _N_r(at) == 21.6  # kN
    assert any("23.11%" in m for m in _messages(at))
    assert not any("un seul pli" in m for m in _messages(at))
    assert any("plusieurs plis" in c.value for c in at.caption)
