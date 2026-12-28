"""
Tests de verifier_resistance_laterale() des vis à bois (12.11.3, p. 263 à 265). Valeurs calculées à la main.

Notations (12.11.3.2) : f_1 = f_2 = 50 G (1 - 0,01 d_F) ; f_3 = 110 G^1,8 (1 - 0,01 d_F) ; f_y du tableau 12.27 ;
R(k) = racine(k x f_3 / (f_1 + f_3) x f_y / f_1).
"""

import pytest

from moteur.commun import registre
from moteur.commun.note_de_calcul import EnTete, donnees_de_la_note, produire_pdf
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ESSENCES_DOUGLAS_PRUCHE_ET_THUYA,
    ESSENCES_EPS_ET_NORDIQUES,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (
    ACIER_FORME_A_FROID_CSA_S136,
    NOTE_PLAQUE_NON_VERIFIEE,
    PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB,
    Plaque,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_3_resistance_laterale import (
    verifier_resistance_laterale as verifier,
)

# 4 vis calibre 10 (d_F = 4.82 mm, f_y = 550 MPa) de 3 po (76.2 mm), élément de 38 mm sur un 89 mm, É-P-S
DEUX = dict(calibre=10, longueur_de_la_vis=76.2, nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38,
            epaisseur_de_l_element_principal=89, G=0.42, n_F=4, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES)
# 4 vis calibre 8 (d_F = 4.16 mm, f_y = 620 MPa) de 4 po (101.6 mm), trois éléments de 38 mm, É-P-S
TROIS = DEUX | dict(calibre=8, longueur_de_la_vis=101.6, nombre_d_elements=3, epaisseur_de_l_element_principal=38,
                    epaisseur_de_l_element_cote_pointe=38)
TOLE = Plaque(ACIER_FORME_A_FROID_CSA_S136, 310)
OSB = Plaque(PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB)


def _modes(r):
    return {e.article.split()[-1]: e.valeur for e in r.etapes if e.description.startswith("Mode")}


def _donnee(r, symbole):
    return next(d.valeur for d in r.donnees if d.symbole == symbole)


def test_deux_elements_bois_sur_bois():
    """
    t_2 = 76.2 mm - 38 mm = 38.2 mm ; f_1 = 50 x 0.42 x 0.9518 = 19.9878 MPa ;
    f_3 = 110 x 0.209821 x 0.9518 = 21.968 MPa ; f_1 d_F² = 19.9878 MPa x 23.2324 mm² = 464.365 N ;
    a) 19.9878 x 4.82 x 38 = 3661.0 N ; b) 19.9878 x 4.82 x 38.2 = 3680.2 N ;
    R(1/6) = racine(1/6 x 21.968 / 41.956 x 550 / 19.9878) = racine(2.40128) = 1.54961 ;
    d) 464.365 x (1.54961 + 1/5 x 38 / 4.82) = 1451.8 N ; e) avec 38.2 mm : 1455.6 N ;
    f) 464.365 / 5 x (7.88382 + 7.92531) = 1468.2 N ; g) 464.365 x 2 x 1.54961 = 1439.2 N, la moindre ;
    N_u = 1439.2 N x 1.15 = 1655.0 N ; N_r = 0.8 x 1655.0 N x 4 x 1 = 5296 N.
    """
    r = verifier(**DEUX, K_D=1.15, N_f=3)
    assert r.etape("t_2").valeur == pytest.approx(38.2)
    assert r.etape("f_y").valeur == 550  # tableau 12.27, pas 50 (16 - d_F) = 559 MPa des clous
    assert _modes(r) == pytest.approx(
        {"a)": 3661.0, "b)": 3680.2, "d)": 1451.8, "e)": 1455.6, "f)": 1468.2, "g)": 1439.2}, abs=0.06)
    assert r.etape("n_u").valeur == pytest.approx(1439.2, abs=0.06)
    assert r.etape("N_r").valeur == pytest.approx(5296, abs=0.5)
    assert _donnee(r, "n_s") == 1
    assert r.verification.ratio == pytest.approx(3 / 5.296, abs=1e-4)
    # Aucun article des clous dans la trace (sauf la note des espacements, qui cite le renvoi de 12.11.2.2)
    assert all(e.article.startswith("12.11.") for e in r.etapes)
    assert not any("12.9" in d.source for d in r.donnees)


def test_trois_elements_densites_differentes():
    """
    Élément central de Douglas-mélèze (G = 0.49), éléments latéraux d'É-P-S (G = 0.42) :
    pénétration = 101.6 mm - 38 mm - 38 mm = 25.6 mm >= 5 x 4.16 mm = 20.8 mm ; t_1 = min(38 ; 25.6) = 25.6 mm ;
    f_1 = 50 x 0.42 x 0.9584 = 20.1264 MPa ; f_2 = 50 x 0.49 x 0.9584 = 23.4808 MPa ;
    f_3 = 110 x 0.276920 x 0.9584 = 29.194 MPa ; f_1 d_F² = 20.1264 MPa x 17.3056 mm² = 348.299 N ;
    a) 20.1264 x 4.16 x 25.6 = 2143.4 N ; c) 1/2 x 23.4808 x 4.16 x 38 = 1855.9 N ;
    R(1/6) = racine(1/6 x 29.194 / 49.320 x 620 / 20.1264) = racine(3.03911) = 1.74330 ;
    d) 348.299 x (1.74330 + 1/5 x 25.6 / 4.16) = 1035.9 N, la moindre ; g) 348.299 x 2 x 1.74330 = 1214.4 N ;
    N_r = 0.8 x 1035.9 N x 4 x 2 plans = 6629.5 N.
    """
    r = verifier(**TROIS, G_de_l_element_principal=0.49)
    assert _modes(r) == pytest.approx({"a)": 2143.4, "c)": 1855.9, "d)": 1035.9, "g)": 1214.4}, abs=0.06)
    assert r.etape("N_r").valeur == pytest.approx(6629.5, abs=0.5)
    assert _donnee(r, "n_s") == 2
    assert r.verification is None


def test_plaque_d_acier():
    """
    Acier formé à froid, 0.91 mm : f_1 = 2.7 x (0.4 / 0.8) x 310 MPa = 418.5 MPa ;
    a) 418.5 MPa x 4.82 mm x 0.91 mm = 1835.6 N ; f_1 d_F² = 418.5 MPa x 23.2324 mm² = 9722.8 N ;
    R(1/6) = racine(1/6 x 21.968 / 440.468 x 550 / 418.5) = racine(0.0109242) = 0.104519 ;
    d) 9722.8 x (0.104519 + 1/5 x 0.91 / 4.82) = 1383.3 N, la moindre ; g) 9722.8 x 2 x 0.104519 = 2032.4 N ;
    f) 19.9878 x 4.82 x 75.29 / 5 + 418.5 x 4.82 x 0.91 / 5 = 1450.7 + 367.1 = 1817.8 N.
    """
    r = verifier(**DEUX | dict(epaisseur_de_l_element_cote_tete=0.91), plaque=TOLE)
    modes = _modes(r)
    assert modes["a)"] == pytest.approx(1835.6, abs=0.1)
    assert modes["d)"] == pytest.approx(1383.3, abs=0.2)
    assert modes["f)"] == pytest.approx(1817.8, abs=0.2)
    assert r.etape("n_u").valeur == modes["d)"]
    assert NOTE_PLAQUE_NON_VERIFIEE in r.notes


def test_panneau_structural():
    # f_1 = 104 x 0.42 x (1 - 0.1 x 4.82) = 22.626 MPa
    r = verifier(**DEUX | dict(epaisseur_de_l_element_cote_tete=12.5), plaque=OSB)
    assert r.etape("f_1").valeur == pytest.approx(22.626, abs=0.001)


def test_vissage_en_biais_et_fil_de_bout():
    # 5296 N x 0.83 = 4395.8 N ; 5296 N x 0.67 = 3548.4 N ; les deux : 5296 N x 0.5561 = 2945.2 N
    for conditions, attendu in (
        (dict(vissage_en_biais=True), 4395.8),
        (dict(vis_posees_dans_le_fil_de_bout=True), 3548.4),
        (dict(vissage_en_biais=True, vis_posees_dans_le_fil_de_bout=True), 2945.2),
    ):
        assert verifier(**DEUX, K_D=1.15, **conditions).etape("N_r").valeur == pytest.approx(attendu, abs=0.5)


def test_K_SF():
    # 0.80 : N_r = 0.8 x 1439.2 N x 0.80 x 4 = 3684.3 N
    assert verifier(**DEUX, K_SF=0.80).etape("N_r").valeur == pytest.approx(3684.3, abs=0.2)


def test_ratio_exactement_1():
    N_r = verifier(**DEUX).etape("N_r").valeur
    assert verifier(**DEUX, N_f=N_r / 1000).verification.respecte
    assert not verifier(**DEUX, N_f=N_r / 1000 * 1.001).verification.respecte


@pytest.mark.parametrize(("essences", "S_P", "S_Q", "a", "e"), [
    (ESSENCES_EPS_ET_NORDIQUES, 77.12, 38.56, 57.84, 19.28),  # 16, 8, 12 et 4 x 4.82 mm
    (ESSENCES_DOUGLAS_PRUCHE_ET_THUYA, 96.4, 48.2, 72.3, 24.1),  # 20, 10, 15 et 5 x 4.82 mm
])
def test_espacements_minimaux(essences, S_P, S_Q, a, e):
    r = verifier(**DEUX | dict(categorie_d_essences=essences))
    assert [r.etape(s).valeur for s in ("S_P", "S_Q", "a", "e")] == pytest.approx([S_P, S_Q, a, e])


@pytest.mark.parametrize(("entrees", "nom", "limite", "sous_la_limite", "message"), [
    # Figure 12.17, d_F = 4.82 mm : bois 3 d_F = 14.46 mm ; panneau 2.5 d_F = 12.05 mm ; acier 0.9 mm
    (DEUX, "epaisseur_de_l_element_cote_tete", 14.46, 14.4, "élément côté tête"),
    (DEUX | dict(plaque=OSB), "epaisseur_de_l_element_cote_tete", 12.05, 12.0, "élément côté tête"),
    (DEUX | dict(plaque=TOLE), "epaisseur_de_l_element_cote_tete", 0.9, 0.89, "élément côté tête"),
    # Pénétration : 38 mm + 5 x 4.82 mm = 62.1 mm
    (DEUX, "longueur_de_la_vis", 62.1, 62.0, "Choisir une vis plus longue"),
    # Élément central, d_F = 4.16 mm : 8 d_F = 33.28 mm
    (TROIS, "epaisseur_de_l_element_principal", 33.28, 33.2, "élément central"),
    # Trois éléments, pénétration : 76 mm + 5 x 4.16 mm = 96.8 mm
    (TROIS, "longueur_de_la_vis", 96.8, 96.7, "Choisir une vis plus longue"),
])
def test_limites_de_la_figure_12_17(entrees, nom, limite, sous_la_limite, message):
    verifier(**entrees | {nom: limite})
    with pytest.raises(ValueError, match=message) as erreur:
        verifier(**entrees | {nom: sous_la_limite})
    assert str(erreur.value).startswith("12.11.2.4 (figure 12.17)")


@pytest.mark.parametrize(("changement", "message"), [
    (dict(nombre_d_elements=4), "12.11.3.2 : la norme donne"),
    (dict(nombre_d_elements=3), "entrer l'épaisseur de l'élément côté pointe"),
    (dict(nombre_d_elements=3, epaisseur_de_l_element_cote_pointe=38, plaque=OSB), "12.11.2.4"),
    (dict(calibre=14), "12.6"),
    (dict(longueur_de_la_vis=38), "la vis de 38 mm n'atteint pas"),
    (dict(n_F=0), "n_F doit"),
    (dict(G=0), "G doit"),
    (dict(G_de_l_element_principal=0), "G_de_l_element_principal doit"),
    (dict(K_D=0), "K_D doit"),
    (dict(N_f=-1), "positive"),
])
def test_calculs_refuses(changement, message):
    with pytest.raises(ValueError, match=message):
        verifier(**DEUX | changement)


@pytest.mark.parametrize(("changement", "exiges"), [
    ({}, False),
    (dict(G=0.50), True),
    (dict(G=0.49), False),
    (dict(G_de_l_element_principal=0.50), True),  # un seul des deux éléments suffit
    (dict(G=0.50, G_de_l_element_principal=0.42), True),
    # Panneau côté tête : G ne sert pas à la plaque, seul le bois de l'élément principal compte
    (dict(G=0.50, G_de_l_element_principal=0.42, plaque=OSB), False),
    (dict(G=0.50, plaque=OSB), True),
])
def test_note_des_avant_trous(changement, exiges):
    assert any(n.startswith("12.11.2.1") for n in verifier(**DEUX | changement).notes) is exiges


def test_registre():
    assert registre.calcul("csa_o86_19", "12.11.3").fonction is verifier


def test_note_pdf():
    entete = EnTete("Client", "Projet", "Adresse", "2026-001", "2026-12-28", "Ingénieur", "000000")
    calculs = [("Bois", verifier(**DEUX, N_f=2)), ("Trois", verifier(**TROIS, N_f=2)),
               ("Acier", verifier(**DEUX | dict(epaisseur_de_l_element_cote_tete=0.91), plaque=TOLE))]
    assert donnees_de_la_note(calculs, entete)["resultats"][0]["verification"]["symbole_charge"] == "N_f"
    assert produire_pdf(calculs, entete).startswith(b"%PDF")
