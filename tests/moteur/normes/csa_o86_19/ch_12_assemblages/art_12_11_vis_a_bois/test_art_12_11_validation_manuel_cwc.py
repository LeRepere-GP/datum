"""
Validation de 12.11 (vis à bois) avec le manuel CWC 2021, vol. 1 : p. 401 (arrachement et poinçonnement)
et p. 408, 411 et 412 (résistance latérale, cisaillement simple). Valeurs indépendantes du code.
"""

import json
from pathlib import Path

import pytest

from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ESSENCES_EPS_ET_NORDIQUES,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (
    ACIER_FORME_A_FROID_CSA_S136,
    G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB,
    PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB,
    Plaque,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois import (
    art_12_11_1_generalites as art_12_11_1,
    art_12_11_3_resistance_laterale as art_12_11_3,
    art_12_11_4_resistance_a_l_arrachement as art_12_11_4,
)

RACINE = next(p for p in Path(__file__).parents if (p / "ARCHITECTURE.md").exists())
G = {"Douglas-mélèze": 0.49, "Pruche-sapin": 0.46, "É-P-S": 0.42, "Nordiques": 0.35}  # tableau A.11


def _donnees(nom):
    return json.loads((RACINE / "tests" / "donnees" / "cwc" / nom).read_text(encoding="utf-8"))


def _trois_chiffres(valeur):
    """Valeur arrondie à 3 chiffres significatifs, comme dans le tableau 7.5."""
    return float(f"{valeur:.3g}")


ARRACHEMENT = _donnees("vis-a-bois-arrachement-vol1-p401.json")


@pytest.mark.parametrize("ligne", ARRACHEMENT["lignes_7_4"])
def test_tableau_7_4_arrachement(ligne):
    calibre, d_F, *valeurs = ligne
    assert art_12_11_1.d_F(calibre) == d_F
    for essence, attendu in zip(ARRACHEMENT["essences"], valeurs, strict=True):
        # phi y_w, imprimé au N/mm près
        assert 0.6 * art_12_11_4.y_w(d_F, G[essence]) == pytest.approx(attendu, abs=0.5)


@pytest.mark.parametrize("ligne", ARRACHEMENT["lignes_7_5"])
def test_tableau_7_5_poinconnement(ligne):
    _, d_w, *cases = ligne
    paires = list(zip(cases[::2], cases[1::2], strict=True))
    for t_1, attendu in paires[:3]:  # bois de sciage, contreplaqué et OSB
        assert _trois_chiffres(art_12_11_4.P_pt_bois(t_1, 1)) == attendu
    for (t_1, attendu), f_u in zip(paires[3:], (310, 400), strict=True):  # MPa
        assert _trois_chiffres(art_12_11_4.P_pt_acier(t_1, d_w, f_u, 1)) == attendu


def _f_1(plaque, G_du_bois, d_F):
    """f_1 (MPa) de la plaque de jonction de chaque tableau."""
    if plaque == "bois":
        return art_12_11_3.f_1_bois(G_du_bois, d_F)  # même essence des deux côtés (note 2, p. 414)
    if plaque == "osb":
        return art_12_11_3.f_1_panneau_structural(G_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB, d_F)
    acier = ACIER_FORME_A_FROID_CSA_S136
    return art_12_11_3.f_1_acier(art_12_11_3.K_sp(acier), art_12_11_3.phi_acier(acier), f_u=310)


CAS = [
    (plaque, penetration, t_1, calibre, longueur, essence, attendu)
    for plaque, fichier in (("bois", "bois-vol1-p408"), ("osb", "osb-vol1-p411"),
                            ("acier", "acier-mince-vol1-p412"))
    for donnees in [_donnees(f"vis-a-bois-laterale-{fichier}.json")]
    for penetration in ("minimale", "maximale")
    for t_1, calibre, longueur, *valeurs in donnees[f"lignes_{penetration}"]
    for essence, attendu in zip(donnees["essences"], valeurs, strict=True)
]


def test_nombre_de_valeurs():
    assert len(CAS) == 2 * 4 * (7 + 12 + 12)  # 248 valeurs


@pytest.mark.parametrize(("plaque", "penetration", "t_1", "calibre", "longueur", "essence", "attendu"), CAS)
def test_resistance_laterale(plaque, penetration, t_1, calibre, longueur, essence, attendu):
    d_F = art_12_11_1.d_F(calibre)
    # Au-delà de la pénétration maximale N'_r n'augmente plus : longueur de la vis - t_1 donne la même valeur
    t_2 = 5 * d_F if penetration == "minimale" else longueur * 25.4 - t_1
    n_u = art_12_11_3.n_u(
        nombre_d_elements=2, d_F=d_F, t_1=t_1, t_2=t_2, f_1=_f_1(plaque, G[essence], d_F),
        f_2=art_12_11_3.f_1_bois(G[essence], d_F), f_3=art_12_11_3.f_3(G[essence], d_F), f_y=art_12_11_1.f_y(d_F),
    )
    # Écart permis : une unité du dernier chiffre imprimé (3 chiffres significatifs)
    unite = 10 ** -len(attendu.split(".")[1])
    assert art_12_11_3.N_r(n_u, n_F=1, n_s=1) / 1000 == pytest.approx(float(attendu), abs=unite)


# Élément côté tête de chaque tableau, pour la vérification complète (None : bois de sciage)
PLAQUES = {
    "bois": None,
    "osb": Plaque(PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB),
    "acier": Plaque(ACIER_FORME_A_FROID_CSA_S136, f_u=310),
}


@pytest.mark.parametrize(("plaque", "penetration", "t_1", "calibre", "longueur", "essence", "attendu"), CAS)
def test_verification_avec_trace(plaque, penetration, t_1, calibre, longueur, essence, attendu):
    """Les mêmes 248 valeurs, cette fois par verifier_resistance_laterale() (trace de la note de calcul)."""
    # Pénétration minimale : la vis s'arrête à 5 d_F dans l'élément principal, assez épais (200 mm) partout
    longueur_de_la_vis = t_1 + 5 * art_12_11_1.d_F(calibre) if penetration == "minimale" else longueur * 25.4
    r = art_12_11_3.verifier_resistance_laterale(
        calibre, longueur_de_la_vis, 2, epaisseur_de_l_element_cote_tete=t_1, epaisseur_de_l_element_principal=200,
        G=G[essence], n_F=1, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES, plaque=PLAQUES[plaque],
    )
    unite = 10 ** -len(attendu.split(".")[1])
    assert r.etape("N_r").valeur / 1000 == pytest.approx(float(attendu), abs=unite)
