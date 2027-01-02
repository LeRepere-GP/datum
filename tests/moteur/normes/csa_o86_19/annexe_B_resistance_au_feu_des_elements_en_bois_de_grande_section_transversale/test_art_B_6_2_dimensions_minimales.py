"""
Tests de B.6.2 à l'envers : plus petites dimensions initiales et pièce proposée (annexe B, CSA O86:19, p. 349 et 350).

Valeurs attendues calculées à la main : x_c,n = 0,80 mm/min × t (B.4.4), x_c,0 = 0,65 mm/min × t (B.4.3) et
x_t = 7 mm pour t >= 20 min (B.5).
"""

import pytest

from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as b6,
)

BOIS = "bois_et_platelage_en_madriers"


@pytest.mark.parametrize(
    ("t", "faces_b", "faces_d", "attendu"),
    [
        # Coin exposé, 60 min : 0,80 × 60 + 7 = 55 mm par face ; 70 + 2 × 55 = 180 mm ; 70 + 55 = 125 mm
        (60, 2, 1, (180.0, 125.0)),
        (60, 2, 2, (180.0, 180.0)),
        # Coin exposé, 45 min : 0,80 × 45 + 7 = 43 mm par face ; 70 + 2 × 43 = 156 mm
        (45, 2, 2, (156.0, 156.0)),
        # Coin exposé sans paire de faces opposées : pas de minimum de 70 mm ; 55 mm de chaque côté
        (60, 1, 1, (55.0, 55.0)),
        # Aucun coin exposé, 60 min : 0,65 × 60 + 7 = 46 mm par face ; 70 + 2 × 46 = 162 mm ; 70 mm sur d
        (60, 2, 0, (162.0, 70.0)),
        (60, 0, 1, (0.0, 46.0)),
    ],
)
def test_dimensions_initiales_minimales(t, faces_b, faces_d, attendu):
    assert b6.dimensions_initiales_minimales(BOIS, t, faces_b, faces_d) == pytest.approx(attendu)


@pytest.mark.parametrize(
    ("b", "d", "faces_b", "faces_d", "attendu"),
    [
        (180.0, 125.0, 2, 1, True),  # exactement 70 mm × 70 mm : la note du tableau B.2 ne s'applique pas
        (179.0, 125.0, 2, 1, False),  # 69 mm × 70 mm
        (180.0, 124.0, 2, 1, False),  # 70 mm × 69 mm
        (38.0, 140.0, 2, 1, False),  # 2x6 : 38 mm - 110 mm, aucune section
        (56.0, 56.0, 1, 1, True),  # 1 mm × 1 mm, sans faces parallèles exposées
        (55.0, 56.0, 1, 1, False),  # 0 mm : aucune section
    ],
)
def test_section_initiale_suffisante_60_min(b, d, faces_b, faces_d, attendu):
    assert b6.section_initiale_suffisante(BOIS, b, d, 60, faces_b, faces_d) is attendu
    # Même réponse que la vérification de B.6.3
    if attendu:
        assert b6.verifier_traction_au_feu(b, d, 5.0, 60, faces_b, faces_d).etape("T_r").valeur > 0
    else:
        with pytest.raises(ValueError):
            b6.verifier_traction_au_feu(b, d, 5.0, 60, faces_b, faces_d)


def test_plus_petite_piece_nominale():
    # Bois sec du tableau A.3 : 6 po = 140 mm ; 8 po = 184 mm (face étroite de 5 po ou plus : gros bois)
    assert b6.plus_petite_piece_nominale(180.0, 125.0) == "8x8"
    assert b6.plus_petite_piece_nominale(37.0, 100.0) == "2x5"  # 38 mm × 114 mm
    # Égalité : la pièce de 38 mm n'est pas proposée (la dimension doit être plus grande)
    assert b6.plus_petite_piece_nominale(38.0, 0.0) == "3x3"
    # Plus grande dimension nominale : 16 po ; rien au-delà
    assert b6.plus_petite_piece_nominale(468.0, 468.0) is None


def test_7_et_9_po_jamais_proposees():
    """7 et 9 po : gros bois vert seulement (CLAUDE.md), jamais une pièce sèche proposée."""
    assert not any({"7", "9"} & set(nom.split("x")) for *_, nom in b6._pieces_nominales())


@pytest.mark.parametrize("t", range(1, 241))
def test_dimensions_minimales_acceptees_a_toutes_les_durees(t):
    """
    Exactement 70 mm entre deux faces exposées est accepté, malgré l'arrondi binaire. Ex. 61 min :
    0,80 × 61 + 7 = 55,8 mm par face ; 70 + 2 × 55,8 = 181,6 mm, affiché au dixième de mm et entré tel quel.
    """
    minimum = b6.dimensions_initiales_minimales(BOIS, t, 2, 2)[0]
    assert b6.section_initiale_suffisante(BOIS, minimum, minimum, t, 2, 2)
    if t >= 20:  # x_t = 7 mm : le minimum tombe juste au dixième de mm
        assert b6.section_initiale_suffisante(BOIS, round(minimum, 1), round(minimum, 1), t, 2, 2)


def test_piece_nominale_hauteur_exactement_egale():
    # Hauteur minimale de 38 mm « à dépasser » : 2x2 (38 mm x 38 mm) ne suffit pas, 2x3 (38 mm x 64 mm) oui
    assert b6.plus_petite_piece_nominale(0.0, 38.0) == "2x3"
