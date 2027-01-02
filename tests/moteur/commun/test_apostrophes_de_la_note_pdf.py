"""Apostrophes dans les formules de la note de calcul PDF (« largeur d'un pli », pas « d‘un pli »)."""

import io

import pytest
from pypdf import PdfReader

from moteur.commun.note_de_calcul import EnTete, produire_pdf
from moteur.commun.resultat import Etape, Resultat
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
)

GUILLEMETS = "‘’‚‛“”„"  # ce que Typst mettait à la place d'une apostrophe droite


def texte_du_pdf(resultat):
    """Texte de toute la note PDF, avec des espaces simples."""
    pdf = produire_pdf([("2-2x6", resultat)], EnTete(projet="Projet", date="2027-01-02"))
    return " ".join(" ".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages).split())


def test_largeur_d_un_pli_dans_les_formules():
    # 2-2x6 cloués (6.5.5.4) : « largeur d'un pli » est dans les formules de C_C, K_Zc et P_r d'un pli
    texte = texte_du_pdf(art_6_5_5.verifier_compression_parallele_element_compose(
        largeur_d_un_pli=38, nombre_de_plis=2, d=140, L=2438, L_selon_b=1500, L_selon_d=2438,
        f_c=11.5, E_05=6500, assemblage=art_6_5_5.CLOUS, P_f=40.0,
    ))
    assert texte.count("largeur d'un pli") >= 3
    assert not any(guillemet in texte for guillemet in GUILLEMETS)


@pytest.mark.parametrize("mots", [
    "plaque d'acier",  # 12.9.3.2
    "de l'élément attaché",  # 12.6.5
    "profondeur totale de l'entaille",  # 6.5.7
    "face étroite d'une pièce",  # A.6.5.5.3
])
def test_autres_textes_de_formules(mots):
    """Les autres textes avec une apostrophe dans les formules du moteur."""
    r = Resultat("CSA O86:19", "6.5.5", "Essai")
    r.ajouter_etape(Etape(
        article="6.5.5", description="Étape", symbole="A", formule=rf"A = b \times \text{{{mots}}}",
        substitution=r"2 \times 3", valeur=6.0,
    ))
    texte = texte_du_pdf(r)
    assert mots in texte
    assert not any(guillemet in texte for guillemet in GUILLEMETS)
