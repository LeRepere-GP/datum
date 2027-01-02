"""
Tests de la vérification 12.4.4 avec trace : élément en bois fixé à une ou deux plaques d'acier.

Validation avec le manuel CWC 2021 : vol. 1, p. 454 (une plaque) et p. 469 (deux plaques), 360 valeurs.
Les autres valeurs attendues sont calculées à la main à partir de la norme (calcul en commentaire).
"""

import json
import math
from pathlib import Path

import pytest

from moteur.commun.registre import calculs
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_2_exigences import (  # noqa: E501
    verifier_bois_sur_plaques_d_acier as verifier,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
DOSSIER = RACINE / "tests" / "donnees" / "cwc"
FICHIERS = {  # nombre de plaques -> tableau
    1: "boulons-paralleles-bois-sur-plaque-d-acier-vol1-p454.json",
    2: "boulons-paralleles-bois-entre-plaques-d-acier-vol1-p469.json",
}
# (f_v, f_t) É-P-S, MPa : tableau 6.4, n° 1/n° 2 (38 et 89 mm) ; tableau 6.7, poteaux n° 2 (140 mm)
F_V_ET_F_T = {38: (1.5, 5.5), 89: (1.5, 5.5), 140: (1.2, 2.6)}
K_ZT = {89: 1.5, 140: 1.3, 184: 1.2, 191: 1.2, 235: 1.1}  # tableau 6.13
# « 63 mm » (3 files) = 125 mm / 2, limite de 12.4.3.4 : voir le test de validation des ruptures fragiles
S_Q_MM = {38: 38.1, 63: 62.5, 64: 63.5, 89: 88.9}

CAS = [
    (plaques, t, d, n_R, S_Q, n_c, espacement_po, case)
    for plaques, fichier in FICHIERS.items()
    for t, d, n_R, S_Q, deux, trois in json.loads((DOSSIER / fichier).read_text(encoding="utf-8"))["lignes"]
    for n_c, cases in ((2, deux), (3, trois))
    for espacement_po, case in zip((2, 3, 4, 5, 6), cases, strict=True)
]


def test_nombre_de_cas():
    assert len(CAS) == 360


@pytest.mark.parametrize(("plaques", "t", "d", "n_R", "S_Q", "n_c", "espacement_po", "case"), CAS)
def test_manuel_cwc_parallele_au_fil(plaques, t, d, n_R, S_Q, n_c, espacement_po, case):
    f_v, f_t = F_V_ET_F_T[t]
    r = verifier(
        plaques, 6, 400, t, d, 0.42, 12.7, theta=0, nombre_d_attaches_par_file=n_c, nombre_de_files=n_R,
        # À 2 po, l'espacement gouverne a_cri ; a_L garde son minimum de 5 d_F = 63.5 mm (note 3 du manuel)
        distance_d_extremite=max(espacement_po * 25.4, 63.5), S_P=espacement_po * 25.4, S_Q=S_Q_MM.get(S_Q),
        f_v=f_v, f_t=f_t, K_Zt=K_ZT[d], N_f=1, categorie="Post" if t == 140 else "Lumber",
    )
    attendue, mode = float(case[:-1]), case[-1]
    assert r.verification.resistance == pytest.approx(attendue, rel=0.006)
    if mode in "RGT":  # rupture fragile
        assert r.verification.symbole_resistance == "P_r"
        symbole = {"R": "PR_{rT}", "G": "PG_{rT}", "T": "TN_{rT}"}[mode]
        assert r.etape(symbole).valeur == r.etape("P_r").valeur
    else:
        assert r.verification.symbole_resistance == "N_r"
        ductiles = {e.article[-2]: e.valeur for e in r.etapes if e.description.startswith("Mode de rupture")}
        assert min(ductiles, key=ductiles.get) == mode


# Cas de base : É-P-S (G = 0.42) de 140 x 241 mm entre deux plaques A36 de 6 mm, 2 files de 2 boulons A307
# de 3/4 po (19.05 mm), S_P = S_Q = 80 mm, a_L = 100 mm, groupe centré : e_P = e_Q = (241 - 80) / 2 = 80.5 mm
BASE = dict(
    nombre_de_plaques_d_acier=2, epaisseur_d_une_plaque=6, f_u=400, t=140, d=241, G=0.42, d_F=19.05,
    theta=0, nombre_d_attaches_par_file=2, nombre_de_files=2, distance_d_extremite=100, S_P=80, S_Q=80,
    f_v=1.2, f_t=2.6, categorie="Post",
)


def calculer(**changements):
    return verifier(**{**BASE, **changements})


def minimum(r):
    """Charge pondérée N_f maximale (dernière étape), N."""
    return r.etapes[-1].valeur


def test_charge_parallele_a_la_main():
    r = calculer()
    # f_iP = 50 x 0.42 x (1 - 0.1905) = 17.0 MPa ; c) 1/2 x 17.0 x 19.05 x 140 = 22 669 N ;
    # g) 1200 x 19.05² x racine(2/3 x 17.0/1217.0 x 310/1200) = 21 361 N, qui gouverne
    f_2 = 50 * 0.42 * 0.8095
    g = 1200 * 19.05**2 * math.sqrt(2 / 3 * f_2 / (1200 + f_2) * 310 / 1200)
    assert r.etape("n_u").valeur == pytest.approx(g) == pytest.approx(21361, rel=1e-3)
    assert r.etape("N_r").valeur == pytest.approx(0.8 * g * 2 * 4)
    # PR_ij = 1.2 x 1.2 x 1.0 x 140 x 2 x 80 = 32 256 N ; PR_rT = 0.7 x 32 256 x 2 = 45 158 N
    assert r.etape("PR_{rT}").valeur == pytest.approx(45158.4)
    # A_PG = (80 - 21.05) x 140 = 8253 mm² ; PG_rT = 0.7 (32 256 + 2.6 x 8253) = 37 600 N
    assert r.etape("PG_{rT}").valeur == pytest.approx(37599.66)
    # TN_rT = 0.9 x 2.6 x 140 x (241 - 2 x 21.05) = 65 160 N
    assert r.etape("TN_{rT}").valeur == pytest.approx(65159.64)
    assert minimum(r) == pytest.approx(37599.66)
    assert r.verification is None
    with pytest.raises(KeyError):
        r.etape("Q_r")  # pas de fendage à 0°


def test_charge_perpendiculaire_sans_f_v_ni_f_t():
    r = calculer(theta=90, f_v=None, f_t=None, N_f=20)
    # d_e = 241 - 80.5 = 160.5 mm ; QS_i = 14 x 140 x racine(160.5 / (1 - 160.5/241)) = 42 964 N ;
    # Q_r = 0.7 x 42 964 = 30 075 N ; ratio = 20 / 30.075 = 66.5%
    assert r.etape("Q_r").valeur == pytest.approx(30074.8, rel=1e-5)
    assert r.verification.symbole_charge == "Q_f"
    assert r.verification.ratio == pytest.approx(0.66501, rel=1e-4)
    with pytest.raises(KeyError):
        r.etape("P_r")


def test_charge_oblique_quatre_exigences():
    r = calculer(theta=30, N_f=20)
    P, Q = 37599.66, 30074.8
    d = P * Q / (P * 0.25 + Q * 0.75)  # 12.4.4.2 d) : 35 389 N
    assert P / math.cos(math.radians(30)) > d and Q / 0.5 > d
    assert minimum(r) == pytest.approx(d, rel=1e-5)
    assert r.verification.symbole_charge == "N_f"
    assert r.verification.ratio == pytest.approx(20000 / d, rel=1e-5)


def test_charge_oblique_une_composante_peut_gouverner():
    # Bois vert, 2 files, plaques distinctes (détail B) : Q_r = 0.4 x 30 075 = 12 030 N.
    # Q_r / sin 30° = 24 060 N, sous l'alinéa d) (24 553 N) : d) seul ne suffirait pas.
    r = calculer(theta=30, plaque_distincte_par_file=True, bois_vert_a_la_fabrication=True, N_f=20)
    assert minimum(r) == pytest.approx(24059.8, rel=1e-5)
    assert (r.verification.symbole_charge, r.verification.symbole_resistance) == ("Q_f", "Q_r")
    assert r.verification.ratio == pytest.approx(20000 / 24059.8, rel=1e-5)
    # Enfoncement : 17.0 x 1.00 et 7.4798 x 0.40 = 2.9919 combinés à 30° : 7.832 MPa
    assert r.etape(r"f_{2\theta}").valeur == pytest.approx(7.832, rel=1e-3)
    assert any("K_SF entre 0° et 90°" in note for note in r.notes)


@pytest.mark.parametrize(
    ("files", "distincte", "detail", "K_SF_90"),
    [(1, False, "A", 1.0), (2, True, "B", 0.4), (2, False, "C", 0.4)],
)
def test_detail_du_tableau_12_1_en_bois_vert(files, distincte, detail, K_SF_90):
    vert = calculer(theta=90, nombre_de_files=files, plaque_distincte_par_file=distincte,
                    bois_vert_a_la_fabrication=True)
    sec = calculer(theta=90, nombre_de_files=files, plaque_distincte_par_file=distincte)
    assert next(x.valeur for x in vert.donnees if x.description == "Détail d'assemblage") == detail
    assert vert.etape("Q_r").valeur == pytest.approx(K_SF_90 * sec.etape("Q_r").valeur)


def test_element_en_compression():
    # Ni déchirement de groupe ni traction nette (12.4.4.5) ; a_cri = min(a, S_P) ; f_t inutile
    r = calculer(element_en_traction=False, f_t=None, distance_d_extremite=77)  # a >= 4 d_F = 76.2 mm
    assert r.etape("a_{cri}").valeur == 77
    assert r.etape("P_r").valeur == r.etape("PR_{rT}").valeur
    assert any("compression" in note for note in r.notes)
    with pytest.raises(ValueError, match="12.4.3.1"):
        calculer(distance_d_extremite=77)  # en traction : a_L >= 5 d_F = 95.25 mm


def test_une_seule_attache():
    r = calculer(nombre_d_attaches_par_file=1, nombre_de_files=1, S_P=None, S_Q=None)
    assert r.etape("a_{cri}").valeur == 100  # a_L, sans S_P
    with pytest.raises(KeyError):
        r.etape("PG_{rT}")


def test_charpente_legere():
    # 89 x 89 mm, une file : f_v x 0.6 (12.4.4.4), mais f_t entière dans la traction nette (12.4.4.6.1)
    commun = dict(t=89, d=89, d_F=12.7, nombre_de_files=1, S_Q=None, f_v=1.5, f_t=3.0)
    legere, autre = calculer(categorie="Light", **commun), calculer(categorie="Lumber", **commun)
    assert legere.etape("PR_{rT}").valeur == pytest.approx(0.6 * autre.etape("PR_{rT}").valeur)
    assert legere.etape("TN_{rT}").valeur == autre.etape("TN_{rT}").valeur
    # Deux files : PG_rT = 0.7 (0.6 PR_ij + 0.65 f_t A_PG). PR_ij = 1.2 x 1.2 x 140 x 2 x 80 = 32 256 N
    groupe = calculer(categorie="Light").etape("PG_{rT}").valeur
    assert groupe == pytest.approx(0.7 * (0.6 * 32256 + 0.65 * 2.6 * 8253))


def test_coefficients_de_correction():
    base = calculer()
    r = calculer(K_D=1.15, K_Sv=0.96, K_St=0.84, K_H=1.1, K_Zt=1.2)
    assert r.etape("PR_{rT}").valeur == pytest.approx(1.15 * 0.96 * base.etape("PR_{rT}").valeur)
    assert r.etape("TN_{rT}").valeur == pytest.approx(1.15 * 0.84 * 1.1 * 1.2 * base.etape("TN_{rT}").valeur)
    # K_H et K_Zt n'entrent pas dans le déchirement de groupe
    assert r.etape("PG_{rT}").valeur == pytest.approx(0.7 * 1.15 * (0.96 * 32256 + 0.84 * 2.6 * 8253))


def test_ratio_exactement_1():
    resistance = minimum(calculer()) / 1000
    assert calculer(N_f=resistance).verification.respecte
    assert not calculer(N_f=resistance * 1.0001).verification.respecte


@pytest.mark.parametrize(
    ("changements", "article"),
    [
        (dict(S_P=76.1), "12.4.3.1"),  # 4 d_F = 76.2 mm
        (dict(S_Q=57.1), "12.4.3.1"),  # 3 d_F = 57.15 mm
        (dict(e_P=39.9), "12.4.3.1"),  # S_Q / 2 = 40 mm
        (dict(e_P=121.1), "12.4.3.1"),  # l'autre rive : 241 - 80 - 121.1 = 39.9 mm
        (dict(theta=90, S_P=57.1), "12.4.3.2"),  # 3 d_F
        (dict(theta=90, distance_d_extremite=76.1), "12.4.3.2"),  # 4 d_F
        (dict(theta=90, e_P=28.5), "12.4.3.2"),  # 1.5 d_F = 28.575 mm
        (dict(theta=90, e_P=85), "12.4.3.2"),  # e_Q = 76 mm < 4 d_F
        (dict(theta=45, S_P=70), "12.4.3.1"),  # oblique : le tableau 12.15 s'applique aussi (4 d_F)
        (dict(theta=45, e_P=85), "12.4.3.2"),  # oblique : le tableau 12.16 s'applique aussi (e_Q)
        (dict(S_Q=125.1, d=292), "12.4.3.4"),
        (dict(diametre_du_trou=20.0), "12.2.2.2.1"),  # moins de 1 mm de jeu
        (dict(diametre_du_trou=21.1), "12.2.2.2.1"),  # plus de 2 mm de jeu
        (dict(goujons=True, diametre_du_trou=19.1), "12.2.2.2.1"),
        (dict(d=140, S_Q=60, e_P=40, nombre_de_files=2, d_F=19.05), "5.3.8.2"),  # 97.9 / 140 = 70%
        (dict(theta=91), "theta"),
        (dict(nombre_de_plaques_d_acier=3), "plaques"),
        (dict(nombre_de_files=0), "nombre de files"),
        (dict(S_P=None), "S_P"),
        (dict(S_Q=None), "S_Q"),
        (dict(f_v=None), "12.4.4.4"),
        (dict(f_t=None), "12.4.4.5"),
        (dict(categorie="MSR", K_Zt=1.2), "6.4.5.3"),  # K_Zt = 1.00 (MSR et MEL)
        (dict(categorie="MEL", K_Zt=1.2), "6.4.5.3"),
        # MSR de moins de 64 mm de hauteur : pas de f_t au tableau 6.8 (une file, S_Q sans objet)
        (dict(categorie="MSR", d=63, d_F=12.7, nombre_de_files=1), "tableau 6.8"),
        # Catégorie oubliée ou mal écrite : les facteurs 0.6 et 0.65 seraient sautés
        (dict(categorie=""), "catégorie"),
        (dict(categorie="light"), "catégorie"),
        (dict(theta=90, categorie="light"), "catégorie"),
        (dict(nombre_de_files=1.5), "nombre de files"),
        (dict(G=0), "G doit"),
        (dict(N_f=-1), "positive"),
    ],
)
def test_calcul_refuse(changements, article):
    with pytest.raises(ValueError, match=article):
        calculer(**changements)


# Bois MSR et MEL : 38 x 184 mm entre deux plaques A36, 2 files de 2 boulons A307 de 1/2 po (12.7 mm),
# S_P = S_Q = 60 mm, a_L = 100 mm, trous de 14.7 mm. f_v = 1.5 MPa : tableau 6.4, É-P-S (6.3.2)
CLASSE_MECANIQUEMENT = dict(t=38, d=184, d_F=12.7, S_P=60, S_Q=60, f_v=1.5)


@pytest.mark.parametrize(
    ("categorie", "f_t", "PG_rT", "tableau"),
    [
        # PR_ij = 1.2 x 1.5 x 1.0 x 38 x 2 x 60 = 8208 N ; A_PG = (60 - 14.7) x 38 = 1721.4 mm²
        # 1650Fb-1,5E (tableau 6.8) : 0.7 x (8208 + 11.4 x 1721.4) = 19 482 N, sans facteur 0.65
        ("MSR", 11.4, 19482.4, "Tableau 6.8"),
        # M-10 (tableau 6.9) : 0.7 x (8208 + 9.0 x 1721.4) = 16 590 N
        ("MEL", 9.0, 16590.4, "Tableau 6.9"),
    ],
)
def test_msr_et_mel_f_t_des_tableaux_6_8_et_6_9(categorie, f_t, PG_rT, tableau):
    r = calculer(**CLASSE_MECANIQUEMENT, categorie=categorie, f_t=f_t)
    assert r.etape("PR_{ij}").valeur == pytest.approx(8208)  # f_v du tableau 6.4, sans facteur 0.6
    assert r.etape("PG_{rT}").valeur == pytest.approx(PG_rT, abs=0.1)
    # Traction nette (6.5.8) : 0.9 x f_t x 38 x (184 - 2 x 14.7) x 1.00
    assert r.etape("TN_{rT}").valeur == pytest.approx(0.9 * f_t * 5874.8)
    sources = {donnee.symbole: donnee.source for donnee in r.donnees}
    assert sources["f_t"] == tableau
    assert sources["f_v"] == "Tableau 6.4 (6.3.2)"
    assert any("12.4.4.5 (p. 206)" in note for note in r.notes)  # l'interprétation est dans la note de calcul


def test_note_msr_seulement_si_le_dechirement_de_groupe_est_calcule():
    def note(**changements):
        r = calculer(**{**CLASSE_MECANIQUEMENT, "categorie": "MSR", "f_t": 11.4, **changements})
        return any("12.4.4.5 (p. 206)" in n for n in r.notes)

    assert note() and note(theta=45, distance_d_extremite=100)
    assert not note(nombre_de_files=1)  # une file : pas de groupe
    assert not note(element_en_traction=False, f_t=None, K_Zt=1.2)  # compression : ni f_t ni K_Zt
    assert not any("12.4.4.5 (p. 206)" in n for n in calculer().notes)  # bois classé visuellement


def test_limites_exactes_acceptees():
    calculer(S_P=4 * 19.05, distance_d_extremite=5 * 19.05)
    calculer(theta=90, S_P=3 * 19.05, distance_d_extremite=4 * 19.05, e_P=241 - 80 - 4 * 19.05)
    calculer(S_Q=125, d=292)
    calculer(S_Q=150, d=342, plaque_distincte_par_file=True)  # 12.4.3.4 vise une même plaque seulement
    calculer(categorie="MSR", f_t=11.4, d=64, d_F=12.7, nombre_de_files=1)  # hauteur minimale du tableau 6.8
    calculer(theta=90, categorie="MSR")  # perpendiculaire : ni f_v ni f_t


def test_nombres_entiers_recus_en_decimal():
    entiers = calculer(nombre_de_files=2, nombre_d_attaches_par_file=2, theta=45)
    decimaux = calculer(nombre_de_files=2.0, nombre_d_attaches_par_file=2.0, theta=45)
    assert decimaux.etapes == entiers.etapes


def test_note_du_groupe_non_centre():
    def note(**changements):
        return [n for n in calculer(**changements).notes if "non centré" in n]

    # e_P = 70 mm, donc e_Q = 241 - 80 - 70 = 91 mm ; écart des axes : (91 - 70) / 2 = 10.5 mm
    assert "10.5 mm" in note(e_P=70)[0]
    assert "10.5 mm" in note(e_P=91)[0]  # décalé de l'autre côté
    assert note(e_P=70, theta=45)
    assert not note() and not note(e_P=80.5)  # centré
    assert not note(e_P=70, theta=90)  # aucune composante parallèle au fil


def test_perpendiculaire_sans_categorie():
    calculer(theta=90, categorie="")  # ni f_v ni f_t : la catégorie ne sert pas


def test_diametres_non_arrondis_dans_la_note():
    donnees = {donnee.description: donnee.valeur for donnee in calculer(d_F=12.7).donnees}
    assert donnees["Diamètre nominal de l'attache"] == "12.7 mm (0.500 po)"  # et non « 13 mm »
    assert donnees["Diamètre du trou dans le bois"] == "14.7 mm (0.579 po)"  # d_F + 2 mm


def test_goujons_trou_du_diametre_du_goujon():
    assert calculer(goujons=True).etape("A_n").valeur == pytest.approx(140 * (241 - 2 * 19.05))


def test_inscrit_au_registre():
    assert "12.4.4" in [calcul.article for calcul in calculs("csa_o86_19")]


def test_f_v_nulle_et_trou_de_goujon_nul_refuses():
    with pytest.raises(ValueError, match="entrer f_v"):
        calculer(f_v=0)
    with pytest.raises(ValueError, match="12.2.2.2.1"):
        calculer(goujons=True, diametre_du_trou=0)
