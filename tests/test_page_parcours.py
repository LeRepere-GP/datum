"""
Parcours guidé de la page Bois de sciage (interface_parcours.py ; choix de Gabriel, 1er janv. 2027) : grille des
calculs, étapes ouvertes une à la fois, résultat au bas de l'écran et autres résistances de la pièce à la fin.

Les étapes repliées sont cachées par le CSS, jamais retirées : les tests lisent l'état et les règles CSS. Valeurs
attendues (2-2x6 S-P-F n° 1/n° 2) : M_r = 0.9 x (11.8 MPa x 1.10) x 76 mm x (140 mm)² / 6 x 1.4
= 4 060 351 N·mm = 4.06 kN·m ; 3.5 kN·m / 4.060351 kN·m = 86.20 %.
V_r = 0.9 x (1.5 MPa x 1.10) x 2/3 x (76 mm x 140 mm) x 1.4 = 14 747 N = 14.7 kN.
"""

from unittest import mock

import acces
from tests.test_acces import _connecte


def _cliquer(at, cle):
    next(b for b in at.button if b.key == cle).click().run()
    assert not at.exception
    return at


def _caches(at):
    """Classes cachées par le parcours (première règle « display: none » de commencer())."""
    css = next(h.proto.body for h in at.get("html") if ".st-key-parcours_" in h.proto.body and "dashed" in h.proto.body
               or ".st-key-parcours_onglets" in h.proto.body)
    return css.split("{")[0]


def _ouverte(at):
    return [e for e in ("calcul", "piece", "conditions", "donnees") if f"parcours_{e}_corps" not in _caches(at)]


def _textes(at):
    return [m.value for m in at.markdown]


def test_ouverture_tous_les_calculs_visibles():
    at = _connecte("admin", "mot-admin")
    assert _ouverte(at) == ["calcul"]
    grille = [b.label for b in at.button if (b.key or "").startswith("bouton_calcul_")]
    assert len(grille) == 8 and "Résistance au feu" in grille
    # Le feu est dans sa propre famille (annexe B)
    assert "**Bois de sciage (chapitre 6)**" in _textes(at) and "**Résistance au feu (annexe B)**" in _textes(at)
    assert ".st-key-parcours_fin" in _caches(at)


def test_parcours_complet():
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_flexion")
    assert _ouverte(at) == ["piece"]
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert _ouverte(at) == ["conditions"]
    assert "**Pièce** : 2-2x6 · S-P-F · n1-n2" in _textes(at)
    _cliquer(at, "bouton_parcours_continuer_conditions")
    assert _ouverte(at) == ["donnees"]
    assert "**Conditions** : durée normale · milieu sec · non traité" in _textes(at)
    # Plis pas fixés : aucune résistance dans la barre
    assert any(t.startswith("**Moment de flexion** : pas encore calculé") for t in _textes(at))
    [t for t in at.toggle if t.key == "flex_plis_fixes"][0].set_value(True)
    [t for t in at.text_input if t.key == "flex_mf"][0].set_value("3.5 kN·m").run()
    assert any(
        t.startswith("**Moment de flexion** : $M_r$ = 4.06 kN·m · ") and "**86.20 %**" in t and "Conforme" in t
        for t in _textes(at)
    )
    assert "Provisoire, à confirmer : données et charge." in [c.value for c in at.caption]
    _cliquer(at, "bouton_parcours_continuer_donnees")
    assert _ouverte(at) == [] and ".st-key-parcours_fin" not in _caches(at)
    assert "**Données et charge** : $M_f$ = 3.50 kN·m" in _textes(at)
    assert not [c for c in at.caption if c.value.startswith("Provisoire")]
    # Autres résistances de la même pièce, sans rien ressaisir
    assert any(t.startswith("**Cisaillement**") and "$V_r$ = 14.7 kN" in t for t in _textes(at))
    assert not [b for b in at.button if b.key == "bouton_ouvrir_flexion"]


def test_autre_calcul_garde_la_piece_et_modifier_une_valeur():
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_flexion")
    _cliquer(at, "bouton_parcours_defaut_piece")  # raccourci : pièce et conditions par défaut
    assert _ouverte(at) == ["donnees"]
    _cliquer(at, "bouton_parcours_continuer_donnees")
    _cliquer(at, "bouton_ouvrir_cisaillement")
    assert _ouverte(at) == ["donnees"] and at.session_state["parcours_onglets"] == "Cisaillement"
    _cliquer(at, "bouton_parcours_continuer_donnees")
    # Modifier une seule étape, puis « Terminé » : tout se replie, sans repasser par les autres
    _cliquer(at, "bouton_parcours_modifier_piece")
    assert _ouverte(at) == ["piece"]
    [t for t in at.text_input if t.key == "piece"][0].set_value("2x10").run()
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert _ouverte(at) == [] and any(t.startswith("**Pièce** : 2x10 ") for t in _textes(at))


def test_piece_refusee_reste_ouverte():
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_flexion")
    [t for t in at.text_input if t.key == "piece"][0].set_value("abc").run()
    assert not at.exception and at.error
    assert _ouverte(at) == ["piece"]
    assert not [b for b in at.button if b.key == "bouton_parcours_continuer_piece"]


def test_calcul_garde_mais_plus_offert():
    """Un calcul gardé dans le navigateur, puis retiré du compte : retour au choix du calcul."""
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"cisaillement"})}):
        at = _connecte("lantier", "mot-lantier")
        at.session_state["parcours_calcul"] = "flexion"
        at.session_state["parcours_etape"] = "donnees"
        at.run()
    assert not at.exception
    assert _ouverte(at) == ["calcul"] and at.session_state["parcours_calcul"] == ""


def test_piece_refusee_puis_continuer_rouvre_l_etape():
    """Revue de la PR #235 : « Continuer » juste après une pièce illisible laissait la page vide, sans message."""
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_flexion")
    [t for t in at.text_input if t.key == "piece"][0].set_value("abc")
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert _ouverte(at) == ["piece"] and any("abc" in e.value for e in at.error)
    assert "piece" not in at.session_state["parcours_faites"]
    # Une fois la pièce corrigée, le parcours continue
    [t for t in at.text_input if t.key == "piece"][0].set_value("2x8").run()
    _cliquer(at, "bouton_parcours_continuer_piece")
    assert _ouverte(at) == ["conditions"]


def test_avertissements_rappeles_apres_termine():
    """Revue de la PR #235 : L non entrée (8 pi par défaut) et calcul en test restent visibles près du résultat."""
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_compression_parallele")
    _cliquer(at, "bouton_parcours_defaut_piece")
    _cliquer(at, "bouton_parcours_continuer_donnees")
    notes = [c.value for c in at.caption]
    assert "† Valeurs par défaut, voir « Données et charge »." in notes  # barre du cellulaire
    assert any(n.startswith("† Longueur") and "8 pi" in n for n in notes)  # panneau de l'ordinateur
    assert notes.count("En test : vérifiez les résultats avant de les utiliser.") == 2


def test_verification_demandee_mais_incomplete_reste_visible():
    """
    Revue de la PR #235 : charge près de l'appui cochée, sans sa longueur d'appui. Q_r est conforme, mais Q'_r
    (6.5.6.3) n'est pas calculée : elle doit rester affichée à côté.
    """
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_compression_perpendiculaire")
    [t for t in at.text_input if t.key == "cp_rf"][0].set_value("5 kN").run()
    assert not any("(6.5.6.3) : Données à entrer" in t for t in _textes(at))  # pas demandée
    [c for c in at.checkbox if c.key == "cp_near_load"][0].check().run()
    textes = [t for t in _textes(at) if t.startswith("**Compression perpendiculaire au fil** (")]
    assert len(textes) == 2 and "Conforme" in textes[0] and textes[1].endswith("(6.5.6.3) : Données à entrer")


def test_flexion_et_charge_axiale_mene_aux_calculs_requis():
    """Revue de la PR #235 : plus d'onglets, donc un bouton vers chaque calcul à faire d'abord."""
    at = _cliquer(_connecte("admin", "mot-admin"), "bouton_calcul_flexion_et_charge_axiale")
    _cliquer(at, "bouton_requis_flexion")
    assert at.session_state["parcours_calcul"] == "flexion"
