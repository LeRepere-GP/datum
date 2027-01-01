"""Tests de verifier_resistance_a_l_arrachement() (12.11.4, p. 265 et 266). Valeurs calculées à la main."""

import pytest

from moteur.commun import registre
from moteur.commun.note_de_calcul import EnTete, donnees_de_la_note, produire_pdf
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois.art_12_11_4_resistance_a_l_arrachement import (
    ACIER,
    CONTREPLAQUE_OU_OSB,
    L_pt,
    verifier_resistance_a_l_arrachement as verifier,
)

# 4 vis calibre 10 de 3 po (76.2 mm), filetées sur 2 po (50.8 mm), élément de 38 mm fixé à un 89 mm, É-P-S
ENTREES = dict(calibre=10, longueur_de_la_vis=76.2, longueur_filetee=50.8, t_1=38,
               epaisseur_de_l_element_cote_pointe=89, G=0.42, n_F=4)


@pytest.mark.parametrize(("arguments", "attendu"), [
    # Le filet commence dans l'élément côté tête (25.4 mm < 38 mm) : 76.2 mm - 38 mm = 38.2 mm
    ((76.2, 50.8, 38, 89), 38.2),
    # Le filet commence dans l'élément côté pointe (56.2 mm > 38 mm) : tout le filet compte, 20 mm
    ((76.2, 20, 38, 89), 20),
    # La vis dépasse de l'autre côté : 38 mm + 30 mm - 38 mm = 30 mm
    ((76.2, 50.8, 38, 30), 30),
    # Filet entièrement sorti : 38 mm + 20 mm = 58 mm, avant le début du filet (66.2 mm)
    ((76.2, 10, 38, 20), 0),
    # La vis n'atteint pas l'élément côté pointe
    ((30, 20, 38, 89), 0),
])
def test_L_pt(arguments, attendu):
    assert L_pt(*arguments) == pytest.approx(attendu)


def test_L_pt_refuse():
    with pytest.raises(ValueError, match="dépasse la longueur de la vis"):
        L_pt(50, 51, 38, 89)
    with pytest.raises(ValueError, match="12.11.4"):
        L_pt(50, 0, 38, 89)


def test_poinconnement_gouverne():
    r = verifier(**ENTREES, K_D=1.15, P_fw=4)
    # y_w = 59 x 4.82^0.82 (3.63161) x 0.42^1.77 (0.215353) = 46.143 N/mm
    assert r.etape("y_w").valeur == pytest.approx(46.143, abs=0.002)
    # P_rw = 0.6 x (46.143 N/mm x 1.15) x 38.2 mm x 4 = 4865 N
    assert r.etape("P_{rw}").valeur == pytest.approx(4865, abs=1)
    # P_pt = 65 x 0.4 x 38 mm x 4 x 1.15 = 4544.8 N, la moindre
    assert r.etape("P_{pt}").valeur == pytest.approx(4544.8)
    assert r.verification.resistance == pytest.approx(4.5448)  # kN
    assert r.verification.symbole_resistance == "P_{pt}"
    assert r.verification.symbole_charge == "P_{fw}"  # choix de Gabriel : la norme n'en donne pas
    assert r.verification.ratio == pytest.approx(4 / 4.5448)
    assert r.verification.respecte


def test_arrachement_gouverne_bois_vert():
    # K_SF = 0.40 (tableau 12.1, vert) : P_rw = 0.6 x 46.143 N/mm x 0.40 x 38.2 mm x 4 = 1692.2 N
    r = verifier(**ENTREES, K_SF=0.40, P_fw=2)
    assert r.verification.resistance == pytest.approx(1.6922, abs=0.0002)
    assert r.verification.symbole_resistance == "P_{rw}"
    assert not r.verification.respecte
    # K_SF n'entre pas dans P_pt : 65 x 0.4 x 38 mm x 4 = 3952 N
    assert r.etape("P_{pt}").valeur == pytest.approx(3952)


def test_ratio_exactement_1():
    assert verifier(**ENTREES, K_D=1.15, P_fw=65 * 0.4 * 38 * 4 * 1.15 / 1000).verification.respecte


def test_plaque_d_acier():
    entrees = ENTREES | dict(t_1=0.91, materiau_cote_tete=ACIER)
    r = verifier(**entrees, d_w=8.64, f_u=310, K_D=1.15)
    # 1.5 x 0.4 x 0.91 mm x 8.64 mm x 310 MPa x 4 = 5849.6 N, sans K_D
    assert r.etape("P_{pt}").valeur == pytest.approx(5849.6, abs=0.1)
    assert r.etape("P_{pt}").article == "12.11.4.3 a)"
    assert r.verification is None  # aucune charge entrée
    for manquant in (dict(d_w=8.64), dict(f_u=310)):
        with pytest.raises(ValueError, match="12.11.4.3 a"):
            verifier(**entrees, **manquant)


@pytest.mark.parametrize(("changement", "limite", "sous_la_limite"), [
    ({}, 14.46, 14.4),  # bois : 3 x 4.82 mm = 14.46 mm
    (dict(materiau_cote_tete=CONTREPLAQUE_OU_OSB), 12.05, 12.0),  # 2.5 x 4.82 mm = 12.05 mm
    (dict(materiau_cote_tete=CONTREPLAQUE_OU_OSB, calibre=6), 8.75, 8.7),  # 2.5 x 3.50 mm > 7.5 mm
    (dict(materiau_cote_tete=ACIER, d_w=8.64, f_u=310), 0.9, 0.89),
])
def test_epaisseur_minimale_cote_tete(changement, limite, sous_la_limite):
    verifier(**ENTREES | changement | dict(t_1=limite))
    with pytest.raises(ValueError, match="12.11.2.4"):
        verifier(**ENTREES | changement | dict(t_1=sous_la_limite))


def test_penetration_minimale():
    # 5 x 4.82 mm = 24.1 mm : vis de 38 mm + 24.1 mm = 62.1 mm
    verifier(**ENTREES | dict(longueur_de_la_vis=62.1))
    for longueur in (62.0, 38, 37):
        with pytest.raises(ValueError, match="pénétrer d'au moins"):
            verifier(**ENTREES | dict(longueur_de_la_vis=longueur, longueur_filetee=30))


def test_filet_sorti_de_l_assemblage():
    # Pénétration de 30 mm acceptée, mais les 5 mm de filet sont au-delà de 38 mm + 30 mm = 68 mm
    with pytest.raises(ValueError, match="aucune partie filetée"):
        verifier(**ENTREES | dict(epaisseur_de_l_element_cote_pointe=30, longueur_filetee=5))


@pytest.mark.parametrize(("changement", "message"), [
    (dict(vis_posees_dans_le_fil_de_bout=True), "12.11.4.4"),
    (dict(materiau_cote_tete="Béton"), "matériau"),
    (dict(calibre=14), "12.6"),
    (dict(n_F=0), "n_F"),
    (dict(G=0), "G doit"),
    (dict(P_fw=-1), "positive"),
])
def test_calculs_refuses(changement, message):
    with pytest.raises(ValueError, match=message):
        verifier(**ENTREES | changement)


def test_note_des_avant_trous():
    assert not any("12.11.2.1" in n for n in verifier(**ENTREES).notes)
    assert any("12.11.2.1" in n for n in verifier(**ENTREES | dict(G=0.50)).notes)


def test_note_des_avant_trous_selon_l_element_cote_tete():
    def note(**changements):
        return any("12.11.2.1" in n for n in verifier(**ENTREES, **changements).notes)

    assert note(G_de_l_element_cote_tete=0.50)  # élément côté pointe à 0.42 : l'autre suffit
    assert not note(G_de_l_element_cote_tete=0.49)
    # Élément côté tête en panneau : la densité entrée pour le bois ne s'applique pas
    assert not note(G_de_l_element_cote_tete=0.50, materiau_cote_tete=CONTREPLAQUE_OU_OSB)
    # La résistance ne dépend que de la densité de l'élément côté pointe
    assert verifier(**ENTREES, G_de_l_element_cote_tete=0.50).etape("y_w").valeur == pytest.approx(46.143, abs=0.002)
    with pytest.raises(ValueError, match="12.11.4"):
        verifier(**ENTREES, G_de_l_element_cote_tete=0)


def test_registre():
    assert registre.calcul("csa_o86_19", "12.11.4").fonction is verifier


def test_formules_rendues_dans_la_note_pdf():
    entete = EnTete("Client", "Projet", "Adresse", "2026-001", "2026-12-25", "Ingénieur", "000000")
    pdf = produire_pdf([("Vis", verifier(**ENTREES, P_fw=2))], entete)
    assert pdf.startswith(b"%PDF")


def test_note_donne_le_symbole_de_la_charge():
    entete = EnTete("Client", "Projet", "Adresse", "2026-001", "2026-12-25", "Ingénieur", "000000")
    donnees = donnees_de_la_note([("Vis", verifier(**ENTREES, P_fw=2))], entete)
    verification = donnees["resultats"][0]["verification"]
    assert "fw" in verification["symbole_charge"]
    assert verification["nom_charge"] == ""


def test_epaisseur_d_un_panneau_non_arrondie():
    def t_1(**changements):
        r = verifier(**ENTREES | changements)
        return next(donnee.valeur for donnee in r.donnees if donnee.symbole == "t_1")

    assert t_1(t_1=12.5, materiau_cote_tete=CONTREPLAQUE_OU_OSB) == "12.5 mm (0.492 po)"
    assert t_1() == 38  # bois de sciage : arrondi au mm habituel, fait par la note


def test_L_pt_vis_filetee_sur_toute_sa_longueur():
    # Filet de 50 mm sur une vis de 50 mm, permis : 50 mm - 38 mm (élément côté tête) = 12 mm
    assert L_pt(50, 50, 38, 89) == pytest.approx(12)
