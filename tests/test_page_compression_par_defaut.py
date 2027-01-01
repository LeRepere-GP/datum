"""
Page Bois de sciage : valeurs par défaut de la compression (issue #209). Un résultat est affiché dès
l'ouverture avec un 2-2x6, L = L_(b) = L_(d) = 8 pi (aucun appui latéral ; décisions de Gabriel, 29 déc. 2026)
et L_b = 89 mm ; les hypothèses sont écrites dans l'onglet et dans les notes de la trace (reprises dans la note
de calcul PDF).

Calcul à la main, 2-2x6 S-P-F n° 1/n° 2 sec (tableau 6.4 : f_c = 11.5 MPa, E_05 = 6500 MPa), b = 76 mm,
d = 140 mm, plis cloués (60 %, 6.5.5.4.2), L = L_(b) = L_(d) = 2438.4 mm, tous les autres K = 1 :
- selon b, élément composé : C_C = 2438.4 mm / 76 mm = 32.084 ; K_Zc = 6.3 (76 x 2438.4)^-0.13 = 1.3017 -> 1.3
  (plafond) ; K_C = 1 / (1 + 11.5 x 1.3 x 32.084³ / (35 x 6500)) = 0.3154 ;
  P_r(b) = 0.60 x 0.8 x 11.5 MPa x 10 640 mm² x 1.3 x 0.3154 = 24 080 N -> gouverne : 24.1 kN
  (un pli seul : C_C = 2438.4 mm / 38 mm = 64.2 > 50, donc seul l'élément composé est possible, issue #32) ;
- selon d, chaque pli : C_C = 2438.4 mm / 140 mm = 17.417 ; K_Zc = 6.3 (140 x 2438.4)^-0.13 = 1.2023 ;
  K_C = 1 / (1 + 11.5 x 1.2023 x 17.417³ / (35 x 6500)) = 0.7569
  P_r(d) = 2 x 0.8 x 11.5 MPa x 5320 mm² x 1.2023 x 0.7569 = 89 080 N.
"""

from unittest import mock

import interface_note
from moteur.commun.note_de_calcul import donnees_de_la_note, produire_pdf
from tests.test_acces import _connecte, _connecte_2x6
from tests.test_page_compression_cales import _cales
from tests.test_page_compression_composee import _p_r
from tests.test_page_resume import _ligne, _lignes

TITRE = "**Valeurs par défaut utilisées**"


def _entrer(at, **valeurs):
    """Remplit des champs de texte par leur clé, puis relance la page."""
    for cle, valeur in valeurs.items():
        at.text_input(key=cle).set_value(valeur)
    at.run()
    assert not at.exception
    return at


def _hypotheses(at) -> str:
    """Avertissement de l'onglet Compression parallèle (vide s'il n'est pas affiché ; jamais deux fois)."""
    # Ceux de la compression perpendiculaire (longueur d'appui) et de la flexion (plis fixés) sont vérifiés à part
    textes = [w.value for w in at.warning if w.value.startswith(TITRE)
              and "Longueur d'appui" not in w.value and "Plis fixés" not in w.value]
    assert len(textes) <= 1
    return "".join(textes)


def test_resultat_des_l_ouverture():
    at = _connecte("admin", "mot-admin")
    assert not at.exception
    assert at.text_input(key="piece").value == "2-2x6"
    assert _p_r(at) == ["$P_r = 24.1 kN$"]
    texte = _hypotheses(at)
    assert "Longueur de l'élément par défaut (non entrée) : 2\u00a0438.4 mm (8 pi 0 po)" in texte
    assert "Aucun appui latéral supposé pour le flambage selon la largeur b" in texte
    assert "Aucun appui latéral supposé pour le flambage selon la hauteur d" in texte


def test_2x6_seul_refuse_tant_que_L_b_est_vide():
    # C_C = 2438.4 mm / 38 mm = 64.2 > 50 (6.5.5.2.2) : refus, accepté par Gabriel (issue #209)
    at = _entrer(_connecte("admin", "mot-admin"), piece="2x6")
    assert _p_r(at) == []
    assert any("6.5.5.2.2" in e.value for e in at.error)
    # Appuis latéraux aux 2 pi : P_r(b) = 50.0 kN ; P_r(d) = 89 080 N / 2 = 44.5 kN gouverne
    assert _p_r(_entrer(at, cpa_L_selon_b="609.6 mm")) == ["$P_r = 44.5 kN$"]


def test_tout_est_entre_aucun_avertissement():
    # Mêmes longueurs, entrées par l'utilisateur : même résistance, aucune hypothèse à confirmer
    at = _entrer(
        _connecte("admin", "mot-admin"), cpa_L="2438.4 mm", cpa_L_selon_b="2438.4 mm", cpa_L_selon_d="2438.4 mm"
    )
    assert _p_r(at) == ["$P_r = 24.1 kN$"]
    assert _hypotheses(at) == ""


def test_L_entree_les_entraxes_suivent():
    # L = 400 mm : L_(b) = L_(d) = 400 mm (jamais un entraxe plus grand que l'élément)
    # selon b, un pli : C_C = 10.526, K_Zc = 1.3, K_C = 1 / (1 + 14.95 x 1166.3 / 227 500) = 0.9288
    #   2 plis : P_r(b) = 2 x 48 944 N x 1.3 x 0.9288 = 118 200 N -> gouverne : 118 kN (plus que l'élément composé :
    #   0.60 x 97 888 N x 1.3 x 0.9905 = 75 600 N ; la valeur la plus permissive est prise, 6.5.5.4.1)
    # selon d : C_C = 2.857, K_Zc = 1.3 (plafond), K_C = 0.9985 ; P_r(d) = 2 x 63 530 N = 127 060 N
    at = _entrer(_connecte("admin", "mot-admin"), cpa_L="400 mm")
    assert _p_r(at) == ["$P_r = 118 kN$"]
    texte = _hypotheses(at)
    assert "Longueur de l'élément par défaut" not in texte
    assert texte.count("400 mm") == 2


def test_valeur_refusee_jamais_remplacee_par_le_defaut():
    for cle in ("cpa_L", "cpa_L_selon_b", "cpa_L_selon_d"):
        at = _entrer(_connecte("admin", "mot-admin"), **{cle: "abc"})
        assert _p_r(at) == [], cle
        assert _hypotheses(at) == ""
        assert any(i.value.startswith("Corrigez $L$") for i in at.info), cle


def test_entraxe_plus_grand_que_L_refuse():
    # L = 4 pi avec L_(d) = 8 pi est impossible ; K_Zc dépend de L (6.5.5.2.4)
    at = _entrer(_connecte("admin", "mot-admin"), cpa_L="4 pi", cpa_L_selon_d="8 pi")
    assert _p_r(at) == []
    erreurs = [e.value for e in at.error if "plus grand que la longueur de l'élément" in e.value]
    assert len(erreurs) == 1 and "$L_{(d)}$" in erreurs[0] and "$L_{(b)}$" not in erreurs[0]
    # L vide : la longueur par défaut (8 pi) est nommée comme telle
    at = _entrer(_connecte("admin", "mot-admin"), cpa_L_selon_b="10 pi")
    assert _p_r(at) == []
    assert any("$L_{(b)}$" in e.value and "(valeur par défaut)" in e.value for e in at.error)


def test_entraxe_egal_a_L_a_l_arrondi_pres_accepte():
    # 8 pi = 2438.4 mm et L = 2438 mm : même longueur à l'arrondi des unités, calcul fait
    at = _entrer(_connecte("admin", "mot-admin"), cpa_L="2438 mm", cpa_L_selon_d="8 pi")
    assert _p_r(at) == ["$P_r = 24.1 kN$"]


def test_cales_de_l_annexe_entraxe_plus_grand_que_L_refuse():
    at = _cales(_connecte("admin", "mot-admin"), "cales_annexe")
    at = _entrer(at, cpa_L="2000 mm")  # L_(b) = L_(d) = 3000 mm
    assert _p_r(at) == []
    assert any("$L_{(b)}$" in e.value and "$L_{(d)}$" in e.value for e in at.error)


def test_cales_de_l_annexe_longueurs_toujours_requises():
    # A.6.5.5.3 : pas de géométrie courante, donc aucune valeur par défaut
    at = _cales(_connecte("admin", "mot-admin"), "cales_annexe", L="")
    assert not at.exception
    assert _p_r(at) == []
    assert _hypotheses(at) == ""
    assert any(i.value.startswith("Spécifiez $L$") for i in at.info)


def test_hypotheses_dans_la_note_de_calcul():
    # Traces données à la note PDF, avec les charges P_f = 5 kN, R_f = 10 kN et M_f = 1 kN·m. 6.5.9 utilise
    # P_r et P_E de l'onglet Compression parallèle : elle reprend les mêmes hypothèses.
    with mock.patch.object(interface_note, "note_a_la_demande", return_value=b"%PDF") as produire:
        _entrer(_connecte_2x6("admin", "mot-admin"), cpa_L_selon_b="600 mm", cpa_pf="5 kN", cp_rf="10 kN", flex_mf="1 kN·m")
    notes = {r[1].article: " ".join(r[1].notes) for r in produire.call_args.args[0]}
    for article in ("6.5.5", "6.5.9"):
        assert notes[article].count("Aucun appui latéral supposé pour le flambage selon la hauteur d") == 1, article
        assert notes[article].count("Longueur de l'élément par défaut") == 1, article
    assert notes["6.5.6.2"].count("Longueur d'appui par défaut (non entrée) : 89 mm") == 1


def test_resume_et_avertissement_signalent_les_valeurs_par_defaut():
    # « Conforme » sur des valeurs non entrées : marqué « † » dans le Résumé, avec une ligne d'explication
    at = _entrer(_connecte_2x6("admin", "mot-admin"), cpa_L_selon_b="600 mm", cpa_pf="5 kN", cp_rf="10 kN", flex_mf="1 kN·m")
    for article in ("6.5.5", "6.5.6.2", "6.5.9"):
        assert _ligne(at, article)[4].strip("*").endswith(" †"), article
    assert not _ligne(at, "6.5.3")[4].strip("*").endswith("†")
    assert any(c.value.startswith("† ") for c in at.caption)
    # L'onglet Compression perpendiculaire a le même avertissement que l'onglet Compression parallèle
    assert any(w.value.startswith(TITRE) and "Longueur d'appui" in w.value for w in at.warning)
    # Tout est entré : ni marque ni explication
    at = _entrer(at, cpa_L="2400 mm", cpa_L_selon_b="600 mm", cpa_L_selon_d="2400 mm", cp_support_length="89 mm",
                 cob_L="2400 mm", cob_profondeur="35 mm", cob_L_b="140 mm")
    at.number_input(key="cob_theta").set_value(45.0).run()  # θ de la compression oblique, aussi entré
    assert not any("†" in cellule for ligne in _lignes(at) for cellule in ligne)
    assert not any(c.value.startswith("† ") for c in at.caption)
    assert not any(w.value.startswith(TITRE) for w in at.warning)


def test_hypotheses_sous_le_resume_de_la_note_sans_page():
    # M_f et V_f seulement : le résumé du PDF donne P_r et Q_r (« Charge manquante † »), sans page pour 6.5.5 et
    # 6.5.6.2. Leurs hypothèses doivent quand même être écrites dans le PDF, sous le tableau.
    donnees = {}

    def produire(resultats, en_tete, apparence, commentaires, verifications_offertes):
        donnees.update(donnees_de_la_note(resultats, en_tete, apparence, commentaires, verifications_offertes))
        donnees["pdf"] = produire_pdf(resultats, en_tete, apparence, commentaires, verifications_offertes)
        return b"%PDF"

    with mock.patch.object(interface_note, "note_a_la_demande", side_effect=produire):
        _entrer(_connecte_2x6("admin", "mot-admin"), cpa_L_selon_b="600 mm", flex_mf="1 kN·m", cis_vf="1 kN")
    lignes = {l["article"]: l for l in donnees["resume"]}
    assert lignes["6.5.5"]["indice"] is None and lignes["6.5.6.2"]["indice"] is None
    assert any("Aucun appui latéral supposé" in n for n in lignes["6.5.5"]["valeurs_par_defaut"])
    assert lignes["6.5.6.2"]["valeurs_par_defaut"] == [
        "Longueur d'appui par défaut (non entrée) : 89 mm (3 1/2 po). À confirmer."
    ]
    assert lignes["6.5.3"]["valeurs_par_defaut"] == []
    assert donnees["pdf"].startswith(b"%PDF")


def test_hypotheses_absentes_de_la_note_si_tout_est_entre():
    with mock.patch.object(interface_note, "note_a_la_demande", return_value=b"%PDF") as produire:
        _entrer(
            _connecte_2x6("admin", "mot-admin"), cpa_pf="5 kN", cp_rf="10 kN", flex_mf="1 kN·m", cpa_L="2400 mm",
            cpa_L_selon_b="600 mm", cpa_L_selon_d="2400 mm", cp_support_length="89 mm",
        )
    notes = " ".join(n for r in produire.call_args.args[0] for n in r[1].notes)
    assert "par défaut" not in notes and "supposé" not in notes
