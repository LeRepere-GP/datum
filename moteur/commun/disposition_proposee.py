"""
Nombre d'attaches et disposition proposés par Datum (application proactive), communs aux boulons et aux tire-fond.

Aucune formule de la norme ici : chaque essai appelle la vérification complète de l'attache, qui refuse (ValueError) une
disposition que la norme ne permet pas.
"""

from collections.abc import Callable, Sequence

from moteur.commun.resultat import Resultat

# Dispositions essayées : au plus 4 files de 8 attaches
NOMBRE_MAXIMAL_DE_FILES_PROPOSEES = 4
NOMBRE_MAXIMAL_D_ATTACHES_PAR_FILE_PROPOSEES = 8
# Sans charge : 2 files de 2 attaches, sinon la disposition permise la plus proche
_ATTACHES_PAR_FILE_COURANTES = _FILES_COURANTES = 2


def _ratio(traces: Sequence[Resultat]) -> float:
    """Le plus grand ratio charge / résistance des vérifications faites (une trace sans charge n'en a pas)."""
    return max(t.verification.ratio for t in traces if t.verification is not None)


def _conforme(traces: Sequence[Resultat]) -> bool:
    """True si toutes les vérifications faites sont respectées."""
    return all(t.verification.respecte for t in traces if t.verification is not None)


def disposition_proposee(
    verifier: Callable[[int, int], Sequence[Resultat]], avec_une_charge: bool,
    nombre_d_attaches_par_file: int | None = None, nombre_de_files: int | None = None,
) -> tuple[int, int, Sequence[Resultat]] | None:
    """
    Le plus petit nombre d'attaches qui suffit pour toutes les charges entrées ; à nombre égal, la disposition la plus
    résistante. Ajouter une attache n'augmente pas toujours la résistance : chaque essai est la vérification complète.

    Args:
        verifier (Callable): Vérifications de l'assemblage, qui reçoit (attaches par file, files) et donne une trace par
            vérification (ex. charge latérale et arrachement) ; elle lève ValueError si la disposition n'est pas permise.
        avec_une_charge (bool): True si au moins une trace a une vérification (charge entrée). False : disposition
            courante, sans calcul du nombre.
        nombre_d_attaches_par_file, nombre_de_files (int | None, optional): Nombres choisis par l'utilisateur,
            respectés. Default to None : proposés.

    Returns:
        tuple[int, int, Sequence[Resultat]] | None: Attaches par file, files et traces. Si aucune disposition essayée ne
            suffit, la plus résistante (vérification non conforme). None si aucune n'est permise.
    """
    par_file = ([nombre_d_attaches_par_file] if nombre_d_attaches_par_file
                else range(1, NOMBRE_MAXIMAL_D_ATTACHES_PAR_FILE_PROPOSEES + 1))
    files = [nombre_de_files] if nombre_de_files else range(1, NOMBRE_MAXIMAL_DE_FILES_PROPOSEES + 1)
    choix = [(n_c, n_R) for n_R in files for n_c in par_file]
    if not avec_une_charge:
        # La plus proche de 2 files de 2 attaches d'abord ; à distance égale, le moins d'attaches
        choix.sort(key=lambda c: (abs(c[0] - _ATTACHES_PAR_FILE_COURANTES) + abs(c[1] - _FILES_COURANTES),
                                  c[0] * c[1]))
        for n_c, n_R in choix:
            try:
                return n_c, n_R, verifier(n_c, n_R)
            except ValueError:
                continue
        return None
    meilleure = None
    choix.sort(key=lambda c: c[0] * c[1])
    for n_c, n_R in choix:
        if meilleure is not None and _conforme(meilleure[2]) and n_c * n_R > meilleure[0] * meilleure[1]:
            break  # un nombre d'attaches plus petit suffit déjà
        try:
            traces = verifier(n_c, n_R)
        except ValueError:
            continue
        if meilleure is None or _ratio(traces) < _ratio(meilleure[2]):
            meilleure = (n_c, n_R, traces)
    return meilleure
