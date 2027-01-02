"""
Page Tenue en service (CSA O86:19, 5.4.2 et 5.4.3, p. 44) : flèche entrée par l'ingénieur, comparée à ses limites.

Valeurs attendues calculées à la main. Portée par défaut : 8 pi = 2438.4 mm ; 2438.4 mm / 180 = 13.55 mm et
2438.4 mm / 360 = 6.773 mm. Portée de 3600 mm : 20 mm et 10 mm.
"""

from unittest import mock

import pytest

import acces
import memoire_des_entrees as memoire
from tests.test_acces import _connecte_a_l_accueil

PAGE = "pages/4_Tenue en service.py"


def _page(contrefleche=False, mot="mot-admin", **champs):
    """Page ouverte directement depuis l'accueil, sans passer par Bois de sciage : elle n'en dépend pas."""
    at = _connecte_a_l_accueil(mot)
    at.switch_page(PAGE).run()
    if contrefleche:
        at.toggle(key="fleche_contrefleche").set_value(True).run()
    for cle, texte in champs.items():
        at.text_input(key=cle).set_value(texte)
    at.run()
    assert not at.exception
    return at


def _textes(at, genre):
    return [e.value for e in getattr(at, genre)]


def _lignes(at):
    """Lignes de 5.4.2 et de 5.4.3 du Résumé."""
    tableau = next(m.value for m in at.markdown if m.value.startswith("| Article"))
    return [ligne for ligne in tableau.splitlines() if ligne.strip("|* ").startswith("5.4.")]


def _panneau(at):
    """Résultat à droite (ordinateur) : un texte par vérification, 5.4.2 puis 5.4.3."""
    return [m for m in _textes(at, "markdown") if m.startswith(("**Flèche élastique**  \n", "**Déformation permanente**  \n"))]


def _barre(at):
    """Résultat au bas de l'écran (cellulaire) : une ligne par vérification."""
    return [m for m in _textes(at, "markdown") if m.startswith(("**Flèche élastique** :", "**Déformation permanente** :"))]


def test_limites_affichees_des_l_ouverture():
    """Rien d'entré : les deux limites pour 8 pi, aucune flèche devinée, portée par défaut signalée."""
    at = _page()
    maximums = _panneau(at)
    assert len(maximums) == 2 and all("Flèche à entrer †" in m for m in maximums)
    assert r"\ell / 180" in maximums[0] and "13.5" in maximums[0]
    assert r"\ell / 360" in maximums[1] and "6.77" in maximums[1]
    assert not _textes(at, "success") and not _textes(at, "error")
    assert any("Portée par défaut" in w for w in _textes(at, "warning"))
    (tableau,) = [m.value for m in at.markdown if m.value.startswith("| Article")]
    assert tableau.splitlines()[0] == "| Article | Flèche | Flèche maximale | Ratio | Statut |"
    for ligne in _lignes(at):
        assert "Flèche manquante" in ligne and "†" in ligne and "Charge" not in ligne


def test_ratios_et_resume():
    """15 mm / 20 mm = 75 % ; 10.5 mm / 10 mm = 105 % (dépassé)."""
    at = _page(fleche_portee="3600 mm", fleche_elastique="15 mm", fleche_charges_continues="10.5 mm")
    assert _textes(at, "success") == ["État limite respecté : 75.00%"]
    assert _textes(at, "error") == ["État limite dépassé : 105.00%"]
    assert not any("Portée par défaut" in w for w in _textes(at, "warning"))
    # Mêmes valeurs à droite (ordinateur), au bas de l'écran (cellulaire) et au Résumé
    for elastique, permanente in (_panneau(at), _barre(at)):
        assert "20.0 mm" in elastique and "**75.00 %**" in elastique and ":green[**Conforme**]" in elastique
        assert "10.0 mm" in permanente and "**105.00 %**" in permanente and "Non conforme" in permanente
    elastique, permanente = _lignes(at)
    assert "Flèche = 15.0 mm" in elastique and r"$\ell / 180$ = 20.0 mm" in elastique and "75.00 %" in elastique
    assert "Flèche = 10.5 mm" in permanente and r"$\ell / 360$ = 10.0 mm" in permanente
    assert "Non conforme" in permanente and "†" not in permanente


def test_au_seuil():
    """20 mm / 20 mm = 100 % : respecté (« ne doit pas dépasser »)."""
    at = _page(fleche_portee="3600 mm", fleche_elastique="20 mm")
    assert _textes(at, "success") == ["État limite respecté : 100.00%"]


def test_contrefleche_ne_reprend_pas_la_fleche_totale():
    """La flèche supplémentaire est un autre champ : la flèche totale entrée n'est pas reprise."""
    at = _page(fleche_portee="3600 mm", fleche_elastique="15 mm")
    at.toggle(key="fleche_contrefleche").set_value(True).run()
    assert not at.exception and not _textes(at, "success")
    at.text_input(key="fleche_supplementaire").set_value("5 mm").run()
    assert _textes(at, "success") == ["État limite respecté : 25.00%"]  # 5 mm / 20 mm
    at.toggle(key="fleche_contrefleche").set_value(False).run()
    assert _textes(at, "success") == ["État limite respecté : 75.00%"]  # la flèche totale est revenue


@pytest.mark.parametrize("portee", ["abc", "-3 m"])
def test_portee_refusee(portee):
    """Jamais la portée par défaut à la place d'une portée entrée mais refusée."""
    at = _page(fleche_portee=portee, fleche_elastique="5 mm")
    assert all("Données à entrer" in m and "ell" not in m for m in _panneau(at)) and not _textes(at, "success")
    assert all("Non calculé" in ligne for ligne in _lignes(at))


def test_note_pdf():
    """La note se produit avec les deux vérifications : « Flèche » et « ℓ / 180 », jamais « charge » ni « résistance »."""
    import interface_note
    from moteur.commun.note_de_calcul import donnees_de_la_note, produire_pdf

    donnees = {}

    def produire(*args, **kwargs):
        donnees.update(donnees_de_la_note(*args, **kwargs))
        donnees["pdf"] = produire_pdf(*args, **kwargs)
        return donnees["pdf"]

    with mock.patch.object(interface_note, "note_a_la_demande", side_effect=produire):
        _page(fleche_portee="3600 mm", fleche_elastique="15 mm", fleche_charges_continues="10.5 mm")
    # Une flèche n'est ni une charge ni une résistance : titres des colonnes propres à cette page
    assert donnees["colonnes_du_resume"] == ["Flèche", "Flèche maximale"]
    assert donnees["pdf"].startswith(b"%PDF")
    lignes = {l["article"]: l for l in donnees["resume"]}
    assert (lignes["5.4.2"]["nom_charge"], lignes["5.4.2"]["charge"]) == ("Flèche", "15.0 mm")
    assert lignes["5.4.2"]["resistance"] == "20.0 mm" and lignes["5.4.3"]["statut"] == "Non conforme"


def test_compte_sans_acces():
    """Case « fleche » non cochée : pas de tuile dans l'accueil."""
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion"})}):
        at = _connecte_a_l_accueil("mot-lantier")
        assert "**Tenue en service**" not in [lien.label for lien in at.get("page_link")]


def test_reinitialiser_seulement_cette_page():
    """Le bouton « Réinitialiser les entrées » efface les champs de la flèche, pas ceux des autres pages."""
    de_la_fleche = {
        "fleche_portee": "3 m", "_fleche_portee__metrique": 3000.0, "tenue_en_service_note_titre": "P-1",
        "note_commentaire_fleche": "x", "note_Flèche élastique (5.4.2)": True,
        "note_Déformation permanente (5.4.3)": True,
    }
    etat = {**de_la_fleche, "piece": "2x6", "clous_nf": "4 kN", "note_client": "Client A", "compte": "admin"}
    assert memoire.cles_a_reinitialiser(etat, memoire.OUTIL_TENUE_EN_SERVICE) == sorted(de_la_fleche)
    assert memoire.cles_a_reinitialiser(etat, memoire.OUTIL_BOIS_DE_SCIAGE) == ["piece"]


def test_rappel_des_elements_attaches():
    """3e phrase de 5.4.2, non vérifiée : rappelée dans la page, même sans flèche entrée."""
    assert any("endommagement" in c for c in _textes(_page(), "caption"))


def test_figure_et_icone():
    """Même figure et même icône aux deux articles : traits noirs, ℓ et « flèche » écrits, accent du compte."""
    from moteur.commun.figures import NOIR, figure_avant_le_calcul, icone_de_l_article

    for article in ("5.4.2", "5.4.3"):
        svg = figure_avant_le_calcul(article, accent="#123456")
        assert "ℓ" in svg and "flèche" in svg
        for dessin in (svg, icone_de_l_article(article, accent="#123456")):
            assert NOIR in dessin and "#123456" in dessin and "#233614" not in dessin
