"""
Page Bois de sciage, onglet Moment de flexion (6.5.3), dont la flexion à plat (axe faible, issue #124).

Valeurs attendues calculées à la main (CSA O86:19, 6.5.3, p. 64 et 65) pour un 2x6 S-P-F n° 1/n° 2
(38 mm x 140 mm) : f_b = 11.8 MPa (tableau 6.4) ; K_Zb = 1.4 (tableau 6.13, grande face de 140 mm,
face étroite de 38 mm) ; K_D = 1.00, K_Sb = 1.00, K_T = 1.00, K_H = 1.00 (1 pli, sans système).
M_r = 0.9 x F_b x S x K_Zb x K_L.
"""

import re

from tests.test_acces import _connecte


def _page(piece="2x6", a_plat=False, M_f=None):
    at = _connecte("admin", "mot-admin")
    [t for t in at.text_input if t.key == "piece"][0].set_value(piece).run()
    if a_plat:
        [t for t in at.toggle if t.key == "flex_a_plat"][0].set_value(True).run()
    if M_f is not None:
        [n for n in at.text_input if n.key == "flex_mf"][0].set_value(M_f)
    at.run()
    assert not at.exception
    return at


def _M_r(at):
    """M_r affichée dans l'onglet (ex. « $M_r = \\text{1.85 kN·m (...)}$ ») : valeur en kN·m."""
    m = next(m.value for m in at.markdown if m.value.startswith("$M_r = "))
    return float(re.search(r"\\text\{([\d.]+) kN", m).group(1))


def _messages(at):
    return [m.value for m in list(at.success) + list(at.error) + list(at.info)]


def test_axe_fort():
    """
    S = 38 mm x (140 mm)² / 6 = 124 133.3 mm³ ; K_L = 1 (140 / 38 = 3.68 <= 4, support aux appuis) ;
    M_r = 0.9 x 11.8 MPa x 124 133.3 mm³ x 1.4 = 1 845 614 N·mm = 1.85 kN·m.
    """
    assert _M_r(_page()) == 1.85


def test_a_plat():
    """
    S = 140 mm x (38 mm)² / 6 = 33 693.3 mm³ ; K_L = 1 (6.5.3.2.1) ;
    M_r = 0.9 x 11.8 MPa x 33 693.3 mm³ x 1.4 = 500 952 N·mm = 0.501 kN·m ;
    M_f = 0.25 kN·m : 0.25 / 0.500952 = 49.90 %.
    """
    at = _page(a_plat=True, M_f="0.25 kN·m")
    assert _M_r(at) == 0.501
    assert "État limite respecté : 49.90%" in _messages(at)
    # Les supports latéraux ne sont pas offerts à plat
    assert not [t for t in at.toggle if t.label == "Support latéral aux appuis"]


def test_a_plat_element_compose_somme_des_plis():
    """
    2 plis de 2x6 à plat : chaque pli seul, avec K_H = 1.10 (tableau 6.12, flexion, « Poutres composées ») ;
    un pli : 0.9 x (11.8 MPa x 1.10 = 12.98 MPa) x 33 693.3 mm³ x 1.4 = 551 048 N·mm ;
    M_r = 2 x 551 048 N·mm = 1 102 095 N·mm = 1.10 kN·m.
    """
    at = _page(piece="2-2x6", a_plat=True)
    assert _M_r(at) == 1.10


def test_a_plat_poutres_et_longerons_sans_charges_sur_la_grande_face():
    """6x10 (poutres et longerons) à plat : il faut le f_b corrigé du tableau 6.6 (grande face)."""
    at = _page(piece="6x10", a_plat=True)
    assert any("Charges appliquées sur la grande face" in m for m in _messages(at))
    assert not [m for m in at.markdown if m.value.startswith("$M_r = ")]
    # Avec les charges sur la grande face : M_r est calculée
    [t for t in at.toggle if t.label == "Charges appliquées sur la grande face"][0].set_value(True).run()
    assert not at.exception
    assert _M_r(at) > 0


def test_poutre_entree_a_plat_12x6_corrigee_d_office():
    """
    12x6 (286 mm x 140 mm, poutres et longerons) : la charge est sur la face de 286 mm, la grande face, sans
    rien à cocher (décision de Gabriel, 29 déc. 2026) : f_b corrigé d'office (tableau 6.6, note *, p. 53).
    S-P-F n° 1 : f_b = 11.0 MPa x 0.77 = 8.47 MPa ; S = 286 mm x (140 mm)² / 6 = 934 267 mm³ ;
    K_Zb = 1.1 (tableau 6.13, grande face de 286 mm) ;
    M_r = 0.9 x 8.47 MPa x 934 267 mm³ x 1.1 = 7 834 111 N·mm = 7.83 kN·m (et non 10.2 kN·m).
    """
    at = _page(piece="12x6")
    assert not [t for t in at.toggle if t.key in ("materiau_charges_sur_la_grande_face", "flex_a_plat")]
    assert any("Pièce entrée à plat" in c.value for c in at.caption)
    assert _M_r(at) == 7.83


def test_piece_entree_a_plat_sans_bascule():
    """
    6x2 (140 mm x 38 mm) : calculé à plat directement, S = 140 mm x (38 mm)² / 6, donc M_r = 0.501 kN·m comme un
    2x6 « à plat » (test_a_plat). « Flexion à plat » n'est pas offerte, même si elle était activée pour la pièce
    d'avant : S = d b² / 6 serait celui de l'axe fort (1.85 kN·m, non conservateur).
    """
    assert _M_r(_page(piece="6x2")) == 0.501
    at = _page(piece="2x6", a_plat=True)
    for piece, M_r in (("6x2", 0.501), ("12x6", 7.83)):
        at.text_input(key="piece").set_value(piece).run()
        assert not at.exception
        assert not [t for t in at.toggle if t.key == "flex_a_plat"]
        assert _M_r(at) == M_r
    # Pièce de nouveau sur chant : la bascule revient avec son choix (désactivée : 1.85 kN·m, non conservateur)
    at.text_input(key="piece").set_value("2x6").run()
    assert at.toggle(key="flex_a_plat").value
    assert _M_r(at) == 0.501


def test_charges_sur_la_grande_face_gardees_apres_un_detour_a_plat():
    # 6x12 sur chant, puis 12x6 (bascule absente), puis 6x12 : le choix de f_b corrigé (tableau 6.6) est gardé
    cle = "materiau_charges_sur_la_grande_face"
    at = _page(piece="6x12")
    at.toggle(key=cle).set_value(True).run()
    M_r = _M_r(at)
    at.text_input(key="piece").set_value("12x6").run()
    assert not [t for t in at.toggle if t.key == cle]
    at.text_input(key="piece").set_value("6x12").run()
    assert at.toggle(key=cle).value
    assert _M_r(at) == M_r


def test_section_carree_a_plat_permise():
    # 4x4 : aucune face n'est plus grande que l'autre, aucune ambiguïté
    assert _M_r(_page(piece="4x4", a_plat=True)) == _M_r(_page(piece="4x4"))
