"""
Page Bois de sciage, onglet Compression parallèle au fil : élément simple (6.5.5.2), calculé par le
nouveau moteur seulement (étape 7 de la feuille de route, ARCHITECTURE.md, section 14).
"""

from unittest import mock

from tests.test_acces import _connecte
from tests.test_page_compression_composee import _element_compose, _p_r


def test_element_simple_P_r_et_verification():
    # 2x6 S-P-F n° 1/n° 2 sec (tableau 6.4 : f_c = 11.5 MPa, E_05 = 6500 MPa), b = 38 mm, d = 140 mm,
    # L = 3000 mm, L_(b) = 1500 mm, L_(d) = 3000 mm, K_e = 1, K_D = K_H = K_Sc = K_T = K_SE = 1.
    # Calcul à la main (tests du moteur, test_art_6_5_5_...) :
    # selon b : C_C = 1500 mm / 38 mm = 39.474 ; K_Zc = 1.3 (plafond) ; K_C = 0.19834
    #   P_r(b) = 0.8 x 11.5 MPa x 5320 mm² x 1.3 x 0.19834 = 12 620 N -> gouverne
    # selon d : P_r(d) = 0.8 x 11.5 MPa x 5320 mm² x 1.1704 x 0.63206 = 36 206 N
    # P_r = 12 620 N = 12.6 kN (3 chiffres significatifs) ; 5 kN / 12.62 kN = 39.62 %
    at = _element_compose(_connecte("admin", "mot-admin"), 1)
    assert not at.exception
    assert _p_r(at) == ["$P_r = 12.6 kN$"]
    assert any(s.value == "État limite respecté: 39.62%" for s in at.success)
    # « Voir plus » : détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
    for article in ("6.5.5.1 ", "6.5.5.2.2 ", "6.5.5.2.4 ", "6.5.5.2.5 ", "6.5.5.2.1 "):
        assert any(m.value.startswith(article) for m in at.markdown), article


def test_element_simple_sans_charge():
    # Sans P_f : P_r affichée, sans ratio
    at = _connecte("admin", "mot-admin")
    [t for t in at.text_input if t.key == "piece"][0].set_value("1 2x6").run()
    [n for n in at.text_input if n.key == "cpa_L"][0].set_value("3000 mm")
    [n for n in at.text_input if n.key == "cpa_L_selon_b"][0].set_value("1500 mm")
    [n for n in at.text_input if n.key == "cpa_L_selon_d"][0].set_value("3000 mm")
    at.run()
    assert not at.exception
    assert _p_r(at) == ["$P_r = 12.6 kN$"]
    assert any(i.value == "Spécifiez une charge pour vérifier l'état limite" for i in at.info)


def test_element_simple_C_C_plus_de_50_refuse():
    # L_(b) = 2000 mm : C_C = 2000 mm / 38 mm = 52.6 > 50 (6.5.5.2.2) -> calcul refusé, pas de P_r
    at = _element_compose(_connecte("admin", "mot-admin"), 1)
    [n for n in at.text_input if n.key == "cpa_L_selon_b"][0].set_value("2000 mm")
    at.run()
    assert not at.exception
    assert _p_r(at) == []
    assert any("50" in e.value for e in at.error)


def test_element_simple_dans_la_note_pdf():
    from moteur.commun import note_de_calcul

    with mock.patch.object(note_de_calcul, "produire_pdf", return_value=b"%PDF") as produire:
        at = _element_compose(_connecte("admin", "mot-admin"), 1)
    assert not at.exception
    traces = [r[1] for r in produire.call_args.args[0]]
    simple = [t for t in traces if t.article == "6.5.5"]
    assert len(simple) == 1
    # 12 620 N calculé à la main (voir test_element_simple_P_r_et_verification), à 0.1 % près
    assert abs(simple[0].etape("P_r").valeur - 12620) <= 12.6  # N
