"""
Vis à bois (12.11) : vis et nombre de vis proposés pour l'interface et figures.

Valeurs à la main, calibre 10 de 3 po, 38 mm sur 38 mm, É-P-S : N_r = 1.151 kN par vis (1.15 kN au manuel CWC 2021,
vol. 1, p. 408) ; P_pt = 65 x 0.4 x 38 mm = 988 N par vis, moindre que P_rw = 0.6 x 46.14 N/mm x 38 mm = 1052 N.
"""

import pytest

from moteur.commun.figures import figure
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois import (
    art_12_11_1_generalites as generalites,
    art_12_11_3_resistance_laterale as laterale,
    art_12_11_4_resistance_a_l_arrachement as arrachement,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_2_configuration_des_assemblages import (  # noqa: E501
    ESSENCES_DOUGLAS_PRUCHE_ET_THUYA,
    ESSENCES_EPS_ET_NORDIQUES,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes.art_12_9_3_resistance_laterale import (  # noqa: E501
    PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS,
)

ASSEMBLAGE = dict(nombre_d_elements=2, epaisseur_de_l_element_cote_tete=38, epaisseur_de_l_element_principal=38,
                  G=0.42, categorie_d_essences=ESSENCES_EPS_ET_NORDIQUES)
VIS = dict(calibre=10, longueur_de_la_vis=76.2)
TIREE = dict(**VIS, longueur_filetee=50.8, t_1=38, epaisseur_de_l_element_cote_pointe=38, G=0.42)


@pytest.mark.parametrize("N_f, n_F", [(0.1, 1), (1.15, 1), (1.16, 2), (4.6, 4), (4.61, 5), (5.8, 6)])
def test_nombre_requis_charge_laterale(N_f, n_F):
    assert laterale.nombre_requis(N_f, **VIS, **ASSEMBLAGE) == n_F


@pytest.mark.parametrize("n_F", range(1, 40))
def test_nombre_requis_au_ratio_exactement_1(n_F):
    """N_f = N_r exactement : le même nombre de vis et une vérification respectée, malgré l'arrondi."""
    N_f = laterale.verifier_resistance_laterale(n_F=n_F, **VIS, **ASSEMBLAGE).etape("N_r").valeur / 1000
    assert laterale.nombre_requis(N_f, **VIS, **ASSEMBLAGE) == n_F
    assert laterale.verifier_resistance_laterale(n_F=n_F, N_f=N_f, **VIS, **ASSEMBLAGE).verification.respecte


@pytest.mark.parametrize("P_fw, n_F", [(0.988, 1), (0.99, 2), (3.952, 4), (4.5, 5)])
def test_nombre_requis_arrachement(P_fw, n_F):
    assert arrachement.nombre_requis(P_fw, **TIREE) == n_F


def test_nombre_requis_en_biais_et_dans_le_bois_de_bout():
    # J_E = 0.67 : 1.151 x 0.67 = 0.771 kN par vis ; 4.6 / 0.771 = 5.96, donc 6 vis au lieu de 4
    assert laterale.nombre_requis(4.6, vis_posees_dans_le_bois_de_bout=True, **VIS, **ASSEMBLAGE) == 6


def test_nombre_requis_charge_nulle_refusee():
    with pytest.raises(ValueError, match="positive"):
        generalites.nombre_de_vis_requis(0, lambda n_F: 1000 * n_F)


def test_symbole_de_la_resistance_la_moindre():
    assert arrachement.symbole_de_la_resistance(
        arrachement.verifier_resistance_a_l_arrachement(n_F=1, **TIREE)) == "P_{pt}"
    # Durée courte (K_D = 1.15) : les deux augmentent ; filet de 25 mm : P_rw = 692 N < 988 N
    assert arrachement.symbole_de_la_resistance(
        arrachement.verifier_resistance_a_l_arrachement(n_F=1, **TIREE | dict(longueur_filetee=25))) == "P_{rw}"


def test_premiere_vis_acceptee():
    essais = [(10, 50.8), (10, 63.5), (10, 76.2)]
    # Pénétration d'au moins 5 d_F = 24.1 mm : 50.8 - 38 = 12.8 mm refusé ; 63.5 - 38 = 25.5 mm accepté
    assert laterale.premiere_vis_acceptee(essais, **ASSEMBLAGE) == (10, 63.5)
    assert laterale.premiere_vis_acceptee(essais[:1], **ASSEMBLAGE) is None


def test_longueur_filetee_courante():
    assert generalites.longueur_filetee_courante(76.2) == pytest.approx(50.8)


def test_figure_de_la_charge_laterale():
    svg = figure(laterale.verifier_resistance_laterale(n_F=4, **VIS, **ASSEMBLAGE))
    assert svg.count("fill='#FFFFFF'") == 2  # 2 vis en élévation, à tête fraisée
    assert svg.count("<circle") == 4  # vue en plan : 2 rangées de 2 vis
    # Bois de bout : pas de vue en plan (elle montrerait des espacements qui ne sont pas les siens)
    bout = figure(laterale.verifier_resistance_laterale(
        n_F=4, vis_posees_dans_le_bois_de_bout=True, **VIS, **ASSEMBLAGE))
    assert "<circle" not in bout


def test_figure_de_l_arrachement():
    def cote(**entrees):
        svg = figure(arrachement.verifier_resistance_a_l_arrachement(n_F=1, **TIREE | entrees))
        assert ">P<tspan" in svg and ">L<tspan" in svg
        return svg

    # Filet qui commence dans l'élément côté tête : L_pt cotée à partir du joint (y = 80) ; sinon, du filet (y = 94)
    assert "M184 80 V128" in cote()
    assert "M184 94 V128" in cote(longueur_filetee=25)


# --- Disposition proposée sur la face (12.11.2.2, qui renvoie à 12.9.2.1 ; tableau 12.25, figure 12.16)
#
# Calibre 10 en É-P-S : d_F = 4.82 mm, S_P = 16 d_F = 77.12 mm, S_Q = 8 d_F = 38.56 mm, a = 12 d_F = 57.84 mm et
# e = 4 d_F = 19.28 mm. Face de 140 mm : plancher((140 - 38.56) / 38.56) + 1 = 3 rangées au plus.


def _dispose(n_F=4, **entrees):
    r = laterale.verifier_resistance_laterale(n_F=n_F, **VIS, **ASSEMBLAGE | dict(largeur_de_la_face=140) | entrees)
    valeurs = {d.description: d.valeur for d in r.donnees} | {e.description: e.valeur for e in r.etapes}
    return r, lambda debut: next((v for nom, v in valeurs.items() if nom.startswith(debut)), None)


def test_disposition_dans_la_trace():
    # 4 vis : 2 par rangée au moins (4 / 3 rangées), donc 2 rangées de 2 ; rive = (140 - 38.56) / 2 = 50.72 mm ;
    # chevauchement = 2 x 57.84 + 77.12 = 192.80 mm
    r, valeur = _dispose()
    assert (valeur("Rangées de vis proposées"), valeur("Vis par rangée proposées")) == (2, 2)
    assert valeur("Nombre maximal de rangées") == 3
    assert valeur("Distance de rive des rangées") == pytest.approx(50.72)
    assert valeur("Longueur de chevauchement minimale") == pytest.approx(192.80)
    assert laterale.les_vis_entrent(r)
    # Trace d'une vis : jamais le mot « clou » ni l'article des clous, et plus de « n'est pas vérifiée »
    textes = " ".join([d.description for d in r.donnees] + [e.description + e.formule for e in r.etapes] + r.notes)
    assert "clou" not in textes.lower() and "n'est pas vérifiée" not in textes
    assert {e.article for e in r.etapes if "rangée" in e.description} == {"12.11.2.2"}


def test_disposition_colonne_du_sapin_de_douglas():
    # 1re colonne : S_P = 20 d_F = 96.4 mm et a = 15 d_F = 72.3 mm ; chevauchement = 2 x 72.3 + 96.4 = 241.0 mm
    _, valeur = _dispose(categorie_d_essences=ESSENCES_DOUGLAS_PRUCHE_ET_THUYA)
    assert valeur("Longueur de chevauchement minimale") == pytest.approx(241.0)


def test_disposition_au_seuil_du_chevauchement():
    # 192.80 mm : 2 vis par rangée, exactement ; 192.7 mm : 1 par rangée, donc 3 vis au plus
    assert laterale.les_vis_entrent(_dispose(longueur_de_chevauchement=192.80)[0])
    r, valeur = _dispose(longueur_de_chevauchement=192.7)
    assert valeur("Nombre maximal de vis") == 3 and not laterale.les_vis_entrent(r)
    assert any("12.11.2.2" in n and "au plus 3 vis" in n for n in r.notes)


def test_disposition_vis_decalees_et_groupe_centre():
    # 200 mm : 2 vis par rangée, 3 x 2 + 2 x 1 = 8 au plus. 8 vis : 6 alignées et 2 décalées. 7 vis : pas de
    # disposition symétrique, donc 8 proposées. 9 vis : n'entrent pas
    longueur = dict(longueur_de_chevauchement=200)
    r, valeur = _dispose(8, **longueur)
    assert valeur("Vis décalées") == 2 and laterale.les_vis_entrent(r)
    assert any("ne peuvent pas être centrées" in n for n in _dispose(7, **longueur)[0].notes)
    propose = laterale.verifier_avec_le_nombre_propose(
        7, "Proposé", largeur_de_la_face=140, **longueur, **VIS, **ASSEMBLAGE)
    n_F = next(d for d in propose.donnees if d.symbole == "n_F")
    assert (n_F.valeur, n_F.source) == (8, generalites.SOURCE_N_F_CENTREE)
    assert not laterale.les_vis_entrent(_dispose(9, **longueur)[0])


def test_disposition_face_trop_etroite():
    # 2 e = 38.56 mm : une face de 38 mm ne peut recevoir aucune vis de calibre 10
    r, valeur = _dispose(1, largeur_de_la_face=38)
    assert valeur("Rangées de vis proposées") is None and not laterale.les_vis_entrent(r)


def test_disposition_a_angle():
    # 90° : 3 rangées dans l'élément incliné ; S_P dans l'élément continu, plancher((140 - 38.56) / 77.12) + 1 = 2 ;
    # 8 vis au plus. 4 vis : 2 x 2 ; dépassement = 57.84 - (140 - 77.12) / 2 = 26.40 mm. N_r ne change pas
    r, valeur = _dispose(angle_entre_les_pieces=90)
    assert (valeur("Rangées de vis proposées"), valeur("Vis par rangée proposées")) == (2, 2)
    assert valeur("Nombre maximal de vis entre les deux pièces") == 8
    assert valeur("Dépassement minimal") == pytest.approx(26.40)
    assert r.etape("N_r").valeur == _dispose()[0].etape("N_r").valeur
    svg = figure(r)
    assert svg.count("<circle") == 4 and svg.count("fill='#FFFFFF'") == 1  # 4 vis en plan, 1 vis en coupe


@pytest.mark.parametrize("entrees, message", [
    (dict(angle_entre_les_pieces=91), "0 à 90"),
    (dict(angle_entre_les_pieces=45, longueur_de_chevauchement=300), "pièces alignées"),
    (dict(angle_entre_les_pieces=45, plaque=laterale.Plaque(PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS)), "une plaque n'en a pas"),
])
def test_angle_refuse(entrees, message):
    with pytest.raises(ValueError, match=message):
        _dispose(**entrees)


@pytest.mark.parametrize("entrees", [
    dict(vis_posees_dans_le_bois_de_bout=True), dict(vissage_en_biais=True, biais_au_bout=True, longueur_de_la_vis=150)])
def test_aucune_disposition_sans_chevauchement(entrees):
    r = laterale.verifier_resistance_laterale(
        n_F=4, largeur_de_la_face=140, **VIS | {k: v for k, v in entrees.items() if k in VIS},
        **ASSEMBLAGE | dict(epaisseur_de_l_element_principal=140), **{k: v for k, v in entrees.items() if k not in VIS})
    assert any(n.startswith("12.11.2.2 : aucune disposition proposée") for n in r.notes)
    assert not any("proposées" in d.description for d in r.donnees)


def test_proposer_une_vis_dont_le_nombre_entre():
    # 9 kN / 1.151 kN = 7.8, donc 8 vis de calibre 10, qui entrent dans 200 mm ; 10 kN : 9 vis n'entrent pas, une
    # autre vis est proposée, dont le nombre requis entre
    vis = [(c, 76.2) for c in (10, 8, 12, 6)]
    entrees = dict(largeur_de_la_face=140, longueur_de_chevauchement=200, **ASSEMBLAGE)
    assert laterale.proposer_une_vis(vis, 9, **entrees) == ((10, 76.2), "")
    (calibre, longueur), raison = laterale.proposer_une_vis(vis, 10, **entrees)
    assert calibre < 10 and "les 9 vis requises de calibre 10" in raison
    choix = dict(calibre=calibre, longueur_de_la_vis=longueur, **entrees)
    r = laterale.verifier_avec_le_nombre_propose(laterale.nombre_requis(10, **choix), "", N_f=10, **choix)
    assert laterale.les_vis_entrent(r) and r.verification.respecte
    # Aucune vis ne suffit : la première est gardée (sa trace dit que les vis n'entrent pas) ; aucune acceptée : None
    assert laterale.proposer_une_vis(vis, 100, **entrees) == ((10, 76.2), "")
    assert laterale.proposer_une_vis([(10, 50.8)], 9, **entrees) is None
