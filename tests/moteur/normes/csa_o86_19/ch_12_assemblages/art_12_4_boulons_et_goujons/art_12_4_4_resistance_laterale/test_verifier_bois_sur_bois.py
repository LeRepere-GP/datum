"""
Tests de la vérification 12.4.4 avec trace : assemblage bois sur bois à deux ou trois éléments.

Validation avec le manuel CWC 2021, vol. 1 : types 1 (p. 436), 3 (p. 442), 4 (p. 445) et 5 (p. 448), soit
1659 valeurs et leur mode de rupture. Les autres valeurs attendues sont calculées à la main à partir de la
norme (calcul en commentaire).
"""

import json
import math
from dataclasses import replace
from pathlib import Path

import pytest

from moteur.commun.registre import calcul
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale.art_12_4_4_2_exigences import (  # noqa: E501
    ElementEnBois,
    verifier_bois_sur_bois as verifier,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
PO = 25.4  # mm par pouce
D_F = 0.5 * PO  # boulons de 1/2 po, 12.7 mm
A_L_MINIMALE = 5 * D_F  # tableau 12.15 : 63.5 mm
S_C_MM = {None: None, 38: 1.5 * PO, 64: 2.5 * PO, 89: 3.5 * PO}  # espacement des rangées


def tableau(nom):
    chemin = RACINE / "tests" / "donnees" / "cwc" / f"boulons-bois-sur-bois-{nom}.json"
    return json.loads(chemin.read_text(encoding="utf-8"))


def element(t, d, theta, **autres):
    """
    Élément en É-P-S (G = 0.42), classe n° 1/n° 2 (38 et 89 mm) ou n° 2 (140 mm ou plus), charge normale.

    f_v et f_t, MPa : tableau 6.4 (38 et 89 mm) ; tableau 6.7, poteaux n° 2 ; tableau 6.6, poutres n° 2, si la
    grande face dépasse la petite de plus de 51 mm. K_Zt : tableau 6.13, selon la grande face.
    """
    K_Zt = {89: 1.5, 140: 1.3, 184: 1.2, 191: 1.2, 235: 1.1, 241: 1.1, 286: 1.0, 292: 1.0, 343: 0.9}[max(t, d)]
    if t < 100:
        f_v, f_t, categorie = 1.5, 5.5, "Lumber"
    elif max(t, d) - min(t, d) > 51:
        f_v, f_t, categorie = 1.2, 2.3, "Beam"
    else:
        f_v, f_t, categorie = 1.2, 2.6, "Post"
    return ElementEnBois(t=t, d=d, G=0.42, theta=theta, f_v=f_v, f_t=f_t, K_Zt=K_Zt, categorie=categorie,
                         **autres)


def comparer(r, case):
    """Compare N_f maximale et le mode qui gouverne à une case du manuel (3 chiffres significatifs)."""
    attendue, mode = float(case[:-1]), case[-1]
    assert r.verification.resistance == pytest.approx(attendue, rel=0.006)
    symbole = r.verification.symbole_resistance
    if mode in "RGT":  # rupture fragile parallèle au fil, dans l'élément 1 ou 2
        assert symbole in ("P_{r(1)}", "P_{r(2)}")
        assert mode in [m for m in "RGT" if est_la_moindre(r, m, symbole.split("(")[1][0])]
    elif mode == "S":
        assert symbole in ("Q_{r(1)}", "Q_{r(2)}")
    else:
        assert symbole == "N_r"
        ductiles = {e.article[-2]: e.valeur for e in r.etapes if e.description.startswith("Mode de rupture")}
        assert ductiles[mode] == pytest.approx(min(ductiles.values()))


def est_la_moindre(r, mode, numero):
    """La résistance R, G ou T de l'élément est la plus petite des trois (celles qui sont calculées)."""
    symboles = {"R": f"PR_{{r{numero}}}", "G": f"PG_{{r{numero}}}", "T": f"TN_{{r{numero}}}"}
    valeurs = {m: e.valeur for m, s in symboles.items() for e in r.etapes if e.symbole == s}
    return mode in valeurs and valeurs[mode] == min(valeurs.values())


def cas_paralleles():
    for elements, nom in ((2, "type-1-vol1-p436"), (3, "type-4-vol1-p445")):
        donnees = tableau(nom)
        for t_1, t_2, d_1, d_2, n_R, S_C, *groupes in donnees["lignes"]:
            for n_c, cases in zip((2, 3), groupes, strict=True):
                for S_R, case in zip(donnees["espacements_po"], cases, strict=True):
                    yield elements, t_1, t_2, d_1, d_2, n_R, S_C, n_c, S_R, case


@pytest.mark.parametrize(
    ("elements", "t_1", "t_2", "d_1", "d_2", "n_R", "S_C", "n_c", "S_R", "case"),
    list(cas_paralleles()),
)
def test_manuel_cwc_types_1_et_4(elements, t_1, t_2, d_1, d_2, n_R, S_C, n_c, S_R, case):
    a_L = max(S_R * PO, A_L_MINIMALE)
    r = verifier(
        elements, element(t_1, d_1, 0, distance_d_extremite=a_L),
        element(t_2, d_2, 0, distance_d_extremite=a_L), D_F, n_c, n_R, S_R * PO, S_C_MM[S_C], N_f=1,
    )
    comparer(r, case)


def cas_perpendiculaires(nom):
    donnees = tableau(nom)
    for *tete, cases in donnees["lignes"]:
        for colonne, case in zip(donnees["colonnes"], cases, strict=True):
            if case is not None:
                yield tete, colonne, case


@pytest.mark.parametrize(("tete", "colonne", "case"), list(cas_perpendiculaires("type-3-vol1-p442")))
def test_manuel_cwc_type_3(tete, colonne, case):
    # Charge parallèle au fil de l'élément principal ; ses « rangées » sont les files de l'élément latéral
    (t_1, t_2, d_2, rangees, S_C), (d_1, attaches_par_rangee, S_R) = tete, colonne
    r = verifier(
        2, element(t_1, d_1, 90, distance_d_extremite=300, e_P=1.5 * D_F),
        element(t_2, d_2, 0, distance_d_extremite=max(S_R * PO, A_L_MINIMALE)), D_F,
        nombre_d_attaches_par_file=rangees, nombre_de_files=attaches_par_rangee, S_P=S_C_MM[S_C], S_Q=S_R * PO,
        angle_entre_les_elements=90, N_f=1,
    )
    comparer(r, case)


@pytest.mark.parametrize(("tete", "colonne", "case"), list(cas_perpendiculaires("type-5-vol1-p448")))
def test_manuel_cwc_type_5(tete, colonne, case):
    # Charge parallèle au fil des deux éléments latéraux, perpendiculaire à celui de l'élément principal
    (t_1, t_2, d_1, rangees, S_C), (d_2_mince, d_2_epais, a_L, attaches_par_rangee, S_R) = tete, colonne
    r = verifier(
        3, element(t_1, d_1, 0, distance_d_extremite=a_L * PO),
        element(t_2, d_2_mince if t_2 < 100 else d_2_epais, 90, distance_d_extremite=300, e_P=a_L * PO), D_F,
        nombre_d_attaches_par_file=attaches_par_rangee, nombre_de_files=rangees, S_P=S_R and S_R * PO,
        S_Q=S_C_MM[S_C], angle_entre_les_elements=90, N_f=1,
    )
    comparer(r, case)


def test_nombre_de_cas():
    # 42 lignes par tableau : 2 x 42 x 10 + 42 x 9 + 42 x 11 - 21 cases vides (type 5, d_2 = 343 mm)
    perpendiculaires = [list(cas_perpendiculaires(nom)) for nom in ("type-3-vol1-p442", "type-5-vol1-p448")]
    assert len(list(cas_paralleles())) + sum(map(len, perpendiculaires)) == 1659


# Cas de base : trois éléments parallèles en É-P-S (G = 0.42), deux latéraux de 38 x 184 mm et un principal de
# 89 x 184 mm, charge parallèle au fil, 2 files de 2 boulons A307 de 1/2 po (12.7 mm), trous de 14.7 mm,
# S_P = 60 mm, S_Q = 70 mm, a_L = 80 mm, groupe centré : e_P = (184 - 70) / 2 = 57 mm
LATERAL = ElementEnBois(t=38, d=184, G=0.42, theta=0, distance_d_extremite=80, f_v=1.5, f_t=5.5,
                        categorie="Lumber")
PRINCIPAL = replace(LATERAL, t=89)
BASE = dict(nombre_d_elements=3, d_F=12.7, nombre_d_attaches_par_file=2, nombre_de_files=2, S_P=60, S_Q=70)


def calculer(lateral=None, principal=None, **changements):
    """Cas de base, avec des changements à l'élément latéral, à l'élément principal ou à l'assemblage."""
    return verifier(
        element_lateral=replace(LATERAL, **(lateral or {})),
        element_principal=replace(PRINCIPAL, **(principal or {})), **{**BASE, **changements},
    )


def deux(**changements):
    """Même changement aux deux éléments (lateral et principal)."""
    return dict(lateral=changements, principal=changements)


def minimum(r):
    """Charge pondérée N_f maximale (dernière étape), N."""
    return r.etapes[-1].valeur


def par_element(r):
    """Étapes « N_f maximale, ruptures fragiles » : élément latéral (ou les deux), puis élément principal."""
    return [etape for etape in r.etapes if "N_f maximale, ruptures fragiles" in etape.description]


def symboles(r):
    return [etape.symbole for etape in r.etapes]


def test_trois_elements_paralleles_a_la_main():
    r = calculer(N_f=20)
    # Latéral : PR_1j = 1.2 x 1.5 x 0.65 x 38 x 2 x 60 = 5335.2 N ; PR_r1 = 0.7 x 5335.2 x 2 = 7469.28 N ;
    # A_PG1 = (70 - 14.7) x 38 = 2101.4 mm² ; PG_r1 = 0.7 (5335.2 + 5.5 x 2101.4) = 11 825 N ;
    # TN_r1 = 0.9 x 5.5 x 38 x (184 - 29.4) = 29 080 N. Somme des deux : P_r(1) = 2 x 7469.28 = 14 938.56 N
    assert r.etape("PR_{r1}").valeur == pytest.approx(7469.28)
    assert r.etape("PG_{r1}").valeur == pytest.approx(11825.03)
    assert r.etape("TN_{r1}").valeur == pytest.approx(29080.26)
    assert r.etape("P_{r(1)}").valeur == pytest.approx(14938.56)
    # Principal, élément intérieur (K_ls = 1.0) : PR_2j = 1.2 x 1.5 x 89 x 2 x 60 = 19 224 N ;
    # PR_r2 = 0.7 x 19 224 x 2 = 26 913.6 N, qui gouverne (une seule fois, pas de somme)
    assert (r.etape("K_{ls(1)}").valeur, r.etape("K_{ls(2)}").valeur) == (0.65, 1.0)
    assert r.etape("P_{r(2)}").valeur == pytest.approx(26913.6)
    # Les deux éléments ne sont pas additionnés : N_f maximale = la plus petite des deux valeurs
    assert minimum(r) == pytest.approx(14938.56)
    assert (r.verification.symbole_charge, r.verification.symbole_resistance) == ("P_{f(1)}", "P_{r(1)}")
    assert r.verification.ratio == pytest.approx(20000 / 14938.56)
    assert r.etapes[-1].formule == (
        r"\min(N_r ; \text{deux éléments latéraux} ; \text{élément principal})"
    )


def test_deux_elements_aucune_somme():
    r = calculer(nombre_d_elements=2)
    # Cisaillement simple : les deux éléments sont chargés par une seule face (figure 12.9) et comparés seuls
    assert (r.etape("K_{ls(1)}").valeur, r.etape("K_{ls(2)}").valeur) == (0.65, 0.65)
    assert r.etape("P_{r(1)}").valeur == pytest.approx(7469.28)
    assert r.etape("P_{r(2)}").valeur == pytest.approx(0.65 * 26913.6)
    assert "n_s" in r.etape("N_r").formule
    assert r.etape("N_r").valeur == pytest.approx(0.8 * r.etape("n_u").valeur * 1 * 4)
    assert calculer().etape("N_r").valeur == pytest.approx(0.8 * calculer().etape("n_u").valeur * 2 * 4)


def test_element_principal_mince_gouverne():
    # Principal de 38 mm entre deux latéraux de 89 mm : PR_r2 = 26 913.6 x 38 / 89 = 11 491.2 N gouverne
    r = calculer(lateral=dict(t=89), principal=dict(t=38), N_f=5)
    assert minimum(r) == pytest.approx(11491.2)
    assert r.verification.symbole_resistance == "P_{r(2)}"


def test_exemple_de_controle_de_l_issue_61():
    """
    Bois vert, milieu sec, un boulon A307 de 1/2 po, latéraux de 38 mm parallèles à la charge, principal de
    140 mm à 30° : N_r = 7.29 kN (issue #61, 23 déc. 2026).

    f_iP = 50 x 0.42 x 0.873 = 18.333 MPa ; f_iQ = 22 x 0.42 x 0.873 x 0.40 = 3.2266 MPa ;
    f_2 = 18.333 x 3.2266 / (18.333 x 0.25 + 3.2266 x 0.75) = 8.4466 MPa
    d) 18.333 x 12.7² x (racine(1/6 x 8.4466 / 26.780 x 310 / 18.333) + 38 / 63.5) = 4557.3 N, qui gouverne
    N_r = 0.8 x 4557.3 x 2 x 1 = 7292 N
    """
    r = calculer(
        principal=dict(t=140, theta=30), nombre_d_attaches_par_file=1, nombre_de_files=1, S_P=None, S_Q=None,
        bois_vert_a_la_fabrication=True,
    )
    assert r.etape(r"f_{2\theta}").valeur == pytest.approx(8.4466, rel=1e-4)
    assert r.etape("N_r").valeur == pytest.approx(7292, abs=2)
    assert any("K_SF entre 0° et 90°" in note for note in r.notes)
    assert any("une seule attache" in note for note in r.notes)


def test_groupe_vu_dans_un_element_perpendiculaire():
    # Latéral parallèle à la charge : 2 files de 3 boulons (S_P = 55 mm, S_Q = 70 mm). Dans le principal,
    # perpendiculaire, le même groupe a 3 files de 2 boulons, espacées de 55 mm, avec S_P = 70 mm.
    r = calculer(principal=dict(theta=90, d=235), angle_entre_les_elements=90, nombre_d_attaches_par_file=3,
                 S_P=55)
    donnees = {donnee.description: donnee.valeur for donnee in r.donnees}
    assert donnees["Nombre de files (élément latéral)"] == 2
    assert donnees["Nombre de files (élément principal)"] == 3
    assert donnees["Espacement parallèle au fil (élément principal)"] == 70
    assert donnees["Espacement perpendiculaire au fil (élément principal)"] == 55
    # Section nette du principal : 3 trous, 89 x (235 - 3 x 14.7) = 16 990.1 mm² ; du latéral : 2 trous
    assert r.etape("A_{n(2)}").valeur == pytest.approx(16990.1)
    assert r.etape("A_{n(1)}").valeur == pytest.approx(38 * (184 - 2 * 14.7))


def test_fendage_du_principal_perpendiculaire():
    # 3 files espacées de 55 mm dans 235 mm, centrées : e_P = (235 - 110) / 2 = 62.5 mm ; d_e = 172.5 mm
    r = calculer(principal=dict(theta=90, d=235, f_v=None, f_t=None, categorie=""),
                 angle_entre_les_elements=90, nombre_d_attaches_par_file=3, S_P=55, N_f=10)
    QS_2 = 14 * 89 * math.sqrt(172.5 / (1 - 172.5 / 235))
    assert r.etape("d_{e(2)}").valeur == pytest.approx(172.5)
    assert r.etape("Q_{r(2)}").valeur == pytest.approx(0.7 * QS_2)
    assert "Q_{r(1)}" not in symboles(r) and "P_{r(2)}" not in symboles(r)
    assert par_element(r)[1].formule == r"Q_{r(2)} / \sin \theta_{(2)}"


def test_fendage_des_deux_lateraux_est_une_somme():
    # Latéraux perpendiculaires à la charge : Q_r(1) = 2 x 0.7 x QS_1, e_P = 57 mm et d_e = 184 - 57 = 127 mm
    # (2 files dans chaque élément)
    r = calculer(lateral=dict(theta=90), angle_entre_les_elements=90)
    QS_1 = 14 * 38 * math.sqrt(127 / (1 - 127 / 184))
    assert r.etape("Q_{r(1)}").valeur == pytest.approx(2 * 0.7 * QS_1)
    assert calculer(lateral=dict(theta=90), angle_entre_les_elements=90, nombre_d_elements=2).etape(
        "Q_{r(1)}").valeur == pytest.approx(0.7 * QS_1)


def test_charge_oblique_exigences_de_chaque_element():
    r = calculer(**deux(theta=30), N_f=10)
    demi_sinus = 0.25  # sin² 30°
    for i in (1, 2):
        P, Q = r.etape(f"P_{{r({i})}}").valeur, r.etape(f"Q_{{r({i})}}").valeur
        a_l_angle = next(e.valeur for e in r.etapes if e.article == "12.4.4.2 d)" and f"P_{{r({i})}}" in e.formule)
        assert a_l_angle == pytest.approx(P * Q / (P * demi_sinus + Q * 0.75))
        # b) P_r / cos 30°, c) Q_r / sin 30° et d) : la plus petite valeur de l'élément
        etape = par_element(r)[i - 1]
        assert etape.valeur == pytest.approx(min(P / math.sqrt(0.75), Q / 0.5, a_l_angle))
        assert etape.formule == (
            rf"\min(P_{{r({i})}} / \cos \theta_{{({i})}} ; Q_{{r({i})}} / \sin \theta_{{({i})}} ; "
            r"\text{valeur de d)})"
        )
    assert minimum(r) == min(r.etape("N_r").valeur, *(etape.valeur for etape in par_element(r)))


@pytest.mark.parametrize(
    ("files", "S_Q", "detail", "K_SF_90"), [(1, None, "B", 0.4), (2, 127, "B", 0.4), (2, 127.1, "C", 0.4)]
)
def test_detail_du_tableau_12_1_en_bois_vert(files, S_Q, detail, K_SF_90):
    commun = dict(nombre_de_files=files, S_Q=S_Q)
    vert = calculer(**deux(theta=90, d=292), **commun, bois_vert_a_la_fabrication=True)
    sec = calculer(**deux(theta=90, d=292), **commun)
    details = [x.valeur for x in vert.donnees if x.description.startswith("Détail d'assemblage")]
    assert details == [detail] * 2
    assert vert.etape("Q_{r(2)}").valeur == pytest.approx(K_SF_90 * sec.etape("Q_{r(2)}").valeur)
    # À 0° : le détail B n'est pas réduit (1.00) ; le détail C l'est (0.40)
    parallele = [calculer(**deux(d=292), **commun, bois_vert_a_la_fabrication=v).etape(r"f_{1\theta}").valeur
                 for v in (True, False)]
    assert parallele[0] == pytest.approx(parallele[1] * (1.0 if detail == "B" else 0.4))


@pytest.mark.parametrize(("par_file", "files", "S_Q", "details"), [
    (2, 1, None, ["B", "B"]),  # principal : 2 files d'un boulon, espacées de S_P (moins de 127 mm)
    (2, 2, 70, ["B", "B"]),
    (3, 2, 70, ["B", "C"]),  # principal : 3 files de 2 boulons
])
def test_elements_perpendiculaires_en_bois_vert(par_file, files, S_Q, details):
    """
    Mêmes critères que pour des éléments parallèles (tableau 12.1, p. 175 ; figure du détail B, manuel CWC 2021,
    vol. 2, p. 1151) : le détail dépend des files vues dans chaque élément.
    """
    commun = dict(principal=dict(theta=90, d=292), angle_entre_les_elements=90, nombre_d_attaches_par_file=par_file,
                  nombre_de_files=files, S_Q=S_Q)
    vert, sec = (calculer(**commun, bois_vert_a_la_fabrication=v) for v in (True, False))
    assert [x.valeur for x in vert.donnees if x.description.startswith("Détail d'assemblage")] == details
    # Latéral à 0°, détail B : K_SF = 1.00 ; principal à 90°, détail B ou C : K_SF = 0.40
    assert vert.etape(r"f_{1\theta}").valeur == pytest.approx(sec.etape(r"f_{1\theta}").valeur)
    assert vert.etape(r"f_{2\theta}").valeur == pytest.approx(0.4 * sec.etape(r"f_{2\theta}").valeur)


def test_une_seule_attache_perpendiculaire_en_bois_vert():
    # File d'une attache, sans plaque d'acier : détail B, K_SF = 1.00 à 0° et 0.40 à 90°
    commun = dict(principal=dict(theta=90, d=292), nombre_d_attaches_par_file=1, nombre_de_files=1, S_P=None, S_Q=None)
    vert, sec = (calculer(**commun, bois_vert_a_la_fabrication=v) for v in (True, False))
    assert vert.etape(r"f_{1\theta}").valeur == pytest.approx(sec.etape(r"f_{1\theta}").valeur)
    assert vert.etape(r"f_{2\theta}").valeur == pytest.approx(0.4 * sec.etape(r"f_{2\theta}").valeur)


def test_element_en_compression():
    r = calculer(lateral=dict(en_traction=False, f_t=None, distance_d_extremite=51))  # a >= 50.8 mm
    assert r.etape("a_{cr1}").valeur == 51  # la moindre de a et de S_P
    assert "PG_{r1}" not in symboles(r) and "TN_{r1}" not in symboles(r)
    assert "PG_{r2}" in symboles(r)
    assert any("compression" in note for note in r.notes)


def test_charpente_legere_et_msr():
    r = calculer(lateral=dict(categorie="Light"), principal=dict(categorie="MSR", f_t=11.4))
    base = calculer()
    assert r.etape("PR_{r1}").valeur == pytest.approx(0.6 * base.etape("PR_{r1}").valeur)
    assert r.etape("PR_{r2}").valeur == pytest.approx(base.etape("PR_{r2}").valeur)
    # PG_r2 = 0.7 x (19 224 + 11.4 x 55.3 x 89) = 52 733 N : f_t du tableau 6.8 sans facteur
    assert r.etape("PG_{r2}").valeur == pytest.approx(0.7 * (19224 + 11.4 * 55.3 * 89))
    sources = {donnee.symbole: donnee.source for donnee in r.donnees}
    assert (sources["f_{t1}"], sources["f_{t2}"]) == ("Tableaux 6.4 à 6.7", "Tableau 6.8")


def test_coefficients_de_correction_propres_a_chaque_element():
    base, r = calculer(), calculer(lateral=dict(K_Sv=0.96), principal=dict(K_St=0.84, K_H=1.1, K_Zt=1.2), K_D=1.15)
    assert r.etape("PR_{r1}").valeur == pytest.approx(1.15 * 0.96 * base.etape("PR_{r1}").valeur)
    assert r.etape("PR_{r2}").valeur == pytest.approx(1.15 * base.etape("PR_{r2}").valeur)
    assert r.etape("TN_{r1}").valeur == pytest.approx(1.15 * base.etape("TN_{r1}").valeur)
    assert r.etape("TN_{r2}").valeur == pytest.approx(1.15 * 0.84 * 1.1 * 1.2 * base.etape("TN_{r2}").valeur)


def test_ratio_exactement_1():
    resistance = minimum(calculer()) / 1000
    assert calculer(N_f=resistance).verification.respecte
    assert not calculer(N_f=resistance * 1.0001).verification.respecte
    assert calculer().verification is None


def test_une_attache_seule_a_un_angle_quelconque():
    seule = dict(nombre_d_attaches_par_file=1, nombre_de_files=1, S_P=None, S_Q=None)
    r = calculer(principal=dict(theta=37), **seule)
    assert "Position des éléments" not in [donnee.description for donnee in r.donnees]
    assert not any("une seule attache" in note for note in r.notes)  # bois sec : K_SF pareil pour A et B
    # Plusieurs attaches : les angles doivent concorder avec la position des éléments
    with pytest.raises(ValueError, match="être de 0°"):
        calculer(principal=dict(theta=37))
    with pytest.raises(ValueError, match="être de 60°"):
        calculer(lateral=dict(theta=30), principal=dict(theta=30), angle_entre_les_elements=90)


@pytest.mark.parametrize(
    ("changements", "message"),
    [
        (dict(nombre_d_elements=4), "12.4.4.3.2"),
        (dict(lateral=dict(distance_d_extremite=63.4)), r"12.4.3.1.*élément latéral"),  # 5 d_F = 63.5 mm
        (dict(principal=dict(distance_d_extremite=63.4)), r"12.4.3.1.*élément principal"),
        (dict(S_P=50.7), "12.4.3.1"),  # 4 d_F = 50.8 mm
        (dict(S_Q=38.0), "12.4.3.1"),  # 3 d_F = 38.1 mm
        (dict(principal=dict(e_P=34.9)), r"12.4.3.1.*élément principal"),  # S_Q / 2 = 35 mm
        # Principal perpendiculaire de 140 mm : e_Q = (140 - 60) / 2 = 40 mm < 4 d_F
        (dict(principal=dict(theta=90, d=140), angle_entre_les_elements=90), r"12.4.3.2.*élément principal"),
        (dict(lateral=dict(d=114, distance_d_extremite=80), S_Q=40), "5.3.8.2"),  # 84.6 / 114 = 74.2%
        (dict(lateral=dict(theta=91)), r"theta \(élément latéral\)"),
        (dict(principal=dict(f_v=None)), r"f_v \(élément principal\)"),
        (dict(principal=dict(f_t=0)), r"f_t \(élément principal\)"),
        (dict(lateral=dict(categorie="light")), r"catégorie du bois \(élément latéral\)"),
        (dict(lateral=dict(t=0)), r"t \(élément latéral\)"),
        (dict(principal=dict(categorie="MEL", K_Zt=1.2)), r"6.4.5.3.*élément principal"),
        (dict(d_F=0), "d_F"),
        (dict(S_P=None), "S_P"),
        (dict(diametre_du_trou=15.0), "12.2.2.2.1"),
        (dict(nombre_de_files=1.5), "nombre de files"),
        (dict(N_f=-1), "positive"),
    ],
)
def test_calcul_refuse(changements, message):
    with pytest.raises(ValueError, match=message):
        calculer(**changements)


def test_limites_exactes_acceptees():
    calculer(**deux(distance_d_extremite=63.5), S_P=50.8, S_Q=38.1)
    # 12.4.3.4 (125 mm) vise une plaque de jonction en acier seulement
    calculer(**deux(d=300), S_Q=150)


def test_notes():
    r = calculer(**deux(theta=30))
    assert len(r.notes) == len(set(r.notes))
    assert any("somme des deux éléments latéraux" in note for note in r.notes)
    assert any("chaque élément seul" in note for note in calculer(nombre_d_elements=2).notes)
    assert any("non centré (élément latéral)" in note for note in calculer(lateral=dict(e_P=50)).notes)


def test_inscrit_au_registre():
    assert calcul("csa_o86_19", "12.4.4-bois-sur-bois").fonction is verifier


# --- Groupe qui suit l'angle de deux éléments (approuvé par Gabriel, 31 déc. 2026)

def a_60_degres(**changements):
    return calculer(principal=dict(theta=60), angle_entre_les_elements=60, **changements)


def test_groupe_a_60_degres():
    r = a_60_degres()
    donnees = {d.symbole: d.valeur for d in r.donnees if d.symbole}
    # sin 60° = 0.866025 : S_P(2) = 70 / sin = 80.83 mm ; S_Q(2) = 60 x sin = 51.96 mm ; e = (184 - 51.96) / 2
    assert donnees["S_{P(2)}"] == pytest.approx(80.829, abs=0.001)
    assert donnees["S_{Q(2)}"] == pytest.approx(51.962, abs=0.001)
    assert donnees["e_{Q(2)}"] == donnees["e_{P(2)}"] == pytest.approx(66.019, abs=0.001)
    # Élément latéral chargé dans son fil : mêmes ruptures fragiles que si les éléments étaient parallèles
    assert r.etape("P_{r(1)}").valeur == pytest.approx(calculer().etape("P_{r(1)}").valeur)
    # Élément principal : a_cr2 = min(80 ; 80.83) = 80 mm ; PR_2j = 1.2 x 1.5 x 1.0 x 89 x 2 x 80 = 25 632 N
    assert r.etape("PR_{2j}").valeur == pytest.approx(25632)
    # A_PG2 = (51.962 - 14.7) x 89 = 3316.3 mm² ; PG_r2 = 0.7 x (25 632 + 5.5 x 3316.3) = 30 710 N, la moindre
    assert r.etape("P_{r(2)}").valeur == pytest.approx(30710, abs=2)
    # d_e = 117.98 mm ; QS = 14 x 89 x racine(117.98 / (1 - 0.6412)) = 22 594 N ; Q_r = 0.7 x QS = 15 816 N
    assert r.etape("Q_{r(2)}").valeur == pytest.approx(15816, abs=3)
    # 12.4.4.2 d) : 30 710 x 15 816 / (30 710 x 0.75 + 15 816 x 0.25) = 17 998 N
    assert par_element(r)[1].valeur == pytest.approx(17998, abs=4)
    assert any("selon l'angle des pièces" in note for note in r.notes)


def test_charge_dans_chaque_element():
    """Gabriel, 31 déc. 2026 : composante parallèle au fil dans les deux éléments, perpendiculaire dans un seul."""
    r = a_60_degres(N_f=10)
    assert r.etape("P_{r(1)}") and "Q_{r(1)}" not in symboles(r)  # latéral : N_f au complet dans son fil
    assert r.etape("P_{r(2)}") and r.etape("Q_{r(2)}")


def test_groupe_a_90_degres_par_la_meme_formule():
    # sin 90° = 1 : S_P et S_Q échangés, aucun décalage
    r = calculer(principal=dict(theta=90), angle_entre_les_elements=90)
    donnees = {d.symbole: d.valeur for d in r.donnees if d.symbole}
    assert (donnees["S_{P(2)}"], donnees["S_{Q(2)}"]) == pytest.approx((70, 60))
    assert not any(e.article == "12.2.2.3.3" for e in r.etapes)


def test_files_decalees_trop_rapprochees():
    # Une attache par file : décalage = S_Q / tan(angle). À 14°, 70 / 0.2493 = 280.8 mm > 4 x 70 mm : refusé
    commun = dict(nombre_d_attaches_par_file=1, S_P=None)
    with pytest.raises(ValueError, match=r"12.2.2.3.3.*élément latéral"):
        calculer(principal=dict(theta=14), angle_entre_les_elements=14, **commun)
    r = calculer(principal=dict(theta=15), angle_entre_les_elements=15, **commun)  # 261.2 mm / 4 = 65.3 mm
    assert next(e for e in r.etapes if e.article == "12.2.2.3.3").valeur == pytest.approx(65.31, abs=0.01)


def test_angles_qui_ne_concordent_pas():
    # Éléments à 60°, charge à 20° du latéral : 40° (entre les deux fils) ou 80° (du même côté) du principal
    for theta in (40, 80):
        calculer(lateral=dict(theta=20, d=235), principal=dict(theta=theta), angle_entre_les_elements=60)
    with pytest.raises(ValueError, match="40° ou de 80°"):
        calculer(lateral=dict(theta=20), principal=dict(theta=60), angle_entre_les_elements=60)
    with pytest.raises(ValueError, match="0° à 90°"):
        calculer(angle_entre_les_elements=91)
