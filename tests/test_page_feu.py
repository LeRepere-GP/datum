"""
Page Bois de sciage, case « Résistance au feu » d'un calcul (annexe B, CSA O86:19, p. 344 à 351 ; décision de Gabriel,
1er janv. 2027) : durée en heures selon la pièce et les charges spécifiées D et L.

Valeurs attendues calculées à la main pour un 8x8 S-P-F n° 1 (184 mm × 184 mm, tableau 6.7, p. 55) : f_b = 9.6 MPa,
f_v = 1.2 MPa, f_c = 8.7 MPa, f_t = 5.6 MPa, E = 7500 MPa ; K_Zb = K_Zv = 1.3 et K_Zt = 1.2 (tableau 6.13, section
d'origine, B.3.5). Au feu : 1.15 × 1.5 = 1.725 (B.3). Coin exposé : 0.80 mm/min × t + 7 mm par face exposée.
    t = 60 min : 55.0 mm par face ; 3 faces : 74.0 mm × 129.0 mm ; 4 faces : 74.0 mm × 74.0 mm
    t = 61 min : 55.8 mm par face ; 3 faces : 72.4 mm × 128.2 mm ; 4 faces : 72.4 mm × 72.4 mm
"""

from unittest import mock

import pytest

import acces
from moteur.commun.figures import figure, section_au_feu
from moteur.commun.note_de_calcul import produire_pdf
from tests.test_acces import _connecte

# calcul -> (D, L) en unités métriques : D + L entre la résistance à 61 min et celle à 60 min
CHARGES_D_UNE_HEURE = {
    # M_r = 16.56 MPa × 1.3 × b d² / 6 = 4.418 kN·m à 60 min et 4.269 kN·m à 61 min
    "flexion": ("2.4 kN·m", "2 kN·m"),
    # V_r = 2.07 MPa × 1.3 × 2 b d / 3 = 17.13 kN à 60 min et 16.65 kN à 61 min
    "cisaillement": ("10 kN", "7 kN"),
    # T_r = 9.66 MPa × 1.2 × b d = 63.5 kN à 60 min et 60.8 kN à 61 min
    "traction": ("33 kN", "30 kN"),
    # P_r = 17.5 kN à 60 min, L = 3 m (test_art_B_6_3_compression_au_feu.py)
    "compression_parallele": ("10 kN", "7.4 kN"),
}


def _champ(at, cle, genre="text_input"):
    return next(w for w in getattr(at, genre) if w.key == cle)


def _a_la_case(at):
    return any(c.key == "feu_actif" for c in at.checkbox)


def _ouvrir(at, calcul):
    if not any(b.key == f"bouton_calcul_{calcul}" for b in at.button):  # grille repliée : la rouvrir
        _champ(at, "bouton_parcours_modifier_calcul", "button").click().run()
    _champ(at, f"bouton_calcul_{calcul}", "button").click().run()
    assert not at.exception


def _page(calcul="flexion", piece="8x8", compte="admin", cochee=True, **champs):
    at = _connecte(compte, f"mot-{compte}")
    _ouvrir(at, calcul)
    _champ(at, "piece").set_value(piece).run()
    for cle, texte in champs.items():
        _champ(at, cle).set_value(texte)
    at.run()
    if cochee:
        _champ(at, "feu_actif", "checkbox").check().run()
    assert not at.exception
    return at


def _charges(at, calcul, D, L):
    _champ(at, f"feu_D_{calcul}").set_value(D)
    _champ(at, f"feu_L_{calcul}").set_value(L).run()
    assert not at.exception


def _duree(at):
    """Durée affichée dans le calcul choisi ; None si aucune."""
    return next((s.value for s in at.success if "Résistance au feu" in s.value), None)


def _messages(at):
    return " ".join(e.value for e in [*at.info, *at.error, *at.warning, *at.caption])


@pytest.mark.parametrize("calcul", CHARGES_D_UNE_HEURE)
def test_une_heure(calcul):
    at = _page(calcul, **({"cpa_L": "3 m"} if calcul == "compression_parallele" else {}))
    _charges(at, calcul, *CHARGES_D_UNE_HEURE[calcul])
    assert _duree(at) == "**Résistance au feu : 1 h**"


def test_case_pas_cochee_rien_n_est_calcule():
    with mock.patch("interface_feu.art_B_7.degre_de_resistance_au_feu") as calcul_au_feu:
        at = _page(cochee=False, flex_mf="5 kN·m")
    assert not calcul_au_feu.called and _a_la_case(at)
    assert not any("B.6.3" in m.value for m in at.markdown)


def test_dit_ce_qui_manque_sans_prendre_la_charge_ponderee():
    """Décisions de Gabriel : D et L ou S (un seul champ) non pondérées ; M_f entré ne sert jamais au feu."""
    at = _page(flex_mf="2 kN·m")
    assert _champ(at, "feu_L_flexion").label == "Moment dû à $L$ ou $S$ (kN·m)"
    assert "entrez $D$ et $L$ ou $S$ (non" in _messages(at) and _duree(at) is None
    _champ(at, "feu_D_flexion").set_value("2 kN·m").run()
    assert "entrez $L$ ou $S$ (non" in _messages(at) and _duree(at) is None
    _champ(at, "feu_L_flexion").set_value("0").run()  # aucune surcharge : 0 est une réponse
    assert _duree(at) is not None
    _champ(at, "feu_L_flexion").set_value("abc").run()
    assert "corrigez la charge $L$ ou $S$." in _messages(at) and _duree(at) is None


def test_limite_de_70_mm():
    """D + L = 1 kN·m : 184 - 2 × (0.8 × 62 + 7) = 70.8 mm à 62 min et 69.2 mm < 70 mm à 63 min (tableau B.2)."""
    at = _page()
    _charges(at, "flexion", "0.5 kN·m", "0.5 kN·m")
    assert _duree(at) == "**Résistance au feu : 1 h 2 min**"
    assert "< 70 mm" in _messages(at)


def test_surchargee_des_la_premiere_minute():
    """À 1 min : 181.7 mm × 182.85 mm, M_r = 21.8 kN·m < 30 kN·m."""
    at = _page()
    _charges(at, "flexion", "30 kN·m", "0")
    assert _duree(at) is None and "Aucune résistance au feu dès la première minute" in _messages(at)


@pytest.mark.parametrize("calcul, piece, champs, raison", [
    ("flexion", "2-2x6", {}, "B.1.5"),
    ("flexion", "2x10", {}, "tableau B.2"),
    ("flexion", "12x8", {}, "à plat"),  # entrée à plat, poutres et longerons
    ("cisaillement", "8x8", {"cis_d_n": "20 mm", "cis_e": "100 mm"}, "entaillée"),
])
def test_case_pas_proposee_et_raison(calcul, piece, champs, raison):
    at = _page(calcul, piece, cochee=False, **champs)
    assert not _a_la_case(at) and raison in _messages(at)


def test_case_pas_proposee_a_plat_ni_section_reduite():
    at = _page()
    _charges(at, "flexion", "2 kN·m", "1 kN·m")
    _champ(at, "flex_a_plat", "toggle").set_value(True).run()
    assert not _a_la_case(at) and _duree(at) is None
    _champ(at, "flex_a_plat", "toggle").set_value(False).run()  # la case et les charges sont retrouvées
    assert _duree(at) is not None
    _ouvrir(at, "traction")
    _champ(at, "trac_reduction", "toggle").set_value(True).run()
    assert not _a_la_case(at) and "5.3.8" in _messages(at)


@pytest.mark.parametrize("calcul", ["compression_perpendiculaire", "compression_oblique", "flexion_et_charge_axiale"])
def test_calculs_sans_feu(calcul):
    at = _page(calcul, cochee=False)
    assert not _a_la_case(at) and "Résistance au feu" not in _messages(at)


def test_faces_a_confirmer_puis_confirmees_et_gardees():
    at = _page()
    _charges(at, "flexion", "2.4 kN·m", "2 kN·m")
    assert "3 faces exposées, dessus protégé, par défaut" in _messages(at)
    _champ(at, "bouton_feu_confirmer_les_faces", "button").click().run()
    assert "par défaut. À confirmer" not in _messages(at)
    _champ(at, "feu_faces_poutre", "radio").set_value("4 faces").run()
    duree = _duree(at)
    assert duree != "**Résistance au feu : 1 h**"  # une face de plus : moins longtemps
    for calcul in ("traction", "flexion"):
        _ouvrir(at, calcul)
    assert _champ(at, "feu_faces_poutre", "radio").value == "4 faces" and _duree(at) == duree


def test_autres_faces():
    """Dessous seulement : aucun coin exposé, x_c,0 = 0.65 t ; aucune face : message."""
    at = _page()
    _charges(at, "flexion", "2.4 kN·m", "2 kN·m")
    _champ(at, "feu_faces_poutre", "radio").set_value("Autre").run()
    _champ(at, "feu_faces_laterales_poutre_autre", "radio").set_value(0).run()
    # M_r = 21.528 MPa × 184 mm × h² / 6 > 4.4 kN·m : h > 81.64 mm, 177 - 0.65 t > 81.64 : t < 146.7 min
    assert _duree(at) == "**Résistance au feu : 2 h 26 min**"
    _champ(at, "feu_faces_dessus_dessous_poutre_autre", "radio").set_value(0).run()
    assert _duree(at) is None and "au moins une face" in _messages(at)


def test_poteau_appuis_intermediaires_ignores_sauf_s_ils_resistent():
    """B.3.7 : sans confirmation, P_r au feu est celle de la longueur au complet (1 h, comme sans appui)."""
    at = _page("compression_parallele", cpa_L="3 m", cpa_L_selon_b="1 m", cpa_L_selon_d="1 m")
    _charges(at, "compression_parallele", *CHARGES_D_UNE_HEURE["compression_parallele"])
    assert _duree(at) == "**Résistance au feu : 1 h**"
    _champ(at, "feu_appuis_resistent_compression_parallele", "checkbox").check().run()
    assert _duree(at) == "**Résistance au feu : 1 h 2 min**"  # limite de 70 mm


def test_poutre_appuis_intermediaires():
    """La question n'est posée que si un appui intermédiaire est coché en flexion (B.3.6)."""
    at = _page()
    assert not any(c.key == "feu_appuis_resistent_flexion" for c in at.checkbox)
    _champ(at, "flex_entremises", "toggle").set_value(True).run()
    assert any(c.key == "feu_appuis_resistent_flexion" for c in at.checkbox)


def test_K_e_entre_garde():
    """K_e de 2.00 entré à la main, détour par les cales d'espacement : il ne revient pas à 1.00."""
    at = _page("compression_parallele", "2-2x6", cochee=False)
    _champ(at, "bouton_cpa_degre_selon_d_autre", "button").click().run()
    _champ(at, "cpa_K_e_selon_d", "number_input").set_value(2.0).run()
    for choix in ("cales_annexe", "compose"):
        _champ(at, "cpa_type_d_element", "radio").set_value(choix).run()
    assert _champ(at, "cpa_K_e_selon_d", "number_input").value == 2.0


def test_resume_et_note_pdf():
    """Résumé : la durée au lieu du ratio, sans gouverner. Note PDF : D et L dans les données, durée dans le titre."""
    with mock.patch("interface_note.note_a_la_demande", return_value=b"pdf") as note:
        at = _page(flex_mf="5 kN·m")
        _charges(at, "flexion", "2.4 kN·m", "2 kN·m")
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    ligne = next(l for l in tableau.splitlines() if "B.6.3 (flexion)" in l)
    assert "1 h au feu" in ligne and "%" not in ligne and "**" not in ligne
    assert "Charge spécifiée = 4.40 kN·m" in ligne
    resultats, *_ = note.call_args.args
    trace = resultats[-1][1]
    assert trace.titre.endswith("(1 h)")
    assert [(d.description, d.valeur) for d in trace.donnees[:2]] == [
        ("Moment, charge permanente spécifiée D (B.1.4)", 2.4), ("Moment, surcharge L ou neige S spécifiée (B.1.4)", 2.0),
    ]
    # La figure de la note vient de la trace : section exposée sur 3 faces
    assert figure(trace) == section_au_feu(2, 1)
    en_tete, apparence = note.call_args.args[1:3]
    offertes = note.call_args.kwargs["verifications_offertes"]
    assert produire_pdf(resultats, en_tete, apparence, "", verifications_offertes=offertes).startswith(b"%PDF")


def _resume_du_feu(at):
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    return {l.split("(")[1].split(")")[0]: l for l in tableau.splitlines() if "B.6.3" in l}


def test_calcul_cache_jamais_oublie_ni_valide_a_tort():
    """Une charge refusée le reste dans un calcul caché ; un échec et un calcul sans D ni L restent au résumé."""
    at = _page()
    _charges(at, "flexion", "-5 kN·m", "9 kN·m")
    _ouvrir(at, "cisaillement")
    assert "Non calculé" in _resume_du_feu(at)["flexion"]
    _charges(at, "cisaillement", "600 kN", "0")  # V_r à 1 min : 2.69 MPa × 2/3 × 181.7 × 182.85 mm² = 59.6 kN
    _ouvrir(at, "flexion")
    _charges(at, "flexion", "2.4 kN·m", "2 kN·m")
    lignes = _resume_du_feu(at)
    assert "1 h au feu" in lignes["flexion"] and "0 min au feu" in lignes["cisaillement"]
    assert "Non calculé" in lignes["traction"]


def test_copies_du_feu_toujours_presentes():
    """Case et faces d'un autre élément : leurs copies existent même cachées, donc remises après un rafraîchissement."""
    at = _page()
    for cle in ("_feu_garde_feu_actif", "_feu_garde_feu_faces_axial"):
        assert cle in at.session_state
    assert any(c.key == "feu_D_traction" for c in at.text_input)  # D et L des calculs cachés aussi


def test_entaille_de_0_mm():
    assert _a_la_case(_page("cisaillement", cis_d_n="0 mm", cochee=False))


def test_en_test_dans_la_liste_des_autres_resistances():
    """Traction testée, feu pas encore testé : la liste le dit."""
    with mock.patch.object(acces, "TESTEES", frozenset({"traction", "flexion"})):
        at = _page("traction")
        _charges(at, "traction", "33 kN", "30 kN")
        _ouvrir(at, "flexion")
        for etape in ("piece", "conditions", "donnees"):
            _champ(at, f"bouton_parcours_continuer_{etape}", "button").click().run()
        bouton = _champ(at, "bouton_ouvrir_traction", "button").label
    assert "en test" in bouton and "1 h" in bouton


def test_poteau_3_faces_dit_laquelle_est_protegee():
    at = _page("compression_parallele")
    assert [o for o in _champ(at, "feu_faces_axial", "radio").options if "3 faces" in o] == [
        "3 faces (un côté de $b$ protégé)", "3 faces (un côté de $d$ protégé)",
    ]


def test_compte_sans_acces():
    sans = acces.ACCES[acces.LANTIER] - {"feu"}
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: sans}):
        at = _page(compte="lantier", cochee=False)
        assert not _a_la_case(at) and "Résistance au feu" not in _messages(at)
