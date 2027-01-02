"""
Parcours guidé de la page Assemblages (demande de Gabriel, 1er janv. 2027 : « le même principe pour tous les outils ») :
attache, éléments, conditions, puis charge et nombre ; même assemblage avec une autre attache, sans rien ressaisir.
"""

import interface_unites as iu
from tests.test_acces import _connecte_aux_assemblages


def _cliquer(at, cle):
    next(b for b in at.button if b.key == cle).click().run()
    assert not at.exception
    return at


def _champ(at, cle):
    champs = [*at.text_input, *at.number_input, *at.selectbox, *at.checkbox, *at.radio, *at.button_group, *at.toggle]
    return next(c for c in champs if c.key == cle)


def _entrer(at, **valeurs):
    for cle, valeur in valeurs.items():
        _champ(at, cle).set_value(valeur)
        at.run()
    assert not at.exception
    return at


def _ouverte(at):
    return at.session_state["assemblages_parcours_etape"]


def _textes(at):
    return [m.value for m in at.markdown] + [c.value for c in at.caption]


def test_parcours_des_clous():
    """Quatre étapes dans l'ordre, résultat visible dès le choix de l'attache, valeurs sur les étapes repliées."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    assert _ouverte(at) == "piece"
    # N_r = 2.83 kN : calcul à la main en tête de test_page_clous.py
    assert any(t.startswith("$N_r$ = 2.83 kN") for t in _textes(at))
    assert any("Provisoire, à confirmer : éléments, conditions, charge et nombre." == t for t in _textes(at))
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert _ouverte(at) == "conditions"
    _cliquer(at, "bouton_parcours_continuer_conditions")
    assert _ouverte(at) == "donnees"
    _cliquer(_entrer(at, clous_nf="2 kN"), "bouton_parcours_continuer_donnees")
    assert _ouverte(at) == ""
    textes = _textes(at)
    assert any(t.startswith("**Éléments** : 2 x 38 mm") and t.endswith("S-P-F") for t in textes)
    assert "**Conditions** : durée normale · milieu sec" in textes
    # 2 kN / (0.8 x 884.24 N) = 2.83 : 3 clous, plus un pour centrer le groupe au besoin
    assert any(t.startswith("**Charge et nombre** : $N_f$ = 2.00 kN · ") and "clous" in t for t in textes)


def test_meme_assemblage_avec_des_vis():
    """Les éléments, les conditions, la pose et la charge des clous passent aux vis ; seule la dernière étape s'ouvre."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    _entrer(at, clous_t_tete="19 mm", clous_bois_principal="D Fir-L (N)", clous_angle=90,
            clous_milieu_humide=True, clous_duree_de_la_charge="Courte (≤ 7 jours)")
    _cliquer(_cliquer(at, "bouton_parcours_continuer_piece"), "bouton_parcours_continuer_conditions")
    _cliquer(_entrer(at, clous_nf="1 kN"), "bouton_parcours_continuer_donnees")
    _cliquer(at, "bouton_ouvrir_vis")
    assert _ouverte(at) == "donnees" and at.session_state["assemblages_parcours_calcul"] == "vis"
    for fin, valeur in (("t_tete", "19 mm"), ("bois_principal", "D Fir-L (N)"), ("angle", 90), ("milieu_humide", True),
                        ("duree_de_la_charge", "Courte (≤ 7 jours)"), ("nf", "1 kN")):
        assert _champ(at, f"vis_{fin}").value == valeur, fin
    assert _champ(at, "vis_categorie_d_essences").value == _champ(at, "clous_categorie_d_essences").value
    # Les clous ont leur charge : leur résultat est montré et ils se rouvrent sans rien perdre
    clous = next(b.label for b in at.button if b.key == "bouton_ouvrir_clous")
    assert "$N_r$ = " in clous
    _entrer(at, vis_t_tete="25 mm")
    _cliquer(at, "bouton_ouvrir_clous")
    assert _champ(at, "clous_t_tete").value == "19 mm"


def test_plaque_reprise_avec_sa_nuance():
    """Un champ affiché selon un autre choix (épaisseur de la plaque, f_u entrée à la main) est repris aussi."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    _entrer(at, clous_materiau_cote_tete="Plaque d'acier doux (CSA S16)")
    _entrer(at, clous_t_tete_acier_doux="5 mm", clous_nuance_acier_doux="Autre acier")
    _entrer(at, clous_f_u_acier_doux=410.0)
    _cliquer(at, "bouton_parcours_defaut_piece")
    _cliquer(at, "bouton_parcours_continuer_donnees")
    assert any("la plaque elle-même" in w.value for w in at.warning)
    _cliquer(at, "bouton_ouvrir_vis")
    assert _champ(at, "vis_t_tete_acier_doux").value == "5 mm" and _champ(at, "vis_f_u_acier_doux").value == 410


def test_boulons_pieces_a_choisir():
    """Les boulons reprennent les conditions et la charge, jamais les pièces : l'étape « Éléments » reste à faire."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    _entrer(at, clous_vert=True)
    _cliquer(at, "bouton_parcours_defaut_piece")
    _cliquer(_entrer(at, clous_nf="3 kN"), "bouton_parcours_continuer_donnees")
    _cliquer(at, "bouton_ouvrir_boulons")
    assert _ouverte(at) == "piece"
    assert _champ(at, "boulons_vert").value is True and _champ(at, "boulons_nf").value == "3 kN"
    assert any(t == "Provisoire, à confirmer : éléments, conditions, charge et nombre." for t in _textes(at))


def test_etapes_faites_propres_a_chaque_attache():
    """Les éléments confirmés pour les clous ne sont pas confirmés pour les vis, qui ont leurs propres champs."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    _cliquer(at, "bouton_parcours_defaut_piece")
    _cliquer(at, "bouton_parcours_modifier_calcul")
    _cliquer(at, "bouton_calcul_vis")
    assert _ouverte(at) == "piece"
    _cliquer(at, "bouton_parcours_modifier_calcul")
    _cliquer(at, "bouton_calcul_clous")
    assert _ouverte(at) == "donnees"


def test_dimension_refusee_rouvre_les_elements():
    """« Continuer » juste après une épaisseur illisible : l'étape se rouvre, avec son message."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    _champ(at, "clous_t_tete").set_value("19 mmm")
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert _ouverte(at) == "piece" and _champ(at, "clous_t_tete").value == "19 mmm"


def test_clous_qui_n_entrent_pas_rappeles_avec_le_resultat():
    """« Conforme » ne cache pas des clous qui n'entrent pas dans la face : rappel à côté du résultat, étape repliée."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_clous")
    _entrer(at, clous_largeur_de_la_face="38 mm", clous_chevauchement="100 mm")
    _cliquer(at, "bouton_parcours_defaut_piece")
    _entrer(at, clous_nf="1 kN")
    _cliquer(_entrer(at, clous_n_F_entre=40), "bouton_parcours_continuer_donnees")
    assert any("n'entre pas dans l'assemblage" in w.value for w in at.warning)


def test_pages_au_parcours_independant():
    """Bois de sciage et Assemblages gardent chacun leur étape (clés séparées)."""
    at = _cliquer(_connecte_aux_assemblages(), "bouton_calcul_vis")
    at.switch_page("pages/1_Bois de sciage.py").run()
    assert not at.exception and at.session_state["parcours_calcul"] == ""
    _cliquer(at, "bouton_calcul_flexion")
    assert at.session_state["assemblages_parcours_calcul"] == "vis"


def _terminer(attache, **valeurs):
    """Parcours fait au complet pour une attache, avec ses entrées."""
    at = _entrer(_connecte_aux_assemblages(attache=attache), **valeurs)
    return _cliquer(_cliquer(at, "bouton_parcours_defaut_piece"), "bouton_parcours_continuer_donnees")


def test_reprise_apres_un_changement_d_unite():
    """« 5 » entré en kN reste 5 kN pour les vis, même si les charges sont affichées en lb au moment de la reprise."""
    at = _terminer("clous", clous_nf="5")
    at.session_state[iu.CHARGES] = iu.IMPERIAL
    # Champ vide des vis, gardé dans le navigateur par une version précédente : il ne doit rien remplacer
    at.session_state["memoire_des_entrees_en_attente"] = {
        "vis_nf": "", "_vis_nf__metrique": None, "_vis_nf__texte_lu": ""}
    at.run()
    _cliquer(at, "bouton_ouvrir_vis")
    assert at.session_state["_vis_nf__metrique"] == 5
    assert not [c for c in at.session_state["memoire_des_entrees_en_attente"] if "vis_nf" in c]


def test_bois_vert_et_incise_des_boulons_repris():
    """« 4x6 vert » et « Bois incisé » : bois vert et traité pour les clous ; leurs conditions restent à confirmer."""
    at = _terminer("boulons", boulons_entre_acier_piece="4x6 vert", boulons_bois_incise=True, boulons_nf="2 kN")
    _cliquer(at, "bouton_ouvrir_clous")
    assert _champ(at, "clous_vert").value is True and _champ(at, "clous_bois_traite").value is True
    assert at.session_state["assemblages_parcours_faites_clous"] == "calcul"


def test_etape_jamais_confirmee_ne_le_devient_pas():
    """Boulons ouverts sans rien confirmer, puis vis : aucune étape des vis n'est confirmée."""
    at = _terminer("clous", clous_nf="2 kN")
    _cliquer(_cliquer(at, "bouton_parcours_modifier_calcul"), "bouton_calcul_boulons")
    _cliquer(at, "bouton_ouvrir_vis")
    assert at.session_state["assemblages_parcours_faites_vis"] == "calcul"


def test_conditions_des_clous_a_confirmer_apres_des_vis():
    """Rivetés et diaphragme (J_B et J_D) n'existent pas pour les vis : l'étape Conditions des clous s'ouvre."""
    at = _cliquer(_terminer("vis", vis_nf="2 kN"), "bouton_ouvrir_clous")
    assert _ouverte(at) == "conditions"


def test_arrachement_des_vis_non_repris():
    at = _terminer("vis", vis_arrachement=True, vis_nf="1 kN", vis_pfw="1 kN")
    bouton = next(b for b in at.button if b.key == "bouton_ouvrir_clous")
    assert "même charge latérale, sans l'arrachement" in bouton.label
    _cliquer(at, "bouton_ouvrir_clous")
    rappel = "charge d'arrachement entrée pour une autre attache n'est pas vérifiée"
    assert any(rappel in w.value for w in at.warning)
    # Encore rappelé après une deuxième reprise, des clous vers les boulons
    assert "sans l'arrachement" in next(b.label for b in at.button if b.key == "bouton_ouvrir_boulons")
    _cliquer(at, "bouton_ouvrir_boulons")
    assert any(rappel in w.value for w in at.warning)


def test_vis_avec_seulement_un_arrachement_jamais_ecrasees():
    """P_fw cachée par « Vissage en biais » : ces vis ont quand même leur charge, donc leurs entrées sont gardées."""
    at = _terminer("vis", vis_arrachement=True, vis_pfw="3 kN", vis_biais=True)
    _cliquer(_cliquer(at, "bouton_parcours_modifier_calcul"), "bouton_calcul_clous")
    assert "ses propres entrées" in next(b.label for b in at.button if b.key == "bouton_ouvrir_vis")


def test_condition_cochee_en_meme_temps_que_la_reprise():
    """« Bois vert » coché et reprise cliquée dans le même passage : les clous sont en bois vert aussi."""
    at = _terminer("boulons", boulons_nf="2 kN")
    _champ(at, "boulons_vert").set_value(True)
    _cliquer(at, "bouton_ouvrir_clous")
    assert _champ(at, "clous_vert").value is True


def test_attache_avec_sa_charge_jamais_ecrasee():
    """Vis à trois éléments en biais : calcul refusé, mais leur charge de 9 kN n'est pas remplacée par celle des clous."""
    at = _terminer("clous", clous_nf="2 kN")
    _cliquer(_cliquer(at, "bouton_parcours_modifier_calcul"), "bouton_calcul_vis")
    _entrer(at, vis_nf="9 kN", vis_nombre_d_elements=3, vis_biais=True)
    _cliquer(_cliquer(at, "bouton_parcours_modifier_calcul"), "bouton_calcul_clous")
    assert "ses propres entrées" in next(b.label for b in at.button if b.key == "bouton_ouvrir_vis")
    _cliquer(at, "bouton_ouvrir_vis")
    assert _champ(at, "vis_nf").value == "9 kN" and _champ(at, "vis_nombre_d_elements").value == 3


def test_charge_gardee_dans_le_navigateur_jamais_ecrasee():
    """Vis entrées avant cette version, pas encore ouvertes : leurs champs sont affichés, pas remplacés."""
    at = _terminer("clous", clous_nf="2 kN")
    at.session_state["memoire_des_entrees_en_attente"] = {"vis_nf": "7 kN"}
    at.run()
    assert "ses propres entrées" in next(b.label for b in at.button if b.key == "bouton_ouvrir_vis")


def test_resistance_des_boulons_sans_charge():
    """Proactif : la charge maximale des boulons est affichée à côté, avant d'entrer N_f (voir test_page_boulons.py)."""
    at = _connecte_aux_assemblages(attache="boulons")
    assert any(t.startswith("$N_f$ maximale = 19.4 kN") for t in _textes(at))


def test_arrachement_repris_entre_les_vis_et_les_tire_fond():
    """Les deux vérifient l'arrachement : P_fw suit ; les pièces restent à choisir."""
    at = _terminer("vis", vis_arrachement=True, vis_nf="1 kN", vis_pfw="1.5 kN", vis_milieu_humide=True)
    assert "sans l'arrachement" not in next(b.label for b in at.button if b.key == "bouton_ouvrir_tirefond")
    _cliquer(at, "bouton_ouvrir_tirefond")
    assert _ouverte(at) == "piece"
    for fin, valeur in (("arrachement", True), ("nf", "1 kN"), ("pfw", "1.5 kN"), ("milieu_humide", True)):
        assert _champ(at, f"tirefond_{fin}").value == valeur, fin
    assert not any("n'est pas vérifiée ici" in w.value for w in at.warning)
    # Les boulons n'ont pas d'arrachement : dit sur le bouton, puis dans leur étape
    assert "sans l'arrachement" in next(b.label for b in at.button if b.key == "bouton_ouvrir_boulons")
    _cliquer(at, "bouton_ouvrir_boulons")
    assert any("n'est pas vérifiée ici" in w.value for w in at.warning)


def test_bois_vert_et_incise_des_tire_fond_repris():
    at = _terminer("tirefond", tirefond_principal_piece="6x6 vert", tirefond_bois_incise=True, tirefond_nf="2 kN")
    _cliquer(at, "bouton_ouvrir_boulons")
    for fin in ("vert", "bois_traite", "bois_incise"):
        assert _champ(at, f"boulons_{fin}").value is True, fin


def test_arrachement_des_tire_fond_perdu_en_passant_par_les_boulons():
    """Tire-fond, boulons, puis vis : P_fw n'a pas suivi, l'onglet des vis le dit."""
    at = _terminer("tirefond", tirefond_arrachement=True, tirefond_nf="2 kN", tirefond_pfw="5 kN")
    _cliquer(at, "bouton_ouvrir_boulons")
    _cliquer(at, "bouton_ouvrir_vis")
    assert any("n'est pas vérifiée ici" in w.value for w in at.warning)
