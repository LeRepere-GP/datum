"""
Page Assemblages, onglet Vis (12.11, issue #61) : résultat affiché d'emblée et mêmes valeurs que la norme.

Valeurs attendues :
- N_r d'une vis de calibre 10 et de 3 po, deux éléments de 38 mm en É-P-S : 1.15 kN (manuel CWC 2021, vol. 1,
  p. 408, transcrit dans tests/donnees/cwc/). 4 vis : 4 x 1.15 kN = 4.6 kN ;
- arrachement (12.11.4), mêmes vis, filet des 2/3 de 76.2 mm = 50.8 mm : il commence à 25.4 mm, dans l'élément côté
  tête, donc L_pt = 76.2 mm - 38 mm = 38.0 mm au plus (épaisseur côté pointe de 38 mm) ;
  y_w = 59 x 4.82^0.82 x 0.42^1.77 = 59 x 3.632 x 0.2153 = 46.14 N/mm ;
  P_rw = 0.6 x 46.14 N/mm x 38 mm x 4 = 4208 N ; P_pt = 65 x 0.4 x 38 mm x 4 x 1.0 = 3952 N, qui gouverne.
"""

import re
from unittest import mock

import pytest

import acces
from tests.test_acces import _connecte, _connecte_aux_assemblages


def _page(at=None, attache="vis", **valeurs):
    at = at or _connecte_aux_assemblages(attache=attache)
    for cle, valeur in valeurs.items():
        champs = [c for genre in (at.text_input, at.number_input, at.selectbox, at.checkbox, at.toggle, at.radio,
                                  at.button_group) for c in genre if c.key == cle]
        champs[0].set_value(valeur)
        at.run()
        assert not at.exception, at.exception
    return at


def _onglet(at):
    return next(t for t in at.tabs if t.label == "Vis")


def _kN(at, symbole):
    texte = next(m.value for m in _onglet(at).markdown if m.value.startswith(f"${symbole} = "))
    return float(re.search(r"\\text\{([\d.]+) kN", texte).group(1))


def _lignes(at, article):
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    return [l for l in tableau.splitlines() if article in l]


def _nombre(at):
    return next(n for n in at.number_input if n.key == "vis_n_F_entre").placeholder


def _erreurs(at):
    return " ".join(e.value for e in _onglet(at).error)


def test_resultat_deja_affiche_a_l_ouverture():
    at = _page()
    assert _kN(at, "N_r") == pytest.approx(4 * 1.15, rel=0.005)
    assert _nombre(at) == "Proposé : 4"
    assert "Charge manquante" in _lignes(at, "12.11.3")[0]
    assert not _lignes(at, "12.11.4")  # arrachement pas demandé


def test_nombre_de_vis_propose_selon_N_f():
    # 5.8 kN / 1.151 kN par vis = 5.04 : 6 vis
    at = _page(vis_nf="5.8 kN")
    assert _nombre(at) == "Proposé : 6"
    assert "Conforme" in _lignes(at, "12.11.3")[0]
    # Nombre entré à la main : respecté, même insuffisant
    at = _page(at, vis_n_F_entre=2)
    assert "Non conforme" in _lignes(at, "12.11.3")[0]


def test_arrachement_la_moindre_des_deux_resistances():
    at = _page(vis_arrachement=True)
    assert _kN(at, "P_{pt}") == 3.95
    ligne = _lignes(at, "12.11.4")[0]
    assert "P_{pt}" in ligne and "3.95 kN" in ligne  # jamais P_rw = 4.21 kN, non conservatrice
    # 4.5 kN / 0.988 kN par vis = 4.55 : 5 vis ; le nombre vaut pour les deux charges
    at = _page(at, vis_pfw="4.5 kN")
    assert _nombre(at) == "Proposé : 5"
    at = _page(at, vis_nf="5.8 kN")
    assert _nombre(at) == "Proposé : 6"
    # Même avertissement à l'écran et dans les deux pages de la note PDF
    with mock.patch("interface_note.resume_et_note") as note:
        at.run()
    traces = note.call_args.args[1]
    for nom in ("Vis : résistance latérale (12.11.3)", "Vis : arrachement (12.11.4)"):
        assert sum("équation d'interaction" in n for n in traces[nom].notes) == 1
    assert any("équation d'interaction" in w.value for w in _onglet(at).warning)


def test_arrachement_dans_le_fil_de_bout_refuse():
    # 12.11.4.4 : arrachement refusé ; la résistance latérale reste calculée, avec J_E = 0.67
    at = _page(vis_arrachement=True, vis_pfw="1 kN", vis_fil_de_bout=True)
    assert "12.11.4.4" in _erreurs(at)
    assert _kN(at, "N_r") == pytest.approx(4 * 1.15 * 0.67, rel=0.005)
    assert "Non calculé" in _lignes(at, "12.11.4")[0]


def test_trois_elements_vis_proposee():
    # Élément central de 38 mm < 8 d_F = 38.56 mm du calibre 10 : le calibre 8 est proposé (33.3 mm), avec la
    # première longueur qui pénètre d'au moins 5 d_F = 20.8 mm : 76 mm + 20.8 mm = 96.8 mm, donc 4 po
    at = _page(vis_nombre_d_elements=3)
    choix = {s.key: s.options[0] for s in at.selectbox if s.key in ("vis_calibre", "vis_longueur")}
    assert choix == {"vis_calibre": "Proposé : 8", "vis_longueur": "Proposé : 4 po (102 mm)"}
    assert _kN(at, "N_r") > 0


@pytest.mark.parametrize("cle, valeur", [("vis_biais", True), ("vis_nombre_d_elements", 3)])
def test_arrachement_demande_mais_non_offert_jamais_ignore(cle, valeur):
    """La charge P_fw entrée ne disparaît pas en silence : message et ligne « Non calculé » au Résumé."""
    at = _page(vis_nf="4 kN", vis_arrachement=True, vis_pfw="50 kN", **{cle: valeur})
    assert "Arrachement non calculé" in _erreurs(at)
    assert "Non calculé" in _lignes(at, "12.11.4")[0]


def test_arrachement_refuse_N_r_reste_calculee():
    # Filet de 100 mm, plus long que la vis de 76.2 mm : 12.11.4 refusé, 12.11.3 calculé (4 vis pour 4 kN)
    at = _page(vis_nf="4 kN", vis_arrachement=True, vis_longueur_filetee="100 mm", vis_pfw="1 kN")
    assert _kN(at, "N_r") == pytest.approx(4 * 1.15, rel=0.005)
    assert "filet" in _erreurs(at)


def test_espacements_en_pouces_jamais_sous_le_minimum():
    # a = 12 x 4.82 = 57.84 mm = 2.277 po -> 2 5/16 po (et non 2 1/4 po = 57.15 mm) ; e = 19.28 mm -> 13/16 po
    texte = next(c.value for c in _onglet(_page()).caption if c.value.startswith("Espacements minimaux"))
    assert "57.9 mm (2 5/16 po)" in texte and "19.3 mm (13/16 po)" in texte


def _succes(at):
    return " ".join(s.value for s in _onglet(at).success)


def test_disposition_proposee_a_l_ouverture():
    # 4 vis de calibre 10 sur une face de 140 mm : 2 rangées de 2, chevauchement de 2 x 57.84 + 77.12 = 192.8 mm
    at = _page()
    assert "Disposition proposée : 2 rangées de 2 vis, chevauchement d'au moins 192.8 mm (7 5/8 po)" in _succes(at)


def test_disposition_nombre_centre_puis_autre_vis():
    # 200 mm : 8 vis de calibre 10 au plus. 8.0 kN / 1.151 = 6.95, donc 7 vis, qui ne peuvent pas être centrées : 8
    at = _page(vis_chevauchement="200 mm", vis_nf="8 kN")
    assert _nombre(at) == "Proposé : 8"
    assert "2 vis décalées entre les files" in _succes(at)
    # 10 kN : 9 vis de calibre 10 n'entrent pas, un autre calibre est proposé avec la raison
    at = _page(at, vis_nf="10 kN")
    assert any(c.value.startswith("Autre vis proposée") for c in _onglet(at).caption)
    assert "Disposition proposée" in _succes(at) and "Conforme" in _lignes(at, "12.11.3")[0]
    # Vis choisie par l'utilisateur : gardée, et l'erreur dit que les vis n'entrent pas
    at = _page(at, vis_calibre=10, vis_longueur="3 po (76 mm)")
    assert "9 vis n'entrent pas dans le chevauchement : 8 vis au plus" in _erreurs(at)


def test_autre_vis_proposee_selon_l_arrachement():
    """
    2 kN et 9 kN en arrachement, élément principal de 140 mm, chevauchement de 200 mm. Calibre 10 : P_pt = 988 N par
    vis, donc 10 vis, mais 8 au plus entrent. Calibre 8 (S_Q = 33.28 mm, a = 49.92 mm, S_P = 66.56 mm) : 4 rangées
    de 2 et 3 décalées, donc 11 vis au plus : 10 entrent.
    """
    at = _page(vis_t_principal="140 mm", vis_chevauchement="200 mm", vis_arrachement=True, vis_pfw="9 kN")
    for N_f in ("", "2 kN"):  # l'arrachement seul, puis les deux charges
        at = _page(at, vis_nf=N_f)
        calibre = next(s for s in at.selectbox if s.key == "vis_calibre").options[0]
        assert calibre != "Proposé : 10" and "Disposition proposée" in _succes(at)
        assert "n'entrent pas" not in _erreurs(at) and "Conforme" in _lignes(at, "12.11.4")[0]
        assert any("les 10 vis requises de calibre 10" in c.value for c in _onglet(at).caption)


def test_filet_entre_compte_dans_la_vis_proposee():
    # Filet de 20 mm entré : P_rw = 0.6 x 46.14 N/mm x 20 mm = 554 N par vis de calibre 10 ; 4 kN : 8 vis (4000 / 554
    # = 7.2), pas 5 comme avec le filet courant (P_pt = 988 N)
    at = _page(vis_arrachement=True, vis_longueur_filetee="20 mm", vis_pfw="4 kN")
    assert _nombre(at) == "Proposé : 8"


def test_disposition_a_angle_et_retour():
    at = _page(vis_angle=90)
    assert "2 rangées de 2 vis. L'élément incliné dépasse l'autre d'au moins 26.4 mm" in _succes(at)
    at = _page(at, vis_largeur_continue="38 mm")
    assert "Face trop étroite" in _erreurs(at)
    # Une plaque n'a pas de fil : angle retiré, puis retrouvé avec le bois
    at = _page(at, vis_materiau_cote_tete="Plaque d'acier doux (CSA S16)")
    assert not [n for n in at.number_input if n.key == "vis_angle"] and "chevauchement" in _succes(at)


def test_disposition_entree_illisible_aucun_calcul():
    at = _page(vis_largeur_de_la_face="abc")
    assert not [m for m in _onglet(at).markdown if m.value.startswith("$N_r")]


def test_plaque_d_acier_et_arrachement():
    # Acier de 6 mm, f_u = 400 MPa (A36), d_w = 8.64 mm : P_pt = 1.5 x 0.4 x 6 x 8.64 x 400 x 4 = 49 766 N. La
    # moindre est donc P_rw. La vis de 76.2 mm traverse l'élément de 38 mm, qui finit à 6 + 38 = 44 mm ; le filet
    # commence à 25.4 mm : L_pt = 44 - 25.4 = 18.6 mm et P_rw = 0.6 x 46.14 N/mm x 18.6 mm x 4 = 2060 N
    at = _page(vis_materiau_cote_tete="Plaque d'acier doux (CSA S16)", vis_arrachement=True)
    assert _kN(at, "P_{rw}") == pytest.approx(2.06, abs=0.01)
    assert any("plaque" in w.value for w in _onglet(at).warning)


def test_biais_refuse_ou_bout_d_une_piece():
    at = _page(vis_biais=True, vis_pose_en_biais="Bout d'une pièce sur l'autre")
    assert any("Placer les vis" in i.value for i in _onglet(at).info)
    at = _page(at, vis_nombre_d_elements=3)
    assert "deux éléments en bois seulement" in _erreurs(at)


def test_vis_trop_courte_refusee():
    # 2 po - 38 mm = 12.8 mm < 5 d_F = 24.1 mm
    at = _page(vis_calibre=10, vis_longueur="2 po (51 mm)")
    assert "12.11.2.4" in _erreurs(at)
    assert "Non calculé" in _lignes(at, "12.11.3")[0]


def test_entree_illisible_aucun_calcul():
    at = _page(vis_t_principal="abc")
    assert not [m for m in _onglet(at).markdown if m.value.startswith("$N_r")]
    at = _page(vis_longueur="Autre longueur")
    assert any("Entrez la longueur" in i.value for i in _onglet(at).info)
    at = _page(at, vis_longueur_entree="3 po")
    assert _kN(at, "N_r") == pytest.approx(4 * 1.15, rel=0.005)


def test_acces_a_l_onglet_vis_seul():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"vis", "note_pdf"})}):
        at = _connecte_aux_assemblages("mot-lantier")
        assert [t.label for t in at.tabs][0] == "Vis" and "Clous" not in [t.label for t in at.tabs]
