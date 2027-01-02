"""Cotes modifiables de la page des vis : elles changent la disposition, jamais la résistance (Gabriel, 2 janv. 2027)."""

import re

import pytest

from api.assemblages import calculer, lire_la_charge

BASE = {"piece_principale": "2x10", "angle": "90", "N_f": "7"}


def vis(**entrees):
    return calculer(BASE | entrees)["attache"]


def test_la_resistance_ne_change_pas():
    """S_P passe du minimum à 90 mm : mêmes vis, même N_r, toujours conforme."""
    propose, choisi = vis(), vis(cote_S_P="90")
    assert choisi["resistance"] == propose["resistance"] and choisi["nombre"] == propose["nombre"]
    assert choisi["conforme"] is True
    assert re.search(r"data-cote='S_P'.*? = 90<", choisi["figure"])


def test_cote_sous_le_minimum_jamais_conforme():
    """Vis de calibre 10 en É-P-S : S_P >= 16 d_F = 16 x 4.82 mm = 77.1 mm."""
    reponse = vis(cote_S_P="77")
    assert reponse["conforme"] is False and reponse["ratio"] < 1
    assert reponse["empechement"].startswith("Espacement trop petit")
    assert next(s for s in reponse["espacements"] if s["symbole"] == "S_P")["trop_petit"]
    assert vis(cote_S_P="78")["conforme"] is True
    assert vis(cote_S_P="3 1/16 po")["conforme"] is True  # 77.8 mm


@pytest.mark.parametrize("cotes", [
    {"cote_S_P": "60"}, {"cote_S_Q": "120"}, {"cote_e": "75"}, {"cote_a": "20"}, {"cote_S_P": "60", "cote_S_Q": "120"},
    {"cote_S_P": "300", "angle": "0", "chevauchement": "350"}, {"cote_S_P": "200", "nombre_vis": 9},
])
def test_chaque_solution_offerte_fonctionne(cotes):
    reponse = vis(**cotes)
    assert reponse["empechement"] and reponse["solutions"]
    for solution in reponse["solutions"]:
        assert not vis(**cotes | solution["champs"])["empechement"], solution


def test_la_plus_grande_valeur_est_offerte():
    """Face de 140 mm et e >= 4 d_F = 19.3 mm : deux rangées entrent jusqu'à S_Q = 140 - 2 x 19.3 = 101 mm."""
    assert vis(cote_S_Q="120")["solutions"][0]["champs"] == {"cote_S_Q": "101 mm"}


def test_s_p_sans_effet_a_30_degres_ou_moins():
    """Figure 12.16 : à 30° ou moins, seul S_Q est coté ; une valeur de S_P gardée de 90° ne compte plus."""
    assert not vis(angle="30", cote_S_P="10")["empechement"]
    assert vis(angle="31", cote_S_P="10")["empechement"]


@pytest.mark.parametrize("valeur", ["abc", "0", "-5", "9000", "5 kN"])
def test_cote_refusee(valeur):
    reponse = calculer(BASE | {"cote_a": valeur})
    assert reponse["erreur"]["champ"] == "cote_a" and "attache" not in reponse


def test_cote_sans_unite_suit_l_unite_affichee():
    """La figure est en pouces avec l'affichage impérial : « 4 » y veut dire 4 po = 101.6 mm, jamais 4 mm."""
    assert vis(cote_S_P="4", unite="imperial", N_f="7 kN")["figure"] == vis(cote_S_P="101.6 mm", unite="imperial", N_f="7 kN")["figure"]
    assert vis(cote_S_P="4")["empechement"]  # en métrique : 4 mm, trop petit


def test_piece_1_au_bord():
    """Pièce 2 de 235 mm : a = 58 mm de chaque côté, S_P = 78 mm : 2 lignes. Une seule cote, avec le minimum de a."""
    reponse = vis(bout_piece_1="bord", N_f="5")
    assert reponse["conforme"] is True and "s'arrête au bord de la pièce 2" in reponse["disposition"]
    assert reponse["cotes"]["a"]["nom"] == "a_{(1)} = e_{(2)}" and reponse["cotes"]["a"]["minimum"].startswith("58 mm")
    assert reponse["resistance"] == vis(N_f="5")["resistance"]
    assert vis(bout_piece_1="bord", N_f="5", cote_a="30")["conforme"] is False


def test_piece_1_au_bord_solution_laisser_depasser():
    """Deux 2x6, 5 vis imposées de calibre 10 : une seule ligne de 3 vis au plus si la pièce 1 s'arrête au bord."""
    entrees = dict(piece_principale="2x6", bout_piece_1="bord", calibre=10, longueur=3, nombre_vis=5)
    reponse = vis(**entrees)
    assert reponse["empechement"]
    solution = next(s for s in reponse["solutions"] if "dépasser" in s["texte"])
    assert not vis(**entrees | solution["champs"])["empechement"]


def test_bout_sans_effet_en_parallele():
    assert vis(angle="0", bout_piece_1="bord") == vis(angle="0")


@pytest.mark.parametrize("nombre", [2, 3])
@pytest.mark.parametrize("angle", ["0", "20", "90"])
@pytest.mark.parametrize("autres", [{}, {"cote_S_P": "50"}, {"cote_e_continu": "10"}, {"longueur": 1.5}, {"nombre_vis": 200},
                                    {"piece_principale": "1x4"}, {"bout_piece_1": "bord", "piece_principale": "2x4"}])
def test_pieces_toujours_numerotees(nombre, angle, autres):
    """Aucun texte de la page ne parle d'élément latéral, principal, central, incliné, côté tête ou côté pointe."""
    reponse = vis(nombre_d_elements=nombre, angle=angle, **autres)
    textes = [reponse.get("refus"), reponse.get("empechement"), reponse.get("raison"), reponse.get("disposition"),
              *reponse.get("notes", []), *(etape["description"] for etape in reponse.get("etapes", []))]
    interdits = r"(élément|pièce)s? (latéral|principal|central|incliné|continu|côté)|côté (tête|pointe)"
    assert not [t for t in textes if t and re.search(interdits, t)]


def test_solution_laisser_depasser_sans_vieille_cote():
    """Revue de la PR #252 : une distance e de la pièce 2 gardée dans la page ne rend pas la solution impossible."""
    entrees = dict(nombre_d_elements=3, piece_laterale="2x4", angle="45", nombre_vis=8, cote_S_P="90", cote_e_continu="15",
                   bout_piece_1="bord")
    solution = next(s for s in vis(**entrees)["solutions"] if "dépasser" in s["texte"])
    assert not vis(**entrees | solution["champs"])["empechement"]


@pytest.mark.parametrize("attache", ["clous", "boulons"])
@pytest.mark.parametrize("autres", [{"bout_piece_1": "bord"}, {"cote_S_P": "10"}])
def test_cotes_et_bord_refuses_pour_les_autres_attaches(attache, autres):
    """Jamais ignorés en silence : 10 mm serait jugé conforme (revue de la PR #252)."""
    assert "vis seulement" in vis(attache=attache, **autres)["refus"]


@pytest.mark.parametrize("calcul, resultat", [("(7+3) kN", 10), ("(50% de 4) kN", 2), ("(2x3) kN", 6), ("(1e1) kN", 10)])
def test_calcul_suivi_de_son_unite(calcul, resultat):
    """Forme écrite par la page quand l'unité change : l'unité vaut pour tout le calcul."""
    assert lire_la_charge({"N_f": calcul}, True) == pytest.approx(resultat)
