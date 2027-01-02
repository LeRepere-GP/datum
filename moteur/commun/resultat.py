"""
Trace des calculs : Resultat.

Chaque fonction de vérification retourne un Resultat. Cette trace est la source unique pour le détail
affiché dans l'interface, la note de calcul PDF et les tests (ARCHITECTURE.md, section 8).

Toutes les valeurs sont en unités métriques, comme dans les normes. Les formules sont écrites en LaTeX.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Verification:
    """
    Vérification finale : charge pondérée comparée à la résistance pondérée.

    La règle de comparaison vient de la norme (ex. CSA O86:19, 5.1.2 : voir
    ch_5_conception_generale/art_5_1_calculs_aux_etats_limites.py). Cette structure ne fait que
    conserver le résultat dans la trace.

    Args:
        article (str): Article qui exige la vérification (ex. "5.1.2").
        symbole_charge (str): Symbole de la charge pondérée en LaTeX (ex. "P_f").
        charge (float): Charge pondérée, en unités métriques.
        symbole_resistance (str): Symbole de la résistance pondérée en LaTeX (ex. "P_r").
        resistance (float): Résistance pondérée, dans la même unité que la charge.
        ratio (float): Ratio charge / résistance (infini si la résistance est nulle ou négative).
        respecte (bool): True si l'état limite est respecté.
        unite (str): Unité métrique de la charge et de la résistance (ex. "kN").
        grandeur (str | None): Grandeur pour l'affichage en impérial (voir unites.GRANDEURS).
        motif (str): Raison d'un état limite dépassé sans ratio calculable (ex. 6.5.9 : P_f >= P_E,
            l'élément flambe dans le plan du moment ; ratio infini). Vide dans les autres cas.
        nom_charge (str): Nom de la charge quand la norme ne lui donne pas de symbole (ex. B.7), affiché
            dans la note de calcul à la place du symbole. Vide dans les autres cas.
    """

    article: str
    symbole_charge: str
    charge: float
    symbole_resistance: str
    resistance: float
    ratio: float
    respecte: bool
    unite: str = ""
    grandeur: str | None = None
    motif: str = ""
    nom_charge: str = ""

    def message(self) -> str:
        """Message affiché à l'utilisateur, avec le ratio en % (2 décimales)."""
        if self.motif:
            # Ratio non calculable (ex. 6.5.9, P_f >= P_E) : la raison remplace le ratio
            return f"État limite dépassé : {self.motif}"
        if self.resistance <= 0:
            return "État limite dépassé : résistance pondérée nulle ou négative"
        etat = "respecté" if self.respecte else "dépassé"
        return f"État limite {etat} : {self.ratio * 100:.2f}%"


@dataclass(frozen=True)
class Donnee:
    """
    Une donnée d'entrée du calcul (ligne du tableau « Données » de la note de calcul).

    Args:
        symbole (str): Symbole en LaTeX (ex. "f_c").
        description (str): Description (ex. "Résistance prévue en compression parallèle au fil").
        valeur (float | str): Valeur en unités métriques, ou texte (ex. "S-P-F n° 1/n° 2").
        unite (str): Unité métrique (ex. "MPa"). Vide si sans unité.
        grandeur (str | None): Grandeur pour la conversion en impérial (voir unites.GRANDEURS).
            None si la donnée n'a pas d'équivalent impérial.
        source (str): Provenance (ex. "Tableau 6.4"). Vide si entrée par l'utilisateur.
    """

    symbole: str
    description: str
    valeur: float | str
    unite: str = ""
    grandeur: str | None = None
    source: str = ""


@dataclass(frozen=True)
class Etape:
    """
    Une étape de calcul (ligne du tableau « Calcul » de la note de calcul).

    Args:
        article (str): Article de la norme (ex. "6.5.5.2.5").
        description (str): Description (ex. "Coefficient d'élancement").
        symbole (str): Symbole du résultat en LaTeX (ex. "K_C").
        formule (str): Formule avec les symboles, en LaTeX.
        substitution (str): Formule avec les valeurs remplacées, en LaTeX.
        valeur (float): Résultat de l'étape, en unités métriques.
        unite (str): Unité métrique du résultat. Vide si sans unité.
        grandeur (str | None): Grandeur pour l'affichage en impérial, si pertinent.
    """

    article: str
    description: str
    symbole: str
    formule: str
    substitution: str
    valeur: float
    unite: str = ""
    grandeur: str | None = None


@dataclass
class Resultat:
    """
    Trace complète d'une vérification.

    Args:
        norme (str): Norme et édition (ex. "CSA O86:19").
        article (str): Article principal de la vérification (ex. "6.5.5").
        titre (str): Titre de la vérification (ex. "Compression parallèle au fil").
        figure (str | None): Identifiant de la figure schématique (ex. "colonne_compression").
        donnees (list[Donnee]): Données d'entrée.
        etapes (list[Etape]): Étapes de calcul, dans l'ordre.
        verification (Verification | None): Vérification finale (charge / résistance).
        notes (list[str]): Notes de la norme à afficher avec le calcul, sans valeur calculée (ex. les
            exigences d'assemblage de 6.5.5.4, que Datum ne vérifie pas : issue #32). Affichées dans
            l'interface et dans la note PDF, après les étapes. Liste vide : aucune note.
        valeurs_par_defaut (list[str]): Notes des valeurs par défaut utilisées, que l'utilisateur n'a pas
            entrées (issue #209) ; elles sont aussi dans « notes ». Liste non vide : la ligne du résumé est
            marquée « † » (page et note PDF).
        duree_de_resistance_au_feu (int | None): Annexe B, B.7 : plus longue durée d'exposition permise, min. La trace est
            alors celle de cette durée et le résumé affiche la durée au lieu du ratio. None : autre vérification.
    """

    norme: str
    article: str
    titre: str
    figure: str | None = None
    donnees: list[Donnee] = field(default_factory=list)
    etapes: list[Etape] = field(default_factory=list)
    verification: Verification | None = None
    notes: list[str] = field(default_factory=list)
    valeurs_par_defaut: list[str] = field(default_factory=list)
    duree_de_resistance_au_feu: int | None = None

    def ajouter_donnee(self, donnee: Donnee) -> float | str:
        """Ajoute une donnée et retourne sa valeur."""
        self.donnees.append(donnee)
        return donnee.valeur

    def ajouter_etape(self, etape: Etape) -> float:
        """Ajoute une étape et retourne sa valeur, pour enchaîner les calculs."""
        self.etapes.append(etape)
        return etape.valeur

    def ajouter_note(self, note: str) -> None:
        """Ajoute une note (texte de la norme ou rappel), affichée après les étapes."""
        self.notes.append(note)

    def ajouter_valeur_par_defaut(self, note: str) -> None:
        """Ajoute la note d'une valeur par défaut (non entrée par l'utilisateur) et marque la trace."""
        self.ajouter_note(note)
        self.valeurs_par_defaut.append(note)

    def etape(self, symbole: str) -> Etape:
        """
        Retourne la dernière étape dont le symbole correspond.

        Raises:
            KeyError: Si aucune étape n'a ce symbole.
        """
        for etape in reversed(self.etapes):
            if etape.symbole == symbole:
                return etape
        raise KeyError(f"Aucune étape avec le symbole {symbole!r}.")
