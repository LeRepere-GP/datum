"""Réglages communs à tous les tests."""

import pytest

import interface_note


@pytest.fixture(autouse=True)
def note_pdf_produite_a_chaque_passage(request, monkeypatch):
    """
    Dans l'application, la note PDF est produite au clic (interface_note.note_a_la_demande()), que AppTest ne simule pas.
    Ici, elle est produite à chaque passage : une note qui plante fait donc toujours échouer le test de la page. La
    marque « note_au_clic » garde le fonctionnement de l'application.
    """
    if "note_au_clic" not in request.keywords:
        monkeypatch.setattr(interface_note, "note_a_la_demande", lambda *a, **k: interface_note.produire_pdf(*a, **k))
