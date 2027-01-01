"""
Page Résistance au feu (annexe B, CSA O86:19, p. 344 à 351 ; issue #30).

Valeurs attendues calculées à la main pour un 8x8 S-P-F n° 1 (184 mm × 184 mm, tableau 6.7, p. 55) :
f_b = 9.6 MPa, f_v = 1.2 MPa, f_c = 8.7 MPa, f_t = 5.6 MPa, E = 7500 MPa ; K_Zb = K_Zv = 1.3 et K_Zt = 1.2
(tableau 6.13, section d'origine, B.3.5) ; K_S = K_T = 1.00. Au feu : phi = 1.0, K_D = 1.15, K_H = 1.0 et
K_fi = 1.5 (B.3), donc chaque résistance prévue est multipliée par 1.15 × 1.5 = 1.725.
60 min avec un coin exposé : x_c,n + x_t = 0.80 mm/min × 60 min + 7 mm = 55 mm par face exposée.
"""

import base64
from unittest import mock

import pytest

import acces
import memoire_des_entrees
from moteur.commun.figures import figure, section_au_feu
from tests.test_acces import _connecte, _connecte_a_l_accueil

PAGE = "pages/5_Resistance au feu.py"
NOMS = {"poutre": "Poutre", "poteau": "Poteau", "tirant": "Traction"}


def _champ(at, cle, genre="text_input"):
    return next(w for w in getattr(at, genre) if w.key == cle)


def _ouvrir(at, type_d_element):
    """Choisit l'élément, comme un clic sur sa tuile."""
    at.session_state["feu_parcours_calcul"] = f"feu_{type_d_element}"
    at.run()
    assert not at.exception
    return at


def _page(piece="8x8", type_d_element="poutre", faces=None, mot="mot-admin", **champs):
    """Page avec la pièce, l'élément, les faces (latérales, dessus et dessous) et les champs donnés."""
    at = _connecte_a_l_accueil(mot)
    at.switch_page(PAGE).run()
    _ouvrir(at, type_d_element)
    _champ(at, "feu_piece").set_value(piece).run()
    if faces:
        _champ(at, f"feu_faces_laterales_{type_d_element}", "radio").set_value(faces[0])
        _champ(at, f"feu_faces_dessus_dessous_{type_d_element}", "radio").set_value(faces[1])
    for cle, texte in champs.items():
        _champ(at, cle).set_value(texte)
    at.run()
    assert not at.exception
    return at


def _onglet(at):
    """Étape « Faces et charge » de l'élément choisi."""
    nom = NOMS[at.session_state["feu_parcours_calcul"].removeprefix("feu_")]
    return next(t for t in at.tabs if t.label == nom)


def _resistance(at, symbole):
    """Texte de la résistance affichée dans l'onglet du feu (None si elle n'est pas calculée)."""
    return next((m.value for m in _onglet(at).markdown if m.value.startswith(f"${symbole} = ")), None)


def _lignes_du_resume(at):
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    return [ligne for ligne in tableau.splitlines() if "B.6.3" in ligne]


def _erreurs(at):
    """Messages de refus de l'onglet (erreurs et informations)."""
    return " ".join(e.value for e in [*_onglet(at).error, *at.info])


def test_poutre_par_defaut_resultat_sans_rien_entrer():
    """
    Poutre, 60 min, deux côtés et dessous exposés : 184 - 110 = 74 mm × 184 - 55 = 129 mm.
    M_r = 9.6 × 1.725 MPa × (74 × 129² / 6) mm³ × 1.3 = 4 418 385 N·mm -> 4.42 kN·m ;
    V_r = 1.2 × 1.725 MPa × (2 × 74 × 129 / 3) mm² × 1.3 = 17 125 N -> 17.1 kN.
    """
    at = _page()
    assert "4.42 kN·m" in _resistance(at, "M_r")
    assert "17.1 kN" in _resistance(at, "V_r")
    assert [ligne.count("Charge manquante") for ligne in _lignes_du_resume(at)] == [1, 1]


def test_poutre_charges_specifiees():
    """2 kN·m / 4.418385 kN·m = 45.27 % ; 20 kN / 17.1255 kN = 116.78 % (dépassé, gouverne)."""
    at = _page(feu_moment="2 kN·m", feu_cisaillement="20 kN")
    assert "État limite respecté : 45.27%" in [m.value for m in _onglet(at).success]
    assert "État limite dépassé : 116.78%" in _erreurs(at)
    flexion, cisaillement = _lignes_du_resume(at)
    # Charge sans symbole dans la norme (B.7) : « Charge spécifiée », jamais « M_f »
    assert "B.6.3 (flexion)" in flexion and "Charge spécifiée = 2.00 kN·m" in flexion and "M_f" not in flexion
    assert "B.6.3 (cisaillement)" in cisaillement and "Charge spécifiée = 20.0 kN" in cisaillement


def test_poteau_longueur_par_defaut_de_3_m():
    """
    4 faces : 74 mm × 74 mm = 5476 mm² ; F_c = 8.7 × 1.725 = 15.0075 MPa ;
    K_Zc = 6.3 × (184 × 3000)^-0.13 = 1.1295 ; C_C = 3000 / 74 = 40.54 ;
    K_C = [1 + 15.0075 × 1.1295 × 40.54³ / (35 × 7500)]^-1 = 0.18858 (E moyen de 7500 MPa, B.6.4) ;
    P_r = 15.0075 × 5476 × 1.1295 × 0.18858 = 17 505 N -> 17.5 kN.
    """
    at = _page(type_d_element="poteau")
    assert "17.5 kN" in _resistance(at, "P_r")
    (ligne,) = _lignes_du_resume(at)  # seulement la vérification du type choisi
    assert "B.6.3 (compression)" in ligne
    # Longueur non entrée : écrite dans les notes et marquée « † » dans le Résumé (issue #209)
    assert "†" in ligne
    assert any("Longueur du poteau par défaut (non entrée)" in w.value for w in at.warning)
    at = _page(type_d_element="poteau", feu_L="3000 mm")  # entrée : plus de marque
    assert "17.5 kN" in _resistance(at, "P_r")
    assert "†" not in _lignes_du_resume(at)[0]


def test_poteau_entraxe_plus_grand_que_L_refuse():
    # Issue #210 : L vide (3 m par défaut) ou entrée, un entraxe plus grand est impossible
    for champs in ({"feu_L_d": "4000 mm"}, {"feu_L": "2000 mm", "feu_L_b": "2500 mm"}):
        at = _page(type_d_element="poteau", **champs)
        assert _resistance(at, "P_r") is None
        assert any("plus grand que la longueur du poteau" in e.value for e in at.error)


def _aller_au_feu(at):
    """
    De la page Bois de sciage à la page Résistance au feu. AppTest n'exécute pas Accueil.py après un changement de page
    (voir test_memoire_des_entrees.py) : les entrées connues sont donc notées ici, comme le fait
    garder_au_changement_de_page() dans l'application.
    """
    connues = memoire_des_entrees.entrees_a_garder(at.session_state._state.filtered_state)
    at.session_state[memoire_des_entrees.CLE_DES_ENTREES_CONNUES] = connues
    at.switch_page(PAGE).run()
    assert not at.exception
    return at


def _du_bois_de_sciage(**champs):
    """Page Bois de sciage avec les champs donnés, puis page Résistance au feu."""
    at = _connecte("admin", "mot-admin")
    for cle, texte in champs.items():
        _champ(at, cle).set_value(texte)
        at.run()
    return _aller_au_feu(at)


def test_reprend_la_piece_du_bois_de_sciage_mais_pas_ses_appuis():
    """
    8x10 D Fir-L traité et L = 2000 mm de la page Bois de sciage, repris en un clic. L_(b) = 1000 mm n'est pas repris
    (B.3.7 : l'appui doit résister au feu). Puis 8x8 S-P-F non traité, même L : C_C = 2000 / 74 = 27.03 selon b et d.
    K_Zc = 6.3 × (184 × 2000)^-0.13 = 1.1906 ;
    K_C = [1 + 15.0075 × 1.1906 × 27.03³ / 262 500]^-1 = 0.42665 ;
    P_r = 15.0075 × 5476 × 1.1906 × 0.42665 = 41 747 N -> 41.7 kN.
    """
    at = _connecte("admin", "mot-admin")
    for cle, valeur in {"piece": "8x10", "cpa_L": "2000 mm", "cpa_L_selon_b": "1000 mm"}.items():
        _champ(at, cle).set_value(valeur).run()
    _champ(at, "materiau_groupe_d_essences", "segmented_control").set_value("D Fir-L (N)").run()
    _champ(at, "coef_bois_traite", "checkbox").set_value(True).run()
    _aller_au_feu(at)
    _ouvrir(at, "poteau")
    assert _champ(at, "feu_piece").value == "8x8"  # rien n'est repris sans le clic
    bouton = next(b for b in at.button if b.key == "bouton_feu_reprendre")
    assert bouton.label.endswith("(8x10)")
    bouton.click().run()
    assert not at.exception
    assert _champ(at, "feu_piece").value == "8x10"
    assert _champ(at, "feu_materiau_groupe_d_essences", "segmented_control").value == "D Fir-L (N)"
    assert _champ(at, "feu_coef_bois_traite", "checkbox").value is True
    assert _champ(at, "feu_L").value == "2000 mm" and not _champ(at, "feu_L_b").value
    assert not any(b.key == "bouton_feu_reprendre" for b in at.button)  # rien de plus à reprendre
    _champ(at, "feu_piece").set_value("8x8")
    _champ(at, "feu_materiau_groupe_d_essences", "segmented_control").set_value("S-P-F")
    _champ(at, "feu_coef_bois_traite", "checkbox").set_value(False)
    at.run()
    assert "41.7 kN" in _resistance(at, "P_r")


def test_conditions_d_appui_reprises():
    """K_e = 2.00 choisi à la page Bois de sciage : jamais remplacé par 1.00 en silence par la reprise."""
    at = _connecte("admin", "mot-admin")
    _champ(at, "piece").set_value("8x8").run()
    bouton = next(b for b in at.button if b.key.startswith("bouton_cpa_degre_selon_b_") and b.label == "2.00")
    bouton.click().run()
    _aller_au_feu(at)
    _ouvrir(at, "poteau")
    avant = _resistance(at, "P_r")
    next(b for b in at.button if b.key == "bouton_feu_reprendre").click().run()
    assert not at.exception
    assert at.session_state["feu_degre_selon_b"] == int(bouton.key.rsplit("_", 1)[1])
    assert _resistance(at, "P_r") != avant


@pytest.mark.parametrize("piece", ["2-2x10", "abc"])
def test_piece_du_bois_de_sciage_pas_offerte(piece):
    """Plusieurs plis (B.1.5) ou pièce illisible : pas de bouton."""
    at = _du_bois_de_sciage(piece=piece)
    assert not any(b.key == "bouton_feu_reprendre" for b in at.button)


def test_poteau_longueur_illisible_aucun_calcul():
    """Jamais la valeur par défaut à la place d'une valeur entrée mais illisible."""
    at = _page(type_d_element="poteau", feu_L="abc")
    assert _resistance(at, "P_r") is None


def test_poutre_entree_a_plat_refusee():
    """12x8 (poutres et longerons, charge sur la face de 12 po) : f_b du tableau 6.6 serait à corriger."""
    at = _page("12x8")
    assert _resistance(at, "M_r") is None and "à plat" in _erreurs(at)


def test_traction():
    """T_r = 5.6 × 1.725 MPa × 5476 mm² × 1.2 = 63 478 N -> 63.5 kN ; 63.478 kN > 60 kN : 94.52 %."""
    at = _page(type_d_element="tirant", feu_traction="60 kN")
    assert "63.5 kN" in _resistance(at, "T_r")
    assert "État limite respecté : 94.52%" in [m.value for m in _onglet(at).success]


def test_excentricite_note_visible():
    """Une seule face latérale exposée (décision de Gabriel, PR #204) : calcul donné, avec la note."""
    at = _page(type_d_element="tirant", faces=(1, 2))
    assert _resistance(at, "T_r") is not None
    assert any("Une seule des deux faces opposées" in w.value for w in _onglet(at).warning)


def test_aucune_face_exposee():
    at = _page(faces=(0, 0))
    assert _resistance(at, "M_r") is None
    assert any("au moins une face" in i.value for i in at.info)


def test_piece_trop_mince_puis_piece_proposee():
    """2x6 : 38 mm < 180 mm ; le bouton propose un 8x8 (184 mm >= 180 mm et 125 mm), puis M_r s'affiche."""
    at = _page("2x6")
    assert not _onglet(at).error  # une information, pas une erreur
    assert "180 mm" in _erreurs(at) and "125 mm" in _erreurs(at)
    assert all("Non calculé" in ligne for ligne in _lignes_du_resume(at))
    bouton = next(b for b in at.button if b.key == "bouton_feu_piece_proposee_0")
    assert bouton.label == "Prendre une pièce 8x8"
    bouton.click().run()
    assert not at.exception
    assert _champ(at, "feu_piece").value == "8x8"
    assert "4.42 kN·m" in _resistance(at, "M_r")


def test_plis_refuses():
    """B.1.5 : éléments composés non visés, même assez larges (5-2x8 : 190 mm × 184 mm)."""
    at = _page("5-2x8")
    assert "B.1.5" in _erreurs(at)
    assert _resistance(at, "M_r") is None and _resistance(at, "V_r") is None


def test_flexion_a_plat_refusee_mais_pas_le_cisaillement():
    """Seule la flexion selon l'axe fort est codée au feu : à plat, M_r serait trop élevé."""
    at = _page("8x12")  # poutres et longerons (tableau 6.6)
    assert _resistance(at, "M_r") is not None
    _champ(at, "feu_materiau_charges_sur_la_grande_face", "toggle").set_value(True).run()
    assert not at.exception
    assert _resistance(at, "M_r") is None and "à plat" in _erreurs(at)
    assert _resistance(at, "V_r") is not None


def test_section_effective_elancee_support_lateral():
    """
    8x16, 60 min : 74 mm × (394 - 55) mm ; d/b > 4 : refus (6.5.3.2) ; rive supérieure maintenue
    (6.5 au maximum) : M_r calculée, avec la note de B.3.6.
    """
    at = _page("8x16")
    assert "d/b" in _erreurs(at) and _resistance(at, "M_r") is None
    _champ(at, "feu_rive_superieure_maintenue", "toggle").set_value(True).run()
    assert _resistance(at, "M_r") is not None
    assert any("B.3.6" in w.value for w in _onglet(at).warning)


def test_note_pdf_du_feu():
    """La note PDF est produite avec le résumé (2 vérifications) et le nom de la charge spécifiée."""
    at = _page(feu_moment="2 kN·m", feu_cisaillement="5 kN")
    assert any(c.label == "Résistance au feu, flexion (B.6.3)" for c in at.checkbox)


def test_lantier_seulement_si_la_case_est_cochee():
    for cases, offerte in (({"flexion"}, False), ({"feu"}, True)):  # « feu » ne dépend d'aucune autre case
        with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset(cases)}):
            at = _connecte_a_l_accueil("mot-lantier")
            assert ("**Résistance au feu**" in [lien.label for lien in at.get("page_link")]) is offerte


def test_testee_une_seule_case_pour_les_trois_elements():
    assert any("En test" in w.value for w in _page().warning)
    with mock.patch.object(acces, "TESTEES", frozenset({"feu"})):
        for type_d_element in NOMS:
            assert not any("En test" in w.value for w in _page(type_d_element=type_d_element).warning)


def test_faces_et_supports_gardes_apres_un_aller_retour():
    """
    8x12 (184 mm × 286 mm), poutre dont le dessus et le dessous sont exposés et sans support latéral aux
    appuis. Poutre, poteau, poutre, puis 60, 120 et 60 min : rien ne revient à la valeur par défaut (sinon M_r
    monterait sans avertissement : dessus de nouveau protégé).
    """
    at = _page("8x12", faces=(2, 2))
    _champ(at, "feu_support_lateral_aux_appuis", "toggle").set_value(False).run()
    M_r = _resistance(at, "M_r")

    def verifier():
        assert not at.exception
        assert _champ(at, "feu_faces_dessus_dessous_poutre", "radio").value == 2
        assert _champ(at, "feu_support_lateral_aux_appuis", "toggle").value is False
        assert _resistance(at, "M_r") == M_r

    for type_d_element in ("poteau", "poutre"):
        _ouvrir(at, type_d_element)
    verifier()
    for duree in (120, 60):  # 120 min : pièce trop mince, les bascules disparaissent
        _champ(at, "feu_duree", "number_input").set_value(duree).run()
    verifier()


def test_minimum_affiche_accepte_si_on_l_entre():
    """b minimal de 180 mm : « 7 1/8 po » (180.975 mm) et non « 7 1/16 po » (179.4 mm), qui serait refusé."""
    at = _page("2x6")
    assert "180 mm (7 1/8 po)" in _erreurs(at)
    _champ(at, "feu_piece").set_value("7 1/8 x 8").run()
    assert _resistance(at, "M_r") is not None


@pytest.mark.parametrize("classement", ["MSR", "MEL"])
def test_msr_et_mel_38_mm_de_largeur_seulement(classement):
    """Tableaux 6.8 et 6.9 : « 38 mm de largeur » : pas de pièce plus large proposée (refusée, issue #214)."""
    at = _page("2x6")
    _champ(at, "feu_materiau_msr_mel", "segmented_control").set_value(classement).run()
    assert not at.exception
    assert not any((b.key or "").startswith("bouton_feu_piece_proposee") for b in at.button)
    assert any("classé visuellement" in c.value for c in at.caption)


@pytest.mark.parametrize("type_d_element", ["poutre", "poteau", "tirant"])
def test_chaque_trace_a_sa_figure(type_d_element):
    """La figure de la note PDF est tirée de la trace : toutes les vérifications au feu doivent en avoir une."""
    vues = []

    def _figure(resultat, *args, **kwargs):
        vues.append(figure(resultat, *args, **kwargs))
        return vues[-1]

    charge = {"poutre": {"feu_moment": "2 kN·m", "feu_cisaillement": "5 kN"}, "poteau": {"feu_compression": "5 kN"},
              "tirant": {"feu_traction": "5 kN"}}[type_d_element]
    with mock.patch("moteur.commun.note_de_calcul.figure", _figure):
        _page(type_d_element=type_d_element, **charge)
    faces = (2, 1) if type_d_element == "poutre" else (2, 2)
    assert vues and set(vues) == {section_au_feu(*faces)}


def test_figure_visible_meme_si_la_piece_est_trop_mince():
    svg_en_base64 = base64.b64encode(section_au_feu(2, 1).encode("utf-8")).decode("ascii")
    for piece in ("2x6", "8x8"):
        images = _onglet(_page(piece)).get("image")
        assert any(svg_en_base64 in str(image.proto) for image in images), piece


def _cliquer(at, cle):
    next(b for b in at.button if b.key == cle).click().run()
    assert not at.exception
    return at


def _textes(at):
    return [m.value for m in at.markdown] + [c.value for c in at.caption]


def test_parcours_guide():
    """Élément, pièce, exposition, faces et charge, puis la même pièce comme autre élément."""
    at = _connecte_a_l_accueil("mot-admin")
    at.switch_page(PAGE).run()
    _cliquer(at, "bouton_calcul_feu_poutre")
    assert at.session_state["feu_parcours_etape"] == "piece"
    assert any("$M_r$ = 4.42 kN·m" in t for t in _textes(at))  # résultat dès le choix de l'élément
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert at.session_state["feu_parcours_etape"] == "conditions"
    _cliquer(at, "bouton_parcours_continuer_conditions")
    _champ(at, "feu_moment").set_value("2 kN·m")
    _cliquer(at, "bouton_parcours_continuer_donnees")
    assert at.session_state["feu_parcours_etape"] == ""
    textes = _textes(at)
    assert any(t.startswith("**Pièce** : 8x8 · S-P-F") for t in textes)
    assert "**Exposition** : 60 min · milieu sec · non traité" in textes
    assert any(t.startswith("**Faces et charge** : 3 faces exposées · ") and "2.00 kN·m" in t for t in textes)
    poteau = next(b.label for b in at.button if b.key == "bouton_ouvrir_feu_poteau")
    assert "$P_r$ = 17.5 kN" in poteau and "†" in poteau  # faces et longueur jamais vues
    _cliquer(at, "bouton_ouvrir_feu_poteau")
    # Les faces d'un poteau ne sont pas celles d'une poutre : l'étape s'ouvre, la pièce et l'exposition sont gardées
    assert at.session_state["feu_parcours_etape"] == "donnees"
    assert _champ(at, "feu_faces_dessus_dessous_poteau", "radio").value == 2


def test_raison_visible_avec_le_resultat():
    """Pièce trop mince : la raison est à la place du résultat et dans la liste, jamais « données à entrer »."""
    at = _page("2x6")
    assert any(t.startswith("Pièce trop mince pour 60 min") for t in _textes(at))
    at.session_state["feu_parcours_termine"] = True
    at.run()
    assert "Pièce trop mince" in next(b.label for b in at.button if b.key == "bouton_ouvrir_feu_poteau")


def test_flexion_refusee_rappelee_avec_le_cisaillement():
    """8x16 : le cisaillement est calculé, le refus de la flexion (d/b) est rappelé avec le résultat."""
    at = _page("8x16")
    assert _resistance(at, "V_r") is not None
    assert len([w for w in at.warning if "d/b" in w.value]) == 1
