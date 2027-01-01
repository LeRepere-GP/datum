"""
Section « Coefficients de correction » de la page Bois de sciage : affichage (« Voir plus ») des
coefficients de 5.3.2 et 6.4, appelés directement dans le nouveau moteur (art_5_3 et art_6_4, étape 7).

Valeurs attendues lues dans la norme (CSA O86:19), pour la pièce par défaut de la page, 38 x 140 mm
(2 x 6) classée visuellement, avec toutes les cases cochées :
- K_D : durée courte, tableau 5.1 (p. 42) : 1.15 ;
- K_S : milieu humide, face étroite 38 mm <= 89 mm, tableau 6.10 (p. 61) ;
- K_T : bois traité d'au plus 89 mm, incisé, milieu humide, tableau 6.11 (p. 62) : module d'élasticité
  0.95, autres propriétés 0.85 ;
- K_H : cas 2, classé visuellement, tableau 6.12 (p. 62) ; traction « — » : 1.00 (issue #7) ;
- K_Z : grande face 140 mm, face étroite 38 à 64 mm, tableau 6.13 (p. 63) : K_Zb = K_Zv = 1.4,
  K_Zt = 1.3, autre propriété 1.0. En compression, l'affichage renvoie à l'article (K_Zc de 6.5.5.2.4
  et K_Zcp de 6.5.6.4, calculés dans leurs onglets) ; au cisaillement par fissuration, « sans objet » :
  6.5.4.4.1 (p. 66), Ff = ff (KD KH KSf KT), n'a pas de K_Z (décision de l'utilisateur, PR #173).
"""

import pytest

from tests.test_acces import _connecte_2x6

# Propriété affichée : (K_D, K_S, K_T, K_H, K_Z) attendus, sans unité ; K_Z sans valeur : ligne affichée
ATTENDUS = {
    "Flexion": ("1.15", "0.84", "0.85", "1.4", "1.4"),
    "Cisaillement par fissuration": ("1.15", "0.7", "0.85", "1.0", "$K_Z$ : sans objet"),
    "Cisaillement longitudinal": ("1.15", "0.96", "0.85", "1.4", "1.4"),
    "Compression parallèle au fil": ("1.15", "0.69", "0.85", "1.1", "$K_{Zc}$ : voir 6.5.5.2.4"),
    "Compression perpendiculaire au fil": ("1.15", "0.67", "0.85", "1.0", "$K_{Zcp}$ : voir 6.5.6.4"),
    "Traction parallèle au fil": ("1.15", "0.84", "0.85", "1.0", "1.3"),
    "Module d'élasticité": ("1.15", "0.94", "0.95", "1.0", "1.0"),
}


def _coefficients_affiches(at) -> tuple[str, ...]:
    """
    Valeurs de K_D, K_S, K_T, K_H et K_Z de la section « Voir plus » des coefficients. Un coefficient
    sans valeur (renvoi à l'article ou « sans objet ») donne sa ligne entière.
    """
    valeurs = {}
    for symbole in ("K_D", "K_S", "K_T", "K_H", "K_Z"):
        lignes = [m.value for m in at.markdown if m.value.startswith(f"${symbole}$ $=")]
        if lignes:
            assert len(lignes) == 1, (symbole, lignes)
            valeurs[symbole] = lignes[0].removeprefix(f"${symbole}$ $=").removesuffix("$")
        else:
            # Renvoi ou « sans objet » : « $K_{Zc}$ : voir 6.5.5.2.4 », « $K_Z$ : sans objet »
            # (la valeur calculée « $K_{Zcp} = 1.0000$ » des onglets de compression n'en est pas un)
            lignes = [
                m.value for m in at.markdown
                if m.value.startswith(("$K_Z$ : ", "$K_{Zc}$ : ", "$K_{Zcp}$ : "))
            ]
            assert symbole == "K_Z" and len(lignes) == 1, (symbole, lignes)
            valeurs[symbole] = lignes[0]
    return tuple(valeurs.values())


@pytest.fixture(scope="module")
def page_avec_toutes_les_cases():
    at = _connecte_2x6("admin", "mot-admin")
    at.radio(key="coef_duree_de_la_charge").set_value("Courte (≤ 7 jours)")
    for cle in ("coef_milieu_humide", "coef_bois_traite", "coef_bois_incise", "coef_cas_1", "coef_cas_2"):
        at.checkbox(key=cle).check()
    at.run()
    assert not at.exception
    return at


@pytest.mark.parametrize("propriete", ATTENDUS)
def test_coefficients_affiches_selon_la_norme(page_avec_toutes_les_cases, propriete):
    at = page_avec_toutes_les_cases
    at.segmented_control(key="coef_propriete_affichee").set_value(propriete).run()
    assert not at.exception
    assert _coefficients_affiches(at) == ATTENDUS[propriete]


def test_coefficients_par_defaut():
    # Aucune case cochée, durée normale : tous les coefficients valent 1.0, sauf K_Zb = 1.4 (tableau 6.13).
    at = _connecte_2x6("admin", "mot-admin")
    assert _coefficients_affiches(at) == ("1.0", "1.0", "1.0", "1.0", "1.4")


def _page(piece="2x6", msr=False, cas_1_et_2=True):
    """Page connectée, pièce entrée et cases du cas 1 et du cas 2 (6.4.4.1, 6.4.4.2) cochées."""
    at = _connecte_2x6("admin", "mot-admin")
    at.text_input(key="piece").set_value(piece).run()
    if msr:
        at.segmented_control(key="materiau_msr_mel").set_value("MSR").run()
    if cas_1_et_2:
        at.checkbox(key="coef_cas_1").check()
        at.checkbox(key="coef_cas_2").check()
        at.run()
    assert not at.exception
    return at


@pytest.mark.parametrize(
    "propriete, K_H",
    [
        # 2 plis : toujours la colonne « Poutres composées » du tableau 6.12 (p. 62), même au cas 2
        # (6.4.4.3, issue #7) : flexion 1.10 (et non 1.40), compression parallèle et traction 1.00.
        ("Flexion", "1.1"),
        ("Cisaillement longitudinal", "1.1"),
        ("Compression parallèle au fil", "1.0"),
        ("Traction parallèle au fil", "1.0"),
    ],
)
def test_K_H_element_compose(propriete, K_H):
    at = _page("2 2x6")
    at.segmented_control(key="coef_propriete_affichee").set_value(propriete).run()
    assert _coefficients_affiches(at)[3] == K_H


@pytest.mark.parametrize(
    "propriete, K_H, K_Z",
    [
        # MSR, cas 2 : sous-colonne MSR du tableau 6.12 (p. 62) : flexion 1.20 ; K_Z = 1.00 sauf K_Zv
        # (6.4.5.3, p. 61) : 2x6, grande face 140 mm, face étroite 38 à 64 mm -> K_Zv = 1.4 (tableau 6.13).
        ("Flexion", "1.2", "1"),
        ("Cisaillement longitudinal", "1.2", "1.4"),
        ("Traction parallèle au fil", "1.0", "1"),
    ],
)
def test_K_H_et_K_Z_du_MSR(propriete, K_H, K_Z):
    at = _page(msr=True)
    at.segmented_control(key="coef_propriete_affichee").set_value(propriete).run()
    K_D, K_S, K_T, K_H_affiche, K_Z_affiche = _coefficients_affiches(at)
    assert (K_H_affiche, float(K_Z_affiche)) == (K_H, float(K_Z))


def test_K_D_calcule_par_les_charges():
    # 5.3.2.2 (p. 42) : P_L = 10, S = 2, L = 1 (kN/m) -> P_s = max(2 ; 1 ; 2 + 0.5 x 1 ; 0.5 x 2 + 1)
    # = 2.5 kN/m ; K_D = 1.0 - 0.50 log(10 / 2.5) = 1.0 - 0.50 x 0.60206 = 0.69897 (>= 0.65).
    at = _page(cas_1_et_2=False)
    at.radio(key="coef_duree_de_la_charge").set_value("Continue (permanente)").run()
    at.checkbox(key="kd_charges").check().run()
    at.number_input(key="kd_p_l").set_value(10.0)
    at.number_input(key="kd_s").set_value(2.0)
    at.number_input(key="kd_l").set_value(1.0)
    at.run()
    assert not at.exception
    assert float(_coefficients_affiches(at)[0]) == pytest.approx(0.69897, abs=1e-5)


def test_K_H_piece_seule_avec_cales():
    # Cales d'espacement, pièces calculées seules (6.5.5.3, issue #115) : 2-2x6, cas 1 coché. Chaque
    # pièce prend le K_H d'une pièce seule du tableau 6.12 (p. 62) : cas 1, compression parallèle au fil
    # = 1.10 (et non 1.00 de la colonne « Poutres composées » de l'élément de 2 plis).
    from tests.test_page_compression_cales import _cales

    at = _connecte_2x6("admin", "mot-admin")
    at.checkbox(key="coef_cas_1").check().run()
    at = _cales(at, "cales_pieces_seules", L="1500 mm")
    assert not at.exception
    # Onglet Compression parallèle seulement : la compression oblique affiche aussi un F_c dès l'ouverture
    onglet = next(t for t in at.tabs if t.label == "Compression parallèle au fil")
    lignes_F_c = [m.value for m in onglet.markdown if m.value.startswith("6.5.5.2.4 Résistance corrigée")]
    assert len(lignes_F_c) == 1
    # F_c = f_c (K_D K_H K_Sc K_T) : K_H = 1.10 en 2e position
    assert "(1.00 \\times 1.10 \\times 1.00 \\times 1.00)" in lignes_F_c[0]
    # L'élément de 2 plis lui-même garde la colonne « Poutres composées » : compression parallèle 1.00
    at.segmented_control(key="coef_propriete_affichee").set_value("Compression parallèle au fil").run()
    assert _coefficients_affiches(at)[3] == "1.0"


@pytest.mark.parametrize(
    "piece, propriete, K_T",
    [
        # Tableau 6.11 (p. 62), « bois traité d'au plus 89 mm, incisé », milieu sec
        ("2x6", "Flexion", 0.75),
        ("2x6", "Module d'élasticité", 0.90),
        # Plus de 89 mm d'épaisseur : absent du tableau, K_T = 1.00 (issue #45)
        ("6x6", "Flexion", 1.00),
    ],
)
def test_bois_incise_considere_comme_traite(piece, propriete, K_T):
    # « Bois incisé » coché sans « Bois traité » : traité d'office (décision de Gabriel, issue #210)
    at = _page(piece, cas_1_et_2=False)
    at.checkbox(key="coef_bois_incise").check()
    at.segmented_control(key="coef_propriete_affichee").set_value(propriete).run()
    assert not at.exception
    assert not at.checkbox(key="coef_bois_traite").value
    assert float(_coefficients_affiches(at)[2]) == K_T
    assert any("considéré comme traité" in c.value for c in at.caption)
    if piece == "2x6" and propriete == "Flexion":
        # M_r = 0.9 x 11.8 MPa x (38 x 140² / 6) mm³ x 1.4 (K_Zb) x 0.75 (K_T) = 1 384 211 N·mm
        assert any(m.value.startswith("$M_r = \\text{1.38 kN") for m in at.markdown)
