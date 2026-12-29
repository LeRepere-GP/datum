"""Tests de 6.3 Résistances prévues (CSA O86:19, tableaux 6.4 à 6.8, p. 51-57). Valeurs des tableaux."""

import pytest

from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    ResistancesPrevues,
    classes,
    coefficients_charges_sur_grande_face,
    flexion_sur_la_grande_face,
    f_cp_des_tableaux_6_8_et_6_9_permis,
    largeur_des_tableaux_6_8_et_6_9,
    resistances_prevues,
    source_de_f_cp,
    source_de_f_v,
)


def test_tableau_6_4_spf_n1_n2():
    # É-P-S n° 1/n° 2 : fb 11.8 MPa, fv 1.5 MPa, fc 11.5 MPa, fcp 5.3 MPa, ft 5.5 MPa,
    # E 9500 MPa, E05 6500 MPa
    assert resistances_prevues("Lumber", "spf", "n1-n2") == ResistancesPrevues(
        11.8, 1.5, 11.5, 5.3, 5.5, 9500, 6500
    )


def test_tableau_6_4_df_ss():
    # D.Fir-L SS : fb 16.5 MPa, fv 1.9 MPa (commun aux classes), fc 19.0 MPa, fcp 7.0 MPa,
    # ft 10.6 MPa, E 12 500 MPa, E05 8500 MPa
    assert resistances_prevues("Lumber", "df", "ss") == ResistancesPrevues(
        16.5, 1.9, 19.0, 7.0, 10.6, 12500, 8500
    )


def test_tableau_6_5_spf_construction():
    # É-P-S Const. : fb 15.3 MPa, fv 2.6 MPa, fc 13.1 MPa, fcp 5.3 MPa, ft 6.2 MPa,
    # E 9000 MPa, E05 5500 MPa
    assert resistances_prevues("Light", "spf", "cst") == ResistancesPrevues(
        15.3, 2.6, 13.1, 5.3, 6.2, 9000, 5500
    )


def test_tableau_6_6_df_ss():
    # D.Fir-L SS : fb 19.5 MPa, fv 1.5 MPa, fc 13.2 MPa, fcp 7.0 MPa, ft 10.0 MPa,
    # E 12 000 MPa, E05 8000 MPa
    assert resistances_prevues("Beam", "df", "ss") == ResistancesPrevues(
        19.5, 1.5, 13.2, 7.0, 10.0, 12000, 8000
    )


def test_coefficients_charges_sur_grande_face():
    assert coefficients_charges_sur_grande_face("ss") == (0.88, 1.0)
    assert coefficients_charges_sur_grande_face("n1") == (0.77, 0.9)
    assert coefficients_charges_sur_grande_face("n2") == (0.77, 0.9)


def test_flexion_sur_la_grande_face():
    """Tableau 6.6, note * (p. 53) : face chargée = b en flexion normale, d à plat ; mm."""
    assert not flexion_sur_la_grande_face(140, 286)  # 6x12 sur chant : charge sur la face de 140 mm
    assert flexion_sur_la_grande_face(140, 286, a_plat=True)  # 6x12 à plat : face de 286 mm
    assert flexion_sur_la_grande_face(286, 140)  # 12x6 : face de 286 mm
    assert not flexion_sur_la_grande_face(286, 140, a_plat=True)  # 12x6 fléchi sur sa face de 140 mm
    assert not flexion_sur_la_grande_face(457, 457)  # section carrée
    assert flexion_sur_la_grande_face(457, 457, a_plat=True)  # carrée à plat : choix prudent


def test_tableau_6_6_grande_face_ss():
    r = resistances_prevues("Beam", "df", "ss", charges_sur_grande_face=True)
    assert r.f_b == pytest.approx(17.16)  # 19.5 MPa x 0.88 = 17.16 MPa
    assert (r.E, r.E_05) == (12000, 8000)  # x 1.00
    assert (r.f_v, r.f_c, r.f_cp, r.f_t) == (1.5, 13.2, 7.0, 10.0)  # inchangées


def test_tableau_6_6_grande_face_n1():
    r = resistances_prevues("Beam", "spf", "n1", charges_sur_grande_face=True)
    assert r.f_b == pytest.approx(8.47)  # 11.0 MPa x 0.77 = 8.47 MPa
    assert r.E == pytest.approx(7650)  # 8500 MPa x 0.90 = 7650 MPa
    assert r.E_05 == pytest.approx(5400)  # 6000 MPa x 0.90 = 5400 MPa


def test_tableau_6_6_grande_face_spf_ss():
    # Cas déplacé de l'ancien sawn_lumber._tests() (specified_strengths, retirée à l'étape 7)
    r = resistances_prevues("Beam", "spf", "ss", charges_sur_grande_face=True)
    assert r.f_b == pytest.approx(11.968)  # 13.6 MPa x 0.88 = 11.968 MPa
    assert (r.E, r.E_05) == (8500, 6000)  # x 1.00 pour la classe « structure choisie »
    assert (r.f_v, r.f_c, r.f_cp, r.f_t) == (1.2, 9.5, 5.3, 7.0)  # MPa, inchangées


def test_grande_face_sans_effet_hors_poutres():
    # Le coefficient du tableau 6.6 ne s'applique qu'aux poutres et longerons
    assert resistances_prevues("Lumber", "spf", "ss", charges_sur_grande_face=True) == (
        resistances_prevues("Lumber", "spf", "ss")
    )
    assert resistances_prevues("Post", "df", "n1", charges_sur_grande_face=True) == (
        resistances_prevues("Post", "df", "n1")
    )


def test_tableau_6_8_msr_1500():
    # 1500Fb-1.4E : fb 21.7 MPa, E 9700 MPa, ft 10.1 MPa, fc 17.5 MPa, fcp 5.3 MPa
    r = resistances_prevues("MSR", "normal", "1500-1.4")
    assert (r.f_b, r.E, r.f_t, r.f_c, r.f_cp) == (21.7, 9700, 10.1, 17.5, 5.3)
    assert r.E_05 == pytest.approx(0.82 * 9700)  # 0.82 x 9700 MPa = 7954 MPa


# --- MSR et MEL : f_v et f_cp selon le groupe d'essences (6.3.2, p. 50 ; notes des p. 58 et 59)
# f_v, tableau 6.4 (p. 51) : D Fir-L 1.9 MPa, Hem-Fir 1.6 MPa, É-P-S 1.5 MPa, essences nordiques 1.3 MPa.
# f_cp, tableau 6.4 : D Fir-L 7.0 MPa, Hem-Fir 4.6 MPa, essences nordiques 3.5 MPa.
@pytest.mark.parametrize(
    "categorie, groupe, classe, essence, f_v, f_cp",
    [
        # É-P-S, toutes les classes : f_cp du tableau 6.8 ou 6.9 (p. 57 à 59)
        ("MSR", "normal", "1200-1.2", "spf", 1.5, 5.3),
        ("MSR", "courant", "2400-2.0", "spf", 1.5, 6.5),
        ("MEL", "normal", "m-18", "spf", 1.5, 6.5),
        # Pruche-sapin : E = 9700 MPa et 9000 MPa < 10 300 MPa -> tableau 6.4
        ("MSR", "normal", "1500-1.4", "hf", 1.6, 4.6),
        ("MEL", "normal", "m-13", "hf", 1.6, 4.6),
        ("MSR", "rare", "1650-1.3", "hf", 1.6, 4.6),
        # Pruche-sapin : E = 10 300 MPa exactement (« ou plus ») et au-dessus -> tableau 6.8 ou 6.9
        ("MSR", "courant", "1650-1.5", "hf", 1.6, 5.3),
        ("MEL", "normal", "m-11", "hf", 1.6, 5.3),
        ("MSR", "courant", "2100-1.8", "hf", 1.6, 6.5),
        # Autres essences : tableau 6.4, même pour une classe E élevée
        ("MSR", "courant", "2400-2.0", "df", 1.9, 7.0),
        ("MEL", "normal", "m-10", "df", 1.9, 7.0),
        ("MSR", "courant", "1650-1.5", "ns", 1.3, 3.5),
        ("MSR", "courant", "2400-2.0", "ns", 1.3, 3.5),
        ("MEL", "normal", "m-26", "ns", 1.3, 3.5),
    ],
)
def test_msr_et_mel_f_v_et_f_cp_selon_l_essence(categorie, groupe, classe, essence, f_v, f_cp):
    r = resistances_prevues(categorie, groupe, classe, groupe_d_essences=essence)
    assert (r.f_v, r.f_cp) == (f_v, f_cp)  # MPa
    # Les autres résistances ne dépendent pas de l'essence : celles de la classe, comme l'É-P-S
    spf = resistances_prevues(categorie, groupe, classe)  # É-P-S par défaut
    assert (r.f_b, r.f_c, r.f_t, r.E, r.E_05) == (spf.f_b, spf.f_c, spf.f_t, spf.E, spf.E_05)


def test_f_cp_permis_au_seuil_du_pruche_sapin():
    # Note † : pruche-sapin « avec une classe E de 10 300 MPa ou plus »
    assert not f_cp_des_tableaux_6_8_et_6_9_permis("hf", 10_299)
    assert f_cp_des_tableaux_6_8_et_6_9_permis("hf", 10_300)


@pytest.mark.parametrize("essence", ["courant", "S-P-F", ""])
def test_msr_groupe_d_essences_inconnu(essence):
    with pytest.raises(ValueError, match="Groupe d'essences inconnu"):
        resistances_prevues("MSR", "courant", "1650-1.5", groupe_d_essences=essence)


def test_groupe_d_essences_sans_objet_pour_le_bois_classe_visuellement():
    # Tableaux 6.4 à 6.7 : l'essence est déjà choisie, le paramètre du MSR et du MEL ne change rien
    assert resistances_prevues("Lumber", "ns", "ss", groupe_d_essences="df") == (
        resistances_prevues("Lumber", "ns", "ss")
    )


def test_sources_de_f_v_et_de_f_cp():
    assert source_de_f_v("Light", "hf") == source_de_f_cp("Light", 9000, "hf") == "Tableau 6.5"
    assert source_de_f_v("MSR", "ns") == "Tableau 6.4 (Essences nordiques)"
    assert source_de_f_cp("MSR", 8300) == "Tableau 6.8 (Épinette-pin-sapin)"
    assert source_de_f_cp("MEL", 10_300, "hf") == "Tableau 6.9 (Pruche-sapin)"
    assert source_de_f_cp("MEL", 9700, "hf") == "Tableau 6.4 (Pruche-sapin)"


def test_classes():
    assert classes("Lumber", "spf") == ["ss", "n1-n2", "n3-stud"]
    assert classes("Light", "df") == ["cst", "std"]
    assert classes("Beam", "hf") == ["ss", "n1", "n2"]
    assert classes("Post", "ns") == ["ss", "n1", "n2"]
    assert classes("Beam", "inconnu") == []


def test_classe_introuvable():
    with pytest.raises(ValueError, match="introuvable"):
        resistances_prevues("Lumber", "spf", "n1")  # au tableau 6.4 : n1-n2, pas n1


def test_tableau_des_resistances():
    from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
        tableau_des_resistances,
    )

    attendus = {"Lumber": "6.4", "Light": "6.5", "Beam": "6.6", "Post": "6.7", "MSR": "6.8", "MEL": "6.9"}
    for categorie, tableau in attendus.items():
        assert tableau_des_resistances(categorie) == f"Tableau {tableau}"
    with pytest.raises(ValueError, match="inconnue"):
        tableau_des_resistances("Autre")


def test_largeur_des_tableaux_6_8_et_6_9():
    """Titre des tableaux 6.8 et 6.9 : 38 mm de largeur, toutes hauteurs ; au mm près."""
    assert largeur_des_tableaux_6_8_et_6_9(38, 286)
    assert largeur_des_tableaux_6_8_et_6_9(38.1, 140)  # « 1.5 po »
    assert largeur_des_tableaux_6_8_et_6_9(140, 38)  # à plat
    assert not largeur_des_tableaux_6_8_et_6_9(39, 140)
    assert not largeur_des_tableaux_6_8_et_6_9(184, 184)
