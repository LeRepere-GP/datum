"""
Tests de la vérification avec trace de 12.6.5 : deux éléments en bois de même direction de fil, assemblés par des
tire-fond (CSA O86:19, p. 209 à 215).

Valeurs attendues calculées à la main à partir des formules de la norme, puis comparées au tableau de sélection du
manuel CWC 2021 (vol. 1, p. 502).
"""

from dataclasses import replace

import pytest

from moteur.commun import registre
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import art_12_6_5_resistance_laterale as art

from .test_art_12_6_validation_manuel_cwc import BOIS, D_F, G, _concorde, _penetration

# 4 tire-fond de 1/2 po x 6 po (12.7 x 152.4 mm, pointe de 7.9 mm), rondelle de 3 mm
# É-P-S : élément latéral de 38 x 184 mm sur un élément principal de 140 x 184 mm
LATERAL = art.ElementEnBois(38, 184, 0.42, 100)
PRINCIPAL = art.ElementEnBois(140, 184, 0.42, 100)
ENTREES = {
    "d_F": 12.7, "longueur_du_tire_fond": 152.4, "longueur_de_la_pointe": 7.9, "epaisseur_de_la_rondelle": 3,
    "element_lateral": LATERAL, "element_principal": PRINCIPAL, "theta": 0, "nombre_d_attaches_par_file": 2,
    "nombre_de_files": 2, "S_P": 65, "S_Q": 70,
}

# t_2 = 152.4 - 7.9 - 3 - 38 = 103.5 mm > 8 d_F = 101.6 mm, donc J_PL = 1.0
# 0° : f_1 = f_2 = 50 x 0.42 x 0.873 = 18.333 MPa ; f_1 d_F² = 2956.93 N
#   c) racine(1/6 x 1/2 x 310 / 18.333) + 1/5 x 38 / 12.7 = 1.18706 + 0.59843 = 1.78549, donc 5279.6 N (la plus faible)
# 90° : f_1 = f_2 = 22 x 0.42 x 0.873 = 8.06652 MPa ; f_1 d_F² = 1301.05 N
#   e) 1/5 x (38 / 12.7 + 103.5 / 12.7) = 2.22835, donc 2899.2 N (la plus faible)
P_U, Q_U = 5279.6, 2899.2


def _verifier(lateral=None, principal=None, **changements):
    """Vérification de base, avec des changements aux entrées ou à un des deux éléments."""
    return art.verifier_bois_sur_bois(**{
        **ENTREES, "element_lateral": replace(LATERAL, **(lateral or {})),
        "element_principal": replace(PRINCIPAL, **(principal or {})), **changements,
    })


def _valeur(r, symbole):
    return r.etape(symbole).valeur


def _donnee(r, symbole):
    return [d.valeur for d in r.donnees if d.symbole == symbole]


def test_charge_parallele_au_fil():
    r = _verifier(N_f=10)
    assert _valeur(r, "t_1") == 38
    assert _valeur(r, "t_2") == pytest.approx(103.5)
    assert _valeur(r, "J_{PL}") == 1.0
    assert _valeur(r, "f_1") == _valeur(r, "f_2") == pytest.approx(18.333)
    assert _valeur(r, "J_G") == 1.0
    assert _valeur(r, "p_u") == pytest.approx(P_U, abs=0.1)
    assert _valeur(r, "P_r") == pytest.approx(0.6 * P_U * 4, abs=1)
    assert (r.verification.symbole_charge, r.verification.symbole_resistance) == ("N_f", "P_r")
    assert r.verification.ratio == pytest.approx(10 / (0.6 * P_U * 4 / 1000), rel=1e-4)
    assert not [e for e in r.etapes if e.symbole in ("Q_r", "N_r")]


def test_charge_perpendiculaire_au_fil():
    r = _verifier(theta=90, N_f=5)
    assert _valeur(r, "f_1") == _valeur(r, "f_2") == pytest.approx(8.06652)
    assert _valeur(r, "q_u") == pytest.approx(Q_U, abs=0.1)
    assert _valeur(r, "Q_r") == pytest.approx(0.6 * Q_U * 4, abs=1)
    assert r.verification.symbole_resistance == "Q_r"
    # Ni traction ni compression, aucune extrémité chargée
    assert not [d for d in r.donnees if d.description.startswith("Sens de la charge")]
    assert _donnee(r, "a") == [100, 100] and not _donnee(r, "a_L")


def test_charge_a_30_degres():
    P, Q = 0.6 * P_U * 4, 0.6 * Q_U * 4
    r = _verifier(theta=30, N_f=5)
    assert _valeur(r, "N_r") == pytest.approx(P * Q / (0.25 * P + 0.75 * Q), rel=1e-4)  # sin² 30° = 0.25
    assert r.verification.symbole_resistance == "N_r"
    assert {"12.6.2.1", "12.6.2.2"} <= {e.article for e in r.etapes}


def test_essences_differentes():
    """f_1 vient de l'élément latéral et f_2 de l'élément principal, pas l'inverse."""
    r = _verifier({"G": 0.35}, {"G": 0.49})
    assert _valeur(r, "f_1") == pytest.approx(15.2775)  # 50 x 0.35 x 0.873
    assert _valeur(r, "f_2") == pytest.approx(21.3885)  # 50 x 0.49 x 0.873
    # c) 15.2775 x 161.29 x (racine(1/6 x 21.3885 / 36.666 x 310 / 15.2775) + 0.59843) = 2464.11 x 2.00298
    assert _valeur(r, "p_u") == pytest.approx(4935.6, abs=0.2)


@pytest.mark.parametrize("ligne", BOIS["lignes"], ids=lambda ligne: "-".join(map(str, ligne[:3])))
def test_manuel_cwc_p_502(ligne):
    """
    Un tire-fond, charge parallèle aux deux fils : P'_r du manuel, par la vérification complète.

    3/4 po dans 38 mm compris : 12.6.4.1 (p. 213) demande 2 d_F = 38.1 mm, mais 38 mm est accepté comme dans le manuel
    (Gabriel, 1er janv. 2027), avec une note.
    """
    diametre, t_1, L_p, *valeurs = ligne
    d_F = D_F[diametre]
    t_2 = _penetration(d_F, L_p)
    for i, essence in enumerate(BOIS["essences"]):
        entrees = (d_F, t_2 + t_1 + 3 + 10, 10, 3, art.ElementEnBois(t_1, 292, G[essence], 150),
                   art.ElementEnBois(241, 292, G[essence], 150), 0, 1, 1)
        r = art.verifier_bois_sur_bois(*entrees)
        assert any("3/4 po" in note for note in r.notes) == ((diametre, t_1) == ("3/4", 38))
        assert _concorde(_valeur(r, "P_r") / 1000, valeurs[3 * i]), essence


def test_action_de_groupe():
    # 4 par file : A_s = 38 x 184 = 6992 mm² (ligne « < 8000 »), A_m = 140 x 184 = 25 760 mm², rapport 0.27143.
    # Tableau 12.2 (p. 178) : 0.84 à 0.5 et 0.92 à 1.0, extrapolé : 0.84 - 0.08 x 0.22857 / 0.5 = 0.80343
    r = _verifier(nombre_d_attaches_par_file=4)
    assert _valeur(r, "A_s") == 6992 and _valeur(r, "A_m") == 25760
    assert _valeur(r, "J_G") == pytest.approx(0.80343, abs=1e-5)
    assert _valeur(r, "P_r") == pytest.approx(0.6 * P_U * 8 * 0.80343, abs=2)
    # À 90°, 4 par file ne sont pas alignés avec la charge
    assert _valeur(_verifier(theta=90, nombre_d_attaches_par_file=4), "J_G") == 1.0
    with pytest.raises(ValueError, match="jusqu'à 12"):
        _verifier(nombre_d_attaches_par_file=13)


@pytest.mark.parametrize(
    ("files", "S_Q", "vert", "humide", "a_0", "a_90"),
    [(1, None, False, False, 1.00, 1.00), (1, None, True, False, 1.00, 0.40), (1, None, True, True, 0.67, 0.27),
     (2, 127, True, False, 1.00, 0.40),  # 127 mm exactement : détail B
     (2, 127.1, True, False, 0.40, 0.40), (2, 127.1, False, True, 0.67, 0.67)],  # détail C
)
def test_K_SF_et_K_D(files, S_Q, vert, humide, a_0, a_90):
    hauteurs = {"hauteur": 292}
    r = _verifier(hauteurs, hauteurs, theta=45, nombre_de_files=files, S_Q=S_Q, bois_vert_a_la_fabrication=vert,
                  milieu_humide=humide, K_D=1.15)
    assert _donnee(r, "K_{SF}") == [a_0, a_90]
    assert _valeur(r, "P_u") == pytest.approx(P_U * 1.15 * a_0, abs=0.2)
    assert _valeur(r, "Q_u") == pytest.approx(Q_U * 1.15 * a_90, abs=0.2)


def test_trois_files():
    grand = {"hauteur": 292}
    # Parallèle au fil : permis, détail C
    r = _verifier(grand, grand, nombre_de_files=3, bois_vert_a_la_fabrication=True)
    assert _donnee(r, "n_F") == [6] and _donnee(r, "K_{SF}") == [0.40]


def test_action_de_groupe_charge_perpendiculaire_au_fil():
    """Plus de 2 files à 90° : aire = épaisseur x largeur du groupe (manuel CWC 2021, vol. 1, p. 543 et 544, note 2)."""
    grand = {"hauteur": 292}
    # 2 par file à 65 mm : A_m = 140 x 65 = 9100 mm², A_s = 38 x 65 = 2470 mm² (ligne « < 8000 »), rapport 0.27143
    # Tableau 12.2, 3 attaches : 0.92 à 0.5 et 0.97 à 1.0, extrapolé : 0.92 - 0.05 x 0.22857 / 0.5 = 0.89714
    r = _verifier(grand, grand, nombre_de_files=3, theta=90)
    assert _valeur(r, "J_G") == pytest.approx(0.89714, abs=1e-5)
    assert _valeur(r, "Q_r") == pytest.approx(0.6 * Q_U * 6 * 0.89714, abs=2)
    assert [e.valeur for e in r.etapes if "charge perpendiculaire au fil" in e.description and e.unite == "mm²"] == [
        pytest.approx(2470), pytest.approx(9100)]
    assert art.NOTE_AIRES_CHARGE_PERPENDICULAIRE in r.notes
    # 3 par file : largeur de 2 x 65 = 130 mm, A_s = 4940 mm², même ligne et même rapport, donc même J_G
    r = _verifier(grand, grand, nombre_d_attaches_par_file=3, nombre_de_files=3, theta=90)
    assert _valeur(r, "J_G") == pytest.approx(0.89714, abs=1e-5)
    # Une seule rangée : la même largeur pour les deux aires, le plus grand des S_P minimums des deux éléments
    # (39.625 mm et 63.5 mm). A_s = 38 x 63.5 = 2413 mm², A_m = 140 x 63.5 = 8890 mm², même rapport de 0.27143
    r = _verifier(grand, grand, nombre_d_attaches_par_file=1, nombre_de_files=3, theta=90)
    assert [e.valeur for e in r.etapes if "charge perpendiculaire au fil" in e.description and e.unite == "mm²"] == [
        pytest.approx(2413), pytest.approx(8890)]
    assert _valeur(r, "J_G") == pytest.approx(0.89714, abs=1e-5)
    # Minimum de l'élément latéral de 89 mm (5 d_F = 63.5 mm) plus grand que celui de l'élément principal :
    # t_2 = 163.9 - 7.9 - 3 - 89 = 64 mm, 31.75 + (64 - 25.4) x 2.5 / 4 = 55.875 mm
    r = _verifier({**grand, "epaisseur": 89}, grand, nombre_d_attaches_par_file=1, nombre_de_files=3, theta=90,
                  longueur_du_tire_fond=163.9)
    largeur, = (e.valeur for e in r.etapes if e.description.startswith("Largeur du groupe"))
    assert largeur == pytest.approx(63.5)


def test_action_de_groupe_charge_oblique():
    """Chaque direction a son J_G : 2 par file à 0° (1.00) et 3 files à 90° (0.89714, voir ci-dessus)."""
    grand = {"hauteur": 292}
    r = _verifier(grand, grand, nombre_de_files=3, theta=30)
    assert [e.valeur for e in r.etapes if e.symbole == "J_G"] == [1.0, pytest.approx(0.89714, abs=1e-5)]
    P, Q = 0.6 * P_U * 6, 0.6 * Q_U * 6 * 0.89714
    assert _valeur(r, "N_r") == pytest.approx(P * Q / (0.25 * P + 0.75 * Q), rel=1e-4)


@pytest.mark.parametrize(
    ("changements", "limite", "article"),
    [
        ({}, ("S_P", 50.8), "12.6.2.1"),  # 4 d_F
        ({}, ("S_Q", 25.4), "12.6.2.1"),  # 2 d_F
        # Tableau 12.19 : S_P = 5 d_F = 63.5 mm dans l'élément principal (t_2 = 103.5 mm > 6 d_F = 76.2 mm)
        ({"theta": 90}, ("S_P", 63.5), "12.6.2.2.*élément principal"),
        # S_Q = S_P minimum de l'élément principal = 5 d_F = 63.5 mm, même si le S_P réel est de 65 mm
        ({"theta": 90}, ("S_Q", 63.5), "12.6.2.2.*élément latéral"),
        # Pénétration de 5 d_F = 63.5 mm : longueur = 63.5 + 7.9 + 3 + 38 = 112.4 mm
        ({}, ("longueur_du_tire_fond", 112.4), "12.6.3.3"),
    ],
)
def test_minimums_du_groupe_a_la_limite(changements, limite, article):
    """Exactement au minimum : accepté ; 0.1 mm de moins : refusé, avec l'article."""
    nom, minimum = limite
    _verifier(**changements, **{nom: minimum})
    with pytest.raises(ValueError, match=article):
        _verifier(**changements, **{nom: minimum - 0.1})


@pytest.mark.parametrize("element", ["lateral", "principal"])
@pytest.mark.parametrize(
    ("theta", "changements", "champ", "minimum"),
    [
        (0, {}, "distance_d_extremite", 88.9),  # 7 d_F
        (0, {"en_traction": False}, "distance_d_extremite", 50.8),  # 4 d_F
        (0, {}, "hauteur", 140),  # e = 1/2 S_Q = 35 mm de chaque côté : 2 x 35 + 70
        (90, {}, "distance_d_extremite", 50.8),  # 4 d_F
        (90, {}, "hauteur", 171.6),  # e_Q = 4 d_F = 50.8 mm : 2 x 50.8 + 70
    ],
)
def test_minimums_de_chaque_element_a_la_limite(element, theta, changements, champ, minimum):
    """Chaque élément est vérifié, même quand l'autre respecte ses minimums."""
    nom = {"lateral": "latéral", "principal": "principal"}[element]
    _verifier(**{element: {**changements, champ: minimum}}, theta=theta)
    with pytest.raises(ValueError, match=f"12.6.2.*élément {nom}"):
        _verifier(**{element: {**changements, champ: minimum - 0.1}}, theta=theta)


def test_S_Q_selon_le_S_P_de_l_element_attache():
    """Tableau 12.19 : S_P minimum de l'autre élément, pas le réel (Gabriel, 1er janv. 2027)."""
    def minimums(theta=90, **changements):
        etapes = _verifier(theta=theta, **changements).etapes
        return [e.valeur for e in etapes if "(S_Q), élément" in e.description and e.article == "12.6.2.2"]

    # Élément principal : 5 d_F = 63.5 mm. Élément latéral : 2.5 x 12.7 + (38 - 25.4) x 2.5 / 4 = 39.625 mm > 3 d_F
    attendu = [pytest.approx(63.5), pytest.approx(39.625)]
    assert minimums() == minimums(nombre_d_attaches_par_file=1) == attendu
    assert minimums(S_P=80) == attendu  # le S_P réel de 80 mm ne compte pas : S_Q = 70 mm reste accepté
    # Charge oblique : l'élément latéral est aussi chargé parallèlement au fil, S_P minimum = 4 d_F = 50.8 mm
    assert minimums(theta=30) == [pytest.approx(63.5), pytest.approx(50.8)]


def test_epaisseur_minimale_de_l_element_lateral():
    _verifier({"epaisseur": 25.4})  # 2 d_F
    with pytest.raises(ValueError, match="12.6.4.1"):
        _verifier({"epaisseur": 25.3})


@pytest.mark.parametrize("theta", [0, 30, 90])
def test_trois_quarts_de_po_dans_38_mm(theta):
    """38 mm accepté malgré 2 d_F = 38.1 mm, avec une note, à tous les angles ; 37.9 mm toujours refusé."""
    entrees = {"d_F": 19.05, "theta": theta, "nombre_d_attaches_par_file": 1, "nombre_de_files": 1,
               "longueur_du_tire_fond": 200}
    element = {"distance_d_extremite": 140, "hauteur": 292}
    r = _verifier(element, element, **entrees)
    assert [note for note in r.notes if note.startswith("12.6.4.1")]
    etape, = (e for e in r.etapes if e.article == "12.6.4.1")
    assert etape.valeur == pytest.approx(38.1) and "respecté" not in etape.description
    with pytest.raises(ValueError, match="12.6.4.1"):
        _verifier({**element, "epaisseur": 37.9}, element, **entrees)
    # 38.1 mm : la limite de la norme est respectée, aucune note
    assert not [note for note in _verifier({**element, "epaisseur": 38.1}, element, **entrees).notes
                if note.startswith("12.6.4.1")]


@pytest.mark.parametrize("element", ["lateral", "principal"])
def test_section_nette_de_chaque_element(element):
    # 3 files de 12.7 mm à 30 mm dans 140 mm, bois traversé : 1 - 3 x 12.7 / 140 = 0.728
    autre = {"lateral": "principal", "principal": "lateral"}[element]
    entrees = {"nombre_de_files": 3, "S_Q": 30, "longueur_du_tire_fond": 152.4}
    dimensions = {"hauteur": 140, "epaisseur": 38 if element == "lateral" else 89}
    _verifier(nombre_de_files=3, S_Q=30)  # 184 mm : 1 - 38.1 / 184 = 0.793
    with pytest.raises(ValueError, match="5.3.8.2"):
        _verifier(**{element: dimensions, autre: {"hauteur": 292}}, **entrees)


def test_tire_fond_qui_traverse():
    assert _valeur(_verifier(principal={"epaisseur": 89}), "t_2") == 89  # la partie qui ressort ne compte pas


def test_rondelle_exigee():
    for epaisseur in (0, -1):
        with pytest.raises(ValueError, match="12.2.2.4.1"):
            _verifier(epaisseur_de_la_rondelle=epaisseur)


def test_espacements_sans_objet_ou_manquants():
    r = _verifier(nombre_d_attaches_par_file=1, nombre_de_files=1)  # S_P et S_Q reçus sont ignorés
    assert not _donnee(r, "S_P") and not _donnee(r, "S_Q")
    for manquant in ("S_P", "S_Q"):
        with pytest.raises(ValueError, match=f"entrer {manquant}"):
            _verifier(**{manquant: None})


@pytest.mark.parametrize("valeur", [0, -1])
@pytest.mark.parametrize("nom", ["d_F", "longueur_du_tire_fond", "longueur_de_la_pointe", "f_y", "K_D",
                                 "nombre_d_attaches_par_file", "nombre_de_files"])
def test_valeurs_nulles_ou_negatives_refusees(nom, valeur):
    with pytest.raises(ValueError):
        _verifier(**{nom: valeur})


@pytest.mark.parametrize("valeur", [0, -1])
@pytest.mark.parametrize("champ", ["epaisseur", "hauteur", "G", "distance_d_extremite"])
@pytest.mark.parametrize("element", ["lateral", "principal"])
def test_element_nul_ou_negatif_refuse(element, champ, valeur):
    with pytest.raises(ValueError, match="plus grand que 0"):
        _verifier(**{element: {champ: valeur}})


@pytest.mark.parametrize("theta", [-1, 91])
def test_angle_hors_limites(theta):
    with pytest.raises(ValueError, match="entre 0° et 90°"):
        _verifier(theta=theta)


def test_registre_notes_et_ratio_de_1():
    assert registre.calcul("csa_o86_19", "12.6.5-bois-sur-bois").fonction is art.verifier_bois_sur_bois
    resistance = _valeur(_verifier(), "P_r") / 1000
    assert _verifier(N_f=resistance).verification.respecte
    assert not _verifier(N_f=resistance * 1.0001).verification.respecte
    r = _verifier()
    assert r.verification is None
    assert not [note for note in r.notes if "plaque d'acier" in note]
    assert [note for note in r.notes if note.startswith("12.2.2.4.1")]
