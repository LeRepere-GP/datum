"""
CSA O86:19: Règles de calcul des charpentes en bois.

6 Bois de sciage..
----------------------------------------------------

6.2 Matériaux.

6.3 Résistances prévues et modules d'élasticité : dans le nouveau moteur
    (moteur/normes/csa_o86_19/ch_6_bois_de_sciage/art_6_3_resistances_prevues_et_modules_d_elasticite.py).

6.4 Coefficients de correction.

    6.4.1 Coefficient de durée d'application de la charge, Kd.

    6.4.2 Coefficient de conditions d'utilisation, Ks.

    6.4.3 Coefficient de traitement, Kt.

    6.4.4 Coefficient de système, Kh.

    6.4.5 Coefficient de dimensions, Kz.

6.5 Calcul des résistances (6.5.3 à 6.5.9) : dans le nouveau moteur
    (moteur/normes/csa_o86_19/ch_6_bois_de_sciage/art_6_5_calcul_des_resistances/). 6.5.10 à 6.5.12
    (platelage, fondations permanentes en bois, fermes) ne sont pas encore codés.

Il ne reste ici que modification_factors (6.4), en attendant que la page Bois de sciage appelle
directement art_6_4_coefficients_de_correction (étape 7, ARCHITECTURE.md, section 14).

____________________________________________________________________________________________________

    auteur: GabPoulin
    email: poulin33@me.com

"""

# IMPORTS
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import (
    art_6_4_coefficients_de_correction as _art_6_4,
)
import general_design


# 6.3 Résistances prévues : la classe SawnLumberStrengths (SQLAlchemy) et specified_strengths sont
# retirées (étape 7). La page Bois de sciage appelle directement le nouveau moteur
# (art_6_3_resistances_prevues_et_modules_d_elasticite : classes, resistances_prevues).


# CODE
def modification_factors(
    width: int,
    depth: int,
    prop: str,
    duration: str,
    category: str,
    wet_service: bool = False,
    treated: bool = False,
    incised: bool = False,
    _2ft_spacing: bool = False,
    connected_subfloor: bool = False,
    built_up_beam: bool = False,
    loads: dict | None = None,
) -> tuple[float, float, float, float, float]:
    """
    6.4 Coefficients de correction. Déplacé dans le nouveau moteur
    (art_6_4_coefficients_de_correction : K_S, K_T, K_H, K_Z). K_D reste dans general_design (5.3.2).

    Args:
        prop (str): "flex", "cis_f", "cis_v", "comp_para", "comp_perp", "trac" ou "moe".
        loads (dict | None, optional): Charges spécifiées pour K_D selon 5.3.2.2 (clés « dead » = P_L,
            « live » = L, « snow » = S ; même unité). None : K_D du tableau 5.1. Default to None.

    Returns:
        tuple: Kd, Ks, Kt, Kh, Kz. Comportement conservé pour l'interface : Kz = 1 en compression
        (K_Zc et K_Zcp sont calculés à 6.5.5 et 6.5.6) et Kz du cisaillement par fissuration = Kz de la
        flexion.
    """
    propriete = _PROPRIETES_6_4[prop]
    face_etroite = min(width, depth)

    kd = general_design.load_duration(duration, **(loads or {}))
    ks = _art_6_4.K_S(propriete, wet_service, face_etroite)
    kt = _art_6_4.K_T(propriete, treated, incised, face_etroite, wet_service)
    cas = _art_6_4.cas_de_systeme(_2ft_spacing, connected_subfloor, built_up_beam)
    kh = _art_6_4.K_H(propriete, cas, msr=category == "MSR")
    if propriete in (_art_6_4.COMPRESSION_PARALLELE, _art_6_4.COMPRESSION_PERPENDICULAIRE):
        kz = 1
    elif propriete == _art_6_4.CISAILLEMENT_PAR_FISSURATION:
        kz = _art_6_4.K_Z(_art_6_4.FLEXION, width, depth, category)
    else:
        kz = _art_6_4.K_Z(propriete, width, depth, category)

    return kd, ks, kt, kh, kz


_PROPRIETES_6_4 = {
    "flex": _art_6_4.FLEXION,
    "cis_f": _art_6_4.CISAILLEMENT_PAR_FISSURATION,
    "cis_v": _art_6_4.CISAILLEMENT_LONGITUDINAL,
    "comp_para": _art_6_4.COMPRESSION_PARALLELE,
    "comp_perp": _art_6_4.COMPRESSION_PERPENDICULAIRE,
    "trac": _art_6_4.TRACTION_PARALLELE,
    "moe": _art_6_4.MODULE_D_ELASTICITE,
}


# 6.5 Calcul des résistances (6.5.3 à 6.5.9) : les onglets de la page Bois de sciage appellent
# directement le nouveau moteur (étape 7, ARCHITECTURE.md, section 14). Les anciennes fonctions
# (classe Resistances, comp_angle, combined_bending_axial) et les ébauches vides de 6.5.10 à 6.5.12
# (decking, foundations, truss), que plus rien n'appelait, sont retirées.


# TESTS
def _tests():
    """
    Tests pour les calculs de bois de sciage.

    """
    # Tests de specified_strengths déplacés dans test_art_6_3 (nouveau moteur).

    # Test modification_factors
    test_modification_factors = modification_factors(
        width=38,
        depth=140,
        prop="flex",
        duration="continue",
        category="Lumber",
        wet_service=True,
        treated=True,
        incised=True,
        _2ft_spacing=True,
        connected_subfloor=True,
        built_up_beam=True,
    )
    # KH = 1,1 : élément composé -> colonne « Poutres composées » même au cas 2 (6.4.4.2, 6.4.4.3,
    # issue #7). Ce test attendait 1,4 avant la correction.
    expected_result = (0.65, 0.84, 0.85, 1.1, 1.4)
    assert (
        test_modification_factors == expected_result
    ), f"modification_factors -> FAILED\n {expected_result = }\n {test_modification_factors = }"

    # Test modification_factors (2)
    test_modification_factors_2 = modification_factors(
        width=150,
        depth=150,
        prop="flex",
        duration="normale",
        category="MSR",
        wet_service=True,
        treated=True,
        incised=False,
        _2ft_spacing=False,
        connected_subfloor=False,
        built_up_beam=False,
    )
    expected_result = (1, 1, 1, 1, 1)
    assert (
        test_modification_factors_2 == expected_result
    ), f"modification_factors_2 -> FAILED\n {expected_result = }\n {test_modification_factors_2 = }"

    # Test modification_factors : KZ selon la catégorie (6.4.5.2, 6.4.5.3, tableau 6.13)
    # 2x6 (38 x 140) : tableau 6.13, grande face 140, face étroite 38 à 64 -> KZb = KZv = 1,4
    for category, prop, expected_kz in (
        ("Lumber", "flex", 1.4),
        ("Lumber", "cis_v", 1.4),
        ("MSR", "cis_v", 1.4),  # 6.4.5.3 : KZv selon le tableau 6.13
        ("MEL", "cis_v", 1.4),  # 6.4.5.3 : KZv selon le tableau 6.13
        ("MSR", "flex", 1),  # 6.4.5.3 : KZ = 1,00
        ("MEL", "flex", 1),
        ("MSR", "trac", 1),
        ("MEL", "cis_f", 1),
        ("Light", "cis_v", 1),  # 6.4.5.2 : KZ = 1,00
        ("Light", "flex", 1),
    ):
        kz_test = modification_factors(38, 140, prop, "normale", category)[4]
        assert (
            kz_test == expected_kz
        ), f"modification_factors KZ ({category}, {prop}) -> FAILED {kz_test = } {expected_kz = }"
    # 2x10 (38 x 235) MSR : tableau 6.13, grande face 235 à 241, face étroite 38 à 64 -> KZv = 1,1
    kz_test = modification_factors(38, 235, "cis_v", "normale", "MSR")[4]
    assert kz_test == 1.1, f"modification_factors KZv MSR 2x10 -> FAILED {kz_test = }"

    # Test modification_factors : KH selon le tableau 6.12 (6.4.4.1 à 6.4.4.3, issue #7)
    # (catégorie, 3 éléments <= 610 mm, revêtement, composé, propriété, KH attendu)
    kh_cases = [
        ("Lumber", False, False, False, "flex", 1),
        ("Lumber", True, False, False, "flex", 1.1),  # cas 1
        ("Lumber", True, False, False, "trac", 1.1),  # cas 1
        ("Lumber", True, True, False, "flex", 1.4),  # cas 2, classé visuellement
        ("Lumber", True, True, False, "comp_para", 1.1),
        ("MSR", True, True, False, "flex", 1.2),  # cas 2, MSR
        ("MSR", True, False, False, "flex", 1.1),  # cas 1 (la colonne MSR est au cas 2)
        ("Lumber", True, True, False, "trac", 1),  # cas 2 : « — » au tableau -> 1,00
        ("MSR", True, True, False, "trac", 1),  # cas 2 : « — » au tableau -> 1,00
        ("Lumber", False, False, True, "flex", 1.1),  # poutre composée seule
        ("Lumber", True, False, True, "flex", 1.1),  # composée + cas 1 -> poutres composées
        ("Lumber", True, False, True, "comp_para", 1),  # composée + cas 1 -> 1,00 (et non 1,10)
        ("Lumber", True, False, True, "trac", 1),  # composée + cas 1 -> 1,00 (et non 1,10)
        ("Lumber", True, True, True, "flex", 1.1),  # composée + cas 2 -> 1,10 (et non 1,40)
        ("Lumber", True, True, True, "cis_v", 1.1),  # composée + cas 2 -> 1,10 (et non 1,40)
        ("MSR", True, True, True, "flex", 1.1),  # MSR composé + cas 2 -> 1,10 (et non 1,20)
    ]
    for category, spacing, sheathing, built_up, prop, expected_kh in kh_cases:
        kh_test = modification_factors(
            38, 140, prop, "normale", category,
            _2ft_spacing=spacing, connected_subfloor=sheathing, built_up_beam=built_up,
        )[3]
        assert kh_test == expected_kh, (
            f"modification_factors KH {category, spacing, sheathing, built_up, prop} -> FAILED "
            f"{kh_test = } {expected_kh = }"
        )

    # Tests de Resistances (6.5.3, 6.5.4, 6.5.5, 6.5.6, 6.5.8), comp_angle (6.5.7) et
    # combined_bending_axial (6.5.9) : fonctions retirées ; les cas vérifiables à la main sont déplacés
    # dans les tests du nouveau moteur (tests/moteur/.../art_6_5_calcul_des_resistances/).
    # Tests 6.5.5 : déplacés dans tests/moteur/.../test_art_6_5_5_resistance_a_la_compression_parallele_au_fil.py

    print("All tests passed.")


# RUN FILE
if __name__ == "__main__":
    _tests()


# END
