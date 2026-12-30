"""
Tests de verifier_resistance_laterale() des vis à bois (12.11.3, p. 263 à 265). Valeurs calculées à la main.

Cas de base : 4 vis calibre 10 de 3 po (76.2 mm), pièce de 38 mm vissée sur une pièce de 89 mm, É-P-S (G = 0.42).
    d_F = 4.82 mm et f_y = 550 MPa (tableau 12.27)
    f_1 = f_2 = 50 x 0.42 x (1 - 0.0482) = 19.988 MPa ; f_3 = 110 x 0.42^1.8 x (1 - 0.0482) = 21.968 MPa
    f_1 d_F² = 464.37 N ; racine avec 1/6 : 1.5496 ; avec 2/3 : 3.0992
"""

import pytest

from moteur.commun import registre
from moteur.commun.note_de_calcul import EnTete, produire_pdf
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    CATEGORIES_D_ESSENCES,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (
    ACIER_DOUX_CSA_S16,
    NOTE_PLAQUE_NON_VERIFIEE,
    PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS,
    Plaque,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_3_resistance_laterale import (
    verifier_resistance_laterale as verifier,
)

DOUGLAS, EPINETTE = CATEGORIES_D_ESSENCES  # colonnes du tableau 12.25
ENTREES = dict(calibre=10, longueur_de_la_vis=76.2, nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38,
               epaisseur_de_l_element_principal=89, G=0.42, n_F=4, categorie_d_essences=EPINETTE)
# Trois éléments : 6 vis calibre 12 de 110 mm, pièces de 38, 44 et 38 mm
TROIS = ENTREES | dict(calibre=12, longueur_de_la_vis=110, nombre_d_elements=3, epaisseur_de_l_element_principal=44,
                       epaisseur_de_l_element_cote_pointe=38, n_F=6)


def _donnee(resultat, symbole):
    return next(donnee.valeur for donnee in resultat.donnees if donnee.symbole == symbole)


def test_deux_elements():
    r = verifier(**ENTREES, K_D=1.15, N_f=5)
    assert _donnee(r, "f_y") == 550  # tableau 12.27, pas 50 (16 - d_F) = 559 MPa des clous
    assert r.etape("t_1").valeur == 38
    assert r.etape("t_2").valeur == pytest.approx(38.2)  # 76.2 mm - 38 mm
    assert r.etape("f_1").valeur == pytest.approx(19.988, abs=0.001)
    assert r.etape("f_3").valeur == pytest.approx(21.968, abs=0.002)
    modes = {e.article: e.valeur for e in r.etapes if e.description.startswith("Mode de rupture")}
    assert list(modes) == [f"12.11.3.2 {lettre})" for lettre in "abdefg"]
    assert modes["12.11.3.2 d)"] == pytest.approx(1451.8, abs=0.2)  # 464.37 N x (1.5496 + 38 / 4.82 / 5)
    assert modes["12.11.3.2 f)"] == pytest.approx(1468.2, abs=0.2)  # 464.37 N x (38 + 38.2) / 4.82 / 5
    assert r.etape("n_u").valeur == pytest.approx(1439.2, abs=0.2)  # g) 464.37 N x 3.0992, la moindre
    # N_r = 0.8 x (1439.2 N x 1.15) x 4 vis x 1 plan = 5296 N
    assert r.etape("N_r").valeur == pytest.approx(5296, abs=1)
    assert r.verification.resistance == pytest.approx(5.296, abs=0.001)  # kN
    assert r.verification.symbole_charge == "N_f"
    assert r.verification.respecte


def test_trois_elements():
    r = verifier(**TROIS)
    assert _donnee(r, "n_s") == 2
    # Pénétration côté pointe : 110 mm - 38 mm - 44 mm = 28 mm, moindre que les 38 mm côté tête
    assert r.etape("t_1").valeur == pytest.approx(28)
    assert r.etape("t_2").valeur == 44  # élément central
    # f_1 = 19.849 MPa ; c) 1/2 x 19.849 x 5.48 x 44 = 2393 N ; d) 596.08 N x (1.5550 + 28 / 5.48 / 5) = 1536.0 N
    modes = {e.article[-2]: e.valeur for e in r.etapes if e.description.startswith("Mode de rupture")}
    assert list(modes) == ["a", "c", "d", "g"]
    assert modes["c"] == pytest.approx(2393.0, abs=0.2)
    assert r.etape("n_u").valeur == pytest.approx(1536.0, abs=0.2)
    # N_r = 0.8 x 1536.0 N x 6 vis x 2 plans = 14 746 N
    assert r.etape("N_r").valeur == pytest.approx(14746, abs=2)
    assert r.verification is None  # aucune charge entrée


def test_trois_elements_cote_tete_moindre():
    # Côté tête de 19 mm : 110 mm - 19 mm - 44 mm = 47 mm, limité aux 38 mm de l'élément côté pointe
    r = verifier(**TROIS | dict(epaisseur_de_l_element_cote_tete=19))
    assert r.etape("t_1").valeur == 19


def test_coefficients_J_et_K():
    base = verifier(**ENTREES).etape("N_r").valeur
    assert verifier(**ENTREES, vis_posees_dans_le_bois_de_bout=True).etape("N_r").valeur == pytest.approx(0.67 * base)
    assert verifier(**ENTREES, K_D=0.65, K_SF=0.67).etape("N_r").valeur == pytest.approx(0.65 * 0.67 * base)


def test_densites_differentes():
    r = verifier(**ENTREES | dict(G=0.35), G_de_l_element_principal=0.49)
    # f_1 avec G = 0.35 (côté tête), f_2 avec G = 0.49 (côté pointe)
    assert r.etape("f_1").valeur == pytest.approx(50 * 0.35 * 0.9518)
    assert r.etape("f_2").valeur == pytest.approx(50 * 0.49 * 0.9518)
    assert [d.valeur for d in r.donnees if d.symbole == "G"] == [0.35, 0.49]


def test_plaque_d_acier():
    plaque = Plaque(ACIER_DOUX_CSA_S16, f_u=400)
    r = verifier(**ENTREES | dict(epaisseur_de_l_element_cote_tete=6.35), plaque=plaque)
    assert r.etape("f_1").valeur == pytest.approx(1200)  # 3.0 x (0.8 / 0.8) x 400 MPa
    assert NOTE_PLAQUE_NON_VERIFIEE in r.notes
    assert {d.source for d in r.donnees if d.symbole == "K_{sp}"} == {"12.11.3.2"}  # pas l'article des clous


def test_ratio_exactement_1():
    N_r = verifier(**ENTREES).etape("N_r").valeur / 1000
    assert verifier(**ENTREES, N_f=N_r).verification.respecte
    assert not verifier(**ENTREES, N_f=N_r * 1.01).verification.respecte


@pytest.mark.parametrize(("base", "changement", "limite", "sous_la_limite"), [
    (ENTREES, "epaisseur_de_l_element_cote_tete", 14.46, 14.4),  # 3 x 4.82 mm
    (ENTREES, "longueur_de_la_vis", 62.1, 62.0),  # 38 mm + 5 x 4.82 mm
    (ENTREES, "epaisseur_de_l_element_principal", 24.1, 24.0),  # pièce plus mince que 5 d_F
    (TROIS, "epaisseur_de_l_element_principal", 43.84, 43.8),  # 8 x 5.48 mm
    (TROIS, "longueur_de_la_vis", 109.4, 109.3),  # 38 mm + 44 mm + 5 x 5.48 mm
    (ENTREES | dict(plaque=Plaque(ACIER_DOUX_CSA_S16, f_u=400)), "epaisseur_de_l_element_cote_tete", 0.9, 0.89),
    # 2.5 x 4.82 mm = 12.05 mm (plus que 7.5 mm)
    (ENTREES | dict(plaque=Plaque(PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS)), "epaisseur_de_l_element_cote_tete",
     12.05, 12.0),
])
def test_exigences_de_la_figure_12_17(base, changement, limite, sous_la_limite):
    verifier(**base | {changement: limite})
    with pytest.raises(ValueError, match="12.11.2.4"):
        verifier(**base | {changement: sous_la_limite})


@pytest.mark.parametrize(("changement", "message"), [
    (dict(nombre_d_elements=4), "12.11.3.2"),
    (dict(nombre_d_elements=1), "12.11.3.2"),
    (dict(nombre_d_elements=3), "côté pointe"),  # épaisseur manquante
    (dict(nombre_d_elements=3, epaisseur_de_l_element_cote_pointe=0), "plus grand que 0"),
    (dict(nombre_d_elements=3, epaisseur_de_l_element_cote_pointe=38, plaque=Plaque(ACIER_DOUX_CSA_S16, f_u=400)),
     "deux éléments seulement"),
    (dict(longueur_de_la_vis=38), "la vis de 38 mm n'atteint pas"),
    (dict(longueur_de_la_vis=50), "Choisir une vis plus longue"),
    (dict(calibre=14), "12.6"),
    (dict(n_F=0), "n_F"),
    (dict(G=0), "G doit"),
    (dict(K_D=0), "K_D"),
    (dict(N_f=-1), "positive"),
])
def test_calculs_refuses(changement, message):
    with pytest.raises(ValueError, match=message):
        verifier(**ENTREES | changement)


def test_espacements_du_tableau_12_25():
    # É-P-S : 16, 8, 12 et 4 d_F, avec d_F = 4.82 mm
    r = verifier(**ENTREES)
    for symbole, multiple in (("S_P", 16), ("S_Q", 8), ("a", 12), ("e", 4)):
        assert r.etape(symbole).valeur == pytest.approx(multiple * 4.82)
        assert r.etape(symbole).article == "12.11.2.2"
    assert verifier(**ENTREES | dict(categorie_d_essences=DOUGLAS)).etape("S_P").valeur == pytest.approx(20 * 4.82)


def test_note_des_avant_trous():
    def note(**changements):
        return any("12.11.2.1" in n for n in verifier(**ENTREES | changements).notes)

    assert not note()
    assert note(G=0.50)
    assert note(G_de_l_element_principal=0.50)  # un seul élément dense suffit
    # Avec une plaque, G ne décrit aucun élément en bois si la densité de l'élément principal est donnée
    assert not note(G=0.50, G_de_l_element_principal=0.42, plaque=Plaque(ACIER_DOUX_CSA_S16, f_u=400))


def test_vissage_en_biais():
    """
    12.11.3.1, issue #217 : t_1 = 38 mm ; t_2 = 76.2 x cos 30° - 38 = 27.991 mm.
    e) = 464.37 N x (1.5496 + 27.991 / 4.82 / 5) = 464.37 x 2.71105 = 1258.9 N ;
    f) = 464.37 / 5 x (38 + 27.991) / 4.82 = 1271.5 N ; g) = 1439.2 N ; d) = 1451.8 N. e) gouverne.
    N_r = 0.8 x 1258.9 N x 4 x 1 x 0.83 = 3344 N
    """
    r = verifier(**ENTREES, vissage_en_biais=True)
    assert r.etape("t_1").valeur == pytest.approx(38)
    assert r.etape("t_2").valeur == pytest.approx(27.991, abs=0.001)
    assert r.etape("n_u").valeur == pytest.approx(1258.9, abs=0.1)
    assert r.etape("N_r").valeur == pytest.approx(3344, abs=1)
    assert any("pose en biais" in note for note in r.notes)
    # Exemple de l'issue #217 : 40 mm x 0.866025 - 15 mm = 19.6 mm, sous 5 x 4.82 mm = 24.1 mm
    with pytest.raises(ValueError, match="une vis plus longue"):
        verifier(**ENTREES | dict(longueur_de_la_vis=40, epaisseur_de_l_element_cote_tete=15), vissage_en_biais=True)
    with pytest.raises(ValueError, match="12.11.3.1"):
        verifier(**TROIS, vissage_en_biais=True)


def test_biais_au_bout_d_une_piece():
    """
    Issue #221, vis de 101.6 mm : a = 12 x 4.82 = 57.84 mm ; t_1 = 57.84 x tan 30° = 33.394 mm ;
    t_2 = 101.6 x cos 30° - 57.84 = 30.148 mm ; f) = 464.37 / 5 x (33.394 + 30.148) / 4.82 = 1224.3 N, la moindre
    (e) = 464.37 x (1.5496 + 30.148 / 24.1) = 1300.5 N) ; N_r = 0.8 x 1224.3 N x 4 x 1 x 0.83 = 3252 N.
    """
    vis = ENTREES | dict(longueur_de_la_vis=101.6)
    r = verifier(**vis, vissage_en_biais=True, biais_au_bout=True)
    assert r.etape("t_1").valeur == pytest.approx(33.394, abs=0.001)
    assert r.etape("t_2").valeur == pytest.approx(30.148, abs=0.001)
    assert r.etape("n_u").valeur == pytest.approx(1224.3, abs=0.1)
    assert r.etape("N_r").valeur == pytest.approx(3252, abs=1)
    assert [e.symbole for e in r.etapes].count("a") == 1
    with pytest.raises(ValueError, match="5 d_F"):  # 76.2 mm : il reste 8.2 mm
        verifier(**ENTREES, vissage_en_biais=True, biais_au_bout=True)
    with pytest.raises(ValueError, match="pose en biais"):
        verifier(**vis, biais_au_bout=True)


def test_la_trace_ne_parle_pas_des_clous():
    for entrees in (ENTREES, ENTREES | dict(vissage_en_biais=True),
                    ENTREES | dict(longueur_de_la_vis=101.6, vissage_en_biais=True, biais_au_bout=True), TROIS, ENTREES | dict(plaque=Plaque(ACIER_DOUX_CSA_S16, f_u=400))):
        r = verifier(**entrees, N_f=1)
        textes = [e.article + e.description + e.formule for e in r.etapes] + [str(d.source) for d in r.donnees]
        assert not any("clou" in texte or "12.9" in texte for texte in textes)


def test_registre():
    assert registre.calcul("csa_o86_19", "12.11.3").fonction is verifier


@pytest.mark.parametrize("entrees", [ENTREES, TROIS])
def test_formules_rendues_dans_la_note_pdf(entrees):
    entete = EnTete("Client", "Projet", "Adresse", "2026-001", "2026-12-25", "Ingénieur", "000000")
    assert produire_pdf([("Vis", verifier(**entrees, N_f=2))], entete).startswith(b"%PDF")
