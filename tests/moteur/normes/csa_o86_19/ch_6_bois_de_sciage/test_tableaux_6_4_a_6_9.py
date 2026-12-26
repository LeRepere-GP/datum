"""
Tests des tables des tableaux 6.4 à 6.9 (résistances prévues du bois de sciage, p. 51-59).

Les valeurs attendues sont transcrites du PDF de la norme (`pdf/CSA O86-F19.pdf`), pas des CSV : chaque
valeur des six tables est comparée à la norme, avec le même ordre de lignes.
"""

import csv
import shutil

import pytest

from moteur.normes.csa_o86_19.base_de_donnees import construction, lire
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    classes,
    resistances_prevues,
)

# Groupe d'essences : (f_v, f_cp, {classe: (f_b, f_c, f_t, E, E_05)}), MPa. Dans la norme, f_v et f_cp
# sont écrits une seule fois par groupe d'essences ; la table les répète sur chaque ligne.
RESISTANCES_CLASSEES_VISUELLEMENT = {
    "tableau_6_4_solives_madriers_et_montants": {
        "Sapin de Douglas-mélèze": (1.9, 7, {
            "SS": (16.5, 19, 10.6, 12500, 8500),
            "n° 1/n° 2": (10, 14, 5.8, 11000, 7000),
            "n° 3/Stud": (4.6, 7.3, 2.1, 10000, 5500),
        }),
        "Pruche-sapin": (1.6, 4.6, {
            "SS": (16, 17.6, 9.7, 12000, 8500),
            "n° 1/n° 2": (11, 14.8, 6.2, 11000, 7500),
            "n° 3/Stud": (7, 9.2, 3.2, 10000, 6000),
        }),
        "Épinette-pin-sapin": (1.5, 5.3, {
            "SS": (16.5, 14.5, 8.6, 10500, 7500),
            "n° 1/n° 2": (11.8, 11.5, 5.5, 9500, 6500),
            "n° 3/Stud": (7, 9, 3.2, 9000, 5500),
        }),
        "Essences nordiques": (1.3, 3.5, {
            "SS": (10.6, 13, 6.2, 7500, 5500),
            "n° 1/n° 2": (7.6, 10.4, 4, 7000, 5000),
            "n° 3/Stud": (4.5, 5.2, 2, 6500, 4000),
        }),
    },
    "tableau_6_5_charpente_legere": {
        "Sapin de Douglas-mélèze": (3.2, 7, {
            "Const.": (13, 16, 6.6, 10000, 5500),
            "Stand.": (7.3, 13.1, 3.7, 9000, 5000),
        }),
        "Pruche-sapin": (2.7, 4.6, {
            "Const.": (14.3, 16.9, 7, 10000, 6000),
            "Stand.": (8, 13.9, 3.9, 9000, 5500),
        }),
        "Épinette-pin-sapin": (2.6, 5.3, {
            "Const.": (15.3, 13.1, 6.2, 9000, 5500),
            "Stand.": (8.6, 10.8, 3.5, 8000, 5000),
        }),
        "Essences nordiques": (2.2, 3.5, {
            "Const.": (9.9, 11.9, 4.5, 6500, 4000),
            "Stand.": (5.5, 9.8, 2.5, 6000, 3500),
        }),
    },
    "tableau_6_6_poutres_et_longerons": {
        "Sapin de Douglas-mélèze": (1.5, 7, {
            "SS": (19.5, 13.2, 10, 12000, 8000),
            "n° 1": (15.8, 11, 7, 12000, 8000),
            "n° 2": (9, 7.2, 3.3, 9500, 6000),
        }),
        "Pruche-sapin": (1.2, 4.6, {
            "SS": (16.8, 13, 7.4, 11500, 8000),
            "n° 1": (14.4, 12.4, 6.3, 11000, 7500),
            "n° 2": (14.4, 12.4, 6.3, 11000, 7500),
        }),
        "Épinette-pin-sapin": (1.2, 5.3, {
            "SS": (13.6, 9.5, 7, 8500, 6000),
            "n° 1": (11, 7.9, 4.9, 8500, 6000),
            "n° 2": (6.3, 5.2, 2.3, 6500, 4500),
        }),
        "Essences nordiques": (1, 3.5, {
            "SS": (12.8, 7.2, 6.5, 8000, 5500),
            "n° 1": (10.8, 6, 4.6, 8000, 5500),
            "n° 2": (5.9, 3.9, 2.2, 6000, 4000),
        }),
    },
    "tableau_6_7_poteaux_et_bois_carres": {
        "Sapin de Douglas-mélèze": (1.5, 7, {
            "SS": (18.3, 13.8, 10.7, 12000, 8000),
            "n° 1": (13.8, 12.2, 8.1, 10500, 6500),
            "n° 2": (6, 7.5, 3.8, 9500, 6000),
        }),
        "Pruche-sapin": (1.2, 4.6, {
            "SS": (13.6, 11.3, 7.9, 10000, 7000),
            "n° 1": (10.2, 10, 6, 9000, 6000),
            "n° 2": (4.5, 6.1, 2.8, 8000, 5500),
        }),
        "Épinette-pin-sapin": (1.2, 5.3, {
            "SS": (12.7, 9.9, 7.4, 8500, 6000),
            "n° 1": (9.6, 8.7, 5.6, 7500, 5000),
            "n° 2": (4.2, 5.4, 2.6, 6500, 4500),
        }),
        "Essences nordiques": (1, 3.5, {
            "SS": (12, 7.5, 7, 8000, 5500),
            "n° 1": (9, 6.7, 5.3, 7000, 5000),
            "n° 2": (3.9, 4.1, 2.5, 6000, 4000),
        }),
    },
}

# Classe : (f_b, E, f_t 64 à 184 mm, f_t > 184 mm, f_c, f_cp), MPa. None : « — » dans la norme.
TABLEAU_6_8 = {
    "1200Fb-1,2E": (17.4, 8300, 6.7, None, 15.1, 5.3),
    "1350Fb-1,3E": (19.5, 9000, 8.4, None, 16.9, 5.3),
    "1450Fb-1,3E": (21, 9000, 9, None, 17.3, 5.3),
    "1500Fb-1,4E": (21.7, 9700, 10.1, None, 17.5, 5.3),
    "1650Fb-1,5E": (23.9, 10300, 11.4, None, 18.1, 5.3),
    "1800Fb-1,6E": (26.1, 11000, 13.2, None, 18.7, 5.3),
    "1950Fb-1,7E": (28.2, 11700, 15.4, None, 19.3, 5.3),
    "2100Fb-1,8E": (30.4, 12400, 17.7, None, 19.9, 6.5),
    "2250Fb-1,9E": (32.6, 13100, 19.6, None, 20.5, 6.5),
    "2400Fb-2,0E": (34.7, 13800, 21.6, None, 21.1, 6.5),
    "2550Fb-2,1E": (36.9, 14500, 23, None, 21.7, 6.5),
    "2700Fb-2,2E": (39.1, 15200, 24.1, None, 22.3, 6.5),
    "2850Fb-2,3E": (41.3, 15900, 25.8, None, 22.9, 6.5),
    "3000Fb-2,4E": (43.4, 16500, 26.9, None, 23.5, 6.5),
    "1400Fb-1,2E": (20.3, 8300, 9, 9, 17.1, 5.3),
    "1600Fb-1,4E": (23.2, 9700, 10.7, 10.7, 17.9, 5.3),
    "1650Fb-1,3E": (23.9, 9000, 11.4, 11.4, 18.1, 5.3),
    "1800Fb-1,5E": (26.1, 10300, 14.6, 14.6, 18.7, 5.3),
    "2000Fb-1,6E": (29, 11000, 14.6, 14.6, 19.5, 5.3),
    "2250Fb-1,7E": (32.6, 11700, 19.6, 19.6, 20.5, 5.3),
    "2250Fb-1,8E": (32.6, 12400, 19.6, 19.6, 20.5, 6.5),
    "2400Fb-1,8E": (34.7, 12400, 21.6, 21.6, 21.1, 6.5),
}

# Classe : (f_b, E, f_t, f_c, f_cp), MPa
TABLEAU_6_9 = {
    "M-10": (20.3, 8300, 9, 17.1, 5.3),
    "M-11": (22.4, 10300, 9.5, 17.7, 5.3),
    "M-12": (23.2, 11000, 9.5, 17.9, 5.3),
    "M-13": (23.2, 9700, 10.7, 17.9, 5.3),
    "M-14": (26.1, 11700, 11.2, 18.7, 5.3),
    "M-15": (26.1, 10300, 12.3, 18.7, 5.3),
    "M-18": (29, 12400, 13.5, 19.5, 6.5),
    "M-19": (29, 11000, 14.6, 19.5, 5.3),
    "M-21": (33.3, 13100, 15.7, 20.7, 6.5),
    "M-22": (34, 11700, 16.8, 20.9, 5.3),
    "M-23": (34.7, 12400, 21.3, 21.1, 6.5),
    "M-24": (39.1, 13100, 20.2, 22.3, 6.5),
    "M-25": (39.8, 15200, 22.4, 22.5, 6.5),
    "M-26": (40.6, 13800, 20.2, 22.7, 6.5),
}


@pytest.mark.parametrize("table", RESISTANCES_CLASSEES_VISUELLEMENT)
def test_tableaux_6_4_a_6_7_valeurs_de_la_norme(table):
    attendu = [
        (groupe, classe, f_b, f_v, f_c, f_cp, f_t, E, E_05)
        for groupe, (f_v, f_cp, lignes) in RESISTANCES_CLASSEES_VISUELLEMENT[table].items()
        for classe, (f_b, f_c, f_t, E, E_05) in lignes.items()
    ]
    # [:-1] : la dernière colonne est la reference
    assert [tuple(ligne)[:-1] for ligne in lire(f"SELECT * FROM {table} ORDER BY rowid")] == attendu


@pytest.mark.parametrize("table, tableau", [
    ("tableau_6_8_bois_msr", TABLEAU_6_8),
    ("tableau_6_9_bois_mel", TABLEAU_6_9),
])
def test_tableaux_6_8_et_6_9_valeurs_de_la_norme(table, tableau):
    attendu = [(classe, *valeurs) for classe, valeurs in tableau.items()]
    assert [tuple(ligne)[:-1] for ligne in lire(f"SELECT * FROM {table} ORDER BY rowid")] == attendu


def test_groupes_msr():
    # Courantes : A.6.2.1.2 (p. 302). Rares : deuxième partie du tableau 6.8 (après la phrase sur
    # l'homologation). Normales : les 10 autres classes de la première partie.
    assert classes("MSR", "courant") == ["1650-1.5", "1800-1.6", "2100-1.8", "2400-2.0"]
    assert classes("MSR", "rare") == [
        "1400-1.2", "1600-1.4", "1650-1.3", "1800-1.5", "2000-1.6", "2250-1.7", "2250-1.8", "2400-1.8"]
    assert classes("MSR", "normal") == [
        "1200-1.2", "1350-1.3", "1450-1.3", "1500-1.4", "1950-1.7", "2250-1.9", "2550-2.1", "2700-2.2",
        "2850-2.3", "3000-2.4"]
    assert classes("MSR", "spf") == []


def test_groupe_mel():
    assert classes("MEL", "normal") == [f"m-{n}" for n in (10, 11, 12, 13, 14, 15, 18, 19, 21, 22, 23, 24,
                                                           25, 26)]
    assert classes("MEL", "courant") == []


def test_msr_et_mel_f_v_et_E_05():
    # f_v : tableau 6.4, É-P-S = 1,5 MPa (6.3.2). E_05 (6.5.5.2.5) :
    # MSR 2400Fb-2,0E : 0,82 x 13 800 MPa = 11 316 MPa ; MEL M-10 : 0,75 x 8300 MPa = 6225 MPa.
    msr = resistances_prevues("MSR", "courant", "2400-2.0")
    mel = resistances_prevues("MEL", "normal", "m-10")
    assert (msr.f_v, msr.E_05) == (1.5, 11316)
    assert (mel.f_v, mel.E_05) == (1.5, 6225)


def test_classes_retourne_une_nouvelle_liste():
    # Les codes sont gardés en mémoire : modifier la liste reçue ne doit rien changer au prochain appel.
    classes("Light", "spf").clear()
    assert classes("Light", "spf") == ["cst", "std"]


@pytest.mark.parametrize("classe, groupe", [
    ("1650-1.5", "rare"),  # classe courante demandée dans le mauvais groupe
    ("m-10", "courant"),  # classe MEL dans le MSR
])
def test_classe_msr_introuvable(classe, groupe):
    with pytest.raises(ValueError, match="introuvable"):
        resistances_prevues("MSR", groupe, classe)


@pytest.mark.parametrize("table, colonne, valeur, message", [
    ("tableau_6_4_solives_madriers_et_montants", "f_b_MPa", "0", "CHECK"),
    ("tableau_6_4_solives_madriers_et_montants", "groupe_d_essences", "Épinette", "CHECK"),
    ("tableau_6_5_charpente_legere", "classe", "SS", "CHECK"),  # SS n'est pas au tableau 6.5
    ("tableau_6_8_bois_msr", "f_t_plus_de_184_mm_MPa", "-9", "CHECK"),
    ("tableau_6_9_bois_mel", "classe", "M-11", "UNIQUE"),  # M-11 en double
])
def test_ligne_invalide_refusee(tmp_path, monkeypatch, table, colonne, valeur, message):
    # Contraintes de structure.sql : une erreur de saisie dans le CSV arrête la construction de la base.
    dossier = tmp_path / "tableaux"
    shutil.copytree(construction.DOSSIER_DES_TABLEAUX, dossier)
    fichier = dossier / f"{table}.csv"
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        lignes = list(csv.reader(flux, delimiter=";"))
    lignes[1][lignes[0].index(colonne)] = valeur
    with fichier.open("w", encoding="utf-8-sig", newline="") as flux:
        csv.writer(flux, delimiter=";").writerows(lignes)
    monkeypatch.setattr(construction, "DOSSIER_DES_TABLEAUX", dossier)
    with pytest.raises(construction.ErreurDeTableau, match=message):
        construction.construire(tmp_path / "essai.db")
