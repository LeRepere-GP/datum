"""Nombre d'attaches proposé, commun aux boulons et aux tire-fond : deux vérifications à la fois."""

from moteur.commun.disposition_proposee import disposition_proposee
from moteur.commun.resultat import Resultat
from moteur.normes.csa_o86_19.ch_5_conception_generale.art_5_1_calculs_aux_etats_limites import (
    verifier_etat_limite_ultime,
)


def _trace(charge, resistance):
    r = Resultat("", "", "")
    if charge is not None:
        r.verification = verifier_etat_limite_ultime(charge, resistance, "N_f", "N_r", "kN", "force")
    return r


def _verifier(laterale, arrachement, maximum_par_file=8):
    """2 kN par attache en latéral et 1 kN à l'arrachement."""
    def verifier(n_c, n_R):
        if n_c > maximum_par_file:
            raise ValueError("trop d'attaches par file")
        return _trace(laterale, 2 * n_c * n_R), _trace(arrachement, n_c * n_R)
    return verifier


def test_la_charge_la_plus_exigeante_decide():
    n_c, n_R, _ = disposition_proposee(_verifier(6, 2), True)  # 6 / 2 = 3 attaches ; 2 / 1 = 2 attaches
    assert n_c * n_R == 3
    n_c, n_R, _ = disposition_proposee(_verifier(6, 5), True)  # 5 / 1 = 5 attaches, ratio = 1.00 accepté
    assert n_c * n_R == 5


def test_une_trace_sans_charge_ne_compte_pas():
    n_c, n_R, _ = disposition_proposee(_verifier(None, 4), True)
    assert n_c * n_R == 4


def test_nombres_choisis_et_dispositions_refusees():
    assert disposition_proposee(_verifier(None, None), False)[:2] == (2, 2)
    assert disposition_proposee(_verifier(None, None, 1), False)[:2] == (1, 2)
    assert disposition_proposee(_verifier(6, None), True, None, 3)[:2] == (1, 3)
    assert disposition_proposee(_verifier(6, None, 1), True, 2) is None


def test_aucune_ne_suffit_la_plus_resistante():
    n_c, n_R, traces = disposition_proposee(_verifier(1000, None), True)
    assert (n_c, n_R) == (8, 4) and not traces[0].verification.respecte
