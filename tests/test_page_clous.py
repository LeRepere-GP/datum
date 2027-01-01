"""
Page Assemblages (datum-retours #30), onglet Clous (12.9.3) : application proactive (CLAUDE.md, « Rapidité ») et mêmes
valeurs dans l'onglet, le Résumé et la note PDF.

Valeurs attendues calculées à la main (CSA O86:19, 12.9.3, p. 256 à 259), pour l'onglet à son ouverture
(deux 2x6 S-P-F, durée normale, milieu sec) : 2 éléments de 38 mm, clou ordinaire de 3 po calibre 9
(tableau A.21 : d_F = 3.66 mm, longueur 76.2 mm), 4 clous, G = 0.42 (tableau A.11, S-P-F).
  t_1 = 38 mm ; pénétration = min(76.2 mm - 38 mm ; 38 mm) = 38 mm = t_2 ;
  f_1 = f_2 = 50 x 0.42 x (1 - 0.01 x 3.66) = 20.2314 MPa ;
  f_3 = 110 x 0.42^1.8 x (1 - 0.0366) = 110 x 0.209821 x 0.9634 = 22.2356 MPa
      (0.42^1.8 = exp(1.8 x ln 0.42) = exp(1.8 x -0.867501) = exp(-1.561501) = 0.209821) ;
  f_y = 50 x (16 - 3.66) = 617 MPa ;
  racine(2/3 x 22.2356 / (20.2314 + 22.2356) x 617 / 20.2314) = racine(0.349071 x 30.4972)
      = racine(10.6457) = 3.26274 ;
  mode g) = 20.2314 MPa x (3.66 mm)² x 3.26274 = 20.2314 x 13.3956 x 3.26274 = 884.24 N ;
  modes a) = b) = 20.2314 x 3.66 x 38 = 2813.8 N ; d) = e) : racine(1/6 ...) = 3.26274 / 2
      = 1.63137, + 1/5 x 38 / 3.66 = 2.07650 -> 20.2314 x 13.3956 x 3.70787 = 1004.9 N ;
  f) = 20.2314 x 13.3956 / 5 x (38 / 3.66 x 2) = 1125.5 N ;
  n_u = 884.24 N (mode g) ; N_u = 884.24 N (K_D = K_SF = K_T = 1.00) ;
  N_r = 0.8 x 884.24 N x 4 x 1 x 1.0 = 2829.6 N = 2.83 kN.
"""

import re
from unittest import mock

import acces
from tests.test_acces import _connecte, _connecte_a_l_accueil, _connecte_aux_assemblages


def _page(**valeurs):
    at = _connecte_aux_assemblages(attache="clous")
    for cle, valeur in valeurs.items():
        champs = [c for c in list(at.text_input) + list(at.number_input) if c.key == cle]
        champs[0].set_value(valeur)
    at.run()
    assert not at.exception
    return at


def _N_r(at):
    """N_r affichée dans l'onglet Clous , en kN."""
    onglet = next(t for t in at.tabs if t.label == "Clous")
    texte = next(m.value for m in onglet.markdown if m.value.startswith("$N_r = "))
    return float(re.search(r"\\text\{([\d.]+) kN", texte).group(1))


def _ligne_du_resume(at):
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    return next(l for l in tableau.splitlines() if "12.9.3" in l)


def test_resultat_deja_affiche_a_l_ouverture():
    """Principe proactif : N_r est affichée sans rien entrer (valeurs par défaut sensées)."""
    at = _page()
    assert _N_r(at) == 2.83  # kN, voir le calcul en tête du fichier
    assert any("Mode de rupture qui gouverne : g)" in c.value for c in at.caption)
    assert "Charge manquante" in _ligne_du_resume(at)


def test_ajuster_le_nombre_de_clous_et_verifier():
    """6 clous : N_r = 0.8 x 884.24 N x 6 = 4244.4 N = 4.24 kN ; N_f = 4 kN : 4 / 4.2444 = 94.24 %."""
    at = _page(clous_n_F_entre=6, clous_nf="4 kN")
    assert _N_r(at) == 4.24
    assert any(s.value == "État limite respecté : 94.24%" for s in at.success)
    assert "Conforme" in _ligne_du_resume(at)


def test_trois_elements_clou_propose():
    """
    3 éléments de 38 mm : le clou de 3 po ne convient plus (pénétration = 76.2 mm - 38 mm - 38 mm
    = 0.2 mm < 5 d_F = 18.3 mm, 12.9.2.2). Le choix « Proposé » prend le premier clou de la liste qui
    convient, sans message d'erreur. Dans l'ordre de la liste (tableau A.21) :
      - clous ordinaires de 3 1/4 po et moins : pénétration trop petite (ex. 82.55 mm - 76 mm = 6.55 mm) ;
      - 3 1/2 po calibre 8 (d_F = 4.06 mm) : 88.9 mm - 76 mm = 12.9 mm < 5 x 4.06 mm = 20.3 mm ;
      - 4 po et plus (d_F >= 4.88 mm) : élément central de 38 mm < 8 d_F = 39.04 mm (et plus) ;
      - pointes ordinaires (d_F >= 6.4 mm) : même raison ;
      - clous vrillés 2 1/2 à 3 1/2 po : pénétration trop petite (ex. 88.9 - 76 = 12.9 mm < 5 x 3.86 mm
        = 19.3 mm) ;
      - clou vrillé de 4 po calibre 7 (d_F = 4.33 mm) : central 38 mm >= 8 x 4.33 = 34.64 mm et pénétration
        101.6 - 76 = 25.6 mm >= 5 x 4.33 = 21.65 mm : proposé.
    N_r = 0.8 x 1045.08 N x 4 x 2 = 6688.5 N = 6.69 kN (calcul à la main dans
    test_verifier_resistance_laterale.py, test_trois_elements).
    """
    at = _connecte_aux_assemblages(attache="clous")
    [s for s in at.button_group if s.key == "clous_nombre_d_elements"][0].set_value(3).run()
    assert not at.exception
    assert not at.error
    liste = [s for s in at.selectbox if s.key == "clous_clou"][0]
    assert "Proposé" in liste.format_func(liste.value) and "4 po (calibre 7)" in liste.format_func(liste.value)
    assert _N_r(at) == 6.69


def test_clou_choisi_trop_court_refuse_puis_clou_propose():
    """
    Le clou de 3 po choisi dans la liste pour 3 éléments : calcul refusé (12.9.2.2, voir le test
    précédent) ; le bouton revient au clou proposé (vrillé de 4 po), N_r = 6.69 kN.
    """
    at = _connecte_aux_assemblages(attache="clous")
    [s for s in at.button_group if s.key == "clous_nombre_d_elements"][0].set_value(3).run()
    liste = [s for s in at.selectbox if s.key == "clous_clou"][0]
    trois_po = next(o for o in liste.options if "3 po (calibre 9)" in o)
    liste.select(trois_po).run()
    assert not at.exception
    assert any("12.9.2.2" in e.value for e in at.error)
    [b for b in at.button if b.key == "bouton_clous_proposition"][0].click().run()
    assert not at.exception
    assert not at.error
    assert _N_r(at) == 6.69


def test_note_pdf_avec_les_clous():
    """La vérification des clous faite (N_f entrée) est offerte dans la note PDF, sans erreur."""
    at = _page(clous_nf="2 kN")
    assert any(c.label == NOM for c in at.checkbox)
    assert any(b.label == "Télécharger la note de calcul (PDF)" for b in at.get("download_button"))


NOM = "Clous : résistance latérale (12.9.3)"


def test_epaisseur_illisible_aucun_calcul():
    """Texte illisible dans une épaisseur : aucun N_r (jamais l'épaisseur par défaut à sa place)."""
    at = _page(clous_t_tete="64 mmm")
    onglet = next(t for t in at.tabs if t.label == "Clous")
    assert not [m for m in onglet.markdown if m.value.startswith("$N_r = ")]
    assert any("Corrigez la dimension" in i.value for i in at.info)


def test_epaisseur_entree():
    """
    Élément côté tête de 19 mm (>= 3 x 3.66 = 10.98 mm) : pénétration = min(76.2 - 19 ; 38) = 38 mm ;
    t_1 = 19 mm : mode d) = f_1 d_F² (R(1/6) + 1/5 x t_1 / d_F) = 20.2314 x 13.3956 x (1.63137 + 1.03825)
    = 723.48 N, moindre que g) = 884.24 N, a) = 20.2314 x 3.66 x 19 = 1406.9 N et
    f) = 20.2314 x 13.3956 / 5 x (19 / 3.66 + 38 / 3.66) = 844.0 N ;
    N_r = 0.8 x 723.48 N x 4 = 2315.1 N = 2.32 kN.
    """
    at = _page(clous_t_tete="19 mm")
    assert _N_r(at) == 2.32


def _choisir(at, cle, valeur):
    next(s for s in at.selectbox if s.key == cle).set_value(valeur).run()
    assert not at.exception


def test_bois_different_pour_chaque_element():
    """
    Bois de chaque élément (12.9.3.2, p. 258), clou de 3 po, 38 mm + 38 mm, 4 clous :
    - côté tête S-P-F (G = 0.42), principal sapin de Douglas (G = 0.49) : f_1 = 20.2314 MPa,
      f_3 = 110 x 0.49^1.8 x 0.9634 = 29.346 MPa ; g) = 940.17 N ; N_r = 0.8 x 940.17 N x 4 = 3.01 kN ;
    - l'inverse : f_1 = 23.6033 MPa, f_3 = 22.2356 MPa ; g) = 919.29 N ; N_r = 2.94 kN.
    Calcul complet dans test_verifier_resistance_laterale.py. Colonne du tableau 12.25 : la 1re
    (espacements plus grands) dès qu'un des éléments est en sapin de Douglas.
    """
    at = _page()
    assert at.session_state["clous_categorie_d_essences"].startswith("Épinette")
    _choisir(at, "clous_bois_principal", "D Fir-L (N)")
    assert _N_r(at) == 3.01
    assert at.session_state["clous_categorie_d_essences"].startswith("Sapin de Douglas")
    _choisir(at, "clous_bois_lateral", "D Fir-L (N)")
    _choisir(at, "clous_bois_principal", "S-P-F")
    assert _N_r(at) == 2.94
    assert at.session_state["clous_categorie_d_essences"].startswith("Sapin de Douglas")
    _choisir(at, "clous_bois_lateral", "S-P-F")
    assert at.session_state["clous_categorie_d_essences"].startswith("Épinette")


def test_colonne_changee_a_la_main_gardee():
    """Colonne du tableau 12.25 choisie par l'utilisateur : un changement de bois ne la remplace pas."""
    at = _page()
    colonne = [s for s in at.button_group if s.key == "clous_categorie_d_essences"][0]
    colonne.set_value(colonne.options[0]).run()  # 1re colonne, avec du S-P-F
    _choisir(at, "clous_bois_lateral", "S-P-F MSR ou MEL, E de 8300 à 11 700 MPa")  # 2e colonne proposée
    assert at.session_state["clous_categorie_d_essences"].startswith("Sapin de Douglas")


def test_densite_de_chaque_bois_offert():
    """
    G du tableau A.11 (p. 330) pour chaque bois de la liste, le même aux deux éléments : N_r de 4 clous de
    3 po, mode g) = 50 G x 0.9634 x (3.66 mm)² x R(2/3) (calcul en tête du fichier) :
    G = 0.49 : g) = 982.63 N, N_r = 0.8 x 982.63 N x 4 = 3.14 kN ; 0.46 : 941.26 N, 3.01 kN ;
    0.42 : 884.24 N, 2.83 kN ; 0.35 : 778.60 N, 2.49 kN ; 0.47 : 955.18 N, 3.06 kN ; 0.50 : 996.17 N, 3.19 kN.
    """
    attendus = {
        "D Fir-L (N)": 3.14, "Hem-Fir (N)": 3.01, "S-P-F": 2.83, "N. Species": 2.49,
        "S-P-F MSR ou MEL, E de 8300 à 11 700 MPa": 2.83,
        "S-P-F MSR ou MEL, E de 12 400 à 13 100 MPa": 3.06,
        "S-P-F MSR ou MEL, E de 13 800 à 16 500 MPa": 3.19,
    }
    at = _page()
    assert next(s for s in at.selectbox if s.key == "clous_bois_lateral").options == list(attendus)
    for bois, N_r in attendus.items():
        _choisir(at, "clous_bois_lateral", bois)
        _choisir(at, "clous_bois_principal", bois)
        assert _N_r(at) == N_r, bois


def test_essences_nordiques_deuxieme_colonne():
    """Essences nordiques : colonne « Épinette-pin-sapin et essences nordiques » (Gabriel, 23 déc. 2026)."""
    at = _page()
    _choisir(at, "clous_bois_lateral", "N. Species")
    assert at.session_state["clous_categorie_d_essences"].startswith("Épinette")


def test_voir_plus_quatre_lignes_et_un_tableau():
    """
    datum-retours #31 : « Voir plus » = n_u (mode qui gouverne), N_u, J_F et N_r, puis les valeurs des autres
    modes sans leurs formules : a) = b) = 2813.8 N, d) = e) = 1004.9 N, f) = 1125.5 N (en tête du fichier).
    """
    voir_plus = next(e for e in _page().expander if e.label == "Voir plus :")
    *lignes, tableau = [m.value for m in voir_plus.markdown]
    assert len(lignes) == 4
    for ligne, debut in zip(lignes, ("n_u", "N_u", "J_F", "N_r")):
        assert f"${debut} = " in ligne
    assert "Mode g)" in lignes[0] and "= 884$ N" in lignes[0] and "2.83 kN" in lignes[3]
    rangees = tableau.splitlines()[2:]
    assert [r.split("|")[1].strip() for r in rangees] == ["a)", "b)", "d)", "e)", "f)"]
    assert [r.split("|")[2].strip() for r in rangees] == ["2810 N", "2810 N", "1000 N", "1000 N", "1130 N"]
    assert "frac" not in tableau


def test_fil_de_bout_sans_disposition():
    """Clouage en fil de bout : aucune disposition proposée (figure 12.16), N_r = 2829.6 N x 0.67 = 1.90 kN."""
    at = _connecte_aux_assemblages(attache="clous")
    [c for c in at.checkbox if c.key == "clous_fil_de_bout"][0].check().run()
    assert not at.exception
    assert _N_r(at) == 1.90
    onglet = next(t for t in at.tabs if t.label == "Clous")
    assert not [s for s in onglet.success if "Disposition proposée" in s.value]
    assert any("aucune disposition proposée" in c.value for c in at.caption)


def test_clouage_en_biais_deux_elements_seulement():
    at = _page()
    case = lambda: next(c for c in at.checkbox if c.key == "clous_biais")  # noqa: E731
    case().check().run()
    assert not at.exception
    en_biais = _N_r(at)
    # Trois éléments : refusé avec un message, jamais calculé comme des clous droits (12.9.3.1, issue #217)
    [s for s in at.button_group if s.key == "clous_nombre_d_elements"][0].set_value(3).run()
    assert not at.exception
    assert any("deux éléments en bois seulement" in e.value for e in at.error)
    onglet = next(t for t in at.tabs if t.label == "Clous")  # l'onglet Vis affiche sa propre N_r
    assert not [m for m in onglet.markdown if m.value.startswith("$N_r = ")]
    [s for s in at.button_group if s.key == "clous_nombre_d_elements"][0].set_value(2).run()
    assert not at.exception
    assert _N_r(at) == en_biais


def test_pose_en_biais_au_bout_d_une_piece():
    """Issue #221 : choix de la pose, affiché seulement si « Clouage en biais » est coché, gardé d'une fois à l'autre."""
    at = _page()
    case = lambda: next(c for c in at.checkbox if c.key == "clous_biais")  # noqa: E731
    pose = lambda: [c for c in at.radio if c.key == "clous_pose_en_biais"]  # noqa: E731
    assert not pose()
    case().check().run()
    assert pose()[0].value == "Pièces superposées"
    superposees = _N_r(at)
    pose()[0].set_value("Bout d'une pièce sur l'autre").run()
    assert not at.exception
    assert _N_r(at) != superposees
    assert any("aucune disposition proposée pour le bout" in c.value for c in at.caption)
    assert any("Placer les clous à $a$ = 43.9 mm" in i.value for i in at.info)  # 12 x 3.66 mm = 43.92 mm
    case().uncheck().run()
    assert not at.exception and not pose()
    case().check().run()
    assert pose()[0].value == "Bout d'une pièce sur l'autre"


def test_conditions_de_l_assemblage():
    """
    Durée courte (K_D = 1.15), bois vert et milieu humide : K_SF du tableau 12.1 ; les conditions sont
    celles de la page Assemblages, pas de la page Bois de sciage.
    Bois vert, milieu sec : K_SF = 0.80 ; N_r = 2829.6 N x 1.15 x 0.80 = 2603.2 N = 2.60 kN.
    """
    at = _page()
    [c for c in at.checkbox if c.key == "clous_vert"][0].check()
    [r for r in at.radio if r.key == "clous_duree_de_la_charge"][0].set_value("Courte (≤ 7 jours)").run()
    assert not at.exception
    assert any("K_{SF} = 0.800" in c.value and "K_D = 1.15" in c.value for c in at.caption)
    assert _N_r(at) == 2.60


def test_duree_continue_et_charges():
    """
    Durée continue : K_D = 0.65 (tableau 5.1) ; avec P_L = 2, S = 1 (5.3.2.2) : P_s = 1,
    K_D = 1 - 0.50 log(2) = 0.8495 ; N_r = 2829.6 N x 0.8495 = 2403.7 N = 2.40 kN.
    """
    at = _page()
    [r for r in at.radio if r.key == "clous_duree_de_la_charge"][0].set_value("Continue (permanente)").run()
    assert _N_r(at) == 1.84  # 2829.6 N x 0.65 = 1839.2 N
    [c for c in at.checkbox if c.key == "clous_kd_charges"][0].check().run()
    [n for n in at.number_input if n.key == "clous_kd_p_l"][0].set_value(2.0)
    [n for n in at.number_input if n.key == "clous_kd_s"][0].set_value(1.0).run()
    assert not at.exception
    assert _N_r(at) == 2.40


def test_absent_de_la_page_bois_de_sciage():
    """datum-retours #30 : l'onglet Clous n'est plus dans la page Bois de sciage."""
    assert "Clous" not in [t.label for t in _connecte("admin", "mot-admin").tabs]


def test_page_absente_sans_acces():
    """Compte sans la fonction « clous » : pas de tuile Assemblages."""
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion"})}):
        at = _connecte_a_l_accueil("mot-lantier")
        assert "**Assemblages**" not in [lien.label for lien in at.get("page_link")]


def test_bois_traite_avertissement():
    at = _connecte_aux_assemblages(attache="clous")
    [c for c in at.checkbox if c.key == "clous_bois_traite"][0].check().run()
    assert any("12.2.1.7.3" in w.value for w in at.warning)


def test_disposition_proposee_a_l_ouverture():
    """
    Disposition proposée (12.9.2.1, tableau 12.25), sans tableau des espacements : face = 140 mm
    (2x6), É-P-S, d_F = 3.66 mm : e = 14.64 mm, S_Q = 29.28 mm ; rangées maximales =
    plancher((140 - 29.28) / 29.28) + 1 = 4 ; 4 clous : 4 rangées de 1 clou ; chevauchement minimal
    = 2 a = 2 x 43.92 = 87.84 mm. La figure de l'assemblage et celle des modes sont affichées.
    """
    at = _page()
    onglet = next(t for t in at.tabs if t.label == "Clous")
    assert any(m.value.startswith("Disposition proposée : 4 rangées de 1 clou") for m in onglet.success)
    assert not [m for m in onglet.markdown if "Espacements minimaux" in m.value]
    assert any("Modes de rupture de 12.9.3.2" in c.value for c in onglet.caption)


def test_espacements_affiches_comme_des_minimums():
    """
    datum-retours #37 : les valeurs du tableau 12.25 sont des minimums, écrits « ≥ » devant chaque valeur.
    É-P-S (2e colonne), d_F = 3.66 mm : S_P = 16 x 3.66 mm = 58.56 mm, S_Q = 8 x 3.66 mm = 29.28 mm,
    a = 12 x 3.66 mm = 43.92 mm, e = 4 x 3.66 mm = 14.64 mm. Affichés arrondis vers le haut (jamais sous le minimum).
    """
    at = _page()
    onglet = next(t for t in at.tabs if t.label == "Clous")
    texte = next(c.value for c in onglet.caption if c.value.startswith("Espacements minimaux (tableau 12.25)"))
    for symbole, valeur in (("S_P", "58.6"), ("S_Q", "29.3"), ("a", "44 mm"), ("e", "14.7")):
        assert f"${symbole}$ ≥ {valeur}" in texte


def test_clous_qui_n_entrent_pas_dans_le_chevauchement():
    """
    6 clous, chevauchement de 100 mm : plancher((100 - 87.84) / 58.56) + 1 = 1 clou par rangée, 4 rangées,
    donc 4 clous au plus. Proposé : plafond(6 / 4) = 2 clous par rangée, 3 rangées ;
    chevauchement minimal = 87.84 + 58.56 = 146.4 mm. N_r reste affichée.
    """
    at = _page(clous_n_F_entre=6, clous_chevauchement="100 mm")
    onglet = next(t for t in at.tabs if t.label == "Clous")
    erreur = next(e.value for e in onglet.error if "n'entrent pas" in e.value)
    assert "4 clous au plus" in erreur and "3 rangées de 2 clous" in erreur
    assert _N_r(at) == 4.24


def _donnees_des_clous(at):
    """Champ du nombre de clous et texte de la proposition de l'onglet Clous."""
    champ = next(n for n in at.number_input if n.key == "clous_n_F_entre")
    onglet = next(t for t in at.tabs if t.label == "Clous")
    return champ, [m.value for m in onglet.markdown if m.value.startswith("**Proposé : ")]


def test_nombre_de_clous_propose_selon_N_f():
    """
    datum-retours #36 : un clou de 3 po résiste à 0.8 x 884.24 N = 707.4 N. N_f = 4 kN :
    4000 N / 707.4 N = 5.65, donc 6 clous ; N_r = 6 x 707.4 N = 4244.4 N ; ratio = 94.24 %.
    Sans N_f : 4 clous par défaut, sans proposition écrite.
    """
    at = _page()
    champ, propositions = _donnees_des_clous(at)
    assert champ.value is None and champ.placeholder == "Proposé : 4" and not propositions
    at = _page(clous_nf="4 kN")
    champ, propositions = _donnees_des_clous(at)
    assert champ.value is None and champ.placeholder == "Proposé : 6"
    assert propositions[0].startswith("**Proposé : 6 clous**") and "3 po (calibre 9)" in propositions[0]
    assert _N_r(at) == 4.24
    assert any(s.value == "État limite respecté : 94.24%" for s in at.success)


def test_nombre_de_clous_entre_garde_la_priorite():
    """
    5 clous entrés, N_f = 4 kN : N_r = 5 x 707.4 N = 3537 N < 4000 N : état limite dépassé, jamais
    remplacé par la proposition. Champ vidé : la proposition (6 clous) revient.
    """
    at = _page(clous_n_F_entre=5, clous_nf="4 kN")
    champ, propositions = _donnees_des_clous(at)
    assert champ.value == 5 and not propositions
    assert _N_r(at) == 3.54
    assert "Non conforme" in _ligne_du_resume(at)
    champ.set_value(None).run()
    assert not at.exception
    assert _N_r(at) == 4.24


def test_nombre_propose_avec_un_clou_entre_a_la_main():
    """Même clou entré à la main (d_F = 3.66 mm, 76.2 mm), N_f = 4 kN : 6 clous aussi."""
    at = _connecte_aux_assemblages(attache="clous")
    [t for t in at.toggle if t.key == "clous_a_la_main"][0].set_value(True).run()
    for cle, valeur in (("clous_d_F", "3.66 mm"), ("clous_longueur", "76.2 mm"), ("clous_nf", "4 kN")):
        [c for c in at.text_input if c.key == cle][0].set_value(valeur)
    at.run()
    assert not at.exception
    champ, propositions = _donnees_des_clous(at)
    assert champ.placeholder == "Proposé : 6" and propositions
    assert _N_r(at) == 4.24


def test_tres_grande_charge_sans_plantage():
    """
    N_f entrée en N au lieu de kN (1 000 000 kN) : 1e9 N / 707.392 N = environ 1 413 600 clous proposés ; la
    page et la note PDF ne plantent pas (la figure dessine au plus 31 clous par rangée et 11 rangées).
    """
    at = _page(clous_nf="1000000 kN")
    champ, propositions = _donnees_des_clous(at)
    assert int(champ.placeholder.split(" : ")[1]) > 1_000_000 and propositions
    assert any(b.label == "Télécharger la note de calcul (PDF)" for b in at.get("download_button"))


def test_trois_elements_de_bois_differents():
    """
    3 éléments, bois de chacun au choix. Latéraux D Fir-L (tête) et S-P-F (pointe), central S-P-F :
    f_1 avec la plus petite densité (0.42), donc la N_r de trois éléments en S-P-F (6.69 kN), mais la
    1re colonne du tableau 12.25, exigée par le sapin de Douglas.
    Les deux latéraux en D Fir-L : n_u = 1143.08 N (test_verifier_resistance_laterale.py),
    N_r = 0.8 x 1143.08 N x 4 x 2 = 7315.7 N = 7.32 kN.
    """
    at = _page()
    [s for s in at.button_group if s.key == "clous_nombre_d_elements"][0].set_value(3).run()
    _choisir(at, "clous_bois_lateral", "D Fir-L (N)")
    assert _N_r(at) == 6.69
    assert at.session_state["clous_categorie_d_essences"].startswith("Sapin de Douglas")
    _choisir(at, "clous_bois_cote_pointe", "D Fir-L (N)")
    assert _N_r(at) == 7.32


def test_angle_entre_les_pieces():
    """
    datum-retours #35 : à 90°, deux 2x6 (140 mm) : 2 rangées de 2 clous, dépassement de 43.92 - 40.72 = 3.20 mm ;
    N_r inchangée (2.83 kN). 12 clous : 4 x 2 + 3 = 11 au plus, donc une erreur. Retour à 0° : chevauchement.
    """
    at = _page(clous_angle=90)
    assert _N_r(at) == 2.83
    assert any("2 rangées de 2 clous. L'élément incliné dépasse" in s.value for s in at.success)
    assert "clous_chevauchement" not in [c.key for c in at.text_input]
    at = _page(clous_angle=90, clous_n_F_entre=12)
    assert any("11 au plus" in e.value for e in at.error)
    [n for n in at.number_input if n.key == "clous_angle"][0].set_value(0).run()
    assert not at.exception
    assert "clous_chevauchement" in [c.key for c in at.text_input]


def test_clous_non_centres():
    """7 clous dans 150 mm de chevauchement : avertissement, 8 clous proposés (groupe centré, règle de Gabriel)."""
    at = _page(clous_n_F_entre=7, clous_chevauchement="150 mm")
    assert any("Prendre 8 clous" in w.value and "7 clous : 2, 3 et 2" in w.value for w in at.warning)
    at = _page(clous_n_F_entre=7, clous_angle=45)
    assert any("Prendre 8 clous" in w.value for w in at.warning)


def test_trop_de_clous_impair():
    """
    13 clous dans 150 mm : 11 au plus, donc une erreur (et pas de plantage). Proposé : 4 rangées de 3 clous et
    1 clou décalé, 2 x 43.92 + 2 x 58.56 = 204.96 mm de chevauchement.
    """
    at = _page(clous_n_F_entre=13, clous_chevauchement="150 mm")
    assert any("11 clous au plus" in e.value and "4 rangées de 3 clous et 1 clou décalé" in e.value for e in at.error)


def test_clous_decales_proposes():
    """10 clous, chevauchement de 150 mm : 8 clous alignés au plus, donc 2 clous décalés (12.9.2.1)."""
    at = _page(clous_n_F_entre=10, clous_chevauchement="150 mm")
    assert any("4 rangées de 2 clous et 2 clous décalés entre les files" in s.value for s in at.success)


def test_plaque_d_acier_cote_tete():
    """
    Acier doux choisi : un résultat est déjà affiché avec 6 mm d'acier 350W sur 38 mm de S-P-F.
    t_2 = min(76.2 mm - 6 mm ; 38 mm) = 38 mm ; mode g) = 1270.68 N (test_plaque_cote_tete.py), N_r = 0.8 x
    1270.68 N x 4 = 4066 N = 4.07 kN. L'avertissement sur la plaque est visible, le bois côté tête et l'angle non.
    """
    at = _page()
    _choisir(at, "clous_materiau_cote_tete", "Plaque d'acier doux (CSA S16)")
    assert _N_r(at) == 4.07
    assert any("la plaque elle-même n'est pas vérifiée" in w.value for w in at.warning)
    assert "clous_bois_lateral" not in [s.key for s in at.selectbox]
    assert "clous_angle" not in [n.key for n in at.number_input]
    # A36, f_u = 400 MPa : f_1 = 1200 MPa ; g) = 1200 x 13.3956 x racine(2/3 x 22.2356 / 1222.2356 x 617 / 1200)
    # = 16074.72 x racine(0.00623607) = 16074.72 x 0.0789688 = 1269.40 N ; N_r = 4062 N = 4.06 kN
    _choisir(at, "clous_nuance_acier_doux", "A36 (ASTM A36/A36M)")
    assert _N_r(at) == 4.06


def test_plaque_f_u_entree_a_la_main():
    """« Autre acier » : aucun calcul sans f_u, puis N_r avec la valeur entrée (450 MPa : 4.07 kN)."""
    at = _page()
    _choisir(at, "clous_materiau_cote_tete", "Plaque d'acier doux (CSA S16)")
    _choisir(at, "clous_nuance_acier_doux", "Autre acier")
    assert any("Entrez $f_u$" in i.value for i in at.info)
    next(n for n in at.number_input if n.key == "clous_f_u_acier_doux").set_value(450.0)
    at.run()
    assert not at.exception
    assert _N_r(at) == 4.07


def test_chaque_materiau_a_son_epaisseur():
    """Une épaisseur de bois entrée (64 mm) ne devient pas celle de la plaque ; elle ne sert qu'au bois."""
    at = _page(clous_t_tete="64 mm")
    _choisir(at, "clous_materiau_cote_tete", "Contreplaqué de résineux canadiens ou OSB")
    assert next(t.value for t in at.text_input if t.key == "clous_t_tete_contreplaque_ou_osb") == ""
    assert any(c.value.startswith("= 12.5 mm") and "par défaut" in c.value for c in at.caption)
    assert any("la plaque elle-même n'est pas vérifiée" in w.value for w in at.warning)


def test_plaque_absente_a_trois_elements():
    at = _page()
    _choisir(at, "clous_materiau_cote_tete", "Tôle d'acier formé à froid (CSA S136)")
    next(b for b in at.button_group if b.key == "clous_nombre_d_elements").set_value(3)
    at.run()
    assert not at.exception
    assert "clous_materiau_cote_tete" not in [s.key for s in at.selectbox]
    # Onglet Clous seulement : l'onglet Boulons, avec ses plaques d'acier par défaut, a le même avertissement
    onglet = next(t for t in at.tabs if t.label == "Clous")
    assert not any("la plaque elle-même" in w.value for w in onglet.warning)


def test_aller_retour_de_materiau_garde_les_entrees():
    """
    Revue de la PR #203 : bois, plaque, bois garde l'essence et l'angle ; une f_u entrée à la main survit à un
    changement de matériau ; la plaque choisie revient après un passage à 3 éléments.
    """
    def valeur(champs, cle):
        return next(c.value for c in champs if c.key == cle)

    def elements(nombre):
        next(b for b in at.button_group if b.key == "clous_nombre_d_elements").set_value(nombre).run()
        assert not at.exception

    materiau, acier, tole = "clous_materiau_cote_tete", "Plaque d'acier doux (CSA S16)", "Tôle d'acier formé à froid (CSA S136)"
    at = _page(clous_angle=45)
    _choisir(at, "clous_bois_lateral", "N. Species")
    N_r_du_bois = _N_r(at)
    _choisir(at, materiau, acier)
    _choisir(at, "clous_nuance_acier_doux", "Autre acier")
    next(n for n in at.number_input if n.key == "clous_f_u_acier_doux").set_value(300.0).run()
    _choisir(at, materiau, tole)
    _choisir(at, materiau, acier)
    assert valeur(at.selectbox, "clous_nuance_acier_doux") == "Autre acier"
    assert valeur(at.number_input, "clous_f_u_acier_doux") == 300
    elements(3)
    elements(2)
    assert valeur(at.selectbox, materiau) == acier
    _choisir(at, materiau, "Bois")
    assert valeur(at.selectbox, "clous_bois_lateral") == "N. Species"
    assert valeur(at.number_input, "clous_angle") == 45
    assert _N_r(at) == N_r_du_bois
