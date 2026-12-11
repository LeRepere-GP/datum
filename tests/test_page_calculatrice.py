"""
Tests de la page « Calculatrice d'unités » (issue #100), en partant d'Accueil.py avec la connexion.

Valeurs attendues calculées à la main (1 po = 25.4 mm ; 1 pi = 304.8 mm ; 1 lb = 4.448 221 6 N),
affichées avec 3 chiffres significatifs (défaut, datum-retours #24).
"""

from unittest import mock

import acces
from tests.test_acces import MOTS_DE_PASSE, _accueil, _connecte

PAGE = "pages/2_Calculatrice d unites.py"


def _calculatrice(compte="admin", mot="mot-admin"):
    at = _connecte(compte, mot)
    at.switch_page(PAGE).run()
    assert not at.exception
    return at


def _calculer(at, texte):
    [t for t in at.text_input if t.label == "Expression"][0].input(texte)
    [b for b in at.button if b.label == "Calculer"][0].click().run()
    assert not at.exception
    return at


def test_page_au_menu_seulement_pour_un_compte_qui_y_a_acces():
    # Avant la connexion : une seule page (Bois de sciage), menu caché ; la calculatrice n'y est pas.
    at = _accueil(MOTS_DE_PASSE)
    assert not at.exception
    # Admin : la page s'ouvre
    at = _calculatrice()
    assert [h.value for h in at.header] == ["Calculatrice d'unités"]
    # Groupe Lantier : l'accès suit la case `calculatrice_unites` d'ACCES_GROUPE_LANTIER.md.
    # Les deux cas sont simulés (mock) pour que le test ne dépende pas de l'état réel de la case,
    # que Gabriel coche ou décoche lui-même.
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion"})}):
        assert not acces.permis("calculatrice_unites", acces.LANTIER)  # case non cochée
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"calculatrice_unites"})}):
        assert acces.permis("calculatrice_unites", acces.LANTIER)  # case cochée


def test_acces_refuse_au_compte_sans_la_case():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion"})}):
        at = _connecte("lantier", "mot-lantier")
        at.switch_page(PAGE).run()
    assert not at.exception
    assert any("n'est pas offerte" in i.value for i in at.info)
    assert not [t for t in at.text_input if t.label == "Expression"]


def test_exemple_de_l_utilisateur_aire():
    """« 8" x 600 mm en m² » = 203.2 mm x 600 mm = 121 920 mm² = 0.12192 m² -> 0.122 m²."""
    at = _calculer(_calculatrice(), '8" x 600 mm en m²')
    assert at.success[0].value == '`8" x 600 mm en m²` = **0.122 m²**'
    # Autres unités : 121 920 mm² -> 122 000 mm² ; 121 920 / 645.16 mm²/po² = 188.98 po² -> 189 po² ;
    # 121 920 / 92 903.04 mm²/pi² = 1.3123 pi² -> 1.31 pi² (m², déjà affiché, n'est pas répété)
    assert "122000 mm² = 189 po² = 1.31 pi²" in [m.value for m in at.markdown]


def test_exemple_de_l_utilisateur_pression():
    """
    « 400 lb sur 3 po x 3 1/4" en kPa » : 400 lb x 4.448 2 N/lb = 1779.29 N ;
    76.2 mm x 82.55 mm = 6290.31 mm² ; 1779.29 N / 6290.31 mm² = 0.28286 MPa = 282.86 kPa.
    En psi : 400 lb / 9.75 po² = 41.026 psi. Affichés : 283 kPa ; 0.283 MPa ; 41.0 psi.
    """
    at = _calculer(_calculatrice(), '400 lb sur 3 po x 3 1/4" en kPa')
    assert at.success[0].value.endswith("= **283 kPa**")
    conversions = [m.value for m in at.markdown if "MPa" in m.value][0]
    assert "0.283 MPa" in conversions
    assert "41.0 psi" in conversions


def test_sans_unite_demandee_premiere_unite_metrique():
    """« 5 kN * 2 m » = 10 kN·m = 10 000 000 N·mm ; 10 000 000 N·mm / 1 355.8 N·mm/(lb·pi) = 7375.6 lb·pi.
    Affichés : 10.0 kN·m ; 10 000 000 N·mm ; 7380 lb·pi."""
    at = _calculer(_calculatrice(), "5 kN * 2 m")
    assert at.success[0].value == "`5 kN * 2 m` = **10.0 kN·m**"
    conversions = [m.value for m in at.markdown if "N·mm" in m.value][0]
    assert conversions.startswith("10000000 N·mm")
    assert "7380 lb·pi" in conversions


def test_livres_en_kilogrammes_et_tonnes():
    """
    Demande de l'utilisateur (datum-retours #26) : « 2000 lb en kg ». Poids avec g = 9.806 65 m/s² :
    2000 lb x 0.453 592 37 kg/lb = 907.18 kg -> 907 kg. Autres unités : 2000 x 4.448 22 N = 8896.4 N
    -> 8900 N ; 8.90 kN ; 2000 lb ; 2.00 kip ; 0.907 18 t -> 0.907 t (kg, déjà affiché, n'est pas répété).
    """
    at = _calculer(_calculatrice(), "2000 lb en kg")
    assert at.success[0].value == "`2000 lb en kg` = **907 kg**"
    assert "8900 N = 8.90 kN = 2000 lb = 2.00 kip = 0.907 t" in [m.value for m in at.markdown]


def test_nombre_sans_unite():
    at = _calculer(_calculatrice(), "3*4")  # 3 x 4 = 12
    assert at.success[0].value == "`3*4` = **12.0**"


def test_dimension_sans_unite_proposee():
    at = _calculer(_calculatrice(), "5 N / 2 mm^4")  # 5 N / 2 mm⁴ = 2.5 N/mm⁴ (unité de base)
    assert at.success[0].value.endswith("= **2.50 N/mm⁴**")


def test_unite_demandee_ecrite_autrement():
    """« en m2 » : le résultat est en m2 et m² (même valeur) n'est pas répété dans les conversions."""
    at = _calculer(_calculatrice(), '8" x 600 mm en m2')
    assert at.success[0].value.endswith("= **0.122 m2**")
    assert "122000 mm² = 189 po² = 1.31 pi²" in [m.value for m in at.markdown]


def test_erreurs():
    at = _calculer(_calculatrice(), "3 po + 2 kN")  # longueur + force : refusé
    assert at.error and at.error[0].value.startswith("Calcul impossible :")
    assert not at.success
    at = _calculer(at, "3 po en kPa")  # longueur affichée en pression : refusé
    assert at.error[0].value.startswith("Calcul impossible :")
    assert not at.session_state["historique_de_la_calculatrice"]  # une erreur n'entre pas dans l'historique


def test_champ_vide():
    at = _calculer(_calculatrice(), "   ")
    assert not at.error and not at.success


def test_historique():
    at = _calculer(_calculatrice(), "2 pi en mm")  # 2 x 304.8 mm = 609.6 mm
    assert not [s for s in at.subheader if s.value == "Historique de la séance"]  # calcul déjà au-dessus
    at = _calculer(at, "1 kip en kN")  # 4448.2 N = 4.4482 kN -> 4.45 kN
    assert at.success[0].value.endswith("= **4.45 kN**")
    assert [s for s in at.subheader if s.value == "Historique de la séance"]
    assert "`2 pi en mm` = **610 mm**" in [m.value for m in at.markdown]
    assert [h[0] for h in at.session_state["historique_de_la_calculatrice"]] == ["1 kip en kN", "2 pi en mm"]
    [b for b in at.button if b.label == "Effacer l'historique"][0].click().run()
    assert not at.exception
    assert not at.session_state["historique_de_la_calculatrice"]


def test_historique_limite():
    at = _calculatrice()
    for i in range(22):
        at = _calculer(at, f"{i + 1} mm")
    historique = at.session_state["historique_de_la_calculatrice"]
    assert len(historique) == 20
    assert historique[0][0] == "22 mm" and historique[-1][0] == "3 mm"  # les plus récents gardés


def test_chiffres_significatifs_au_choix():
    """
    Demande de l'utilisateur (PR #127) : nombre de chiffres significatifs au choix, 3 par défaut
    (datum-retours #24).
    121 920 mm² = 0.12192 m² ; 121 920 / 645.16 mm²/po² = 188.976 38 po² ; 121 920 / 92 903.04 mm²/pi²
    = 1.312 336 pi².
    """
    at = _calculer(_calculatrice(), '8" x 600 mm en m²')
    champ = [n for n in at.number_input if n.label == "Chiffres significatifs"][0]
    assert champ.value == 3
    # 5 chiffres : le résultat (maintenant dans l'historique) est réaffiché sans refaire le calcul
    champ.set_value(5).run()
    assert not at.exception
    assert '`8" x 600 mm en m²` = **0.12192 m²**' in [m.value for m in at.markdown]
    assert "121920 mm² = 188.98 po² = 1.3123 pi²" in [c.value for c in at.caption]
    # 8 chiffres, avec un nouveau calcul
    [n for n in at.number_input if n.label == "Chiffres significatifs"][0].set_value(8).run()
    at = _calculer(at, '8" x 600 mm en po²')
    assert at.success[0].value.endswith("= **188.97638 po²**")
    assert "121920.00 mm² = 0.12192000 m² = 1.3123360 pi²" in [m.value for m in at.markdown]
    # Hors limites : refusé par le champ (1 à 10)
    assert (champ.proto.min, champ.proto.max) == (1, 10)
