"""Tests des comptes et de la connexion (acces.py, issue #56)."""

import io
import json
from unittest import mock

import pytest
from streamlit.testing.v1 import AppTest

import acces
import memoire_des_entrees as memoire
import retours

MOTS_DE_PASSE = {"admin": "mot-admin", "lantier": "mot-lantier"}


@pytest.mark.parametrize(
    ("entre", "attendu"),
    [
        ("mot-admin", acces.ADMIN),
        ("mot-lantier", acces.LANTIER),
        ("mauvais", None),
        ("", None),
        ("MOT-ADMIN", None),  # sensible à la casse
    ],
)
def test_compte_pour(entre, attendu):
    assert acces.compte_pour(entre, MOTS_DE_PASSE) == attendu


def test_compte_inconnu_ou_vide_ignore():
    assert acces.compte_pour("x", {"pirate": "x"}) is None  # compte absent de NOMS_DES_COMPTES
    assert acces.compte_pour("", {"admin": ""}) is None  # mot de passe vide dans les secrets


def test_permis():
    for fonction in acces.FONCTIONS:
        assert acces.permis(fonction, acces.ADMIN)
    assert not acces.permis("flexion", None)  # non connecté
    assert not acces.permis("flexion", "inconnu")
    assert acces.ACCES[acces.LANTIER] <= set(acces.FONCTIONS)  # aucune fonction inventée


def _accueil(secrets=None):
    at = AppTest.from_file("../Accueil.py", default_timeout=60)
    if secrets is not None:
        at.secrets["mots_de_passe"] = secrets
    return at.run()


def test_connexion_non_configuree():
    at = _accueil()
    assert not at.exception
    assert any("Connexion non configurée" in e.value for e in at.error)
    assert not at.header  # la page s'arrête avant le calcul


def test_mauvais_mot_de_passe():
    at = _accueil(MOTS_DE_PASSE)
    at.text_input[0].input("mauvais")
    at.button[0].click().run()
    assert any("Mot de passe invalide" in e.value for e in at.error)
    assert "compte" not in at.session_state


@pytest.mark.parametrize(("mot", "compte"), [("mot-admin", "admin"), ("mot-lantier", "lantier")])
def test_connexion_et_deconnexion(mot, compte):
    at = _accueil(MOTS_DE_PASSE)
    at.text_input[0].input(mot)
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state["compte"] == compte
    # Après la connexion, l'application reste sur la page d'accueil (issue #128)
    assert "Choisir un outil" in [s.value for s in at.subheader]
    assert any(acces.NOMS_DES_COMPTES[compte] in c.value for c in at.sidebar.caption)
    [b for b in at.sidebar.button if b.label == "Se déconnecter"][0].click().run()
    assert "compte" not in at.session_state
    assert not at.subheader  # retour à l'écran de connexion


def test_corps_de_l_issue():
    corps = retours.corps_de_l_issue("Bois de sciage", "Flexion (6.5.3)", "Bravo", "", "lantier")
    assert "**Compte** : Groupe Lantier" in corps
    assert "**Nom** : (non indiqué)" in corps
    assert corps.endswith("Bravo\n")


def test_formulaire_de_commentaire():
    at = _accueil(MOTS_DE_PASSE)
    at.secrets["retours"] = {"jeton": "faux-jeton", "depot": "LeRepere-GP/datum-retours"}
    at.text_input[0].input("mot-lantier")
    at.button[0].click().run()
    with mock.patch.object(retours, "creer_issue", return_value="https://exemple") as envoi:
        # Boîte du formulaire de retour (la page a aussi des boîtes de commentaires pour la note)
        [t for t in at.text_area if t.label == "Commentaire, erreur ou suggestion"][0].input(
            "Le ratio devrait être arrondi."
        )
        [b for b in at.button if b.label == "Envoyer"][0].click().run()
    assert not at.exception
    titre, corps, jeton, depot = envoi.call_args.args
    assert titre == "[Général] Le ratio devrait être arrondi."
    assert "Groupe Lantier" in corps
    assert (jeton, depot) == ("faux-jeton", "LeRepere-GP/datum-retours")
    assert any("Merci" in s.value for s in at.success)
    assert _champs_du_formulaire(at) == ("Général", "", "")  # vidé après un envoi réussi
    at.run()
    assert not any("Merci" in s.value for s in at.success)  # le message est affiché une seule fois


def _champs_du_formulaire(at):
    """Valeurs affichées dans le formulaire : fonction, commentaire et nom."""
    return (
        at.selectbox(key=retours.CLE_FONCTION).value, at.text_area(key=retours.CLE_COMMENTAIRE).value,
        at.text_input(key=retours.CLE_NOM).value,
    )


def _envoyer_un_commentaire(commentaire, **envoi_simule):
    """Envoie le formulaire de commentaire (GitHub est simulé) et retourne la page et l'envoi simulé."""
    at = _accueil(MOTS_DE_PASSE)
    at.secrets["retours"] = {"jeton": "faux-jeton", "depot": "LeRepere-GP/datum-retours"}
    at.text_input[0].input("mot-lantier")
    at.button[0].click().run()
    with mock.patch.object(retours, "creer_issue", **envoi_simule) as envoi:
        [t for t in at.text_area if t.label == "Commentaire, erreur ou suggestion"][0].input(commentaire)
        [b for b in at.button if b.label == "Envoyer"][0].click().run()
    assert not at.exception
    return at, envoi


def test_commentaire_vide_non_envoye():
    at, envoi = _envoyer_un_commentaire("   ")
    envoi.assert_not_called()
    assert any("Écrivez un commentaire" in w.value for w in at.warning)


def test_envoi_du_commentaire_en_echec():
    # Panne du réseau ou refus de GitHub (URLError est une OSError) : message clair, sans « Merci »
    at, _ = _envoyer_un_commentaire("Bravo", side_effect=OSError("panne"))
    assert any("L'envoi a échoué" in e.value for e in at.error)
    assert not any("Merci" in s.value for s in at.success)


def test_commentaire_garde_apres_un_echec_puis_renvoye():
    # Décision de Gabriel (1er janv. 2027, issue #180) : le texte n'est pas perdu si l'envoi échoue
    at, _ = _envoyer_un_commentaire("Ligne 1\nLigne 2", side_effect=OSError("panne"))
    at.text_input(key=retours.CLE_NOM).input("Gabriel")
    assert _champs_du_formulaire(at)[1] == "Ligne 1\nLigne 2"
    with mock.patch.object(retours, "creer_issue", return_value="https://exemple") as envoi:
        [b for b in at.button if b.label == "Envoyer"][0].click().run()  # sans rien retaper
    titre, corps, *_ = envoi.call_args.args
    assert titre == "[Général] Ligne 1" and "Ligne 1\nLigne 2" in corps and "**Nom** : Gabriel" in corps
    assert any("Merci" in s.value for s in at.success) and not at.error
    assert _champs_du_formulaire(at) == ("Général", "", "")


def test_commentaire_jamais_garde_dans_le_navigateur():
    # Le commentaire n'est pas une donnée du calcul : ni gardé dans le navigateur ni touché par « Réinitialiser »
    for cle in (retours.CLE_FONCTION, retours.CLE_COMMENTAIRE, retours.CLE_NOM, retours.CLE_MESSAGE):
        assert not memoire.est_une_cle_gardee(cle)


def test_requete_de_creer_issue():
    # Requête envoyée à GitHub, sans réseau : urlopen est remplacé
    reponse = mock.MagicMock()
    reponse.__enter__.return_value = io.BytesIO(b'{"html_url": "https://exemple/1"}')
    with mock.patch.object(retours.urllib.request, "urlopen", return_value=reponse) as urlopen:
        assert retours.creer_issue("Titre", "Corps", "faux-jeton", "a/b") == "https://exemple/1"
    requete = urlopen.call_args.args[0]
    assert requete.full_url == "https://api.github.com/repos/a/b/issues" and requete.method == "POST"
    assert requete.get_header("Authorization") == "Bearer faux-jeton"
    assert json.loads(requete.data) == {"title": "Titre", "body": "Corps", "labels": ["retour"]}


def test_page_bois_de_sciage_protegee():
    # Accès direct à la page Bois de sciage (ex. par son adresse) avant la connexion : l'écran de
    # connexion s'y affiche aussi (config.configurer_page() exige la connexion dans chaque page).
    at = _accueil(MOTS_DE_PASSE)
    at.switch_page(PAGE_BOIS_DE_SCIAGE).run()
    assert not at.exception
    assert not at.tabs  # rien du calcul avant la connexion
    at.text_input[0].input("mot-admin")
    at.button[0].click().run()
    assert not at.exception
    assert len(at.tabs) == 7  # onglets du chapitre 6 affichés une fois connecté


# ACCES_GROUPE_LANTIER.md : cases à cocher lues par l'application (issue #56)
EXEMPLE = """
## Fonctions offertes au compte Groupe Lantier
- [x] `flexion` : Flexion
- [ ] `cisaillement` : Cisaillement
## Fonctions testées convenablement
- [X] `flexion`
- [ ] `cisaillement`
## Autre section
- [x] `compression_oblique`
"""


def test_lire_cases():
    cases = acces.lire_cases(EXEMPLE)
    assert cases["offertes"] == {"flexion"}
    assert cases["testees"] == {"flexion"}  # [X] majuscule accepté ; autre section ignorée


def test_lire_cases_identifiant_inconnu():
    with pytest.raises(ValueError, match="inconnue"):
        acces.lire_cases(EXEMPLE.replace("`cisaillement` :", "`cisaillements` :"))


def test_lire_cases_section_manquante():
    with pytest.raises(ValueError, match="section manquante"):
        acces.lire_cases("## Fonctions offertes au compte Groupe Lantier\n- [x] `flexion`\n")


def test_fichier_d_acces_valide():
    texte = acces.FICHIER_ACCES.read_text(encoding="utf-8")
    cases = acces.lire_cases(texte)
    # Garde-fou : une fonction pas encore intégrée au nouveau moteur ne peut pas être offerte. Toutes
    # les vérifications de la page Bois de sciage sont maintenant intégrées (la compression oblique,
    # 6.5.7, en dernier, issue #122). Ajouter ici une future fonction « à venir », le temps de l'intégrer.
    assert not cases["offertes"] & set()
    assert acces.ACCES[acces.LANTIER] == cases["offertes"]


def _connecte_a_l_accueil(mot):
    """Connexion sur la page d'accueil (issue #128) : l'application reste sur l'accueil."""
    at = _accueil(MOTS_DE_PASSE)
    at.text_input[0].input(mot)
    at.button[0].click().run()
    assert not at.exception
    return at


PAGE_BOIS_DE_SCIAGE = "pages/1_Bois de sciage.py"


def _connecte(compte, mot):
    """Connexion, puis ouverture de la page Bois de sciage (utilisée par les tests des pages)."""
    at = _connecte_a_l_accueil(mot)
    at.switch_page(PAGE_BOIS_DE_SCIAGE).run()
    assert not at.exception
    return at


def _choisir_le_calcul(at, calcul: str):
    """
    Page Bois de sciage : choisit le calcul (ex. « flexion »), comme un clic dans la grille. Les figures et le
    titre d'un calcul ne sont affichés que s'il est choisi (interface_parcours.py).
    """
    at.session_state["parcours_calcul"] = calcul
    return at.run()


def _connecte_2x6(compte, mot):
    """
    Page Bois de sciage avec un 2x6 seul (38 mm x 140 mm) : la pièce des calculs à la main de plusieurs fichiers
    de tests. La pièce par défaut de la page est un 2-2x6 (décision de Gabriel, 29 déc. 2026, issue #209).
    """
    at = _connecte(compte, mot)
    at.text_input(key="piece").set_value("2x6").run()
    assert not at.exception
    return at


PAGE_ASSEMBLAGES = "pages/3_Assemblages.py"


def _connecte_aux_assemblages(mot="mot-admin", attache=None):
    """
    Connexion, puis ouverture de la page Assemblages (chapitre 12). « attache » (« clous », « vis », « boulons » ou « tirefond ») : sa
    tuile est choisie ; les champs d'une attache jamais ouverte ne sont pas dans la page (rapidité).
    """
    at = _connecte_a_l_accueil(mot)
    at.switch_page(PAGE_ASSEMBLAGES).run()
    if attache:
        next(b for b in at.button if b.key == f"bouton_calcul_{attache}").click().run()
    assert not at.exception
    return at


def test_lantier_sans_fonction_offerte():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset()}):
        at = _connecte("lantier", "mot-lantier")
    assert not at.tabs
    assert any("Aucune vérification" in i.value for i in at.info)
    assert not [s for s in at.subheader if s.value == "Note de calcul (PDF)"]


def test_lantier_voit_seulement_les_fonctions_offertes():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion", "note_pdf"})}), \
            mock.patch.object(acces, "TESTEES", frozenset()):
        at = _connecte("lantier", "mot-lantier")
    assert [t.label for t in at.tabs] == ["Moment de flexion"]
    assert any("En test" in w.value for w in at.warning)  # flexion non cochée comme testée


def test_fonction_testee_sans_avertissement():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"flexion"})}), \
            mock.patch.object(acces, "TESTEES", frozenset({"flexion"})):
        at = _connecte("lantier", "mot-lantier")
    assert not any("En test" in w.value for w in at.warning)


def test_admin_voit_tout():
    at = _connecte("admin", "mot-admin")
    assert len(at.tabs) == 7  # les 7 onglets du chapitre 6


def test_note_avec_compression_perpendiculaire():
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"compression_perpendiculaire", "note_pdf"})}):
        at = _connecte("lantier", "mot-lantier")

        def ni(cle):
            return [n for n in at.text_input if n.key == cle][0]

        ni("cp_support_length").set_value("89.0 mm")
        ni("cp_rf").set_value("5.0")
        at.run()
        [c for c in at.checkbox if c.key == "cp_near_load"][0].check()
        at.run()
        ni("cp_load_length").set_value("140.0 mm")
        ni("cp_pf").set_value("3.0")
        at.run()
    assert not at.exception
    cases = [c.label for c in at.checkbox if c.key and c.key.startswith("note_")]
    assert cases == [
        "Compression perpendiculaire au fil (6.5.6.2)",
        "Compression perpendiculaire près d'un appui (6.5.6.3)",
    ]
    assert any(b.label.startswith("Télécharger") for b in at.get("download_button"))


def test_note_seulement_les_verifications_faites():
    # Sans charge pondérée, la vérification n'est pas proposée dans la note (pas de page inutile).
    # Dès que la charge est entrée, sa case apparaît, cochée par défaut.
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"compression_perpendiculaire", "note_pdf"})}):
        at = _connecte("lantier", "mot-lantier")

        def ni(cle):
            return [n for n in at.text_input if n.key == cle][0]

        def cases():
            return [(c.label, c.value) for c in at.checkbox if c.key and c.key.startswith("note_")]

        ni("cp_support_length").set_value("89.0 mm")
        at.run()
        assert cases() == []  # Q_r calculée, mais R_f non entrée
        assert any("charge pondérée" in i.value for i in at.info)
        ni("cp_rf").set_value("5.0")  # kN
        at.run()
        assert cases() == [("Compression perpendiculaire au fil (6.5.6.2)", True)]
        [c for c in at.checkbox if c.key and c.key.startswith("note_")][0].uncheck()
        at.run()
        assert cases() == [("Compression perpendiculaire au fil (6.5.6.2)", False)]
        assert not any(b.label.startswith("Télécharger") for b in at.get("download_button"))
    assert not at.exception

def test_aucune_mention_de_le_repere_avant_la_connexion():
    at = _accueil(MOTS_DE_PASSE)
    textes = [e.value for e in at.title] + [e.value for e in at.caption] + [e.value for e in at.markdown]
    assert "Datum" in textes and "Calculatrice Structurale" in textes
    assert not any("Repère" in t for t in textes)


@pytest.mark.parametrize("compte", ["admin", "lantier"])
def test_identite_du_compte(compte):
    import config

    # Chaque compte a son logo pour la barre latérale foncée, son symbole et ses couleurs
    assert config.fichier_du_compte(compte, "logo_renverse.svg")
    assert config.fichier_du_compte(compte, "symbole.svg")
    assert config.fichier_du_compte("", "symbole.svg") is None
    assert config.fichier_du_compte("../x", "symbole.svg") is None
    at = _connecte(compte, f"mot-{compte}")
    textes = [e.value for e in at.title] + [e.value for e in at.caption] + [e.value for e in at.sidebar.caption]
    assert not any("Repère" in t for t in textes)


def test_couleur_du_texte():
    import config

    assert config.couleur_du_texte("#233614") == "#FFFFFF"  # vert forêt : texte blanc
    assert config.couleur_du_texte("#47aeaa") == "#333333"  # sarcelle : texte charbon
    assert config.couleur_du_texte("#9E5A00") == "#FFFFFF"  # orange brûlé : texte blanc


def test_eclaircir():
    import config

    assert config.eclaircir("#273c3c", 0) == "#273C3C"
    assert config.eclaircir("#273c3c", 1) == "#FFFFFF"
    # 0x27 = 39 : 39 + (255 - 39) x 0.5 = 147 = 0x93 ; 0x3c = 60 : 60 + 195 x 0.5 = 157.5 -> 158 = 0x9E
    assert config.eclaircir("#273c3c", 0.5) == "#939E9E"


def test_couleurs_de_l_interface_par_compte():
    import config

    assert config.rvb("#47aeaa") == "71, 174, 170"
    # Admin : couleurs du thème global, rien à remplacer
    assert config.remplacements_du_theme(config.THEME["primaryColor"], None) == []
    assert config.fond_du_compte("admin") is None
    # Groupe Lantier : accents en sarcelle et fond blanc (charte, p. 6)
    assert config.fond_du_compte("lantier") == "#ffffff"
    assert config.remplacements_du_theme("#47aeaa", "#ffffff") == [
        ("158, 90, 0", "71, 174, 170"),  # orange brûlé du thème -> sarcelle
        ("244, 241, 234", "255, 255, 255"),  # sable du thème -> blanc
    ]


def test_fond_invalide(tmp_path):
    import config

    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "couleurs.toml").write_text('fond = "blanc"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        config.fond_du_compte("x", tmp_path)


def test_en_tete_de_la_note():
    # datum-retours #3 à #8 : en-tête toujours visible, liste des ingénieurs, titre = la pièce,
    # commentaires, pas d'options d'apparence
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"compression_perpendiculaire", "note_pdf"})}):
        at = _connecte("lantier", "mot-lantier")
        [n for n in at.text_input if n.key == "cp_support_length"][0].set_value("89.0 mm")
        [n for n in at.text_input if n.key == "cp_rf"][0].set_value("5.0")  # kN
        at.run()
        etiquettes = [e.label for e in at.expander]
        # datum-retours #21 : l'en-tête est une section repliable en haut de la page, ouverte par défaut
        assert "En-tête de la note de calcul" in etiquettes
        assert not any(e.startswith("Apparence") for e in etiquettes)
        assert not at.get("color_picker") and not at.get("file_uploader")
        titre = [t for t in at.text_input if t.label == "Titre"][0]
        assert titre.value == "2-2x6"  # pièce par défaut : 2 plis de 2 po x 6 po nominal (issue #209)
        ingenieur = [s for s in at.selectbox if s.label == "Ingénieur"][0]
        assert ingenieur.options[:2] == ["Gabriel Poulin", "Olivier Lantier"]
        ingenieur.set_value("Simon Boucher").run()
        assert [t for t in at.text_input if t.label == "Numéro OIQ"][0].value == "5025799"
        [t for t in at.text_input if t.key == "piece"][0].set_value("3 2x6").run()  # 3 plis : le titre suit la pièce
        assert [t for t in at.text_input if t.label == "Titre"][0].value == "3-2x6"
        # Millimètres (datum-retours #20) : « mm » dans le titre, pour ne pas être lus comme des pouces
        [t for t in at.text_input if t.key == "piece"][0].set_value("89 x 140 mm").run()
        assert [t for t in at.text_input if t.label == "Titre"][0].value == "89x140 mm"
        # un titre tapé à la main reste, même si la pièce change
        [t for t in at.text_input if t.label == "Titre"][0].set_value("Poutre P-1").run()
        [t for t in at.text_input if t.key == "piece"][0].set_value("2 2x6").run()  # 2 plis
        assert [t for t in at.text_input if t.label == "Titre"][0].value == "Poutre P-1"
        assert [t for t in at.text_area if t.label == "Commentaires généraux"]
    assert not at.exception
    assert any(b.label.startswith("Télécharger") for b in at.get("download_button"))


def test_en_tete_a_la_fin_du_parcours():
    # Parcours guidé (choix de Gabriel, 1er janv. 2027, remplace datum-retours #21) : les champs de l'en-tête
    # sont à la fin de la page, après les étapes et juste avant la note ; ils existent avant le premier calcul (aucune charge pondérée entrée)
    with mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"compression_perpendiculaire", "note_pdf"})}):
        at = _connecte("lantier", "mot-lantier")
    assert not at.exception
    en_tete = [e for e in at.expander if e.label == "En-tête de la note de calcul"][0]
    assert {"Client", "Projet", "Adresse du projet", "Numéro de dossier", "Titre"} <= {
        t.label for t in en_tete.text_input
    }
    # Ordre d'affichage (parcours de la page de haut en bas) : pièce, en-tête, note
    def en_ordre(bloc):
        yield bloc
        for enfant in getattr(bloc, "children", {}).values():
            yield from en_ordre(enfant)

    page = list(en_ordre(at.main))
    position_en_tete = next(i for i, b in enumerate(page) if b is en_tete)
    position = {getattr(b, "value", None): i for i, b in enumerate(page) if b.type == "subheader"}
    assert position["Quelle pièce ?"] < position_en_tete < position["Note de calcul (PDF)"]
    # Pas encore de calcul : pas de bouton de téléchargement, mais l'en-tête se remplit déjà
    assert not at.get("download_button")


def test_commentaire_par_onglet_dans_la_note():
    # datum-retours #21 : une boîte « Commentaires pour la note » par onglet, transmise à la note sur la
    # page de la première vérification de l'onglet seulement (pas répétée sur la 2e vérification)
    import interface_note

    with (
        mock.patch.dict(acces.ACCES, {acces.LANTIER: frozenset({"compression_perpendiculaire", "note_pdf"})}),
        mock.patch.object(interface_note, "note_a_la_demande", return_value=b"%PDF") as produire,
    ):
        at = _connecte("lantier", "mot-lantier")
        boites = [t for t in at.text_area if t.label == "Commentaires pour la note"]
        assert not boites  # seulement celle du calcul choisi (rapidité)
        _choisir_le_calcul(at, "compression_perpendiculaire")
        boites = [t for t in at.text_area if t.label == "Commentaires pour la note"]
        assert [t.key for t in boites] == ["note_commentaire_compression_perpendiculaire"]
        boites[0].input("Appui sur poutre P-2.")
        [n for n in at.text_input if n.key == "cp_support_length"][0].set_value("89.0 mm")
        [n for n in at.text_input if n.key == "cp_rf"][0].set_value("5.0")  # kN
        at.run()
    assert not at.exception
    resultats = produire.call_args.args[0]
    commentaires = [r[3] for r in resultats]
    assert commentaires[0] == "Appui sur poutre P-2."
    assert all(c == "" for c in commentaires[1:])  # 6.5.6.3 (même onglet) : pas répété


def test_selecteur_de_norme_dans_la_barre_laterale():
    # Issue #72 : « Norme et édition » dans la barre latérale ; une seule option pour l'instant
    at = _connecte("admin", "mot-admin")
    choix = [s for s in at.sidebar.selectbox if s.label == "Norme et édition"]
    assert len(choix) == 1
    assert choix[0].options == ["CSA O86:19"]
    assert choix[0].value == "csa_o86_19"
    assert at.session_state["edition"] == "csa_o86_19"
