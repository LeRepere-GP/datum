"""
Tests de verifier_resistance_laterale() (CSA O86:19, 12.9.2.2 et 12.9.3, p. 254 à 259) : assemblages
bois sur bois cloués à 2 et à 3 éléments, avec la trace (Resultat).

Valeurs attendues calculées à la main à partir des formules de la norme (écrites dans chaque test).
Notations des formules (12.9.3.2) : f_1 = f_2 = 50 G (1 - 0,01 d_F) ; f_3 = 110 G^1,8 (1 - 0,01 d_F) ;
f_y = 50 (16 - d_F) ; R(k) = racine(k x f_3 / (f_1 + f_3) x f_y / f_1).
"""

import re

import pytest

from moteur.commun.figures import clous

from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux.tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes import (  # noqa: E501
    clou_entre_a_la_main,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ESSENCES_DOUGLAS_PRUCHE_ET_THUYA,
    ESSENCES_EPS_ET_NORDIQUES,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    ACIER_DOUX_CSA_S16,
    DEBUT_NOTE_AUTRE_CLOU,
    Plaque,
    N_r,
    les_clous_entrent,
    NOTE_SANS_DISPOSITION,
    nombre_de_clous_requis,
    premier_clou_accepte,
    proposer_un_assemblage,
    verifier_avec_le_nombre_requis,
    verifier_resistance_laterale,
)

# Clou ordinaire de 3 po, calibre 9 (tableau A.21) : d_F = 3.66 mm, longueur 76.2 mm
CLOU_3_PO = clou_entre_a_la_main(3.66, 76.2)
# Clou vrillé de 4 po, calibre 7 (tableau A.21) : d_F = 4.33 mm, longueur 101.6 mm
CLOU_VRILLE_4_PO = clou_entre_a_la_main(4.33, 101.6)


def _deux_elements(**autres):
    valeurs = dict(
        clou=CLOU_3_PO, nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38,
        epaisseur_de_l_element_principal=38, G=0.42, n_F=4, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES,
    )
    valeurs.update(autres)
    return verifier_resistance_laterale(**valeurs)


def test_deux_elements_s_p_f():
    """
    2 éléments de 38 mm, G = 0.42 (S-P-F), clou de 3 po (d_F = 3.66 mm), 4 clous :
    pénétration = min(76.2 mm - 38 mm ; 38 mm) = 38 mm ; t_1 = 38 mm, t_2 = 38 mm ;
    f_1 = 50 x 0.42 x 0.9634 = 20.2314 MPa ; f_3 = 110 x 0.42^1.8 x 0.9634 = 110 x 0.209821 x 0.9634
    = 22.2356 MPa ; f_y = 50 x 12.34 = 617 MPa ;
    R(2/3) = racine(2/3 x 22.2356 / 42.467 x 617 / 20.2314) = racine(10.6457) = 3.26274 ;
    g) = 20.2314 MPa x 13.3956 mm² x 3.26274 = 884.24 N : la valeur moindre (a) = b) = 2813.8 N,
    d) = e) = 1004.9 N, f) = 1125.5 N) ;
    N_r = 0.8 x 884.24 N x 4 x 1 x 1.0 = 2829.6 N.
    """
    r = _deux_elements()
    assert r.etape("t_1").valeur == 38
    assert r.etape("t_2").valeur == pytest.approx(38)
    assert r.etape("f_1").valeur == pytest.approx(20.2314)
    assert r.etape("f_3").valeur == pytest.approx(22.2356, abs=1e-3)
    assert r.etape("f_y").valeur == pytest.approx(617)
    modes = {e.article.split()[-1]: e.valeur for e in r.etapes if e.description.startswith("Mode")}
    assert list(modes) == ["a)", "b)", "d)", "e)", "f)", "g)"]  # 12.9.3.2 : a), b), d) à g)
    assert modes["a)"] == pytest.approx(2813.78, abs=0.01)
    assert modes["f)"] == pytest.approx(1125.51, abs=0.01)
    assert r.etape("n_u").valeur == pytest.approx(884.24, abs=0.01)
    assert r.etape("N_r").valeur == pytest.approx(2829.57, abs=0.01)
    assert r.verification is None  # sans N_f, pas de vérification
    # n_S = 1 à deux éléments (donnée de la trace)
    assert next(d.valeur for d in r.donnees if d.symbole == "n_S") == 1


def test_coefficients_k_et_j():
    """
    K_D = 1.15 (courte), K_SF = 0.80 (vert, milieu sec), clouage en biais (J_A = 0.83) dans un
    diaphragme (J_D = 1.3), clous rivetés (J_B = 1.6 : le clou de 101.6 mm traverse les 76 mm) :
    vrillé 4 po, d_F = 4.33 mm, en biais (issue #217) : t_1 = 38 mm ; profondeur côté pointe
    101.6 x 0.866025 - 38 = 49.99 mm, plus que les 38 mm de la pièce, donc t_2 = 38 mm ;
    f_1 = 50 x 0.42 x 0.9567 = 20.0907 MPa ; f_1 d_F² = 20.0907 x 18.7489 = 376.68 N ;
    g) = 376.68 x 3.18402 = 1199.35 N, la moindre (d) = e) = 376.68 x (1.59201 + 38 / 4.33 / 5) = 1260.8 N ;
    f) = 376.68 / 5 x (8.7760 + 8.7760) = 1322.3 N) ;
    N_u = 1199.35 x (1.15 x 0.80 x 1.00) = 1103.40 N ; J_F = 1.0 x 0.83 x 1.6 x 1.3 = 1.72640 ;
    N_r = 0.8 x 1103.40 N x 4 x 1 x 1.7264 = 6095.7 N.
    """
    r = _deux_elements(
        clou=CLOU_VRILLE_4_PO, K_D=1.15, K_SF=0.80, clouage_en_biais=True, clous_rivetes=True,
        diaphragme_ou_mur_de_refend=True,
    )
    assert r.etape("n_u").valeur == pytest.approx(1199.35, abs=0.02)
    assert r.etape("t_1").valeur == 38
    assert r.etape("N_u").valeur == pytest.approx(1103.40, abs=0.02)
    assert r.etape("J_F").valeur == pytest.approx(1.7264)
    assert r.etape("N_r").valeur == pytest.approx(6095.7, abs=0.1)


def test_clouage_en_biais_penetration():
    """
    12.9.3.1, issue #217 : la profondeur côté pointe est longueur x cos 30° - 38 mm.
    Minimum : 5 x 3.66 mm = 18.3 mm, soit un clou de (18.3 + 38) / 0.866025 = 65.01 mm.
    """
    def biais(longueur, **autres):
        return _deux_elements(clou=clou_entre_a_la_main(3.66, longueur), clouage_en_biais=True, **autres)

    r = biais(76.2)
    assert r.etape("t_1").valeur == 38
    assert r.etape("t_2").valeur == pytest.approx(27.991, abs=0.001)  # 76.2 x 0.866025 - 38, au lieu de 38 mm
    assert any("pose en biais" in note for note in r.notes)
    assert not any("pose en biais" in note for note in _deux_elements().notes)
    biais(65.02)
    with pytest.raises(ValueError, match="5 d_F"):
        biais(64.9)
    # 43 x 0.866025 = 37.2 mm : un clou droit de 43 mm dépasse la pièce de 38 mm, pas un clou en biais
    with pytest.raises(ValueError, match="n'atteint pas"):
        biais(43)
    # Clous rivetés : la profondeur en biais (27.99 mm) doit traverser l'élément côté pointe
    biais(76.2, epaisseur_de_l_element_principal=27.9, clous_rivetes=True)
    with pytest.raises(ValueError, match="traverser"):
        biais(76.2, epaisseur_de_l_element_principal=28, clous_rivetes=True)


@pytest.mark.parametrize("autres", [
    dict(nombre_d_elements=3, epaisseur_de_l_element_cote_pointe=38),
    dict(epaisseur_de_l_element_cote_tete=6.35, plaque=Plaque(ACIER_DOUX_CSA_S16, f_u=400)),
])
def test_clouage_en_biais_deux_elements_en_bois_seulement(autres):
    with pytest.raises(ValueError, match="deux éléments en bois seulement"):
        _deux_elements(clou=CLOU_VRILLE_4_PO, clouage_en_biais=True, **autres)


def test_biais_au_bout_d_une_piece():
    """
    Issue #221 : bout d'une pièce de 38 mm sur l'autre, clou de 3 po (d_F = 3.66 mm), É-P-S :
    a = 12 x 3.66 = 43.92 mm ; t_1 = 43.92 x tan 30° = 25.357 mm ; t_2 = 76.2 x cos 30° - 43.92 = 22.071 mm
    (minimum 5 d_F = 18.3 mm). f_1 d_F² = 20.2314 x 13.3956 = 271.01 N ;
    f) = 271.01 / 5 x (25.357 + 22.071) / 3.66 = 702.4 N, la moindre (g) = 884.2 N) ;
    N_r = 0.8 x 702.4 N x 4 x 1 x 0.83 = 1865.5 N.
    """
    def au_bout(**autres):
        return _deux_elements(clouage_en_biais=True, biais_au_bout=True, **autres)

    r = au_bout(largeur_de_la_face=140, longueur_de_chevauchement=10)
    assert r.etape("a").valeur == pytest.approx(43.92)
    assert [e.symbole for e in r.etapes].count("a") == 1
    assert r.etape("t_1").valeur == pytest.approx(25.357, abs=0.001)
    assert r.etape("t_2").valeur == pytest.approx(22.071, abs=0.001)
    assert r.etape("n_u").valeur == pytest.approx(702.4, abs=0.1)
    assert r.etape("N_r").valeur == pytest.approx(1865.5, abs=0.2)
    # Les pièces ne se chevauchent pas : aucune disposition, même avec une face et un chevauchement entrés
    assert any("bout d'une pièce sur l'autre, qui ne se chevauchent pas" in note for note in r.notes)
    assert not any(note.startswith("Disposition impossible") for note in r.notes)
    assert any("plus loin de l'extrémité, t_2 diminue" in note for note in r.notes)
    # Figure propre à ce cas : aucune vue en plan
    assert "<circle" not in clous(r) and ">a<" in clous(r)
    # Le clou ressort de la pièce de bout si elle a moins de a x tan 30° = 25.357 mm
    au_bout(epaisseur_de_l_element_cote_tete=25.36)
    with pytest.raises(ValueError, match="ressort de la pièce de bout"):
        au_bout(epaisseur_de_l_element_cote_tete=25.35)
    # Douglas : a = 15 x 3.66 = 54.9 mm, il reste 65.99 - 54.9 = 11.1 mm, sous 18.3 mm
    with pytest.raises(ValueError, match="5 d_F"):
        au_bout(categorie_d_essences=ESSENCES_DOUGLAS_PRUCHE_ET_THUYA)
    # 50 x cos 30° = 43.3 mm : le clou n'atteint pas le joint, à 43.92 mm
    with pytest.raises(ValueError, match="distance de bout"):
        au_bout(clou=clou_entre_a_la_main(3.66, 50))
    # Clou riveté : la profondeur de 22.07 mm doit traverser l'autre pièce
    au_bout(epaisseur_de_l_element_principal=22, clous_rivetes=True)
    with pytest.raises(ValueError, match="traverser"):
        au_bout(epaisseur_de_l_element_principal=22.1, clous_rivetes=True)
    with pytest.raises(ValueError, match="pose en biais"):
        _deux_elements(biais_au_bout=True)


def test_figure_en_biais_pieces_superposees():
    """Clou incliné de 30° dans l'élévation ; la vue en plan reste celle d'un clou droit (issue #217)."""
    face = dict(largeur_de_la_face=140)
    droit, biais = clous(_deux_elements(**face)), clous(_deux_elements(**face, clouage_en_biais=True))
    assert "rotate(-30" in biais and "rotate(-30" not in droit
    assert biais.count("<circle") == droit.count("<circle") == 4
    angle = dict(**face, angle_entre_les_pieces=45, largeur_de_l_element_continu=140)
    assert "rotate(-30" in clous(_deux_elements(**angle, clouage_en_biais=True))


def test_fil_de_bout():
    """J_E = 0.67 : N_r = 0.8 x 884.24 N x 4 x 0.67 = 1895.8 N."""
    r = _deux_elements(clouage_en_fil_de_bout=True)
    assert r.etape("J_F").valeur == 0.67
    assert r.etape("N_r").valeur == pytest.approx(1895.81, abs=0.01)


def test_verification_ratio_exactement_1():
    """N_f = N_r = 2.8295705 kN : ratio de 1.00, état limite respecté (5.1.2)."""
    n_r = _deux_elements().etape("N_r").valeur
    r = _deux_elements(N_f=n_r / 1000)
    assert r.verification.respecte
    assert r.verification.message() == "État limite respecté : 100.00%"
    r = _deux_elements(N_f=n_r / 1000 * 1.01)
    assert not r.verification.respecte


def test_trois_elements():
    """
    3 éléments de 38 mm, clou vrillé de 4 po (d_F = 4.33 mm), G = 0.42, 4 clous :
    élément central 38 mm >= 8 x 4.33 = 34.64 mm ; pénétration = min(101.6 - 38 - 38 ; 38) = 25.6 mm
    >= 5 x 4.33 = 21.65 mm ; t_1 = min(38 ; 25.6) = 25.6 mm ; t_2 = 38 mm (élément central) ;
    f_1 = f_2 = 20.0907 MPa ; f_3 = 110 x 0.209821 x 0.9567 = 22.0809 MPa ; f_y = 50 x 11.67 = 583.5 MPa ;
    R(1/6) = 1.59201 ; R(2/3) = 3.18402 ; d_F² = 18.7489 mm² ;
    a) = 20.0907 x 4.33 x 25.6 = 2227.01 N ; c) = 1/2 x 20.0907 x 4.33 x 38 = 1652.86 N ;
    d) = 20.0907 x 18.7489 x (1.59201 + 1/5 x 25.6 / 4.33) = 1045.08 N ; g) = 1199.35 N ;
    n_u = 1045.08 N (mode d) ; n_S = 2 ;
    N_r = 0.8 x 1045.08 N x 4 x 2 x 1.0 = 6688.5 N.
    """
    r = verifier_resistance_laterale(
        CLOU_VRILLE_4_PO, 3, 38, 38, 0.42, 4, ESSENCES_EPS_ET_NORDIQUES, epaisseur_de_l_element_cote_pointe=38,
    )
    assert r.etape("t_1").valeur == pytest.approx(25.6)
    assert r.etape("t_2").valeur == 38
    modes = {e.article.split()[-1]: e.valeur for e in r.etapes if e.description.startswith("Mode")}
    assert list(modes) == ["a)", "c)", "d)", "g)"]  # 12.9.3.2 : a), c), d) et g) seulement
    assert modes["a)"] == pytest.approx(2227.01, abs=0.01)
    assert modes["c)"] == pytest.approx(1652.86, abs=0.01)
    assert modes["g)"] == pytest.approx(1199.35, abs=0.01)
    assert r.etape("n_u").valeur == pytest.approx(1045.08, abs=0.01)
    assert next(d.valeur for d in r.donnees if d.symbole == "n_S") == 2
    assert r.etape("N_r").valeur == pytest.approx(6688.5, abs=0.1)


@pytest.mark.parametrize(
    ("G_tete", "G_principal", "f_1", "f_2", "f_3", "n_u"),
    [
        # f_1 = 50 x 0.42 x 0.9634 ; f_2 = 50 x 0.49 x 0.9634 ; f_3 = 110 x 0.49^1.8 x 0.9634
        # = 105.974 x 0.276918 ; R(2/3) = racine(2/3 x 29.346 / 49.578 x 617 / 20.2314) = 3.46910 ;
        # g) = 20.2314 x 13.3956 x 3.46910 = 940.17 N
        (0.42, 0.49, 20.2314, 23.6033, 29.346, 940.17),
        # L'inverse : R(2/3) = racine(2/3 x 22.2356 / 45.839 x 617 / 23.6033) = 2.90749 ;
        # g) = 23.6033 x 13.3956 x 2.90749 = 919.29 N
        (0.49, 0.42, 23.6033, 20.2314, 22.2356, 919.29),
    ],
)
def test_deux_elements_de_bois_differents(G_tete, G_principal, f_1, f_2, f_3, n_u):
    """
    12.9.3.2 (p. 258) : f_1 avec le G de l'élément latéral (côté tête), f_2 et f_3 avec celui de l'élément
    principal (côté pointe). Clou de 3 po, 38 mm + 38 mm : le mode g) gouverne.
    """
    r = _deux_elements(G=G_tete, G_de_l_element_principal=G_principal)
    assert r.etape("f_1").valeur == pytest.approx(f_1, abs=1e-3)
    assert r.etape("f_2").valeur == pytest.approx(f_2, abs=1e-3)
    assert r.etape("f_3").valeur == pytest.approx(f_3, abs=1e-3)
    assert r.etape("n_u").valeur == pytest.approx(n_u, abs=0.02)
    assert [d.valeur for d in r.donnees if d.symbole == "G"] == [G_tete, G_principal]


def test_trois_elements_de_bois_differents():
    """
    Latéraux G = 0.49, central G = 0.42, clou vrillé de 4 po (voir test_trois_elements) : f_1 = 50 x 0.49 x
    0.9567 = 23.4392 MPa ; f_2 = 20.0907 MPa ; f_3 = 22.0809 MPa ; R(1/6) = 1.41869 ;
    d) = 23.4392 x 18.7489 x (1.41869 + 1/5 x 25.6 / 4.33) = 1143.08 N (moindre : a) = 2598.2 N,
    c) = 1/2 x 20.0907 x 4.33 x 38 = 1652.86 N, g) = 1246.91 N).
    """
    r = verifier_resistance_laterale(
        CLOU_VRILLE_4_PO, 3, 38, 38, 0.49, 4, ESSENCES_EPS_ET_NORDIQUES, epaisseur_de_l_element_cote_pointe=38,
        G_de_l_element_principal=0.42,
    )
    modes = {e.article.split()[-1]: e.valeur for e in r.etapes if e.description.startswith("Mode")}
    assert modes["c)"] == pytest.approx(1652.86, abs=0.01)
    assert r.etape("n_u").valeur == pytest.approx(1143.08, abs=0.01)


def test_meme_bois_une_seule_densite():
    """Même G donné aux deux éléments : mêmes résultats et une seule ligne G dans les données."""
    r = _deux_elements(G_de_l_element_principal=0.42)
    assert r.etape("N_r").valeur == _deux_elements().etape("N_r").valeur
    assert [d.valeur for d in r.donnees if d.symbole == "G"] == [0.42]


def test_espacements_du_tableau_12_25():
    """d_F = 3.66 mm, 1re colonne : S_P = 20 x 3.66 = 73.2 mm ; S_Q = 36.6 mm ; a = 54.9 mm ; e = 18.3 mm."""
    r = _deux_elements(categorie_d_essences=ESSENCES_DOUGLAS_PRUCHE_ET_THUYA)
    assert r.etape("S_P").valeur == pytest.approx(73.2)
    assert r.etape("S_Q").valeur == pytest.approx(36.6)
    assert r.etape("a").valeur == pytest.approx(54.9)
    assert r.etape("e").valeur == pytest.approx(18.3)


def test_penetration_au_seuil_acceptee():
    """Pénétration exactement 5 d_F = 18.3 mm (clou de 38 + 18.3 = 56.3 mm) : acceptée (« >= 5 d_F »)."""
    r = _deux_elements(clou=clou_entre_a_la_main(3.66, 56.3))
    assert r.etape("t_2").valeur == pytest.approx(18.3)


@pytest.mark.parametrize(
    ("autres", "message"),
    [
        # Pénétration 56.2 - 38 = 18.2 mm < 5 x 3.66 = 18.3 mm
        (dict(clou=clou_entre_a_la_main(3.66, 56.2)), "au moins 5 d_F"),
        # Élément côté tête 10 mm < 3 x 3.66 = 10.98 mm
        (dict(epaisseur_de_l_element_cote_tete=10), "au moins 3 d_F"),
        # Clou de 30 mm : n'atteint pas l'élément côté pointe (38 mm traversés)
        (dict(clou=clou_entre_a_la_main(3.66, 30)), "n'atteint pas"),
        # Clous rivetés qui ne traversent pas : 76.2 mm <= 38 + 38 = 76 mm ? 76.2 > 76 : traversent ;
        # avec un élément principal de 50 mm : 76.2 <= 88 mm, ne traversent pas
        (dict(clous_rivetes=True, epaisseur_de_l_element_principal=50), "traverser"),
        (dict(nombre_d_elements=4), "deux ou à trois éléments"),
        (dict(n_F=0), "n_F"),
        (dict(G=0), "G"),
    ],
)
def test_calculs_refuses(autres, message):
    with pytest.raises(ValueError, match=message):
        _deux_elements(**autres)


def test_trois_elements_refuses():
    """Élément central de 30 mm < 8 x 3.66 = 29.28 mm ? Non : 30 >= 29.28. Avec 29 mm : refusé."""
    with pytest.raises(ValueError, match="au moins 8 d_F"):
        verifier_resistance_laterale(
            clou_entre_a_la_main(3.66, 120), 3, 38, 29, 0.42, 4, ESSENCES_EPS_ET_NORDIQUES,
            epaisseur_de_l_element_cote_pointe=38,
        )
    with pytest.raises(ValueError, match="côté pointe"):
        verifier_resistance_laterale(CLOU_VRILLE_4_PO, 3, 38, 38, 0.42, 4, ESSENCES_EPS_ET_NORDIQUES)


def test_premier_clou_accepte():
    """
    3 éléments de 38 mm : le clou de 3 po est refusé (pénétration 0.2 mm < 18.3 mm) ; le vrillé de 4 po
    est accepté (voir test_trois_elements) : c'est lui qui est retourné, avec sa trace.
    Aucun clou ne convient (liste du seul clou de 3 po) : None.
    """
    entrees = dict(
        nombre_d_elements=3, epaisseur_de_l_element_cote_tete=38, epaisseur_de_l_element_principal=38,
        epaisseur_de_l_element_cote_pointe=38, G=0.42, n_F=4, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES,
    )
    clou, trace = premier_clou_accepte([CLOU_3_PO, CLOU_VRILLE_4_PO], **entrees)
    assert clou is CLOU_VRILLE_4_PO
    assert trace.etape("N_r").valeur == pytest.approx(6688.5, abs=0.1)
    assert premier_clou_accepte([CLOU_3_PO], **entrees) is None


def test_disposition_dans_la_trace():
    """
    Largeur de la face de 140 mm, 10 clous, É-P-S (d_F = 3.66 mm) : 4 rangées possibles ;
    plafond(10 / 4) = 3 clous par rangée, plafond(10 / 3) = 4 rangées ; rive = (140 - 3 x 29.28) / 2
    = 26.08 mm ; chevauchement minimal = 2 x 43.92 + 2 x 58.56 = 204.96 mm. Chevauchement de 150 mm :
    plancher((150 - 87.84) / 58.56) + 1 = 2 clous par rangée, 4 x 2 + 3 x 1 = 11 clous au plus : 10 clous
    entrent avec 10 - 8 = 2 clous décalés ; 12 clous n'entrent pas (note).
    """
    r = _deux_elements(n_F=10, largeur_de_la_face=140)
    valeurs = {e.description: e.valeur for e in r.etapes}
    donnees = {d.description: d.valeur for d in r.donnees}
    assert donnees["Rangées de clous proposées, parallèles au fil"] == 4
    assert donnees["Clous par rangée proposés"] == 3
    assert donnees["Clous de chaque rangée, centrés sur l'axe des éléments"] == "3, 2, 2 et 3"
    assert valeurs["Distance de rive des rangées centrées sur la face"] == pytest.approx(26.08)
    assert valeurs["Longueur de chevauchement minimale"] == pytest.approx(204.96)
    r = _deux_elements(n_F=10, largeur_de_la_face=140, longueur_de_chevauchement=150)
    valeurs = {e.description: e.valeur for e in r.etapes}
    assert next(d.valeur for d in r.donnees if d.description == "Clous par rangée proposés") == 2
    assert valeurs["Clous décalés entre les files (intersections des diagonales, figure 12.16)"] == 2
    assert valeurs["Clous par rangée, maximum dans la longueur de chevauchement"] == 2
    assert valeurs["Nombre maximal de clous dans la longueur de chevauchement"] == 11
    assert les_clous_entrent(r)
    r = _deux_elements(n_F=12, largeur_de_la_face=140, longueur_de_chevauchement=150)
    assert any("au plus 11 clous" in note for note in r.notes)
    assert not les_clous_entrent(r)


@pytest.mark.parametrize("angle", [20, 45, 90])
def test_angle_ne_change_pas_N_r(angle):
    """12.9.3.2 : f_1, f_2 et f_3 ne dépendent pas de l'angle. N_r = 2829.6 N (test_deux_elements_s_p_f)."""
    r = _deux_elements(largeur_de_la_face=140, angle_entre_les_pieces=angle)
    assert r.etape("N_r").valeur == pytest.approx(2829.6, abs=0.1)
    assert les_clous_entrent(r)


def test_angle_refus():
    with pytest.raises(ValueError, match="0 à 90"):
        _deux_elements(angle_entre_les_pieces=91)
    with pytest.raises(ValueError, match="chevauchement"):
        _deux_elements(largeur_de_la_face=140, angle_entre_les_pieces=45, longueur_de_chevauchement=150)
    assert not les_clous_entrent(_deux_elements(n_F=12, largeur_de_la_face=140, angle_entre_les_pieces=45))
    assert not les_clous_entrent(_deux_elements(largeur_de_la_face=29, angle_entre_les_pieces=45))


def test_disposition_moins_de_rangees_que_possible():
    """
    5 clous, face de 140 mm, É-P-S : 4 rangées possibles, mais 3 rangées de 2, 1 et 2 clous (2 clous par rangée
    au plus) : le groupe est centré sur l'axe des éléments (règle de Gabriel, 24 déc. 2026).
    """
    r = _deux_elements(n_F=5, largeur_de_la_face=140)
    donnees = {d.description: d.valeur for d in r.donnees}
    assert r.etapes and next(e.valeur for e in r.etapes if e.description == "Nombre maximal de rangées dans la face") == 4
    assert donnees["Rangées de clous proposées, parallèles au fil"] == 3
    assert donnees["Clous par rangée proposés"] == 2
    assert donnees["Clous de chaque rangée, centrés sur l'axe des éléments"] == "2, 1 et 2"


def test_clous_non_centres():
    """
    7 clous, face de 140 mm, 150 mm de chevauchement (4 rangées de 2 clous au plus) : ils entrent, mais 7 clous ne
    sont pas symétriques en 4 rangées de 2 et 3 rangées de 2 laissent 1 clou décalé pour 2 files. La note propose
    8 clous, ou 3 rangées de 2, 3 et 2 : 2 x 43.92 + 2 x 58.56 = 204.96 mm.
    """
    r = _deux_elements(n_F=7, largeur_de_la_face=140, longueur_de_chevauchement=150)
    assert any("Prendre 8 clous" in n and "205 mm" in n for n in r.notes)
    assert not les_clous_entrent(r)
    # À 45° (4 rangées de 2 clous au plus) : aucun clou au centre possible avec 7 clous
    r = _deux_elements(n_F=7, largeur_de_la_face=140, angle_entre_les_pieces=45)
    assert any("Prendre 8 clous" in n for n in r.notes)


def test_nombre_propose_centre():
    """N_f = 4.5 kN : 4500 / 707.4 = 6.36, 7 clous, non centrés dans 150 mm : 8 clous sont proposés."""
    r = verifier_avec_le_nombre_requis(CLOU_3_PO, 4.5, largeur_de_la_face=140, longueur_de_chevauchement=150,
                                       **ENTREES_DE_LA_PROPOSITION)
    assert _n_F(r).valeur == 8 and "centrer" in _n_F(r).source
    assert les_clous_entrent(r)


@pytest.mark.parametrize("entrees", [
    dict(n_F=5), dict(n_F=7), dict(n_F=10), dict(n_F=9, longueur_de_chevauchement=150),
    dict(n_F=10, longueur_de_chevauchement=150), dict(n_F=7, longueur_de_chevauchement=150),
    dict(n_F=5000), dict(n_F=4999),
    # Trop de clous pour 150 mm (11 au plus) : 13 = 4 rangées de 3 et 1 clou décalé, dans un chevauchement plus long
    *(dict(n_F=n, longueur_de_chevauchement=150) for n in (12, 13, 14, 15, 29)),
    *(dict(n_F=n, angle_entre_les_pieces=angle) for n in (1, 3, 4, 7, 9, 10, 11, 40) for angle in (20, 45, 90)),
])
def test_figure_groupe_de_clous_centre(entrees):
    """
    « Il faut toujours que le groupe de clous soit centré sur l'axe neutre de l'élément » (Gabriel, 24 déc. 2026).
    Pièces alignées : axe à la mi-hauteur de la face dessinée. À un angle : les axes se croisent à l'origine.
    """
    svg = clous(_deux_elements(largeur_de_la_face=140, **entrees))
    centres = [(float(x), float(y)) for x, y in re.findall(r"<circle cx='([-\d.e]+)' cy='([-\d.e]+)'", svg)]
    x_moyen, y_moyen = (sum(c) / len(centres) for c in zip(*centres))
    if "angle_entre_les_pieces" in entrees:
        assert (x_moyen, y_moyen) == pytest.approx((0, 0), abs=0.1)
    else:
        haut, hauteur = re.findall(r"<rect x='0' y='([\d.]+)' width='[\d.]+' height='(84)'", svg)[-1]
        assert y_moyen == pytest.approx(float(haut) + float(hauteur) / 2, abs=0.1)
        if entrees["n_F"] <= 40:
            assert len(centres) == entrees["n_F"]


def test_disposition_en_biais():
    """
    Issue #217 : en biais, les pièces sont superposées comme pour un clou droit, donc même disposition et même
    refus si les clous n'entrent pas (12.9.2.1, tableau 12.25).
    """
    face = dict(largeur_de_la_face=89, longueur_de_chevauchement=89, n_F=60)
    droit, biais = _deux_elements(**face), _deux_elements(**face, clouage_en_biais=True)
    assert not les_clous_entrent(droit)
    assert not les_clous_entrent(biais)
    assert [n for n in biais.notes if n.startswith("Disposition impossible")] == [
        n for n in droit.notes if n.startswith("Disposition impossible")]
    assert NOTE_SANS_DISPOSITION not in biais.notes


def test_aucune_disposition_en_fil_de_bout():
    """
    12.9.2.1 et figure 12.16 : clous sur la face d'éléments qui se chevauchent seulement. En fil de bout,
    aucune disposition (une note le dit), même si la longueur de chevauchement est trop petite.
    """
    r = _deux_elements(largeur_de_la_face=140, longueur_de_chevauchement=10, clouage_en_fil_de_bout=True)
    assert not [e for e in r.etapes if "angée" in e.description or "chevauchement" in e.description]
    assert NOTE_SANS_DISPOSITION in r.notes
    assert r.etape("S_P").valeur == pytest.approx(58.56)  # tableau 12.25 : 16 x 3.66 mm, toujours affiché
    svg = clous(r)  # aucune vue en plan : ni clous vus de dessus, ni cotes d'espacement
    assert "<circle" not in svg and "S<" not in svg


def test_clou_propose_en_fil_de_bout_sans_disposition():
    """
    En fil de bout, un chevauchement trop court (10 mm) ne fait pas proposer un autre clou :
    N_r d'un clou = 0.8 x 884.24 N x 0.67 = 473.95 N ; 4000 N / 473.95 N = 8.44, donc 9 clous.
    """
    clou, r = proposer_un_assemblage(
        [CLOU_3_PO, CLOU_VRILLE_4_PO], 4, nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38,
        epaisseur_de_l_element_principal=38, G=0.42, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES,
        largeur_de_la_face=140, longueur_de_chevauchement=10, clouage_en_fil_de_bout=True,
    )
    assert clou is CLOU_3_PO
    assert next(d.valeur for d in r.donnees if d.symbole == "n_F") == 9


def test_sans_largeur_de_la_face_aucune_disposition():
    r = _deux_elements()
    assert not [e for e in r.etapes if e.description.startswith("Rangées de clous")]


# --- Nombre de clous et clou proposés selon N_f (datum-retours #36)
# Un clou de 3 po (d_F = 3.66 mm, 2 éléments de 38 mm, G = 0.42) : n_u = 884.24 N (mode g), donc
# N_r = 0.8 x 884.24 N = 707.4 N par clou.

ENTREES_DE_LA_PROPOSITION = dict(
    nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38, epaisseur_de_l_element_principal=38, G=0.42,
    categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES,
)
CLOU_VRILLE_3_PO_ET_DEMI = clou_entre_a_la_main(3.86, 88.9)  # d_F et longueur du tableau A.21


def _n_F(resultat):
    return next(d for d in resultat.donnees if d.symbole == "n_F")


@pytest.mark.parametrize(
    "N_f, attendu",
    [
        (0.01, 1),  # 10 N : la norme ne donne pas de nombre minimal, donc 1 clou
        (0.8, 1),  # 0.8 x 1000 N x 1 = 800 N = N_f : ratio = 1.00, respecté
        (0.801, 2),  # 801 N > 800 N : 2 clous
        (2.4, 3),  # 3 x 800 N = 2400 N : ratio = 1.00
        (4.0, 5),  # 5 x 800 N = 4000 N : ratio = 1.00
        (4.1, 6),  # 4100 N / 800 N = 5.125
    ],
)
def test_nombre_de_clous_requis(N_f, attendu):
    """N_u = 1000 N, n_S = 1, J_F = 1.0 : N_r = 0.8 x 1000 N = 800 N par clou."""
    assert nombre_de_clous_requis(N_f, 1000, 1) == attendu


def test_nombre_de_clous_requis_n_S_et_J_F():
    """N_r d'un clou = 0.8 x 1000 N x 2 x 0.67 = 1072 N ; 4000 N / 1072 N = 3.73 : 4 clous."""
    assert nombre_de_clous_requis(4, 1000, 2, 0.67) == 4


def test_nombre_de_clous_requis_au_seuil():
    """N_f exactement égale à N_r de n clous (ratio = 1.00) : n clous, jamais n + 1 à cause de l'arrondi."""
    for n in range(1, 301):
        assert nombre_de_clous_requis(N_r(884.24, n, 1, 0.83) / 1000, 884.24, 1, 0.83) == n


@pytest.mark.parametrize("N_f", [0, -1])
def test_nombre_de_clous_requis_refuse(N_f):
    with pytest.raises(ValueError, match="N_f"):
        nombre_de_clous_requis(N_f, 1000, 1)


def test_verifier_avec_le_nombre_requis():
    """N_f = 4 kN : 4000 N / 707.4 N = 5.65, 6 clous, N_r = 4244.4 N ; la note dit que n_F est proposé."""
    r = verifier_avec_le_nombre_requis(CLOU_3_PO, 4, **ENTREES_DE_LA_PROPOSITION)
    assert _n_F(r).valeur == 6 and _n_F(r).source.startswith("Proposé")
    assert r.etape("N_r").valeur == pytest.approx(4244.4, abs=0.2)
    assert r.verification.respecte
    assert _n_F(_deux_elements()).source == ""  # nombre entré par l'utilisateur


def test_proposer_un_assemblage_clou_prefere():
    """Sans face, ou avec une face où les 6 clous entrent : le premier clou de la liste est gardé."""
    liste = [CLOU_3_PO, CLOU_VRILLE_3_PO_ET_DEMI]
    for face in ({}, dict(largeur_de_la_face=140), dict(largeur_de_la_face=140, longueur_de_chevauchement=147)):
        # 147 mm >= 2 x 43.92 mm + 58.56 mm = 146.4 mm : 2 clous par rangée, 8 clous au plus
        clou, r = proposer_un_assemblage(liste, 4, **face, **ENTREES_DE_LA_PROPOSITION)
        assert clou is CLOU_3_PO and _n_F(r).valeur == 6


def test_proposer_un_clou_plus_gros():
    """
    N_f = 3 kN, face de 140 mm, chevauchement de 140 mm.
    Clou de 3 po : 3000 N / 707.4 N = 4.24, 5 clous ; 4 rangées et plancher((140 - 87.84) / 58.56) + 1 = 1
    clou par rangée : 4 clous au plus, ils n'entrent pas.
    Clou vrillé de 3 1/2 po (d_F = 3.86 mm) : f_1 = 50 x 0.42 x 0.9614 = 20.1894 MPa ;
    f_3 = 110 x 0.209821 x 0.9614 = 22.1894 MPa ; f_y = 50 x 12.14 = 607 MPa ; mode g) = 20.1894 MPa x
    (3.86 mm)² x racine(2/3 x 22.1894 / 42.3788 x 607 / 20.1894) = 300.81 N x 3.2396 = 974.5 N ;
    N_r d'un clou = 779.6 N ; 3000 N / 779.6 N = 3.85 : 4 clous, N_r = 3118.4 N. Rangées :
    plancher((140 - 30.88) / 30.88) + 1 = 4 ; 2 a = 92.64 mm <= 140 mm : les 4 clous entrent.
    """
    face = dict(largeur_de_la_face=140, longueur_de_chevauchement=140)
    clou, r = proposer_un_assemblage([CLOU_3_PO, CLOU_VRILLE_3_PO_ET_DEMI], 3, **face, **ENTREES_DE_LA_PROPOSITION)
    assert clou is CLOU_VRILLE_3_PO_ET_DEMI and _n_F(r).valeur == 4
    assert r.etape("N_r").valeur == pytest.approx(3118.4, abs=0.2)
    assert any(n.startswith(DEBUT_NOTE_AUTRE_CLOU) and "les 5 clous" in n for n in r.notes)


def test_proposer_un_clou_plus_petit():
    """
    Sapin de Douglas (G = 0.49, 1re colonne du tableau 12.25), face et chevauchement de 89 mm, N_f = 1 kN.
    Clou de 3 po : a = 15 x 3.66 mm = 54.9 mm, 2 a = 109.8 mm > 89 mm : aucun clou n'entre.
    Clou de 2 1/4 po (d_F = 2.95 mm, 57.15 mm) : a = 44.25 mm, 2 a = 88.5 mm <= 89 mm : 1 clou par rangée ;
    e = 14.75 mm, S_Q = 29.5 mm : plancher((89 - 29.5) / 29.5) + 1 = 3 rangées, donc 3 clous au plus.
    t_1 = 38 mm, t_2 = 57.15 - 38 = 19.15 mm (>= 5 x 2.95 = 14.75 mm) ; f_1 = 24.5 x 0.9705 = 23.7773 MPa ;
    f_3 = 110 x 0.49^1.8 x 0.9705 = 110 x 0.276923 x 0.9705 = 29.5628 MPa ; f_y = 50 x 13.05 = 652.5 MPa ;
    R(2/3) = racine(2/3 x 29.5628 / 53.3401 x 652.5 / 23.7773) = racine(10.1396) = 3.18427 ;
    f_1 d_F² = 23.7773 x 8.7025 = 206.922 N ; g) = 658.9 N ; e) = 206.922 x (1.59214 + 0.2 x 19.15 / 2.95)
    = 598.1 N (moindre) ; f) = 206.922 / 5 x (12.8814 + 6.4915) = 801.7 N ;
    N_r d'un clou = 0.8 x 598.1 N = 478.5 N ; 1000 N / 478.5 N = 2.09 : 3 clous, N_r = 1435.4 N.
    """
    petit_clou = clou_entre_a_la_main(2.95, 57.15)
    clou, r = proposer_un_assemblage(
        [CLOU_3_PO, petit_clou], 1, largeur_de_la_face=89, longueur_de_chevauchement=89,
        **{**ENTREES_DE_LA_PROPOSITION, "G": 0.49, "categorie_d_essences": ESSENCES_DOUGLAS_PRUCHE_ET_THUYA},
    )
    assert clou is petit_clou and _n_F(r).valeur == 3
    assert r.etape("N_r").valeur == pytest.approx(1435.4, abs=0.5)
    assert any(n.startswith(DEBUT_NOTE_AUTRE_CLOU) for n in r.notes)


def test_proposer_un_assemblage_aucun_clou_n_entre():
    """
    N_f = 20 kN dans le même chevauchement : 4 clous de chaque sorte au plus. Un clou trop court (d_F = 4 mm,
    50 mm : pénétration de 12 mm < 20 mm) est sauté. La proposition du clou de 3 po est retournée
    (20 000 N / 707.4 N = 28.3, 29 clous) avec la note « n'entrent pas ».
    """
    clou, r = proposer_un_assemblage(
        [CLOU_3_PO, clou_entre_a_la_main(4, 50), CLOU_VRILLE_3_PO_ET_DEMI], 20,
        largeur_de_la_face=140, longueur_de_chevauchement=140, **ENTREES_DE_LA_PROPOSITION,
    )
    assert clou is CLOU_3_PO and _n_F(r).valeur == 29
    assert any("n'entrent pas" in n for n in r.notes)


def test_proposer_un_assemblage_aucun_clou_accepte():
    """12.9.2.2 refuse tous les clous (pénétration de 12 mm < 5 x 4 mm = 20 mm) : None."""
    assert proposer_un_assemblage([clou_entre_a_la_main(4, 50)], 3, **ENTREES_DE_LA_PROPOSITION) is None
