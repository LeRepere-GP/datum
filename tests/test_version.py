"""Version de Datum (décision de l'utilisateur : 0.1.0), dans l'application et la note PDF."""

import re

from moteur import VERSION
from moteur.commun.note_de_calcul import donnees_de_la_note
from tests.moteur.commun.test_note_de_calcul import ENTETE, flexion
from tests.test_acces import _connecte


def test_format_de_la_version():
    # Le numéro lui-même n'est pas recopié ici : une PR de version change une seule ligne (CLAUDE.md, point 7).
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)  # MAJEUR.MINEUR.CORRECTIF


def test_version_dans_la_note():
    assert donnees_de_la_note([("Solive S-1", flexion())], ENTETE)["version"] == VERSION


def test_version_dans_la_barre_laterale():
    at = _connecte("admin", "mot-admin")
    assert f"Datum {VERSION}" in [c.value for c in at.sidebar.caption]
