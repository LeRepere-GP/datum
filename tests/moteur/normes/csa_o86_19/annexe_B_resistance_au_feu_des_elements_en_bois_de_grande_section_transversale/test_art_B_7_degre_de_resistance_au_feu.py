"""B.1.3 et B.7 (CSA O86:19, p. 344 et 351) : plus longue durée d'exposition permise."""

import pytest

from moteur.commun.resultat import Resultat
from moteur.commun.resume import resume, texte_de_la_duree
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_7_degre_de_resistance_au_feu as B7,
)


def _verifier(resistance, charge=10.0, refus=None):
    """Vérification fictive : résistance (kN) donnée par une fonction de la durée ; refus à partir d'une durée."""
    def a_la_duree(t):
        if refus is not None and t >= refus:
            raise ValueError("section effective trop petite")
        r = Resultat("CSA O86:19", "B.6.3", "Essai")
        if charge is not None:
            r.verification = B7.verifier_degre_de_resistance_au_feu(charge, resistance(t), "M_r", "kN·m", "moment")
        return r
    return a_la_duree


def test_resistance_strictement_superieure():
    """40 - 0.5 t : 10.5 kN·m à 59 min ; à 60 min, 10.0 = 10.0 : à égalité, pas attribué (« greater than »)."""
    degre = B7.degre_de_resistance_au_feu(_verifier(lambda t: 40 - 0.5 * t))
    assert degre.duree == 59 == degre.trace.duree_de_resistance_au_feu
    assert degre.trace.verification.resistance == 10.5


def test_s_arrete_au_premier_echec():
    """Une résistance qui remonterait après un échec ne donne jamais une durée plus longue."""
    degre = B7.degre_de_resistance_au_feu(_verifier(lambda t: 5 if t == 30 else 20))
    assert degre.duree == 29


def test_refus_du_moteur():
    degre = B7.degre_de_resistance_au_feu(_verifier(lambda t: 20, refus=46))
    assert (degre.duree, degre.limite) == (45, "section effective trop petite")
    assert any("45 min" in note for note in degre.trace.notes)


def test_aucune_duree_et_duree_maximale():
    degre = B7.degre_de_resistance_au_feu(_verifier(lambda t: 1))
    assert degre.duree == 0 and resume([("P-1", degre.trace)])[0].respecte is False  # échec gardé pour le résumé
    assert B7.degre_de_resistance_au_feu(_verifier(lambda t: 20, refus=1)).trace is None
    assert B7.degre_de_resistance_au_feu(_verifier(lambda t: 20)).duree == B7.DUREE_MAXIMALE_CHERCHEE == 240


def test_charge_requise():
    with pytest.raises(ValueError, match="charge est requise"):
        B7.degre_de_resistance_au_feu(_verifier(lambda t: 20, charge=None))


def test_texte_et_resume():
    assert [texte_de_la_duree(t) for t in (0, 45, 60, 72, 240)] == ["0 min", "45 min", "1 h", "1 h 12 min", "4 h"]
    trace = B7.degre_de_resistance_au_feu(_verifier(lambda t: 82 - t)).trace  # 11 > 10 à 71 min ; 10 = 10 à 72 min
    ligne, = resume([("P-1", trace)])
    assert (ligne.statut, ligne.ratio, ligne.respecte, ligne.gouverne) == ("1 h 11 min", None, None, False)
