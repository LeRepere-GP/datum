"""
Page Bois de sciage, choix de la classe : classe par défaut quand la liste des classes offertes
compte moins de deux éléments (issue #166).

Les 20 combinaisons actuelles de la base ont toutes au moins 2 classes : on simule donc `classes()`
(6.3, nouveau moteur) qui retourne une liste vide ou une seule classe.
"""

from unittest import mock

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import (
    art_6_3_resistances_prevues_et_modules_d_elasticite as art_6_3,
)
from tests.test_acces import _connecte


def _champ_classe(at):
    return next(b for b in at.button_group if b.label == "Classe :")


def test_liste_vide_message_clair_sans_exception():
    with mock.patch.object(art_6_3, "classes", return_value=[]):
        at = _connecte("admin", "mot-admin")
    # Pas d'IndexError : un message clair, puis la page s'arrête (st.stop())
    assert not at.exception
    assert any("Aucune classe n'est offerte" in e.value for e in at.error)
    assert not [b for b in at.button_group if b.label == "Classe :"]


def test_une_seule_classe_prise_par_defaut():
    with mock.patch.object(art_6_3, "classes", return_value=["ss"]):
        at = _connecte("admin", "mot-admin")
        assert not at.exception
        assert _champ_classe(at).value == "ss"


def test_deux_classes_ou_plus_deuxieme_par_defaut():
    # Comportement inchangé : la deuxième classe de la liste (ex. « n1-n2 » pour le S-P-F des
    # montants, solives et madriers, la catégorie par défaut d'un 2x6)
    at = _connecte("admin", "mot-admin")
    assert not at.exception
    assert _champ_classe(at).value == "n1-n2"
