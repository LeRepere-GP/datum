"""
Tests de l'ancien module general_design.py, conservé pendant la migration (sawn_lumber.py est retiré,
étape 7).

Ils roulent la fonction _tests() existante pour que `pytest` vérifie tout le projet.
"""

from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("module", ["general_design"])
def test_module(module, monkeypatch):
    monkeypatch.chdir(RACINE)  # la base de données est lue avec un chemin relatif
    _tests = __import__(module)._tests
    _tests()
