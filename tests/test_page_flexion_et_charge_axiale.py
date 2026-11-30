"""
Page Bois de sciage, onglet Flexion et charge axiale combinées (6.5.9 et A.6.5.9, issue #124).

Charges et résistances reprises des autres onglets (décision 5) : M_f et M_r de l'onglet Moment de
flexion, P_f et P_r de l'onglet Compression parallèle, T_f et T_r de l'onglet Traction. P_r est vérifiée
par les tests de 6.5.5 : ici, elle est lue dans sa trace et l'équation de 6.5.9 est refaite à la main.

2x6 S-P-F n° 1/n° 2 (38 mm x 140 mm) : E_05 = 6500 MPa (tableau 6.4), K_SE = 1.00, K_T = 1.00 ;
L = 3000 mm, L_(b) = 1500 mm, L_(d) = 3000 mm, K_e = 1.0 ; P_f = 5 kN.
M_r (axe fort) = 0.9 x 11.8 MPa x 124 133.3 mm³ x 1.4 = 1 845 614 N·mm (tests/test_page_flexion.py).
"""

import math
from unittest import mock

import pytest

from moteur.commun import note_de_calcul
from tests.test_acces import _connecte

NOM = "Flexion et charge axiale combinées (6.5.9)"
# Axe fort : I = 38 mm x (140 mm)³ / 12 = 8 689 333.3 mm⁴ ; L_e = 1.0 x 3000 mm (L_(d))
# P_E = π² x 6500 MPa x 8 689 333.3 mm⁴ / (3000 mm)² = 61 937.6 N
P_E_AXE_FORT = math.pi**2 * 6500 * (38 * 140**3 / 12) / 3000**2
# Axe faible : I = 140 mm x (38 mm)³ / 12 = 640 173.3 mm⁴ ; L_e = 1.0 x 1500 mm (L_(b))
# P_E = π² x 6500 MPa x 640 173.3 mm⁴ / (1500 mm)² = 18 252.7 N
P_E_AXE_FAIBLE = math.pi**2 * 6500 * (140 * 38**3 / 12) / 1500**2
M_R_AXE_FORT = 0.9 * 11.8 * (38 * 140**2 / 6) * 1.4  # 1 845 614 N·mm
M_R_A_PLAT = 0.9 * 11.8 * (140 * 38**2 / 6) * 1.4  # 500 952 N·mm : 0.9 x 11.8 MPa x 33 693.3 mm³ x 1.4


def _page(M_f="1.0", P_f="5.0", T_f=None, traction=False, a_plat=False, annexe=False, delta_L=None,
          L_selon_b="1500 mm"):
    """Remplit les onglets Moment de flexion, Compression parallèle (et Traction), puis l'onglet 6.5.9."""
    with mock.patch.object(note_de_calcul, "produire_pdf", return_value=b"%PDF") as produire:
        at = _connecte("admin", "mot-admin")
        [t for t in at.text_input if t.key == "piece"][0].set_value("2x6").run()
        if a_plat:
            [t for t in at.toggle if t.key == "flex_a_plat"][0].set_value(True).run()
        for cle, texte in (("flex_mf", M_f), ("cpa_L", "3000 mm"), ("cpa_L_selon_b", L_selon_b),
                           ("cpa_L_selon_d", "3000 mm"), ("trac_tf", T_f)):
            if texte is not None:
                [n for n in at.text_input if n.key == cle][0].set_value(texte)
        at.run()
        if P_f is not None:
            [n for n in at.text_input if n.key == "cpa_pf"][0].set_value(P_f)
        if traction:
            [r for r in at.radio if r.key == "fca_charge_axiale"][0].set_value("Traction")
        at.run()
        if annexe:
            [t for t in at.toggle if t.key == "fca_annexe"][0].set_value(True).run()
            if delta_L is not None:
                [n for n in at.text_input if n.key == "fca_delta_L"][0].set_value(delta_L)
                at.run()
    assert not at.exception
    traces = {r[1].article: r[1] for r in produire.call_args.args[0]} if produire.call_args else {}
    return at, traces


def _messages(at):
    return [m.value for m in list(at.success) + list(at.error) + list(at.info)]


def test_charges_manquantes():
    at, _ = _page(M_f=None, P_f=None)
    assert any(m.startswith("Calculez d'abord") and "M_f" in m and "P_f" in m for m in _messages(at))


def test_compression_axe_fort():
    """(P_f / P_r)² + (M_f / M_r) [1 / (1 - P_f / P_E)], avec P_r lue dans la trace de 6.5.5."""
    _, traces = _page()
    P_r = traces["6.5.5"].etape("P_r").valeur
    attendu = (5000 / P_r) ** 2 + (1_000_000 / M_R_AXE_FORT) / (1 - 5000 / P_E_AXE_FORT)
    t = traces["6.5.9"]
    assert t.etape("P_E").valeur == pytest.approx(61_937.6, rel=1e-5)
    assert t.verification.ratio == pytest.approx(attendu, rel=1e-5)
    assert t.verification.respecte


def test_traction():
    """
    T_r = 34 234.2 N (tests/test_page_traction.py) ; T_f = 10 kN ; M_f = 1.0 kN·m :
    10 000 N / 34 234.2 N + 1 000 000 N·mm / 1 845 614 N·mm = 0.292106 + 0.541825 = 0.833931.
    """
    at, traces = _page(T_f="10 kN", traction=True)
    assert traces["6.5.9"].verification.ratio == pytest.approx(0.833931, rel=1e-4)
    assert "État limite respecté: 83.39%" in _messages(at)


def test_compression_a_plat():
    """Axe faible : P_E selon b (L_(b) = 1500 mm) et M_r à plat (onglet Moment de flexion)."""
    _, traces = _page(M_f="0.2", a_plat=True)
    P_r = traces["6.5.5"].etape("P_r").valeur
    attendu = (5000 / P_r) ** 2 + (200_000 / M_R_A_PLAT) / (1 - 5000 / P_E_AXE_FAIBLE)
    assert traces["6.5.9"].etape("P_E").valeur == pytest.approx(18_252.7, rel=1e-5)
    assert traces["6.5.9"].verification.ratio == pytest.approx(attendu, rel=1e-4)


def test_P_f_atteint_P_E():
    """
    À plat avec L_(b) = 1800 mm (C_C = 1800 mm / 38 mm = 47.4 <= 50) :
    P_E = 18 252.7 N x (1500 mm / 1800 mm)² = 12 675.5 N < P_f = 15 kN : non conforme, sans ratio.
    """
    at, traces = _page(M_f="0.2", P_f="15.0", a_plat=True, L_selon_b="1800 mm")
    assert traces["6.5.9"].verification.motif
    assert any("flambe" in m for m in _messages(at))


def test_annexe_A_6_5_9():
    """
    Δ_L = 10 mm : (P_f / P_r)² + [M_f + P_f Δ_L / (1 - P_f / P_E)] / M_r ; seul P_f Δ_L est amplifié.
    """
    at, _ = _page(annexe=True)
    assert any("Δ_L" in m or "Delta_L" in m for m in _messages(at))  # Δ_L pas encore entrée
    _, traces = _page(annexe=True, delta_L="10 mm")
    P_r = traces["6.5.5"].etape("P_r").valeur
    attendu = (5000 / P_r) ** 2 + (1_000_000 + 5000 * 10 / (1 - 5000 / P_E_AXE_FORT)) / M_R_AXE_FORT
    assert traces["A.6.5.9"].verification.ratio == pytest.approx(attendu, rel=1e-5)
