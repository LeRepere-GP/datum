"""
Page Bois de sciage, onglet Compression parallèle au fil : éléments assemblés avec cales d'espacement
(6.5.5.3 et annexe A.6.5.5.3, issue #115). Valeurs calculées à la main dans les tests du moteur.
"""

from unittest import mock

from tests.test_acces import _connecte
from tests.test_page_compression_composee import _p_r


def _cales(at, type_d_element: str, L: str = "3000 mm", cales: str | None = "38 mm",
           connecteurs: str | None = "150 mm"):
    """
    2-2x6 S-P-F n° 1/n° 2 (pièces de 38 mm x 140 mm), L = L_(b) = L_(d), P_f = 5 kN, tous les
    coefficients K = 1 (durée normale, sec, non traité, pas de cas de système).
    """
    [t for t in at.text_input if t.key == "piece"][0].set_value("2 2x6").run()
    [r for r in at.radio if r.key == "cpa_type_d_element"][0].set_value(type_d_element).run()
    for cle in ("cpa_L", "cpa_L_selon_b", "cpa_L_selon_d"):
        [n for n in at.text_input if n.key == cle][0].set_value(L)
    if type_d_element == "cales_annexe":
        if cales is not None:
            [n for n in at.text_input if n.key == "cpa_epaisseur_des_cales"][0].set_value(cales)
        if connecteurs is not None:
            [n for n in at.text_input if n.key == "cpa_distance_des_connecteurs"][0].set_value(connecteurs)
    at.run()
    [n for n in at.text_input if n.key == "cpa_pf"][0].set_value("5.0")  # kN
    return at.run()


def test_annexe_A_6_5_5_3():
    # 2 pièces 38 mm x 140 mm, cales de 38 mm, L = 3000 mm, connecteurs à 150 mm = L / 20 : condition A.
    # P_r(b) = 14 822 N, P_r(d) = 72 418 N ; P_r = 14 822 N -> 14.8 kN (test_poteau_elance_...)
    at = _cales(_connecte("admin", "mot-admin"), "cales_annexe")
    assert not at.exception
    assert _p_r(at) == ["$P_r = 14.8 kN$"]
    assert any("respecté" in s.value for s in at.success)  # 5 kN / 14.8 kN
    notes = [w.value for w in at.warning if w.value.startswith("**Notes (A.6.5.5.3)**")]
    assert len(notes) == 1 and "condition A" in notes[0] and "A.6.5.5.3.4" in notes[0]
    # Pas de K_e dans l'annexe : pas de choix du degré de retenue (tableau A.4)
    assert not [n for n in at.number_input if n.label.startswith("$K_{e(")]


def test_annexe_champs_requis():
    at = _cales(_connecte("admin", "mot-admin"), "cales_annexe", cales=None, connecteurs=None)
    assert not at.exception
    assert any("épaisseur des cales" in i.value for i in at.info)
    assert not _p_r(at)


def test_annexe_connecteurs_au_dela_de_L_sur_10():
    # 310 mm > L / 10 = 300 mm : ni condition A ni B, calcul refusé (A.6.5.5.3.3)
    at = _cales(_connecte("admin", "mot-admin"), "cales_annexe", connecteurs="310 mm")
    assert not at.exception
    assert any("L / 10" in e.value for e in at.error)


def test_pieces_seules_sans_gain_des_cales():
    # L = 1500 mm, K_e = 1 : P_r d'une pièce = 12 620 N ; 2 pièces : 25 240 N -> 25.2 kN
    at = _cales(_connecte("admin", "mot-admin"), "cales_pieces_seules", L="1500 mm")
    assert not at.exception
    assert _p_r(at) == ["$P_r = 25.2 kN$"]


def test_plis_cote_a_cote_par_defaut():
    at = _connecte("admin", "mot-admin")
    [t for t in at.text_input if t.key == "piece"][0].set_value("2 2x6").run()
    assert [r for r in at.radio if r.key == "cpa_type_d_element"][0].value == "compose"
    assert [r for r in at.radio if r.key == "cpa_assemblage"]


def test_cales_dans_la_note_pdf():
    from moteur.commun import note_de_calcul

    with mock.patch.object(note_de_calcul, "produire_pdf", return_value=b"%PDF") as produire:
        at = _cales(_connecte("admin", "mot-admin"), "cales_annexe")
    assert not at.exception
    traces = [r[1] for r in produire.call_args.args[0]]
    assert [t.article for t in traces if t.article.startswith(("A.6.5.5", "6.5.5"))] == ["A.6.5.5.3"]
