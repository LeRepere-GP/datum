"""
Tests d'une plaque côté tête (CSA O86:19, 12.9.2.2 et figure 12.17, p. 256 ; 12.9.3.2, p. 257 à 259) : acier doux
(CSA S16), acier formé à froid (CSA S136) et panneaux structuraux, cloués sur du bois.

Valeurs attendues calculées à la main (détail dans chaque test). Clou de 3 po, calibre 9 : d_F = 3.66 mm, 76.2 mm.
Élément principal en S-P-F, G = 0.42 : f_2 = 20.2314 MPa, f_3 = 22.2356 MPa, f_y = 617 MPa
(voir test_verifier_resistance_laterale.py). La validation avec les tableaux du manuel CWC est dans
test_art_12_9_3_validation_manuel_cwc.py.
"""

import pytest

from moteur.commun.figures import clous, modes_de_rupture_des_clous
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux.tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes import (  # noqa: E501
    clou_entre_a_la_main,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ESSENCES_EPS_ET_NORDIQUES,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    ACIER_FORME_A_FROID_CSA_S136,
    F_U_DE_LA_NOTE,
    NOTE_PLAQUE_NON_VERIFIEE,
    PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB,
    PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS,
    Plaque,
    verifier_resistance_laterale,
)

ACIER_350W = Plaque(ACIER_DOUX_CSA_S16, 450)
OSB = Plaque(PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB)


def _verifier(plaque, epaisseur, d_F=3.66, longueur=76.2, **autres):
    entrees = dict(
        nombre_d_elements=2, epaisseur_de_l_element_cote_tete=epaisseur, epaisseur_de_l_element_principal=139.7,
        G=0.42, n_F=4, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES, plaque=plaque,
    )
    entrees.update(autres)
    return verifier_resistance_laterale(clou_entre_a_la_main(d_F, longueur), **entrees)


def _donnees(resultat, symbole):
    return [d.valeur for d in resultat.donnees if d.symbole == symbole]


def test_plaque_d_acier_de_6_mm_sur_5_po_et_demi():
    """
    Exemple de Gabriel (datum-retours #32) : plaque de 6 mm (350W, f_u = 450 MPa) sur 5.5 po = 139.7 mm de S-P-F.
    t_1 = 6 mm ; t_2 = min(76.2 mm - 6 mm ; 139.7 mm) = 70.2 mm ;
    f_1 = 3.0 x (0.80 / 0.8) x 450 MPa = 1350 MPa ;
    f_3 / (f_1 + f_3) = 22.2356 / 1372.2356 = 0.0162039 ; f_y / f_1 = 617 / 1350 = 0.457037 ;
    g) racine(2/3 x 0.0162039 x 0.457037) = racine(0.00493718) = 0.0702651 ;
       1350 MPa x 13.3956 mm² x 0.0702651 = 1270.68 N (valeur moindre) ;
    f) 1350 x 13.3956 / 5 x (6 / 3.66 + 20.2314 / 1350 x 70.2 / 3.66) = 3616.812 x (1.639344 + 0.287440)
       = 6968.8 N ;
    d) 1350 x 13.3956 x (0.0702651 / 2 + 6 / 3.66 / 5) = 18084.06 x 0.363001 = 6564.5 N ;
    N_r = 0.8 x 1270.68 N x 4 = 4066.2 N.
    """
    r = _verifier(ACIER_350W, 6)
    assert r.etape("t_1").valeur == 6
    assert r.etape("t_2").valeur == pytest.approx(70.2)
    assert r.etape("f_1").valeur == pytest.approx(1350)
    assert r.etape("f_2").valeur == pytest.approx(20.2314)
    modes = {e.article.split()[-1]: e.valeur for e in r.etapes if e.description.startswith("Mode")}
    assert modes["d)"] == pytest.approx(6564.5, abs=0.5)
    assert modes["f)"] == pytest.approx(6968.8, abs=0.5)
    assert r.etape("n_u").valeur == modes["g)"] == pytest.approx(1270.68, abs=0.05)
    assert r.etape("N_r").valeur == pytest.approx(4066.2, abs=0.2)


def test_acier_forme_a_froid():
    """SS 230, f_u = 310 MPa : f_1 = 2.7 x (0.4 / 0.8) x 310 MPa = 418.5 MPa ; K_sp et phi_acier dans la trace."""
    r = _verifier(Plaque(ACIER_FORME_A_FROID_CSA_S136, 310), 1.9)
    assert r.etape("f_1").valeur == pytest.approx(418.5)
    assert _donnees(r, "K_{sp}") == [2.7]
    assert _donnees(r, r"\phi_{acier}") == [0.4]
    assert _donnees(r, "f_u") == [310]


@pytest.mark.parametrize("materiau, G, f_1", [
    # 104 x 0.49 x (1 - 0.1 x 3.66) = 50.96 x 0.634 = 32.30864 MPa
    (PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS, 0.49, 32.30864),
    # 104 x 0.42 x 0.634 = 43.68 x 0.634 = 27.69312 MPa
    (PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB, 0.42, 27.69312),
])
def test_panneaux_structuraux(materiau, G, f_1):
    r = _verifier(Plaque(materiau), 12.5, G=0.35)
    assert r.etape("f_1").valeur == pytest.approx(f_1)
    # Le panneau garde son G ; l'autre donnée G est celle du bois (0.35), utilisée pour f_2 et f_3 seulement
    assert _donnees(r, "G") == [G, 0.35]
    assert r.etape("f_2").valeur == pytest.approx(50 * 0.35 * 0.9634)


def test_epaisseur_de_la_plaque_sans_arrondi():
    """La note écrit 12.5 mm (12.5 / 25.4 = 0.492 po), pas 12 mm comme l'arrondi des dimensions du bois."""
    donnees = _verifier(OSB, 12.5).donnees
    assert next(d.valeur for d in donnees if d.description == "Épaisseur de l'élément côté tête") == "12.5 mm (0.492 po)"


def test_G_de_l_element_principal():
    """La densité du bois est celle de l'élément principal si elle est donnée, jamais celle « côté tête »."""
    r = _verifier(ACIER_350W, 6, G=0.35, G_de_l_element_principal=0.49)
    assert r.etape("f_2").valeur == pytest.approx(50 * 0.49 * 0.9634)
    assert _donnees(r, "G") == [0.49]


@pytest.mark.parametrize("plaque, d_F, longueur, minimum", [
    (ACIER_350W, 3.66, 76.2, 0.9),  # acier : 0.9 mm, peu importe d_F
    (OSB, 2.84, 50.8, 7.5),  # 2.5 x 2.84 mm = 7.1 mm < 7.5 mm : 7.5 mm gouverne
    (OSB, 3.66, 76.2, 9.15),  # 2.5 x 3.66 mm = 9.15 mm gouverne
])
def test_epaisseur_minimale(plaque, d_F, longueur, minimum):
    """Figure 12.17 : une épaisseur égale au minimum est acceptée, un peu moins est refusée."""
    assert _verifier(plaque, minimum, d_F, longueur).etape("t_1").valeur == minimum
    with pytest.raises(ValueError, match=r"figure 12\.17.*au moins"):
        _verifier(plaque, minimum - 0.05, d_F, longueur)


def test_penetration_minimale_gardee():
    """Clou de 24 mm, plaque de 6 mm : pénétration de 18 mm < 5 x 3.66 mm = 18.3 mm, refusé ; 24.3 mm : accepté."""
    with pytest.raises(ValueError, match="au moins 5 d_F"):
        _verifier(ACIER_350W, 6, longueur=24)
    _verifier(ACIER_350W, 6, longueur=24.3)


def test_plaque_non_verifiee_dite_dans_la_note():
    assert NOTE_PLAQUE_NON_VERIFIEE in _verifier(ACIER_350W, 6).notes
    assert NOTE_PLAQUE_NON_VERIFIEE in _verifier(OSB, 12.5).notes
    assert NOTE_PLAQUE_NON_VERIFIEE not in _verifier(None, 38).notes  # bois sur bois


def test_assemblages_refuses():
    with pytest.raises(ValueError, match="deux éléments seulement"):
        _verifier(ACIER_350W, 6, nombre_d_elements=3, epaisseur_de_l_element_cote_pointe=38)
    with pytest.raises(ValueError, match="une plaque n'en a pas"):
        _verifier(ACIER_350W, 6, angle_entre_les_pieces=45, largeur_de_la_face=140)


@pytest.mark.parametrize("materiau, f_u", [
    ("aluminium", 300), (ACIER_DOUX_CSA_S16, None), (ACIER_DOUX_CSA_S16, 0), (ACIER_FORME_A_FROID_CSA_S136, -310),
    (PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS, 400),  # f_u n'a pas de sens pour un panneau
])
def test_plaque_refusee(materiau, f_u):
    with pytest.raises(ValueError):
        Plaque(materiau, f_u)


def test_f_u_de_la_note():
    """Note de 12.9.3.2 (p. 259) : a) A36, 400 MPa ; b) 300W et 350W, 450 MPa ; c) SS 230, 310 MPa."""
    assert list(F_U_DE_LA_NOTE[ACIER_DOUX_CSA_S16].values()) == [450, 400]
    assert list(F_U_DE_LA_NOTE[ACIER_FORME_A_FROID_CSA_S136].values()) == [310]


def test_figures_acier_hachure():
    """Figure 12.17 : seul l'acier est hachuré, une fois dans l'assemblage et une fois dans chacun des 6 modes."""
    hachures = "stroke-width='0.8'/>"  # traits des hachures ; les lignes de rappel ont un pointillé en plus

    def nombre_de_hachures(svg):
        return svg.count(f"stroke='#000000' {hachures}")

    for plaque, epaisseur, attendu in ((ACIER_350W, 6, 1), (OSB, 12.5, 0), (None, 38, 0)):
        r = _verifier(plaque, epaisseur, largeur_de_la_face=140)
        assert nombre_de_hachures(clous(r)) == attendu
        assert nombre_de_hachures(modes_de_rupture_des_clous(r)) == 6 * attendu
