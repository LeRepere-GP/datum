"""Tests du rechargement automatique du code après un merge (rechargement.py)."""

import os
import sys
from unittest import mock

import pytest

import rechargement


@pytest.fixture
def projet(tmp_path, monkeypatch):
    """
    Faux projet dans un dossier temporaire : un module « faux_moteur_datum » (paquet), un fichier .md et
    un dossier tests/ (ignoré). Le dossier est ajouté à sys.path pour pouvoir importer le faux module
    et RACINE pointe vers lui. L'empreinte connue est remise à None (comme au démarrage de l'app).
    """
    paquet = tmp_path / "faux_moteur_datum"
    paquet.mkdir()
    (paquet / "__init__.py").write_text("VERSION = '1'\n")
    (tmp_path / "ACCES.md").write_text("- [ ] flexion\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("")
    (tmp_path / "image.png").write_bytes(b"png")  # extension non surveillée
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(rechargement, "RACINE", tmp_path.resolve())
    monkeypatch.setattr(rechargement, "_empreinte_connue", None)
    yield tmp_path
    sys.modules.pop("faux_moteur_datum", None)


def _modifier(fichier, texte):
    """Réécrit le fichier et avance sa date de modification de 10 s (sûr, même si l'horloge est grossière)."""
    fichier.write_text(texte)
    etat = fichier.stat()
    os.utime(fichier, ns=(etat.st_atime_ns, etat.st_mtime_ns + 10_000_000_000))


def test_empreinte_fichiers_surveilles_seulement(projet):
    chemins = [chemin for chemin, _, _ in rechargement.empreinte_du_code(projet)]
    # .py et .md surveillés ; tests/ ignoré ; .png non surveillé.
    assert chemins == ["ACCES.md", "faux_moteur_datum/__init__.py"]


def test_empreinte_liens(projet):
    """Un lien brisé est ignoré sans cacher les autres fichiers ; un lien vers un dossier n'est pas suivi."""
    (projet / "AAA.md").symlink_to(projet / "absent.md")
    (projet / "lien").symlink_to(projet / "faux_moteur_datum", target_is_directory=True)
    chemins = [chemin for chemin, _, _ in rechargement.empreinte_du_code(projet)]
    assert chemins == ["ACCES.md", "faux_moteur_datum/__init__.py"]


def test_empreinte_stable_sans_changement(projet):
    assert rechargement.empreinte_du_code(projet) == rechargement.empreinte_du_code(projet)


@pytest.mark.parametrize(
    "changement",
    [
        lambda p: _modifier(p / "faux_moteur_datum" / "__init__.py", "VERSION = '2'\n"),  # fichier modifié
        lambda p: (p / "faux_moteur_datum" / "nouveau.py").write_text(""),  # fichier ajouté
        lambda p: (p / "ACCES.md").unlink(),  # fichier supprimé
        # Tableau de la norme modifié (CSV, PR #188) : le module base_de_donnees doit être relu pour
        # vérifier et reconstruire la base.
        lambda p: (p / "faux_moteur_datum" / "tableau.csv").write_text("a;b\n"),
    ],
)
def test_empreinte_change(projet, changement):
    avant = rechargement.empreinte_du_code(projet)
    changement(projet)
    assert rechargement.empreinte_du_code(projet) != avant


def test_changement_dans_un_dossier_ignore(projet):
    avant = rechargement.empreinte_du_code(projet)
    _modifier(projet / "tests" / "test_x.py", "x = 1\n")
    (projet / "image.png").write_bytes(b"autre image")
    assert rechargement.empreinte_du_code(projet) == avant


def test_modules_du_projet(projet):
    import faux_moteur_datum  # noqa: F401

    noms = rechargement.modules_du_projet(projet)
    assert noms == ["faux_moteur_datum"]  # ni Python, ni Streamlit, ni pytest


def test_modules_du_vrai_projet():
    import acces  # noqa: F401
    import moteur  # noqa: F401

    noms = rechargement.modules_du_projet(rechargement.RACINE)
    assert "acces" in noms and "moteur" in noms
    assert "rechargement" not in noms  # garde l'empreinte en mémoire : jamais retiré
    assert "streamlit" not in noms and "pytest" not in noms
    assert not [nom for nom in noms if nom.startswith("tests")]  # tests/ ignoré


def test_recharger_le_nouveau_code(projet):
    import faux_moteur_datum

    with mock.patch("streamlit.cache_data.clear") as vider_data, mock.patch(
        "streamlit.cache_resource.clear"
    ) as vider_resource:
        # Démarrage de l'app : l'empreinte est seulement retenue.
        assert rechargement.recharger_si_le_code_a_change() is False
        # Aucune modification : rien à faire.
        assert rechargement.recharger_si_le_code_a_change() is False
        assert "faux_moteur_datum" in sys.modules
        vider_data.assert_not_called()

        # Merge d'une PR : le fichier change sur le disque.
        _modifier(projet / "faux_moteur_datum" / "__init__.py", "VERSION = '2'\n")
        assert faux_moteur_datum.VERSION == "1"  # sans rechargement, Python garde l'ancien module
        assert rechargement.recharger_si_le_code_a_change() is True
        assert "faux_moteur_datum" not in sys.modules
        vider_data.assert_called_once()
        vider_resource.assert_called_once()

        import faux_moteur_datum as relu

        assert relu.VERSION == "2"  # l'import suivant relit le nouveau code
        # L'exécution suivante ne recharge plus (nouvelle empreinte retenue).
        assert rechargement.recharger_si_le_code_a_change() is False


def test_app_apres_un_rechargement(monkeypatch):
    """
    L'app fonctionne encore après un rechargement : on simule un merge en remplaçant l'empreinte connue
    par une autre, puis on exécute Accueil.py (connexion et page Bois de sciage). Les modules du projet
    sont alors relus. sys.modules est remis comme avant à la fin, pour que les autres tests gardent les
    modules qu'ils ont importés (ex. mock.patch sur acces).
    """
    from tests.test_acces import _connecte

    modules_avant = dict(sys.modules)
    try:
        _connecte("admin", "mot-admin")  # première exécution : l'empreinte est retenue
        monkeypatch.setattr(rechargement, "_empreinte_connue", ("empreinte", "d'avant", "le merge"))
        import acces as acces_avant

        at = _connecte("admin", "mot-admin")
        assert not at.exception
        assert sys.modules["acces"] is not acces_avant  # acces.py a été relu
        assert rechargement._empreinte_connue == rechargement.empreinte_du_code(rechargement.RACINE)
    finally:
        sys.modules.clear()
        sys.modules.update(modules_avant)
