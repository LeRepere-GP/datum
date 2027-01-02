"""
Page Streamlit : calcul des assemblages (CSA O86:19, chapitre 12), datum-retours #30.

Parcours guidé (interface_parcours.py, demande de Gabriel du 1er janv. 2027) : l'attache (clous, vis, boulons ou tire-fond), les
éléments assemblés, les conditions, puis la charge et le nombre d'attaches. Le résultat est toujours visible. Chaque
attache a ses propres entrées ; à la fin, le même assemblage peut être repris avec une autre attache. Chaque élément de l'assemblage a ses propres entrées (épaisseur et bois), sans passer par la
pièce de la page Bois de sciage. Aucune logique de calcul ici : le moteur (moteur/) fait tous les calculs.
"""

# IMPORTS
import math

import streamlit as st

import acces
import config
import interface_note
import interface_parcours as parcours
import interface_unites as iu
import memoire_des_entrees
from interface_commune import (
    afficher_resistance_et_verification,
    afficher_titre_de_l_onglet,
    afficher_verification,
    avec_les_symboles,
    champ_garde,
    choisir_les_charges_de_K_D,
    valeur_de_l_etape,
)
from moteur.commun.disposition_proposee import disposition_proposee
from moteur.commun.figures import figure, largeur_de_la_vue, modes_de_rupture_des_clous
from moteur.commun.nombres import cs
from moteur.commun.piece import lire_piece
from moteur.commun.resume import VerificationPrevue
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_3_dimensions_minimales_apres_rabotage_du_bois_d_oeuvre as tableau_A_3,
    tableau_A_11_valeurs_de_densite as tableau_A_11,
    tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes as tableau_A_21_A_22,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as art_5_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages import art_12_2_exigences_generales as art_12_2
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons import (
    art_12_4_3_disposition_des_boulons_et_des_goujons as art_12_4_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_4_boulons_et_goujons.art_12_4_4_resistance_laterale import (
    art_12_4_4_2_exigences as art_12_4_4_2,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_6_tire_fond import (
    art_12_6_2_disposition_des_tire_fond_dans_les_assemblages as art_12_6_2,
    art_12_6_3_profondeur_de_penetration_des_tire_fond as art_12_6_3,
    art_12_6_5_resistance_laterale as art_12_6_5,
    art_12_6_6_resistance_a_l_arrachement as art_12_6_6,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art_12_9_2,
    art_12_9_3_resistance_laterale as art_12_9_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_11_vis_a_bois import (
    art_12_11_1_generalites as art_12_11_1,
    art_12_11_3_resistance_laterale as art_12_11_3,
    art_12_11_4_resistance_a_l_arrachement as art_12_11_4,
)

# Bois offerts pour chaque élément : texte affiché -> (groupe d'essences, module E en MPa) de
# tableau_A_11.G() et de categorie_d_essences_par_defaut(). Bois classé visuellement : G selon le groupe
# d'essences (E inutile, 0). MSR et MEL (S-P-F) : G selon la classe E ; le E donné ici est le plus petit de
# sa plage du tableau A.11 (p. 330), toute la plage a le même G. MSR et MEL d'une autre essence : « utiliser
# les valeurs du bois de charpente classé visuellement » (note * du tableau A.11), donc les 4 premiers choix.
ESSENCES = {
    "D Fir-L (N)": ("df", 0),
    "Hem-Fir (N)": ("hf", 0),
    "S-P-F": ("spf", 0),
    "N. Species": ("ns", 0),
    "S-P-F MSR ou MEL, E de 8300 à 11 700 MPa": ("courant", 8300),
    "S-P-F MSR ou MEL, E de 12 400 à 13 100 MPa": ("courant", 12400),
    "S-P-F MSR ou MEL, E de 13 800 à 16 500 MPa": ("courant", 13800),
}
BOIS_OFFERTS = list(ESSENCES)
BOIS_PAR_DEFAUT = "S-P-F"
# Aide des champs du bois : où trouver le MSR et le MEL des autres essences (note * du tableau A.11)
AIDE_DU_BOIS = (
    "Densité G du tableau A.11. MSR ou MEL d'une autre essence que S-P-F : choisir l'essence (même G que le "
    "bois classé visuellement). "
)
# Durées d'application de la charge (tableau 5.1) : texte affiché -> durée de art_5_3
DUREES = {
    "Courte (≤ 7 jours)": "courte",
    "Normale": "normale",
    "Continue (permanente)": "continue",
}


# Matériau de l'élément côté tête (12.9.3.2, datum-retours #32) : texte affiché -> (matériau de
# art_12_9_3.Plaque, None pour le bois ; épaisseur par défaut en mm ; fin de la clé du champ d'épaisseur).
# Chaque matériau a son propre champ d'épaisseur : une épaisseur de bois entrée (ex. 38 mm) ne devient
# jamais celle d'une plaque d'acier. Épaisseurs proposées courantes : plaque de 6 mm (exemple de Gabriel),
# tôle de 1.9 mm (calibre 14) et panneau de 12.5 mm.
MATERIAU_BOIS = "Bois"
MATERIAUX_COTE_TETE = {
    MATERIAU_BOIS: (None, 38.0, ""),
    "Plaque d'acier doux (CSA S16)": (art_12_9_3.ACIER_DOUX_CSA_S16, 6.0, "_acier_doux"),
    "Tôle d'acier formé à froid (CSA S136)": (art_12_9_3.ACIER_FORME_A_FROID_CSA_S136, 1.9, "_acier_mince"),
    "Contreplaqué en sapin de Douglas": (
        art_12_9_3.PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS, 12.5, "_contreplaque_douglas"),
    "Contreplaqué de résineux canadiens ou OSB": (
        art_12_9_3.PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB, 12.5, "_contreplaque_ou_osb"),
}
# Dernier choix de la nuance d'acier : f_u entrée à la main
AUTRE_NUANCE = "Autre acier"


def choisir_l_acier(materiau: str, cle: str, colonne, prefixe: str = "clous") -> art_12_9_3.Plaque | None:
    """
    Nuance de l'acier de la plaque, avec les f_u de la note de 12.9.3.2 (p. 259), ou f_u entrée à la main.

    Args:
        materiau (str): Acier de art_12_9_3.Plaque (CSA S16 ou CSA S136).
        cle (str): Fin de la clé des champs (une nuance gardée par sorte d'acier).
        colonne: Colonne de la page où placer les champs.
        prefixe (str, optional): Début de la clé des champs, propre à l'onglet. Default to "clous".

    Returns:
        Plaque | None: La plaque, ou None tant que f_u n'est pas entrée.
    """
    nuances = art_12_9_3.F_U_DE_LA_NOTE[materiau]
    nuance = champ_garde(
        colonne.selectbox, "Nuance de l'acier", f"{prefixe}_nuance{cle}", next(iter(nuances)),
        options=[*nuances, AUTRE_NUANCE],
        help="Résistance ultime en traction $f_u$ de la note de 12.9.3.2.",
    )
    if nuance != AUTRE_NUANCE:
        colonne.caption(f"$f_u$ = {iu.texte(nuances[nuance], 'contrainte')}")
        return art_12_9_3.Plaque(materiau, nuances[nuance])
    f_u = champ_garde(
        colonne.number_input, "$f_u$ (MPa)", f"{prefixe}_f_u{cle}", None, min_value=0.0, value=None, step=10.0,
        placeholder="Résistance ultime",
        help="Résistance ultime en traction minimale prévue de l'acier, selon la norme de l'acier.",
    )
    return art_12_9_3.Plaque(materiau, f_u) if f_u else None


def G_du_bois(bois: str) -> float:
    """Densité G du tableau A.11 pour un bois de la liste (ESSENCES)."""
    essence, E = ESSENCES[bois]
    return tableau_A_11.G(essence, E)


def afficher_la_disposition(resultat, attache: art_12_9_3.SorteDAttache) -> None:
    """
    Disposition proposée des clous ou des vis (12.9.2.1, 12.11.2.2 ; tableau 12.25), tirée de la trace : une phrase claire au lieu
    d'un tableau des espacements (demande de Gabriel, 17 déc. 2026). En erreur si les n_F attaches n'entrent
    pas dans la face ou dans la longueur de chevauchement entrée, avec leur nombre maximal.

    Args:
        resultat (Resultat): Trace de verifier_resistance_laterale().
        attache (SorteDAttache): CLOU ou VIS_A_BOIS (mots de la trace et de la phrase).
    """
    def valeur(debut: str):
        return next((e.valeur for e in resultat.etapes if e.description.startswith(debut)), None)

    def texte(symbole: str) -> str:
        return iu.texte(resultat.etape(symbole).valeur, "dimension")

    for au_bout in (False, True):
        note = art_12_9_3.note_sans_disposition(attache, au_bout)
        if note in resultat.notes:
            # Fil de bout ou bout d'une pièce sur l'autre : pas de chevauchement, donc aucune disposition (12.9.2.1)
            if au_bout:
                # a fixe t_1 et t_2 : N_r vaut seulement pour des clous placés à cette distance (issue #221)
                st.info(f"Placer les {attache.pluriel} à $a$ = {texte('a')} de l'extrémité de la pièce de bout. $N_r$ vaut pour "
                        "cette distance : plus loin, $t_2$ diminue.", icon=":material/straighten:", width=550)
            st.caption(note, width=550)
            return
    def donnee(debut: str):
        return next((d.valeur for d in resultat.donnees if d.description.startswith(debut)), None)

    rangees, par_rangee = donnee(attache.rangees_proposees), donnee(attache.par_rangee_proposes)
    n_F = int(next(d.valeur for d in resultat.donnees if d.symbole == "n_F"))
    angle = any(d.description == "Angle entre les pièces" for d in resultat.donnees)
    if angle:
        afficher_la_disposition_a_angle(resultat, n_F, attache)
        return
    if rangees is None:
        # Face plus étroite que 2 e : aucune rangée possible
        st.error(f"Face trop étroite : il faut au moins 2 $e$ = {iu.texte_du_minimum(2 * resultat.etape('e').valeur)} "
                 f"pour une rangée de {attache.pluriel} (tableau 12.25).", icon=":material/error:", width=550)
        return
    longueur = iu.texte_du_minimum(valeur("Longueur de chevauchement minimale"))
    disposition = (
        f"{int(rangees)} rangée{'s' if rangees > 1 else ''} de {int(par_rangee)} "
        + mot(attache, par_rangee)
        + texte_des_attaches_restantes(attache, n_F, rangees * par_rangee, valeur(attache.decales),
                                       donnee(attache.de_chaque_rangee))
    )
    # Les valeurs du tableau 12.25 sont des minimums à respecter (« Espacement minimum ») : chacune est
    # écrite avec « ≥ » pour que ce soit clair à la pose, pas un seul mot à la fin (datum-retours #37)
    # Arrondis vers le haut (texte_du_minimum) : la valeur affichée en pouces respecte toujours le minimum
    def minimum(symbole: str) -> str:
        return iu.texte_du_minimum(resultat.etape(symbole).valeur)

    espacements = (
        f"Espacements minimaux (tableau 12.25) : $S_P$ ≥ {minimum('S_P')}, $S_Q$ ≥ {minimum('S_Q')}, "
        f"$a$ ≥ {minimum('a')}, $e$ ≥ {minimum('e')}."
    )
    maximum = valeur(attache.nombre_maximal)
    if maximum is not None and n_F > maximum:
        st.error(
            f"{n_F} {mot(attache, n_F)} n'entre{'nt' if n_F > 1 else ''} pas dans le chevauchement : "
            + (f"{int(maximum)} {mot(attache, maximum)} au plus. " if maximum else
               f"aucun{attache.accord} {attache.nom} ne respecte $a$ aux deux bouts. ") +
            f"Il faut un chevauchement d'au moins {longueur} ({disposition}).", icon=":material/error:", width=550,
        )
    elif not art_12_9_3.les_clous_entrent(resultat):
        # Le groupe de clous est toujours centré sur l'axe des éléments (règle de Gabriel, 24 déc. 2026)
        st.warning(
            f"{n_F} {attache.pluriel} ne peuvent pas être centré{attache.accord}s sur l'axe des éléments dans ce "
            f"chevauchement. Prendre {n_F + 1} {attache.pluriel}, ou un chevauchement d'au moins {longueur} ({disposition}).",
            icon=":material/warning:", width=550,
        )
    else:
        st.success(f"Disposition proposée : {disposition}, chevauchement d'au moins {longueur}.",
                   icon=":material/grid_on:", width=550)
    st.caption(espacements, width=550)


def mot(attache: art_12_9_3.SorteDAttache, nombre: float) -> str:
    """« clou » ou « clous » selon le nombre (« vis » dans les deux cas)."""
    return attache.pluriel if nombre > 1 else attache.nom


def texte_des_attaches_restantes(attache: art_12_9_3.SorteDAttache, n_F: int, places: int, decalees: int | None,
                                 de_chaque_rangee: str | None = None) -> str:
    """
    Suite de « 3 rangées de 2 clous » : clous décalés entre les files, ou total si des places sont vides (avec
    les clous de chaque rangée s'ils sont donnés, ex. « 5 clous : 2, 1 et 2 »).
    """
    if decalees:
        return (f" et {int(decalees)} {mot(attache, decalees)} "
                f"décalé{attache.accord}{'s' if decalees > 1 else ''} entre les files")
    if places == n_F:
        return ""
    return f" ({n_F} {attache.pluriel} : {de_chaque_rangee})" if de_chaque_rangee else f" ({n_F} {attache.pluriel})"


def afficher_la_disposition_a_angle(resultat, n_F: int, attache: art_12_9_3.SorteDAttache) -> None:
    """
    Disposition proposée des attaches de pièces à un angle (figure 12.16), tirée de la trace : même phrase que
    pour des pièces alignées, avec le dépassement de l'élément incliné au lieu du chevauchement.
    """
    def etape(debut: str):
        return next((e.valeur for e in resultat.etapes if e.description.startswith(debut)), None)

    def donnee(debut: str):
        return next((d.valeur for d in resultat.donnees if d.description.startswith(debut)), None)

    maximum = etape(attache.nombre_maximal) or 0
    if n_F > maximum:
        st.error(
            f"{n_F} {mot(attache, n_F)} n'entre{'nt' if n_F > 1 else ''} pas à la rencontre des deux pièces : {int(maximum)} au plus "
            "(tableau 12.25)." if maximum else
            "Face trop étroite : il faut au moins 2 $e$ dans chaque pièce (tableau 12.25).",
            icon=":material/error:", width=550,
        )
    else:
        rangees, par_rangee = donnee(attache.rangees_proposees), donnee(attache.par_rangee_proposes)
        depassement = etape("Dépassement minimal")
        if not art_12_9_3.les_clous_entrent(resultat):
            # Groupe centré sur l'axe des deux pièces : la disposition proposée a un clou de plus
            st.warning(f"{n_F} {attache.pluriel} ne peuvent pas être centré{attache.accord}s sur l'axe des deux "
                       f"pièces. Prendre {n_F + 1} {attache.pluriel}.", icon=":material/warning:", width=550)
            n_F += 1
        st.success(
            f"Disposition proposée : {rangees} rangée{'s' if rangees > 1 else ''} de {par_rangee} "
            + mot(attache, par_rangee)
            + texte_des_attaches_restantes(attache, n_F, rangees * par_rangee, etape(attache.decales))
            + (f". L'élément incliné dépasse l'autre d'au moins {iu.texte_du_minimum(depassement)}"
               if depassement else "") + ".",
            icon=":material/grid_on:", width=550,
        )
    st.caption("Espacements minimaux (tableau 12.25) : " + ", ".join(
        f"${s}$ ≥ {iu.texte_du_minimum(resultat.etape(s).valeur)}" for s in ("S_P", "S_Q", "a", "e")
    ) + ".", width=550)


def afficher_voir_plus_des_clous(resultat, mode_qui_gouverne) -> None:
    """
    Contenu de « Voir plus » de l'onglet Clous : le chemin du calcul de la norme en 4 lignes, n_u (mode qui
    gouverne, avec sa formule), N_u, J_F et N_r, puis un petit tableau des valeurs des autres modes de
    rupture, sans leurs formules (décision de Gabriel, 23 déc. 2026, datum-retours #31). Les valeurs
    viennent de la trace ; le détail complet, avec les formules de tous les modes, est dans la note PDF.

    Args:
        resultat (Resultat): Trace de verifier_resistance_laterale().
        mode_qui_gouverne (Etape): Étape du mode de rupture dont la valeur est n_u.
    """
    n_u, N_u, J_F, N_r = (resultat.etape(symbole) for symbole in ("n_u", "N_u", "J_F", "N_r"))
    mode = mode_qui_gouverne.article.split()[-1]
    # Forces en N, comme dans la norme (12.9.3.2) ; N_r aussi dans les unités de la charge N_f (kN et lb).
    # n_u : la formule du mode qui gouverne sans ses valeurs, trop longues pour un cellulaire (note PDF).
    st.markdown(f"{n_u.article} Mode {mode} : $n_u = {mode_qui_gouverne.formule} = {cs(n_u.valeur)}$ N")
    st.markdown(f"{N_u.article} ${N_u.formule} = {N_u.substitution} = {cs(N_u.valeur)}$ N")
    st.markdown(f"{J_F.article} ${J_F.formule} = {J_F.substitution} = {cs(J_F.valeur)}$")
    st.markdown(f"{N_r.article} ${N_r.formule} = {N_r.substitution} = {cs(N_r.valeur)}$ N "
                f"$= {valeur_de_l_etape(N_r)}$")
    st.markdown("\n".join([
        "| Autres modes (12.9.3.2) | Valeur |",
        "|---|---|",
        *(f"| {e.article.split()[-1]} | {cs(e.valeur)} N |" for e in etapes_des_modes(resultat)
          if e is not mode_qui_gouverne),
    ]))


def afficher_une_etape(etape) -> None:
    """Une étape de la trace sur une ligne : article, formule, substitution et valeur (kN et lb pour une force)."""
    fin = f"{cs(etape.valeur)}$ N $= {valeur_de_l_etape(etape)}$" if etape.unite == "N" else (
        f"{valeur_de_l_etape(etape)}$")
    # Une formule qui commence par son symbole l'a déjà à gauche du signe égal
    st.markdown(f"{etape.article} ${etape.formule} = {etape.substitution} = {fin}")


def afficher_voir_plus_des_vis(resultat, mode_qui_gouverne) -> None:
    """
    « Voir plus » de l'onglet Vis, comme celui des clous : n_u (formule du mode qui gouverne), N_u et N_r, puis les
    valeurs des autres modes. Le détail complet est dans la note PDF.
    """
    n_u = resultat.etape("n_u")
    st.markdown(f"{n_u.article} Mode {mode_qui_gouverne.article.split()[-1]} : "
                f"$n_u = {mode_qui_gouverne.formule} = {cs(n_u.valeur)}$ N")
    for symbole in ("N_u", "N_r"):
        afficher_une_etape(resultat.etape(symbole))
    st.markdown("\n".join([
        "| Autres modes (12.11.3.2) | Valeur |",
        "|---|---|",
        *(f"| {e.article.split()[-1]} | {cs(e.valeur)} N |" for e in etapes_des_modes(resultat)
          if e is not mode_qui_gouverne),
    ]))


def etapes_des_modes(resultat) -> list:
    """Étapes de la trace qui donnent les modes de rupture de 12.9.3.2, dans l'ordre de la norme."""
    return [e for e in resultat.etapes if e.description.startswith("Mode de rupture")]


# ---- en-tête ----
config.configurer_page("Assemblages")
# Attaches offertes au compte connecté (acces.py, ACCES_GROUPE_LANTIER.md)
ATTACHES = {"clous": ("Clous", "12.9.3"), "vis": ("Vis", "12.11.3"), "boulons": ("Boulons", "12.4.4"),
            "tirefond": ("Tire-fond", "12.6.5")}  # nom, icône
ONGLETS_POSSIBLES = {cle: nom for cle, (nom, _) in ATTACHES.items()}
OFFERTS = [cle for cle in ONGLETS_POSSIBLES if acces.permis(cle)]
if not OFFERTS:
    # Le menu ne montre la page qu'aux comptes qui y ont accès ; cette garde couvre un accès direct.
    st.info("Cette page n'est pas offerte à votre compte.", icon=":material/lock:")
    st.stop()
EDITION = config.choisir_edition()  # une seule pour l'instant : CSA O86:19 (issue #72)
iu.choisir_systemes(bouton_sur_cellulaire=False)  # il est dans la barre du résultat (interface_parcours.py)
st.header("Assemblages", anchor=False)

# --- parcours guidé (interface_parcours.py) ---
parcours.commencer(OFFERTS, parcours.PAGE_ASSEMBLAGES)
ETAPES_A_GAUCHE, RESULTAT_A_DROITE = parcours.colonnes()
parcours.grille_des_calculs({"Assemblages (chapitre 12)": OFFERTS}, ATTACHES, ETAPES_A_GAUCHE, "Avec quelles attaches ?")
ETAPE_ELEMENTS = parcours.Etape(parcours.PIECE, "Quels éléments assembler ?", ETAPES_A_GAUCHE)
ETAPE_CONDITIONS = parcours.Etape(parcours.CONDITIONS, "Dans quelles conditions ?", ETAPES_A_GAUCHE)
ETAPE_CHARGE = parcours.Etape(parcours.DONNEES, "Charge et nombre", ETAPES_A_GAUCHE)
# Chaque attache a ses propres champs dans chaque étape : seuls ceux de l'attache choisie sont affichés
ELEMENTS = parcours.champs_par_calcul(ETAPE_ELEMENTS, OFFERTS)
CONDITIONS = parcours.champs_par_calcul(ETAPE_CONDITIONS, OFFERTS)
ONGLETS = parcours.onglets(ETAPE_CHARGE.corps, OFFERTS, ONGLETS_POSSIBLES)

# Rapidité : les champs et le calcul d'une attache jamais ouverte ne sont pas envoyés. Une fois ouverte, elle le reste
# (cachée au besoin), pour que ses entrées et sa vérification ne se perdent jamais.


def a_sa_charge(attache: str) -> bool:
    """
    True si une charge est entrée pour cette attache, même si son calcul est refusé ou si elle est gardée dans le navigateur
    sans être encore remise dans son champ. Ses entrées ne sont alors jamais remplacées.
    """
    en_attente = st.session_state.get(memoire_des_entrees.CLE_EN_ATTENTE, {})
    # Toutes les clés du champ : Streamlit oublie le texte d'un champ caché (ex. P_fw sous « Vissage en biais »), pas le
    # texte lu par iu.champ()
    return any(
        str(entrees.get(cle) or "").strip()
        for entrees in (st.session_state, en_attente) for charge in ("nf", "pfw")
        for cle in iu.cles_d_un_champ(f"{attache}_{charge}")
    )


OUVERTES = [cle for cle in OFFERTS if parcours.deja_ouvert(cle) or a_sa_charge(cle)]

NOTE = {}  # traces des vérifications (nom -> Resultat), pour le résumé et la note PDF
FIGURES = {}  # attache -> figures reprises à droite sur un ordinateur : (SVG, largeur en pixels)
ALERTES = {cle: [] for cle in OFFERTS}  # avertissements à rappeler avec le résultat, une fois l'étape repliée
RESUMES = {}  # attache -> (éléments, conditions, attaches) : textes des étapes repliées
ENTREES_REFUSEES = {}  # attache -> True si une dimension de l'étape « Éléments » est refusée (texte illisible...)


def alerter(attache: str, texte: str) -> None:
    """Avertissement affiché ici, dans l'étape « Charge et nombre », et rappelé avec le résultat."""
    st.warning(texte, icon=":material/warning:")
    ALERTES[attache].append(texte)


def afficher_la_figure(attache: str, *figures: tuple[str, float]) -> None:
    """
    Figures de l'assemblage dans l'étape (cellulaire) ; reprises à droite sur un ordinateur, où celles de l'étape sont
    cachées (interface_parcours.py).

    Args:
        attache (str): « clous », « vis », « boulons » ou « tirefond ».
        *figures (tuple[str, float]): (SVG, largeur en unités du SVG pour une échelle de 360).
    """
    FIGURES[attache] = [(svg, round(largeur / 360 * largeur_de_la_vue(svg))) for svg, largeur in figures]
    for numero, (svg, largeur) in enumerate(FIGURES[attache]):
        with st.container(key=f"parcours_figure_{attache}_{numero}", horizontal_alignment="center"):
            st.image(svg, width=largeur)


def rappeler_la_disposition(attache: str, resultat, pluriel: str) -> None:
    """Rappel, avec le résultat, d'attaches qui n'entrent pas dans l'assemblage : N_r seule pourrait être « Conforme »."""
    if not art_12_9_3.les_clous_entrent(resultat):
        ALERTES[attache].append(
            f"Ce nombre de {pluriel} n'entre pas dans l'assemblage ou ne peut pas être centré : voir la disposition dans "
            f"« {parcours.nom_de_l_etape(parcours.DONNEES)} »."
        )


def texte_des_elements(epaisseurs: list, materiau: str, bois: list[str], avec_plaque: bool, angle: float) -> str:
    """Étape « Éléments » repliée, ex. « 2 x 38 mm (1 1/2 po) S-P-F » ou « 6 mm Plaque d'acier doux + 38 mm S-P-F »."""
    noms = [materiau.split(" (")[0], bois[-1]] if avec_plaque else bois
    textes = [f"{iu.texte(e, 'dimension')} {nom}" if e else "dimension à corriger" for e, nom in zip(epaisseurs, noms)]
    texte = f"{len(textes)} x {textes[0]}" if len(set(textes)) == 1 else " + ".join(textes)
    return texte + (f" · angle de {angle}°" if angle else "")


ATTACHES_AVEC_ARRACHEMENT = ("vis", "tirefond")  # « Vérifier aussi l'arrachement » et sa charge P_fw


def arrachement_laisse(attache: str) -> bool:
    """
    True si l'assemblage vient d'attaches tirées en arrachement, mais que « attache » ne vérifie pas cette charge, ou si
    « attache » la vérifie elle-même : P_fw ne suit alors pas vers une attache sans arrachement.
    """
    if not any(st.session_state.get(f"{autre}_arrachement") for autre in ATTACHES_AVEC_ARRACHEMENT):
        return False
    return bool((attache in ATTACHES_AVEC_ARRACHEMENT and st.session_state.get(f"{attache}_arrachement"))
                or st.session_state.get(f"assemblages_arrachement_laisse_{attache}"))


def rappeler_l_arrachement(attache: str) -> None:
    """Assemblage repris d'attaches tirées en arrachement : cette charge n'est pas vérifiée pour celles-ci."""
    if arrachement_laisse(attache) and not st.session_state.get(f"{attache}_arrachement"):
        alerter(attache, "La charge d'arrachement entrée pour une autre attache n'est pas vérifiée ici : seule la charge "
                "latérale $N_f$ a été reprise.")


def texte_des_conditions(duree: str, *autres: tuple[bool, str]) -> str:
    """Étape « Conditions » repliée, ex. « durée normale · milieu humide · en biais »."""
    return " · ".join([f"durée {duree}", *(texte for vrai, texte in autres if vrai)])


def elements_valides(attache: str, valides: bool) -> None:
    """Note si les entrées de l'étape « Éléments » sont lisibles : sinon, l'étape se rouvre à la fin du passage."""
    ENTREES_REFUSEES[attache] = not valides


# Clous et pointes, résistance latérale (12.9.3). Onglet conçu selon le principe de l'application
# proactive (CLAUDE.md, section « Rapidité ») : dès l'ouverture, un assemblage cloué courant est déjà
# calculé avec des valeurs par défaut sensées (2 éléments de 38 mm en S-P-F, clou de 3 po,
# 4 clous) ; l'utilisateur n'ajuste que ce qui diffère (ex. le nombre de clous).
# Dès que N_f est entrée, Datum propose le nombre de clous requis (datum-retours #36).
NOM_CLOUS = "Clous : résistance latérale (12.9.3)"
# Clou proposé par défaut : clou ordinaire en fil d'acier de 3 po (calibre 9, tableau A.21), courant
# pour assembler deux pièces de 38 mm (pénétration d'environ 38 mm dans la 2e pièce, plus que 5 d_F)
CLOU_PAR_DEFAUT = ("calibre 9", "3")
# Nombre de clous affiché tant que N_f et le nombre de clous sont vides (rien à dimensionner)
POSES_EN_BIAIS = ("Pièces superposées", art_12_9_3.POSE_AU_BOUT)  # issues #217 et #221
NOMBRE_DE_CLOUS_PAR_DEFAUT = 4
CATEGORIES_D_ESSENCES_DES_CLOUS = art_12_9_2.CATEGORIES_D_ESSENCES
# Éléments proposés : des 2x6 secs (tableau A.3 : 38 mm x 140 mm), cloués sur leur grande face
EPAISSEUR_PAR_DEFAUT = 38.0  # mm
LARGEUR_DE_LA_FACE_PAR_DEFAUT = 140.0  # mm
# Choix « Proposé » de la liste des clous (valeur par défaut) : Datum prend le clou de 3 po s'il convient
# à l'assemblage, sinon le premier clou de la liste qui convient (12.9.2.2). Un clou choisi par
# l'utilisateur reste choisi.
CLOU_PROPOSE = "propose"


def choisir_la_face(prefixe: str, attache: art_12_9_3.SorteDAttache, avec_plaque: bool) -> tuple:
    """
    Champs de la disposition sur la face (12.9.2.1, tableau 12.25), communs aux clous et aux vis : angle entre les
    pièces, largeur de la face (vide : 140 mm, un 2x6), puis la longueur de chevauchement (vide : la longueur
    minimale est proposée) ou, à un angle, la largeur de l'élément continu.

    Args:
        prefixe (str): Début de la clé des champs (« clous » ou « vis »).
        attache (SorteDAttache): CLOU ou VIS_A_BOIS (mots des textes d'aide).
        avec_plaque (bool): Plaque côté tête : elle n'a pas de fil, donc pas d'angle (la figure 12.16 montre deux
            pièces de bois).

    Returns:
        tuple: (angle, largeur de la face, largeur de l'élément continu, longueur de chevauchement, True si tous les
            champs sont lisibles). Degrés et mm.
    """
    angle = 0 if avec_plaque else champ_garde(
        st.number_input, "Angle entre les pièces (°)", f"{prefixe}_angle", 0, min_value=0, max_value=90, step=15,
        help="Angle entre les fils des deux pièces, de 0° (alignées) à 90°. Il change la disposition des "
        f"{attache.pluriel} (figure 12.16), pas $N_r$.",
    ) or 0
    c1, c2 = st.columns(2)

    def largeur(libelle: str, cle: str, conteneur, aide: str) -> float | None:
        """Largeur entrée, 140 mm si le champ est vide ou None si le texte est illisible ou nul."""
        valeur = iu.champ(
            f"{libelle} ({{unite}})", "dimension", key=f"{prefixe}_{cle}", conteneur=conteneur, min_value=0.0,
            placeholder=iu.texte(LARGEUR_DE_LA_FACE_PAR_DEFAUT, "dimension"), help=aide,
        )
        if not str(st.session_state.get(f"{prefixe}_{cle}", "")).strip():
            return LARGEUR_DE_LA_FACE_PAR_DEFAUT
        return valeur or None

    largeur_de_la_face = largeur(
        "Largeur, élément incliné" if angle else "Largeur de la face", "largeur_de_la_face", c1,
        "Largeur de la face, perpendiculaire au fil (la plus petite des éléments). Vide : 140 mm (2x6 sec).",
    )
    if angle:
        # À un angle, les largeurs des deux pièces limitent les attaches : pas de chevauchement
        largeur_continue = largeur(
            "Largeur, élément continu", "largeur_continue", c2,
            "Largeur de la pièce qui passe tout droit, perpendiculaire à son fil. L'élément incliné est chargé dans "
            "son fil. Vide : 140 mm (2x6 sec).",
        )
        return angle, largeur_de_la_face, largeur_continue, None, None not in (largeur_de_la_face, largeur_continue)
    cle = f"{prefixe}_chevauchement"
    longueur = iu.champ(
        "Chevauchement ({unite})", "dimension", key=cle, conteneur=c2, min_value=0.0, placeholder="Proposé",
        help="Longueur où les éléments se chevauchent, le long du fil. Vide : Datum propose la longueur minimale "
        f"pour les n_F {attache.pluriel}.",
    )
    vide = not str(st.session_state.get(cle, "")).strip()
    return angle, largeur_de_la_face, None, None if vide else longueur, (
        largeur_de_la_face is not None and (vide or bool(longueur)))


def _prendre_le_clou(choix: int | str) -> None:
    """Bouton « Prendre le clou proposé » : la liste revient au choix « Proposé »."""
    st.session_state["clous_clou"] = choix


if "clous" in OUVERTES:
    with ONGLETS["clous"]:
        if parcours.calcul_choisi() == "clous":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Clous et pointes : résistance latérale (12.9.3)", "12.9.3")
        acces.avertir_si_en_test("clous")
        rappeler_l_arrachement("clous")
        # Liste des clous (tableaux A.21 et A.22 ; clous d'autres fabricants ajoutés à la base) : lue
        # dans la base SQLite, vérifiée une seule fois au démarrage (rapide)
        LISTE_DES_CLOUS = {clou.identifiant: clou for clou in tableau_A_21_A_22.clous()}
        # Ordre des essais du clou proposé : le clou de 3 po d'abord, puis la liste dans son ordre
        CLOUS_A_PROPOSER = sorted(
            LISTE_DES_CLOUS.values(), key=lambda clou: (clou.designation, clou.longueur_po) != CLOU_PAR_DEFAUT
        )
        # Valeurs par défaut écrites une seule fois dans st.session_state (pas de « value= » en plus de la
        # clé : le bouton « Prendre ce clou » change la valeur par la clé)
        st.session_state.setdefault("clous_clou", CLOU_PROPOSE)
        st.session_state.setdefault("clous_nombre_d_elements", 2)
        with st.container(horizontal_alignment="center"):
            # Étape « Charge et nombre » : la charge N_f à côté de la résistance N_r, pour les comparer (datum-retours
            # #34), puis le nombre de clous et le clou. Places réservées : les champs dépendent des étapes précédentes.
            COL_CHARGE, COL_RESISTANCE = st.columns(2, width=550)
            with st.container(width=550):
                # --- 1. Le nombre de clous : vide = proposé par Datum. Le champ est placé ici, mais créé plus
                # bas : le nombre proposé, écrit en gris dans le champ, dépend de N_f et de l'assemblage.
                PLACE_DU_NOMBRE_DE_CLOUS = st.empty()

                # --- 2. Le clou : liste des tableaux A.21 et A.22, ou entré à la main (12.9.1)
                # La liste des clous est placée ici, mais créée plus bas (le clou proposé dépend de
                # l'assemblage) : Streamlit l'affiche à la place réservée
                PLACE_DE_LA_LISTE = st.empty()
                A_LA_MAIN = st.toggle(
                    "Clou absent de la liste",
                    key="clous_a_la_main",
                    help="""Entrer le diamètre et la longueur d'un clou qui n'est pas dans la liste. Il doit
                    respecter 12.9.1 : clou ou pointe rond ordinaire en fil d'acier, ou clou ordinaire
                    vrillé, de CSA B111 ou ASTM F1667.""",
                )
                CLOU = None
                if A_LA_MAIN:
                    c1, c2 = st.columns(2)
                    d_F_entre = iu.champ(
                        "$d_F$ ({unite})", "dimension", key="clous_d_F", conteneur=c1, min_value=0.0,
                        placeholder="Diamètre", help="Diamètre de l'attache (diamètre effectif d'un clou vrillé).",
                    )
                    longueur_entree = iu.champ(
                        "Longueur du clou ({unite})", "dimension", key="clous_longueur", conteneur=c2,
                        min_value=0.0, placeholder="Longueur",
                    )
                    CLOU = (
                        tableau_A_21_A_22.clou_entre_a_la_main(d_F_entre, longueur_entree)
                        if d_F_entre and longueur_entree else None
                    )

            # --- 3. Étape « Éléments » : 2 ou 3 éléments (12.9.3.2) et leurs épaisseurs
            with ELEMENTS["clous"]:
                nombre_d_elements = st.segmented_control(
                    "Assemblage",
                    options=(2, 3),
                    format_func=lambda n: f"{n} éléments",
                    key="clous_nombre_d_elements",
                    width="stretch",
                    help="12.9.3.2 : assemblages à deux ou à trois éléments seulement. Le clou entre par "
                    "l'élément côté tête et sa pointe pénètre dans l'élément côté pointe.",
                ) or 2  # aucun choix (bouton désélectionné) : 2 éléments
                TROIS = nombre_d_elements == 3
                # Plaque d'acier ou panneau côté tête : à deux éléments seulement (figure 12.17)
                materiau_cote_tete = MATERIAU_BOIS if TROIS else champ_garde(
                    st.selectbox, "Matériau, côté tête", "clous_materiau_cote_tete", MATERIAU_BOIS,
                    options=list(MATERIAUX_COTE_TETE),
                    help="Élément traversé par le clou, du côté de sa tête : bois, plaque d'acier ou panneau "
                    "structural (12.9.3.2). L'élément où pénètre la pointe est toujours en bois.",
                )
                MATERIAU_DE_LA_PLAQUE, epaisseur_proposee, cle_du_materiau = MATERIAUX_COTE_TETE[materiau_cote_tete]
                AVEC_PLAQUE = MATERIAU_DE_LA_PLAQUE is not None
                noms_des_epaisseurs = (
                    [("clous_t_tete", "côté tête"), ("clous_t_central", "central"), ("clous_t_pointe", "côté pointe")]
                    if TROIS else [(f"clous_t_tete{cle_du_materiau}", "côté tête"), ("clous_t_principal", "principal (côté pointe)")]
                )
                epaisseurs = []
                EPAISSEUR_INVALIDE = False
                for colonne, (cle, nom) in zip(st.columns(len(noms_des_epaisseurs)), noms_des_epaisseurs):
                    # Épaisseur par défaut : celle du matériau côté tête, 38 mm pour les éléments en bois
                    par_defaut = epaisseur_proposee if nom == "côté tête" else EPAISSEUR_PAR_DEFAUT
                    epaisseur = iu.champ(
                        f"Élément {nom} ({{unite}})", "dimension", key=cle, conteneur=colonne, min_value=0.0,
                        placeholder=iu.texte(par_defaut, "dimension"),
                        help="Épaisseur de l'élément, dans le sens du clou. "
                        f"Vide : {iu.texte(par_defaut, 'dimension')}.",
                    )
                    if not str(st.session_state.get(cle, "")).strip():
                        # Champ vide : la valeur proposée, écrite en gris dans le champ et répétée
                        # dessous pour que l'épaisseur calculée soit claire (datum-retours #32)
                        epaisseur = par_defaut
                        colonne.caption(f"= {iu.texte(epaisseur, 'dimension')}, par défaut")
                    elif not epaisseur:
                        # Texte illisible, hors des bornes ou 0 : message sous le champ (iu.champ) et aucun
                        # calcul (jamais l'épaisseur par défaut à la place d'une valeur entrée)
                        EPAISSEUR_INVALIDE = True
                    epaisseurs.append(epaisseur)

                # Bois de chaque élément (datum-retours #30) : G du tableau A.11, dans l'ordre des épaisseurs
                c1, c2, *autres_colonnes = st.columns(3 if TROIS else 2)
                plaque = None
                if not AVEC_PLAQUE:
                    bois_lateral = champ_garde(
                        c1.selectbox, "Bois, côté tête", "clous_bois_lateral", BOIS_PAR_DEFAUT, options=BOIS_OFFERTS,
                        help=AIDE_DU_BOIS + "Élément traversé par le clou, du côté de sa tête.",
                    )
                elif MATERIAU_DE_LA_PLAQUE in art_12_9_3.F_U_DE_LA_NOTE:
                    plaque = choisir_l_acier(MATERIAU_DE_LA_PLAQUE, cle_du_materiau, c1)
                else:
                    plaque = art_12_9_3.Plaque(MATERIAU_DE_LA_PLAQUE)
                    c1.caption(f"Panneau : $G$ = {plaque.G} (12.9.3.2)")
                F_U_MANQUANTE = AVEC_PLAQUE and plaque is None
                bois_principal = c2.selectbox(
                    "Bois, élément central" if TROIS else "Bois, élément principal",
                    options=BOIS_OFFERTS, index=BOIS_OFFERTS.index(BOIS_PAR_DEFAUT), key="clous_bois_principal",
                    help=AIDE_DU_BOIS
                    + ("Élément entre les deux autres." if TROIS else "Élément où pénètre la pointe du clou."),
                )
                if AVEC_PLAQUE:
                    # Un seul élément en bois : lui seul donne G et la colonne du tableau 12.25
                    bois_lateral = bois_principal
                les_bois = [bois_lateral, bois_principal]
                G_lateral, G_principal = G_du_bois(bois_lateral), G_du_bois(bois_principal)
                if TROIS:
                    bois_cote_pointe = champ_garde(
                        autres_colonnes[0].selectbox, "Bois, côté pointe", "clous_bois_cote_pointe",
                        BOIS_PAR_DEFAUT, options=BOIS_OFFERTS,
                        help=AIDE_DU_BOIS + "Élément où pénètre la pointe du clou. S'il est différent "
                        "de l'élément côté tête, la plus petite des deux densités est utilisée.",
                    )
                    les_bois.append(bois_cote_pointe)
                    # 12.9.3.2 n'a qu'un f_1 pour les deux éléments latéraux : la plus petite densité des deux
                    # (n_u augmente avec f_1, donc conservateur)
                    G_lateral = min(G_lateral, G_du_bois(bois_cote_pointe))

                # Colonne du tableau 12.25 proposée selon le bois des éléments ; bois différents : la 1re
                # colonne (espacements plus grands) dès qu'un des éléments la demande, pour respecter
                # les minimums de tous. Elle suit le bois choisi tant que l'utilisateur ne l'a pas changée à la
                # main ; sinon, un changement de bois garderait l'ancienne colonne (ex. 16 d_F au lieu de
                # 20 d_F pour le sapin de Douglas : non conservateur).
                colonnes_des_bois = {
                    art_12_9_2.categorie_d_essences_par_defaut(ESSENCES[bois][0])
                    for bois in les_bois
                }
                colonne_proposee = (
                    art_12_9_2.ESSENCES_DOUGLAS_PRUCHE_ET_THUYA
                    if art_12_9_2.ESSENCES_DOUGLAS_PRUCHE_ET_THUYA in colonnes_des_bois
                    else art_12_9_2.ESSENCES_EPS_ET_NORDIQUES
                )
                if st.session_state.get("clous_categorie_d_essences") in (
                    None, st.session_state.get("clous_categorie_d_essences_defaut")
                ):
                    st.session_state["clous_categorie_d_essences"] = colonne_proposee
                st.session_state["clous_categorie_d_essences_defaut"] = colonne_proposee

                # Angle, largeur de la face et chevauchement : disposition des clous (12.9.2.1)
                angle, largeur_de_la_face, largeur_continue, longueur_de_chevauchement, face_valide = choisir_la_face(
                    "clous", art_12_9_3.CLOU, AVEC_PLAQUE
                )
                if not face_valide:
                    EPAISSEUR_INVALIDE = True  # texte illisible : aucun calcul (comme une épaisseur)
                elements_valides("clous", not EPAISSEUR_INVALIDE)

            # --- 4. Étape « Conditions » : K_D, K_SF, traitement, espacements et coefficients J
            with CONDITIONS["clous"]:
                # K_D (12.2.1.7.1, 5.3.2) : tableau 5.1, ou 5.3.2.2 si les charges sont entrées
                DUREE = DUREES[st.radio(
                    "Durée d'application de la charge", options=DUREES, index=1, key="clous_duree_de_la_charge", horizontal=True
                )]
                CHARGES, SOURCE_KD = (
                    choisir_les_charges_de_K_D("clous_") if DUREE == "continue" else (None, "Tableau 5.1")
                )
                K_D_DE_L_ASSEMBLAGE = art_5_3.K_D_selon_les_charges(DUREE, **(CHARGES or {}))
                milieu_humide = st.checkbox(
                    "Utilisation en milieu humide", key="clous_milieu_humide", help="Tableau 12.1 (K_SF)."
                )
                vert_a_la_fabrication = st.checkbox(
                    "Bois vert à la fabrication de l'assemblage (> 19 %)",
                    key="clous_vert",
                    help="Tableau 12.1 (K_SF). À cocher si un des éléments est vert.",
                )
                bois_traite = st.checkbox(
                    "Bois traité", key="clous_bois_traite",
                    help="12.2.1.7.3 : aucune valeur de K_T pour les assemblages. À cocher si un des "
                    "éléments est traité : un avertissement rappelle quand des essais sont exigés.",
                )
                categorie_d_essences = st.segmented_control(
                    "Espacements (tableau 12.25)",
                    options=CATEGORIES_D_ESSENCES_DES_CLOUS,
                    key="clous_categorie_d_essences",
                    help="Colonne du tableau 12.25, selon la densité du bois. Thuya géant : choisir la 1re "
                    "colonne, même s'il est vendu avec les essences nordiques.",
                ) or colonne_proposee
                fil_de_bout = st.checkbox("Clouage en fil de bout ($J_E$ = 0.67)", key="clous_fil_de_bout")
                biais = st.checkbox(
                    "Clouage en biais ($J_A$ = 0.83)", key="clous_biais",
                    help="Deux éléments en bois seulement (12.9.3.1). Clous inclinés de 30° par rapport à la "
                    "verticale : leur pénétration est réduite.",
                )
                # Deux poses en biais (issues #217 et #221), avec leur propre géométrie et leur propre figure
                AU_BOUT = biais and champ_garde(
                    st.radio, "Pose en biais", "clous_pose_en_biais", POSES_EN_BIAIS[0], options=POSES_EN_BIAIS,
                    help="Bout d'une pièce sur l'autre (ex. montant sur lisse) : l'élément côté tête est la "
                    "pièce de bout et le clou entre à la distance $a$ (tableau 12.25) de son extrémité.",
                ) == art_12_9_3.POSE_AU_BOUT
                rivetes = st.checkbox(
                    "Clous rivetés du côté éloigné ($J_B$ = 1.6)", key="clous_rivetes",
                    disabled=TROIS, help="Deux éléments seulement (12.9.3.1) : le clou traverse "
                    "l'assemblage et il est replié.",
                )
                diaphragme = st.checkbox(
                    "Diaphragme ou mur de refend ($J_D$ = 1.3)", key="clous_diaphragme"
                )

            # --- 5. La charge N_f, à sa place au début de l'étape « Charge et nombre »
            N_f_clous = iu.champ(
                "$N_f$ ({unite})",
                "force",
                key="clous_nf",
                conteneur=COL_CHARGE,
                min_value=0.0,
                placeholder="Charge pondérée sur l'assemblage",
                icon=":material/input:",
                help="Charge pondérée sur l'assemblage (12.4.4.2), comparée à N_r (12.9.3.1).",
            )

            # --- 6. Le résultat, toujours affiché (valeurs par défaut au besoin)
            K_SF_clous = art_12_2.K_SF(
                art_12_2.CHARGES_LATERALES, bois_vert_a_la_fabrication=vert_a_la_fabrication, milieu_humide=milieu_humide
            )
            entrees_des_clous = dict(
                nombre_d_elements=nombre_d_elements,
                epaisseur_de_l_element_cote_tete=epaisseurs[0],
                epaisseur_de_l_element_principal=epaisseurs[1],
                epaisseur_de_l_element_cote_pointe=epaisseurs[2] if TROIS else None,
                G=G_lateral,
                G_de_l_element_principal=G_principal,
                categorie_d_essences=categorie_d_essences,
                K_D=K_D_DE_L_ASSEMBLAGE,
                K_SF=K_SF_clous,
                clouage_en_fil_de_bout=fil_de_bout,
                clouage_en_biais=biais,
                biais_au_bout=AU_BOUT,
                clous_rivetes=rivetes and not TROIS,
                diaphragme_ou_mur_de_refend=diaphragme,
                N_f=N_f_clous,
                source_K_D=SOURCE_KD,
                largeur_de_la_face=largeur_de_la_face,
                longueur_de_chevauchement=longueur_de_chevauchement,
                angle_entre_les_pieces=angle or 0,
                largeur_de_l_element_continu=largeur_continue,
                plaque=plaque,
            )
            # Nombre de clous entré par l'utilisateur, lu avant la création de son champ (plus bas). Vide :
            # le plus petit nombre tel que N_f <= N_r, ou NOMBRE_DE_CLOUS_PAR_DEFAUT sans charge N_f.
            n_F_entre = st.session_state.get("clous_n_F_entre")
            NOMBRE_A_PROPOSER = n_F_entre is None and bool(N_f_clous)
            # Dimension illisible ou f_u à entrer : rien n'est calculé, ni clou proposé ni N_r
            # Biais à trois éléments ou avec une plaque : refusé par le moteur. Un message le dit, au lieu de
            # « aucun clou ne convient » (la proposition essaie tous les clous et garde seulement un refus).
            BIAIS_REFUSE = biais and (TROIS or AVEC_PLAQUE)
            ENTREE_MANQUANTE = EPAISSEUR_INVALIDE or F_U_MANQUANTE or BIAIS_REFUSE
            n_F_entre_ou_par_defaut = n_F_entre or NOMBRE_DE_CLOUS_PAR_DEFAUT

            def verifier_le_clou(clou):
                """Trace d'un clou choisi, avec le nombre de clous entré ou proposé (ValueError : refusé)."""
                if NOMBRE_A_PROPOSER:
                    return art_12_9_3.verifier_avec_le_nombre_requis(clou, **entrees_des_clous)
                return art_12_9_3.verifier_resistance_laterale(clou, n_F=n_F_entre_ou_par_defaut, **entrees_des_clous)

            if not A_LA_MAIN:
                # Clou proposé : le clou de 3 po s'il convient, sinon le premier qui convient (None : aucun).
                # Nombre de clous proposé aussi : un autre clou est proposé si les clous n'entrent pas.
                if ENTREE_MANQUANTE:
                    propose = None
                elif NOMBRE_A_PROPOSER:
                    propose = art_12_9_3.proposer_un_assemblage(CLOUS_A_PROPOSER, **entrees_des_clous)
                else:
                    propose = art_12_9_3.premier_clou_accepte(
                        CLOUS_A_PROPOSER, n_F=n_F_entre_ou_par_defaut, **entrees_des_clous
                    )
                with PLACE_DE_LA_LISTE:
                    identifiant = st.selectbox(
                        "Clou",
                        options=[CLOU_PROPOSE, *LISTE_DES_CLOUS],
                        format_func=lambda i: (
                            (f"Proposé : {propose[0].nom}" if propose
                             else "Proposé" if ENTREE_MANQUANTE else "Proposé : aucun clou ne convient")
                            if i == CLOU_PROPOSE else LISTE_DES_CLOUS[i].nom
                        ),
                        key="clous_clou",
                        help="« Proposé » : Datum choisit un clou qui convient à l'assemblage (épaisseurs et "
                        "pénétration de 12.9.2.2), le clou de 3 po si possible. Tableaux A.21 (CSA B111) et "
                        "A.22 (ASTM F1667) ; d_F des clous vrillés : diamètre effectif (note * du tableau A.21).",
                    )
                if identifiant != CLOU_PROPOSE:
                    CLOU = LISTE_DES_CLOUS[identifiant]
                elif propose is not None:
                    CLOU = propose[0]
            clous_verifies = None
            with st.container(width=550):
                if EPAISSEUR_INVALIDE:
                    st.info("Corrigez la dimension entrée pour calculer $N_r$.", icon=":material/info:")
                elif F_U_MANQUANTE:
                    st.info("Entrez $f_u$ de l'acier pour calculer $N_r$.", icon=":material/info:")
                elif BIAIS_REFUSE:
                    st.error("Clouage en biais (12.9.3.1) : calculé pour deux éléments en bois seulement. Décochez "
                             "« Clouage en biais » ou changez l'assemblage.", icon=":material/error:")
                elif CLOU is None and not A_LA_MAIN:
                    st.error(
                        "Aucun clou de la liste ne respecte les épaisseurs et la pénétration minimales de "
                        "12.9.2.2 pour cet assemblage.", icon=":material/error:",
                    )
                elif CLOU is None:
                    st.info("Entrez le diamètre $d_F$ et la longueur du clou.", icon=":material/info:")
                else:
                    try:
                        # Clou proposé : sa trace est déjà calculée avec la proposition, pas deux fois
                        clous_verifies = (
                            propose[1] if not A_LA_MAIN and identifiant == CLOU_PROPOSE
                            else verifier_le_clou(CLOU)
                        )
                    except ValueError as error:
                        # Ex. clou choisi trop court (pénétration < 5 d_F, 12.9.2.2) : aucun calcul, jamais
                        # de valeur devinée. Un bouton revient au clou proposé, qui convient.
                        st.error(str(error), icon=":material/error:")
                        if not A_LA_MAIN and propose is not None:
                            st.button(
                                "Prendre le clou proposé",
                                key="bouton_clous_proposition",
                                on_click=_prendre_le_clou,
                                args=(CLOU_PROPOSE,),
                                icon=":material/auto_fix_high:",
                                help=propose[0].nom,
                            )
                    else:
                        NOTE[NOM_CLOUS] = clous_verifies
                        if bois_traite:
                            # 12.2.1.7.3 : pas de K_T pour les assemblages ; les éléments traités par
                            # ignifugation ou avec un produit qui réduit la résistance demandent des essais
                            # (avertissement visible sans refuser le calcul : décision de Gabriel, PR #190)
                            alerter(
                                "clous",
                                "Bois traité : 12.2.1.7.3 ne donne pas de $K_T$ pour les assemblages. Si le "
                                "traitement est ignifuge ou réduit la résistance, la résistance doit venir "
                                "d'essais documentés (4.3.2) : la $N_r$ affichée ne s'applique pas.",
                            )
                        if AVEC_PLAQUE:
                            # N_r ne couvre que les clous : le dire clairement (décision de Gabriel, 23 déc. 2026)
                            alerter("clous", art_12_9_3.NOTE_PLAQUE_NON_VERIFIEE)
                        with COL_RESISTANCE:  # à côté du champ N_f
                            afficher_resistance_et_verification(clous_verifies, "N_r")
                        if NOMBRE_A_PROPOSER:
                            n_F_propose = next(d.valeur for d in clous_verifies.donnees if d.symbole == "n_F")
                            st.markdown(
                                f"**Proposé : {n_F_propose} clou{'s' if n_F_propose > 1 else ''}**, {CLOU.nom}"
                            )
                            for note in clous_verifies.notes:
                                if note.startswith(art_12_9_3.DEBUT_NOTE_AUTRE_CLOU):
                                    st.caption(note)
                        # Mode de rupture qui gouverne : celui dont la valeur est n_u (12.9.3.2)
                        n_u_clous = clous_verifies.etape("n_u").valeur
                        ETAPE_DU_MODE = next(
                            e for e in etapes_des_modes(clous_verifies) if e.valeur == n_u_clous
                        )
                        st.caption(
                            f"Mode de rupture qui gouverne : {ETAPE_DU_MODE.article.split()[-1]} (12.9.3.2). "
                            f"$K_D = {cs(K_D_DE_L_ASSEMBLAGE)}$, $K_{{SF}} = {cs(K_SF_clous)}$."
                        )
                        afficher_la_disposition(clous_verifies, art_12_9_3.CLOU)
                        rappeler_la_disposition("clous", clous_verifies, "clous")

            # Champ du nombre de clous, à sa place réservée, sous la charge. Vide : le nombre proposé est écrit en
            # gris (« Proposé » seulement si aucun calcul n'est possible).
            n_F_calcule = None if clous_verifies is None else next(
                d.valeur for d in clous_verifies.donnees if d.symbole == "n_F"
            )
            with PLACE_DU_NOMBRE_DE_CLOUS:
                st.number_input(
                    "Nombre de clous, $n_F$",
                    min_value=1,
                    step=1,
                    value=None,
                    key="clous_n_F_entre",
                    placeholder="Proposé" if n_F_calcule is None else f"Proposé : {n_F_calcule}",
                    icon=":material/tag:",
                    help="Nombre d'attaches dans l'assemblage (12.9.3.1). Vide : Datum propose le plus petit "
                    f"nombre tel que N_f <= N_r ({NOMBRE_DE_CLOUS_PAR_DEFAUT} clous tant que N_f est vide).",
                )

            RESUMES["clous"] = (
                texte_des_elements(epaisseurs, materiau_cote_tete, les_bois, AVEC_PLAQUE, angle),
                texte_des_conditions(
                    DUREE, (True, "milieu humide" if milieu_humide else "milieu sec"), (vert_a_la_fabrication, "bois vert"),
                    (bois_traite, "bois traité"), (fil_de_bout, "fil de bout"), (biais, "en biais"),
                    (rivetes and not TROIS, "rivetés"), (diaphragme, "diaphragme"),
                ),
                "" if clous_verifies is None else f"{n_F_calcule} clou{'s' if n_F_calcule > 1 else ''} de "
                + (f"{CLOU.longueur_po} po ({CLOU.designation})" if CLOU.longueur_po and CLOU.designation
                   else f"{iu.texte(CLOU.longueur, 'dimension')}"),
            )
            if clous_verifies is not None and parcours.calcul_choisi() == "clous":  # sinon cachés : pas envoyés (rapidité)
                # Figure de l'assemblage (élévation et disposition proposée) et modes de rupture de 12.9.3.2
                apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
                afficher_la_figure(
                    "clous", (figure(clous_verifies, apparence.principale, apparence.accent, avec_section=False), 440))
                svg_des_modes = modes_de_rupture_des_clous(clous_verifies, accent=apparence.accent)
                with st.container(width=550):
                    st.caption("Modes de rupture de 12.9.3.2 : celui qui gouverne est encadré (rotules "
                               "plastiques en points, bois écrasé en gris).")
                st.image(svg_des_modes, width=round(440 / 360 * largeur_de_la_vue(svg_des_modes) * 0.8))
                with st.expander("Voir plus :", width=650):
                    afficher_voir_plus_des_clous(clous_verifies, ETAPE_DU_MODE)


# Vis à bois (12.11, issue #61) : même principe proactif que les clous. Dès l'ouverture, deux 2x6 S-P-F sont
# assemblés par 4 vis de calibre 10 et de 3 po. La résistance latérale (12.11.3) est toujours calculée ;
# l'arrachement (12.11.4), si l'utilisateur le demande. Un seul nombre de vis sert aux deux vérifications.
NOM_VIS = "Vis : résistance latérale (12.11.3)"
NOM_VIS_ARRACHEMENT = "Vis : arrachement (12.11.4)"
NOMBRE_DE_VIS_PAR_DEFAUT = 4
NOTE_SANS_INTERACTION = (
    "Charge latérale et arrachement en même temps : 12.11 ne donne pas d'équation d'interaction pour les vis à bois. "
    "Chaque charge est vérifiée séparément."
)
VIS_PROPOSEE = "Proposé"  # premier choix du calibre et de la longueur
VIS_AUTRE_LONGUEUR = "Autre longueur"
# Longueur affichée (ex. « 2 3/4 po (70 mm) ») -> longueur en mm (1 po = 25.4 mm)
_FRACTIONS = {0.0: "", 0.25: " 1/4", 0.5: " 1/2", 0.75: " 3/4"}
LONGUEURS_DES_VIS = {
    f"{int(po)}{_FRACTIONS[po % 1]} po ({po * 25.4:.0f} mm)": po * 25.4 for po in art_12_11_1.LONGUEURS_COURANTES_PO
}
# Ordre des vis proposées : calibre 10, le plus proche ensuite ; longueur de 3 po d'abord, puis de la plus courte à
# la plus longue
CALIBRES_A_PROPOSER = (10, 8, 12, 6)
LONGUEURS_A_PROPOSER = sorted(LONGUEURS_DES_VIS.values(), key=lambda longueur: (longueur != 3 * 25.4, longueur))
# Matériau de l'élément côté tête pour l'arrachement (12.11.4.3) : même choix que pour la charge latérale
MATERIAUX_DE_L_ARRACHEMENT = {
    None: art_12_11_4.BOIS,
    art_12_9_3.ACIER_DOUX_CSA_S16: art_12_11_4.ACIER,
    art_12_9_3.ACIER_FORME_A_FROID_CSA_S136: art_12_11_4.ACIER,
    art_12_9_3.PANNEAU_CONTREPLAQUE_SAPIN_DE_DOUGLAS: art_12_11_4.CONTREPLAQUE_OU_OSB,
    art_12_9_3.PANNEAU_CONTREPLAQUE_RESINEUX_CANADIENS_ET_OSB: art_12_11_4.CONTREPLAQUE_OU_OSB,
}


def dimension_ou_defaut(libelle: str, cle: str, colonne, par_defaut: float, aide: str) -> float | None:
    """
    Champ d'une dimension avec une valeur par défaut écrite en gris et répétée dessous (datum-retours #32).

    Returns:
        float | None: La dimension en mm ; la valeur par défaut si le champ est vide ; None si le texte entré est
            illisible ou nul (aucun calcul : jamais la valeur par défaut à la place d'une valeur entrée).
    """
    valeur, _ = iu.champ_avec_defaut(
        f"{libelle} ({{unite}})", "dimension", cle, par_defaut, colonne, min_value=0.0,
        help=f"{aide} Vide : {iu.texte(par_defaut, 'dimension')}.",
    )
    return valeur or None


if "vis" in OUVERTES:
    with ONGLETS["vis"]:
        if parcours.calcul_choisi() == "vis":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Vis à bois : résistance latérale (12.11.3) et arrachement (12.11.4)", "12.11.3")
        acces.avertir_si_en_test("vis")
        rappeler_l_arrachement("vis")  # ex. tire-fond, puis boulons, puis vis : la charge n'a pas suivi
        with st.container(horizontal_alignment="center"):
            # Étape « Charge et nombre » : places des charges, à côté des résistances
            PLACE_DE_L_ARRACHEMENT = st.container(width=550)
            COL_N_F, COL_N_R = st.columns(2, width=550)
            PLACE_DE_P_FW = st.container(width=550)
            # --- 1. Le nombre de vis et la vis : champs créés plus bas (ils dépendent de l'assemblage)
            with st.container(width=550):
                PLACE_DU_NOMBRE_DE_VIS = st.empty()
                PLACE_DE_LA_VIS = st.container()

            # --- 2. Étape « Éléments » : 2 ou 3 éléments (12.11.3.2), matériaux et épaisseurs
            with ELEMENTS["vis"]:
                st.session_state.setdefault("vis_nombre_d_elements", 2)
                VIS_TROIS = (st.segmented_control(
                    "Assemblage", options=(2, 3), format_func=lambda n: f"{n} éléments",
                    key="vis_nombre_d_elements", width="stretch",
                    help="12.11.3.2 : assemblages à deux ou à trois éléments seulement. La vis entre par "
                    "l'élément côté tête et sa pointe pénètre dans l'élément côté pointe.",
                ) or 2) == 3
                materiau_des_vis = MATERIAU_BOIS if VIS_TROIS else champ_garde(
                    st.selectbox, "Matériau, côté tête", "vis_materiau_cote_tete", MATERIAU_BOIS,
                    options=list(MATERIAUX_COTE_TETE),
                    help="Élément traversé par la vis, du côté de sa tête : bois, plaque d'acier ou panneau "
                    "structural (12.11.3.2). L'élément où pénètre la pointe est toujours en bois.",
                )
                MATERIAU_DE_LA_PLAQUE_DES_VIS, epaisseur_du_materiau, cle_du_materiau = (
                    MATERIAUX_COTE_TETE[materiau_des_vis]
                )
                VIS_AVEC_PLAQUE = MATERIAU_DE_LA_PLAQUE_DES_VIS is not None
                # (clé de l'épaisseur, nom de l'élément, épaisseur par défaut, clé du bois)
                elements_des_vis = [
                    (f"vis_t_tete{cle_du_materiau}", "côté tête", epaisseur_du_materiau, "vis_bois_lateral"),
                    ("vis_t_central", "central", EPAISSEUR_PAR_DEFAUT, "vis_bois_principal") if VIS_TROIS else
                    ("vis_t_principal", "principal (côté pointe)", EPAISSEUR_PAR_DEFAUT, "vis_bois_principal"),
                    *([("vis_t_pointe", "côté pointe", EPAISSEUR_PAR_DEFAUT, "vis_bois_cote_pointe")]
                      if VIS_TROIS else []),
                ]
                epaisseurs_des_vis = [
                    dimension_ou_defaut(f"Élément {nom}", cle, colonne, par_defaut,
                                        "Épaisseur de l'élément, dans le sens de la vis.")
                    for colonne, (cle, nom, par_defaut, _) in zip(st.columns(len(elements_des_vis)), elements_des_vis)
                ]
                VIS_ENTREE_INVALIDE = None in epaisseurs_des_vis
                plaque_des_vis, bois_des_vis = None, []
                for i, (colonne, (_, nom, _, cle)) in enumerate(zip(st.columns(len(elements_des_vis)), elements_des_vis)):
                    if i == 0 and VIS_AVEC_PLAQUE:
                        if MATERIAU_DE_LA_PLAQUE_DES_VIS in art_12_9_3.F_U_DE_LA_NOTE:
                            plaque_des_vis = choisir_l_acier(
                                MATERIAU_DE_LA_PLAQUE_DES_VIS, cle_du_materiau, colonne, "vis"
                            )
                        else:
                            plaque_des_vis = art_12_9_3.Plaque(MATERIAU_DE_LA_PLAQUE_DES_VIS)
                            colonne.caption(f"Panneau : $G$ = {plaque_des_vis.G} (12.11.3.2)")
                        continue
                    bois_des_vis.append(champ_garde(
                        colonne.selectbox, f"Bois, {nom.split(' (')[0]}", cle, BOIS_PAR_DEFAUT, options=BOIS_OFFERTS,
                        help=AIDE_DU_BOIS,
                    ))
                VIS_F_U_MANQUANTE = VIS_AVEC_PLAQUE and plaque_des_vis is None
                # Densités : l'élément principal (ou central) et l'élément latéral. À trois éléments, un seul f_1
                # pour les deux éléments latéraux : la plus petite densité des deux (conservateur)
                G_principal_des_vis = G_du_bois(bois_des_vis[0] if VIS_AVEC_PLAQUE else bois_des_vis[1])
                G_lateral_des_vis = min(G_du_bois(bois) for i, bois in enumerate(bois_des_vis) if i != 1)

                # Colonne du tableau 12.25 : même règle que pour les clous, la 1re (espacements plus grands) dès
                # qu'un des éléments la demande. Elle suit le bois tant qu'elle n'a pas été changée à la main.
                colonne_des_vis = (
                    art_12_9_2.ESSENCES_DOUGLAS_PRUCHE_ET_THUYA
                    if any(art_12_9_2.categorie_d_essences_par_defaut(ESSENCES[bois][0])
                           == art_12_9_2.ESSENCES_DOUGLAS_PRUCHE_ET_THUYA for bois in bois_des_vis)
                    else art_12_9_2.ESSENCES_EPS_ET_NORDIQUES
                )
                if st.session_state.get("vis_categorie_d_essences") in (
                    None, st.session_state.get("vis_categorie_d_essences_defaut")
                ):
                    st.session_state["vis_categorie_d_essences"] = colonne_des_vis
                st.session_state["vis_categorie_d_essences_defaut"] = colonne_des_vis

                # Angle, largeur de la face et chevauchement : disposition des vis (12.11.2.2)
                angle_des_vis, largeur_des_vis, largeur_continue_des_vis, chevauchement_des_vis, face_valide = (
                    choisir_la_face("vis", art_12_11_3.VIS_A_BOIS, VIS_AVEC_PLAQUE)
                )
                if not face_valide:
                    VIS_ENTREE_INVALIDE = True  # texte illisible : aucun calcul
                elements_valides("vis", not VIS_ENTREE_INVALIDE)

            # --- 3. Étape « Conditions »
            with CONDITIONS["vis"]:
                duree_des_vis = DUREES[st.radio(
                    "Durée d'application de la charge", options=DUREES, index=1, key="vis_duree_de_la_charge", horizontal=True
                )]
                charges_des_vis, SOURCE_KD_DES_VIS = (
                    choisir_les_charges_de_K_D("vis_") if duree_des_vis == "continue" else (None, "Tableau 5.1")
                )
                K_D_DES_VIS = art_5_3.K_D_selon_les_charges(duree_des_vis, **(charges_des_vis or {}))
                conditions_des_vis = dict(
                    milieu_humide=st.checkbox(
                        "Utilisation en milieu humide", key="vis_milieu_humide", help="Tableau 12.1 (K_SF)."
                    ),
                    bois_vert_a_la_fabrication=st.checkbox(
                        "Bois vert à la fabrication de l'assemblage (> 19 %)", key="vis_vert",
                        help="Tableau 12.1 (K_SF). À cocher si un des éléments est vert.",
                    ),
                )
                vis_bois_traite = st.checkbox(
                    "Bois traité", key="vis_bois_traite",
                    help="12.2.1.7.3 : aucune valeur de K_T pour les assemblages. À cocher si un des "
                    "éléments est traité : un avertissement rappelle quand des essais sont exigés.",
                )
                categorie_des_vis = st.segmented_control(
                    "Espacements (tableau 12.25)", options=CATEGORIES_D_ESSENCES_DES_CLOUS,
                    key="vis_categorie_d_essences",
                    help="12.11.2.2 renvoie au tableau 12.25 : colonne selon la densité du bois. Thuya géant : "
                    "choisir la 1re colonne, même s'il est vendu avec les essences nordiques.",
                ) or colonne_des_vis
                vis_fil_de_bout = st.checkbox("Vis dans le bois de bout ($J_E$ = 0.67)", key="vis_fil_de_bout")
                vis_biais = st.checkbox(
                    "Vissage en biais ($J_A$ = 0.83)", key="vis_biais",
                    help="Deux éléments en bois seulement (12.11.3.1). Vis inclinées de 30° par rapport à la "
                    "verticale : leur pénétration est réduite.",
                )
                VIS_AU_BOUT = vis_biais and champ_garde(
                    st.radio, "Pose en biais", "vis_pose_en_biais", POSES_EN_BIAIS[0], options=POSES_EN_BIAIS,
                    help="Bout d'une pièce sur l'autre (ex. montant sur lisse) : l'élément côté tête est la "
                    "pièce de bout et la vis entre à la distance $a$ (tableau 12.25) de son extrémité.",
                ) == art_12_9_3.POSE_AU_BOUT

            # --- 4. Arrachement, en option (12.11.4 : deux éléments seulement, décision de Gabriel, 1er janv.
            # 2027 ; rien dans la norme sur une vis inclinée tirée en arrachement)
            with PLACE_DE_L_ARRACHEMENT:
                ARRACHEMENT_DEMANDE = st.toggle(
                    "Vérifier aussi l'arrachement (12.11.4)", key="vis_arrachement",
                    help="Charge dans l'axe des vis. Vérifié pour deux éléments seulement, sans vissage en biais.",
                )
                VIS_ARRACHEMENT = ARRACHEMENT_DEMANDE and not VIS_TROIS and not vis_biais
                if ARRACHEMENT_DEMANDE and not VIS_ARRACHEMENT:
                    # Jamais ignoré en silence : la ligne 12.11.4 reste « Non calculé » au Résumé
                    ALERTES["vis"].append("Arrachement demandé, mais non calculé.")
                    st.error("Arrachement non calculé : vérifié pour deux éléments seulement, sans vissage en "
                             "biais. La charge $P_{fw}$ n'est pas vérifiée et ne compte pas dans le nombre de vis proposé.",
                             icon=":material/error:")

            # --- 5. Les charges
            N_f_vis = iu.champ(
                "$N_f$ ({unite})", "force", key="vis_nf", conteneur=COL_N_F, min_value=0.0,
                placeholder="Charge latérale pondérée", icon=":material/input:",
                help="Charge latérale pondérée sur l'assemblage (12.4.4.2), comparée à N_r (12.11.3.1).",
            )
            P_fw_vis = None
            if VIS_ARRACHEMENT:
                COL_P_FW, COL_P_R = PLACE_DE_P_FW.columns(2)
                P_fw_vis = iu.champ(
                    "$P_{fw}$ ({unite})", "force", key="vis_pfw", conteneur=COL_P_FW, min_value=0.0,
                    placeholder="Charge d'arrachement pondérée", icon=":material/input:",
                    help="Charge d'arrachement pondérée sur l'assemblage, comparée à la moindre de P_rw et de P_pt "
                    "(12.11.4.1).",
                )

            entrees_des_vis = dict(
                nombre_d_elements=3 if VIS_TROIS else 2,
                epaisseur_de_l_element_cote_tete=epaisseurs_des_vis[0],
                epaisseur_de_l_element_principal=epaisseurs_des_vis[1],
                epaisseur_de_l_element_cote_pointe=epaisseurs_des_vis[2] if VIS_TROIS else None,
                G=G_lateral_des_vis, G_de_l_element_principal=G_principal_des_vis,
                categorie_d_essences=categorie_des_vis, K_D=K_D_DES_VIS,
                K_SF=art_12_2.K_SF(art_12_2.CHARGES_LATERALES, **conditions_des_vis),
                vis_posees_dans_le_bois_de_bout=vis_fil_de_bout, vissage_en_biais=vis_biais, biais_au_bout=VIS_AU_BOUT,
                plaque=plaque_des_vis, source_K_D=SOURCE_KD_DES_VIS,
                largeur_de_la_face=largeur_des_vis, longueur_de_chevauchement=chevauchement_des_vis,
                angle_entre_les_pieces=angle_des_vis, largeur_de_l_element_continu=largeur_continue_des_vis,
            )
            VIS_BIAIS_REFUSE = vis_biais and (VIS_TROIS or VIS_AVEC_PLAQUE)
            CALCUL_DES_VIS_POSSIBLE = not (VIS_ENTREE_INVALIDE or VIS_F_U_MANQUANTE or VIS_BIAIS_REFUSE)

            acier_cote_tete = MATERIAUX_DE_L_ARRACHEMENT[MATERIAU_DE_LA_PLAQUE_DES_VIS] == art_12_11_4.ACIER

            def entrees_de_l_arrachement_de(calibre, longueur, longueur_filetee, d_w) -> dict:
                """Arguments de 12.11.4 pour une vis (charge d'arrachement : même assemblage que N_f)."""
                return dict(
                    calibre=calibre, longueur_de_la_vis=longueur, longueur_filetee=longueur_filetee,
                    t_1=epaisseurs_des_vis[0], epaisseur_de_l_element_cote_pointe=epaisseurs_des_vis[1],
                    G=G_principal_des_vis,
                    G_de_l_element_cote_tete=None if VIS_AVEC_PLAQUE else G_lateral_des_vis,
                    materiau_cote_tete=MATERIAUX_DE_L_ARRACHEMENT[MATERIAU_DE_LA_PLAQUE_DES_VIS],
                    d_w=d_w, f_u=plaque_des_vis.f_u if acier_cote_tete else None, K_D=K_D_DES_VIS,
                    K_SF=art_12_2.K_SF(art_12_2.CHARGES_D_ARRACHEMENT, **conditions_des_vis),
                    vis_posees_dans_le_fil_de_bout=vis_fil_de_bout, source_K_D=SOURCE_KD_DES_VIS,
                )

            def nombre_pour_l_arrachement(calibre, longueur) -> int:
                """Vis requises pour P_fw, avec la partie filetée et la tête entrées, sinon courantes."""
                filet = iu.valeur_deja_entree("vis_longueur_filetee", "dimension")
                tete = iu.valeur_deja_entree("vis_d_w", "dimension") if acier_cote_tete else None
                return art_12_11_4.nombre_requis(P_fw_vis, **entrees_de_l_arrachement_de(
                    calibre, longueur, filet or art_12_11_1.longueur_filetee_courante(longueur),
                    (tete or art_12_11_1.D_W_COURANTS[calibre]) if acier_cote_tete else None,
                ))

            # --- 6. La vis, à sa place sous la charge : calibre et longueur proposés, choisis ou entrés
            with PLACE_DE_LA_VIS:
                COL_CALIBRE, COL_LONGUEUR = st.columns(2)
                # Choix lus avant la création des champs : le texte « Proposé : … » en dépend
                calibre_choisi = st.session_state.get("vis_calibre", VIS_PROPOSEE)
                longueur_choisie = st.session_state.get("vis_longueur", VIS_PROPOSEE)
                longueur_a_la_main = None
                if longueur_choisie == VIS_AUTRE_LONGUEUR:
                    longueur_a_la_main = iu.champ(
                        "Longueur de la vis ({unite})", "dimension", key="vis_longueur_entree", min_value=0.0,
                        placeholder="Longueur",
                    )
                calibres = CALIBRES_A_PROPOSER if calibre_choisi == VIS_PROPOSEE else (calibre_choisi,)
                longueurs = (
                    LONGUEURS_A_PROPOSER if longueur_choisie == VIS_PROPOSEE
                    else [longueur_a_la_main] if longueur_choisie == VIS_AUTRE_LONGUEUR
                    else [LONGUEURS_DES_VIS[longueur_choisie]]
                )
                VIS_CHOISIE_AU_COMPLET = VIS_PROPOSEE not in (calibre_choisi, longueur_choisie)
                LONGUEUR_MANQUANTE = longueurs == [None]
                vis, RAISON_AUTRE_VIS = None, ""
                if CALCUL_DES_VIS_POSSIBLE and not LONGUEUR_MANQUANTE:
                    vis_a_essayer = [(c, l) for c in calibres for l in longueurs]
                    if VIS_CHOISIE_AU_COMPLET:
                        vis = vis_a_essayer[0]
                    elif (N_f_vis or P_fw_vis) and st.session_state.get("vis_n_F_entre") is None:
                        # Nombre de vis proposé aussi : une autre vis est proposée si elles n'entrent pas (12.11.2.2)
                        vis, RAISON_AUTRE_VIS = (
                            art_12_11_3.proposer_une_vis(
                                vis_a_essayer, N_f_vis, nombre_pour_l_arrachement if P_fw_vis else None,
                                **entrees_des_vis) or (None, ""))
                    else:
                        vis = art_12_11_3.premiere_vis_acceptee(vis_a_essayer, **entrees_des_vis)
                nom_de_la_longueur = {valeur: nom for nom, valeur in LONGUEURS_DES_VIS.items()}
                COL_CALIBRE.selectbox(
                    "Calibre de la vis", options=[VIS_PROPOSEE, *art_12_11_1.CALIBRES], key="vis_calibre",
                    format_func=lambda c: f"{c} : {vis[0]}" if c == VIS_PROPOSEE and vis else str(c),
                    help="Vis à bois ASME B18.6.1 des calibres 6 à 12 (tableau 12.27). « Proposé » : Datum choisit "
                    "une vis qui respecte les épaisseurs et la pénétration de 12.11.2.4, le calibre 10 si possible.",
                )
                COL_LONGUEUR.selectbox(
                    "Longueur de la vis", options=[VIS_PROPOSEE, *LONGUEURS_DES_VIS, VIS_AUTRE_LONGUEUR],
                    key="vis_longueur",
                    format_func=lambda l: f"{l} : {nom_de_la_longueur.get(vis[1], '')}"
                    if l == VIS_PROPOSEE and vis else l,
                    help="Longueurs courantes ; confirmer la disponibilité auprès du fournisseur.",
                )

            # --- 7. Entrées propres à l'arrachement : partie filetée et, avec l'acier, tête de la vis
            entrees_de_l_arrachement = None
            if VIS_ARRACHEMENT and vis:
                with st.container(width=550):
                    COL_FILET, COL_TETE = st.columns(2)
                    longueur_filetee = dimension_ou_defaut(
                        "Partie filetée", "vis_longueur_filetee", COL_FILET,
                        art_12_11_1.longueur_filetee_courante(vis[1]),
                        "Longueur filetée, à partir de la pointe. Environ les 2/3 de la vis (manuel CWC 2021, p. 399).",
                    )
                    d_w = dimension_ou_defaut(
                        "$d_w$", "vis_d_w", COL_TETE, art_12_11_1.D_W_COURANTS[vis[0]],
                        "Diamètre de la tête de la vis (12.11.4.3 a)). Valeur courante du manuel CWC 2021, p. 401.",
                    ) if acier_cote_tete else None
                if longueur_filetee and (d_w or not acier_cote_tete):
                    entrees_de_l_arrachement = entrees_de_l_arrachement_de(*vis, longueur_filetee, d_w)

            # --- 8. Le résultat
            vis_verifiees = arrachement_verifie = None
            with st.container(width=550):
                if VIS_ENTREE_INVALIDE or (LONGUEUR_MANQUANTE and longueur_a_la_main is None
                                           and str(st.session_state.get("vis_longueur_entree", "")).strip()):
                    st.info("Corrigez la dimension entrée pour calculer $N_r$.", icon=":material/info:")
                elif VIS_F_U_MANQUANTE:
                    st.info("Entrez $f_u$ de l'acier pour calculer $N_r$.", icon=":material/info:")
                elif VIS_BIAIS_REFUSE:
                    st.error("Vissage en biais (12.11.3.1) : calculé pour deux éléments en bois seulement. Décochez "
                             "« Vissage en biais » ou changez l'assemblage.", icon=":material/error:")
                elif LONGUEUR_MANQUANTE:
                    st.info("Entrez la longueur de la vis.", icon=":material/info:")
                elif vis is None:
                    st.error("Aucune vis courante de ce choix ne respecte les épaisseurs et la pénétration minimales "
                             "de 12.11.2.4 pour cet assemblage.", icon=":material/error:")
                else:
                    entrees_des_vis |= dict(calibre=vis[0], longueur_de_la_vis=vis[1])
                    n_F_des_vis = st.session_state.get("vis_n_F_entre")
                    source_n_F = ""
                    try:
                        # Nombre proposé : le plus petit qui suffit pour les deux charges entrées
                        if n_F_des_vis is None:
                            requis = []
                            if N_f_vis:
                                requis.append(art_12_11_3.nombre_requis(N_f_vis, **entrees_des_vis))
                            if P_fw_vis and entrees_de_l_arrachement:
                                try:
                                    requis.append(art_12_11_4.nombre_requis(P_fw_vis, **entrees_de_l_arrachement))
                                except ValueError:
                                    pass  # arrachement refusé : message plus bas ; N_r reste calculée
                            n_F_des_vis = max(requis, default=NOMBRE_DE_VIS_PAR_DEFAUT)
                            source_n_F = art_12_11_1.SOURCE_N_F_PROPOSE if requis else ""
                        # Nombre proposé : une vis de plus au besoin pour centrer le groupe ; nombre entré : respecté
                        verifier = (art_12_11_3.verifier_avec_le_nombre_propose if source_n_F
                                    else art_12_11_3.verifier_resistance_laterale)
                        vis_verifiees = verifier(
                            n_F=n_F_des_vis, N_f=N_f_vis, source_n_F=source_n_F, **entrees_des_vis
                        )
                        nombre_verifie = next(d for d in vis_verifiees.donnees if d.symbole == "n_F")
                        n_F_des_vis, source_n_F = nombre_verifie.valeur, nombre_verifie.source
                        if RAISON_AUTRE_VIS:
                            vis_verifiees.ajouter_note(RAISON_AUTRE_VIS)
                        NOTE[NOM_VIS] = vis_verifiees
                    except ValueError as error:
                        st.error(str(error), icon=":material/error:")
                    if vis_verifiees is not None and VIS_ARRACHEMENT:
                        if entrees_de_l_arrachement is None:
                            st.info("Corrigez la dimension entrée pour calculer l'arrachement.", icon=":material/info:")
                        else:
                            try:
                                arrachement_verifie = art_12_11_4.verifier_resistance_a_l_arrachement(
                                    n_F=n_F_des_vis, P_fw=P_fw_vis, source_n_F=source_n_F, **entrees_de_l_arrachement
                                )
                                # Valeurs proposées, pas entrées : « † » au Résumé et dans la note (issue #209)
                                for cle, nom, source in (
                                    ("vis_longueur_filetee", "Longueur de la partie filetée", "2/3 de la vis, p. 399"),
                                    ("vis_d_w", "Diamètre de la tête, d_w", "tableau 7.5, p. 401"),
                                ):
                                    if (cle != "vis_d_w" or acier_cote_tete) and not str(
                                            st.session_state.get(cle, "")).strip():
                                        arrachement_verifie.ajouter_valeur_par_defaut(
                                            f"{nom} : valeur courante du manuel CWC 2021, vol. 1 ({source})."
                                        )
                                NOTE[NOM_VIS_ARRACHEMENT] = arrachement_verifie
                            except ValueError as error:  # ex. fil de bout (12.11.4.4)
                                st.error(str(error), icon=":material/error:")

            if vis_verifiees is not None:
                with COL_N_R:
                    afficher_resistance_et_verification(vis_verifiees, "N_r")
                if arrachement_verifie is not None:
                    with COL_P_R:
                        afficher_resistance_et_verification(
                            arrachement_verifie, art_12_11_4.symbole_de_la_resistance(arrachement_verifie)
                        )
                with st.container(width=550):
                    if source_n_F:
                        st.markdown(f"**Proposé : {n_F_des_vis} vis**, calibre {vis[0]}, "
                                    f"{nom_de_la_longueur.get(vis[1]) or iu.texte(vis[1], 'dimension')}")
                        if RAISON_AUTRE_VIS:
                            st.caption(RAISON_AUTRE_VIS)
                    if vis_bois_traite:
                        alerter(
                            "vis",
                            "Bois traité : 12.2.1.7.3 ne donne pas de $K_T$ pour les assemblages. Si le traitement est "
                            "ignifuge ou réduit la résistance, la résistance doit venir d'essais documentés (4.3.2) : "
                            "les résistances affichées ne s'appliquent pas.",
                        )
                    if VIS_AVEC_PLAQUE:
                        alerter("vis", art_12_9_3.NOTE_PLAQUE_NON_VERIFIEE)
                    if arrachement_verifie is not None and arrachement_verifie.valeurs_par_defaut:
                        st.info("Arrachement calculé avec des valeurs par défaut, à confirmer pour la vis choisie. "
                                + " ".join(arrachement_verifie.valeurs_par_defaut), icon=":material/info:")
                    if N_f_vis and P_fw_vis and arrachement_verifie is not None:
                        # Aucune équation d'interaction en 12.11 : dit à l'écran et dans la note PDF
                        alerter("vis", NOTE_SANS_INTERACTION)
                        for trace in (vis_verifiees, arrachement_verifie):
                            trace.ajouter_note(NOTE_SANS_INTERACTION)
                    n_u_des_vis = vis_verifiees.etape("n_u").valeur
                    MODE_DES_VIS = next(e for e in etapes_des_modes(vis_verifiees) if e.valeur == n_u_des_vis)
                    st.caption(
                        f"Mode de rupture qui gouverne : {MODE_DES_VIS.article.split()[-1]} (12.11.3.2). "
                        f"$K_D = {cs(K_D_DES_VIS)}$, $K_{{SF}} = {cs(entrees_des_vis['K_SF'])}$."
                    )
                    afficher_la_disposition(vis_verifiees, art_12_11_3.VIS_A_BOIS)
                    rappeler_la_disposition("vis", vis_verifiees, "vis")
                    for note in vis_verifiees.notes:
                        if note.startswith("12.11.2.1"):  # avant-trous exigés (G >= 0.50) : à savoir pour la pose
                            st.info(note, icon=":material/info:")

            with PLACE_DU_NOMBRE_DE_VIS:
                st.number_input(
                    "Nombre de vis, $n_F$", min_value=1, step=1, value=None, key="vis_n_F_entre",
                    placeholder="Proposé" if vis_verifiees is None else f"Proposé : {n_F_des_vis}",
                    icon=":material/tag:",
                    help="Nombre d'attaches dans l'assemblage (12.11.3.1). Vide : Datum propose le plus petit nombre "
                    f"qui suffit pour les charges entrées ({NOMBRE_DE_VIS_PAR_DEFAUT} vis sans charge).",
                )

            RESUMES["vis"] = (
                texte_des_elements(epaisseurs_des_vis, materiau_des_vis, bois_des_vis, VIS_AVEC_PLAQUE, angle_des_vis),
                texte_des_conditions(
                    duree_des_vis, (True, "milieu humide" if conditions_des_vis["milieu_humide"] else "milieu sec"),
                    (conditions_des_vis["bois_vert_a_la_fabrication"], "bois vert"), (vis_bois_traite, "bois traité"),
                    (vis_fil_de_bout, "bois de bout"), (vis_biais, "en biais"),
                ),
                "" if vis_verifiees is None else f"{n_F_des_vis} vis, calibre {vis[0]}, "
                f"{nom_de_la_longueur.get(vis[1]) or iu.texte(vis[1], 'dimension')}",
            )
            if vis_verifiees is not None and parcours.calcul_choisi() == "vis":  # sinon cachés : pas envoyés (rapidité)
                apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
                afficher_la_figure("vis", *(
                    (figure(trace, apparence.principale, apparence.accent, avec_section=False),
                     440 if trace is vis_verifiees else 330)
                    for trace in (vis_verifiees, arrachement_verifie) if trace is not None
                ))
                svg_des_modes = modes_de_rupture_des_clous(vis_verifiees, accent=apparence.accent)
                with st.container(width=550):
                    st.caption("Modes de rupture de 12.11.3.2 : celui qui gouverne est encadré (rotules "
                               "plastiques en points, bois écrasé en gris).")
                st.image(svg_des_modes, width=round(440 / 360 * largeur_de_la_vue(svg_des_modes) * 0.8))
                with st.expander("Voir plus :", width=650):
                    afficher_voir_plus_des_vis(vis_verifiees, MODE_DES_VIS)
                    if arrachement_verifie is not None:
                        for etape in arrachement_verifie.etapes:
                            if etape.article.startswith("12.11.4"):
                                afficher_une_etape(etape)


# Boulons (12.4, issue #61) : même principe proactif. Dès l'ouverture, un 4x6 S-P-F entre deux plaques d'acier de
# 6 mm est calculé avec 4 boulons de 1/2 po. Toutes les exigences de 12.4.4.2 sont vérifiées (rupture ductile et
# ruptures fragiles) : la valeur affichée est la charge N_f maximale permise par la plus sévère.
NOM_BOULONS = "Boulons : résistance latérale (12.4.4)"
# Texte affiché -> (plaques d'acier, 0 pour du bois ; nombre d'éléments)
ASSEMBLAGES_BOULONNES = {
    "Bois entre deux plaques d'acier": (2, 3),
    "Bois et une plaque d'acier": (1, 2),
    "Trois éléments en bois": (0, 3),
    "Deux éléments en bois": (0, 2),
}
SENS_DE_LA_CHARGE = ("Traction", "Compression")
_NOMS_DES_DIAMETRES = {0.5: "1/2 po", 0.625: "5/8 po", 0.75: "3/4 po", 0.875: "7/8 po", 1.0: "1 po"}
DIAMETRES_DES_BOULONS = {
    f"{_NOMS_DES_DIAMETRES[po]} ({po * 25.4:.1f} mm)": po * 25.4 for po in art_12_4_3.DIAMETRES_COURANTS_PO
}
ACIERS_DES_PLAQUES = {
    nom: valeurs for nom, valeurs in MATERIAUX_COTE_TETE.items() if valeurs[0] in art_12_9_3.F_U_DE_LA_NOTE
}
GROUPES_D_ESSENCES = {bois: essence for bois, (essence, E) in ESSENCES.items() if E == 0}


CLASSES_REMPLACEES = []  # classes prises par Datum, à confirmer (« † » au Résumé et dans la note)


def nom_de_la_classe(classe: art_12_4_4_2.ClasseDeBois) -> str:
    """Ex. « n1-n2 », « const (charpente légère) » ou « MSR 1650-1.5 »."""
    if classe.categorie in ("MSR", "MEL"):
        return f"{classe.categorie} {classe.classe}"
    return classe.classe + (" (charpente légère)" if classe.categorie == "Light" else "")


def choisir_la_piece(nom: str, cle: str, colonne, par_defaut: str):
    """
    Pièce, essence et classe d'un élément en bois boulonné.

    Args:
        nom (str): Ex. « Élément latéral ».
        cle (str): Début de la clé des champs, ex. « boulons_lateral ».
        colonne: Colonne de la page où placer les champs.
        par_defaut (str): Pièce proposée, ex. « 2x6 ».

    Returns:
        tuple | None: (dimensions de la pièce, groupe d'essences, classe) ; None si la pièce est refusée (message
            affiché).
    """
    texte = champ_garde(
        colonne.text_input, nom, f"{cle}_piece", par_defaut, icon=":material/straighten:",
        help="Épaisseur (dans le sens du boulon) x hauteur. Ex. : 2x6 ; 4x6 vert ; 89 x 140 mm. Même écriture que "
        "la page Bois de sciage.",
    )
    essence = GROUPES_D_ESSENCES[champ_garde(
        colonne.selectbox, "Essence", f"{cle}_bois", BOIS_PAR_DEFAUT, options=list(GROUPES_D_ESSENCES),
    )]
    try:
        piece = tableau_A_3.dimensions_de_la_piece(lire_piece(texte))
        if piece.nombre_de_plis != 1:
            raise ValueError("éléments composés non offerts pour les boulons : entrer un seul pli")
        offertes = art_12_4_4_2.classes_de_bois(piece.b, piece.d, essence)
    except ValueError as error:
        colonne.error(f"« {texte} » : {str(error).rstrip('.')}.", icon=":material/error:")
        return None
    colonne.caption(f"$t$ = {iu.texte(piece.b, 'dimension')}, $d$ = {iu.texte(piece.d, 'dimension')}")
    par_nom = {nom_de_la_classe(classe): classe for classe in offertes}
    # La classe choisie reste la même quand la pièce ou l'essence change, si elle est encore offerte : une classe plus
    # résistante prise en silence serait non conservatrice. Sinon, la 2e de la liste (ex. n° 1/n° 2), comme dans la
    # page Bois de sciage : la classe voulue est retenue, un message reste affiché (et va dans la note) jusqu'à ce
    # que l'utilisateur choisisse, et elle revient dès que la pièce l'offre de nouveau.
    cle_de_la_classe, cle_voulue = f"{cle}_classe", f"_{cle}_classe_voulue"
    choisie = st.session_state.get(cle_voulue) or st.session_state.get(
        cle_de_la_classe, st.session_state.get(f"_boulons_garde_{cle_de_la_classe}"))
    classe_par_defaut = list(par_nom)[1]
    if choisie in par_nom:
        st.session_state[cle_de_la_classe], st.session_state[cle_voulue] = choisie, None
    elif choisie is not None:
        if st.session_state.get(cle_de_la_classe) not in par_nom:
            st.session_state[cle_de_la_classe] = classe_par_defaut
        st.session_state[cle_voulue] = choisie
    classe = champ_garde(
        colonne.selectbox, "Classe", cle_de_la_classe, classe_par_defaut, options=list(par_nom),
        help="Résistances f_v et f_t des tableaux 6.4 à 6.9 (ruptures fragiles).",
        on_change=lambda: st.session_state.update({cle_voulue: None}),  # choix de l'utilisateur : plus de message
    )
    if st.session_state.get(cle_voulue):
        colonne.warning(f"Classe « {choisie} » non offerte pour cette pièce : calcul fait avec « {classe} ». "
                        "Choisissez la classe.", icon=":material/warning:")
        CLASSES_REMPLACEES.append(f"{nom} : classe « {classe} », car « {choisie} » n'est pas offerte pour cette pièce.")
    return piece, essence, par_nom[classe]


def afficher_voir_plus_des_boulons(resultat) -> None:
    """
    « Voir plus » de l'onglet Boulons : N_r (rupture ductile), chaque résistance aux ruptures fragiles, puis la charge
    N_f maximale. Le détail complet est dans la note PDF.
    """
    n_u = resultat.etape("n_u")
    mode = next(e for e in etapes_des_modes(resultat) if e.valeur == n_u.valeur)
    st.markdown(f"{n_u.article} Mode {mode.article.split()[-1]} : $n_u = {mode.formule} = {cs(n_u.valeur)}$ N")
    debuts = ("Résistance latérale ductile pondérée", "Résistance pondérée", "Charge pondérée N_f maximale")
    for etape in resultat.etapes:
        if etape.symbole == "n_u" or not etape.description.startswith(debuts):
            continue
        fin = f"{cs(etape.valeur)}$ N $= {valeur_de_l_etape(etape)}$"
        # Charge maximale : la valeur seule (sa formule nomme les éléments, trop longue pour un cellulaire)
        formule = "" if etape.description.startswith("Charge") else f"{etape.formule} = "
        st.markdown(f"{etape.article} {avec_les_symboles(etape.description)} : ${formule}{fin}")


if "boulons" in OUVERTES:
    with ONGLETS["boulons"]:
        if parcours.calcul_choisi() == "boulons":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Boulons : résistance latérale (12.4.4)", "12.4.4")
        acces.avertir_si_en_test("boulons")
        rappeler_l_arrachement("boulons")
        with st.container(horizontal_alignment="center"):
            # Étape « Charge et nombre » : la charge à côté de la résistance, puis les boulons
            COL_N_F_BOULONS, COL_N_R_BOULONS = st.columns(2, width=550)
            with st.container(width=550):
                # --- 1. Le nombre de boulons : champs créés plus bas (la proposition dépend de l'assemblage)
                COL_DIAMETRE, COL_SENS = st.columns(2)
                PLACE_DU_NOMBRE_DE_BOULONS = st.empty()
                PLACE_DES_ESPACEMENTS = st.container()
                d_F_des_boulons = DIAMETRES_DES_BOULONS[COL_DIAMETRE.selectbox(
                    "Diamètre du boulon, $d_F$", options=list(DIAMETRES_DES_BOULONS), key="boulons_diametre",
                    help="Boulons ASTM A307 ou SAE J429, nuance 2 : f_y = 310 MPa (12.4.4.3.3.3). Trous de 2 mm de "
                    "plus que le boulon, le maximum de 12.2.2.2.1 (prudent).",
                )]
                BOULONS_EN_TRACTION = (COL_SENS.segmented_control(
                    "Charge", options=SENS_DE_LA_CHARGE, default="Traction", key="boulons_sens", width="stretch",
                    help="Traction : la charge tire l'élément, parallèlement à son fil, vers son extrémité assemblée "
                    "(cisaillement de file, déchirement de groupe et traction nette). Compression : le "
                    "déchirement et la traction nette sont sans objet (12.4.4.5).",
                ) or "Traction") == "Traction"

            # --- 2. Étape « Éléments »
            with ELEMENTS["boulons"]:
                PLAQUES_DES_BOULONS, ELEMENTS_DES_BOULONS = ASSEMBLAGES_BOULONNES[st.selectbox(
                    "Assemblage", options=list(ASSEMBLAGES_BOULONNES), key="boulons_assemblage",
                    help="12.4.4.3.2 : deux ou trois éléments. À trois éléments, les deux éléments latéraux sont "
                    "identiques.",
                )]
                BOULONS_AVEC_ACIER = PLAQUES_DES_BOULONS > 0
                # Angle entre la charge et le fil de l'élément principal. La charge suit l'élément incliné (élément latéral
                # ou plaque d'acier) : c'est aussi l'angle entre les deux pièces. Le groupe suit les deux directions.
                memoire_des_entrees.convertir_les_anciennes_entrees(st.session_state)  # séance ouverte pendant une mise à jour
                ANGLE_DES_BOULONS = st.number_input(
                    "Angle entre les pièces, $\\theta$ (°)", min_value=0, max_value=90, value=0, step=15, key="boulons_angle",
                    help="Entre la charge et le fil de l'élément principal (ou du bois, avec des plaques d'acier). La "
                    "charge est dans l'axe de l'élément latéral ou de la plaque. 0° : pièces parallèles. Au-dessus de 0°, "
                    "le fendage de l'élément principal est vérifié (12.4.4.7).",
                )
                COL_1, COL_2 = st.columns(2)
                plaque_des_boulons = epaisseur_de_la_plaque = piece_laterale = None
                if BOULONS_AVEC_ACIER:
                    acier_des_boulons = champ_garde(
                        COL_1.selectbox, "Acier" if PLAQUES_DES_BOULONS == 1 else "Acier des deux plaques",
                        "boulons_acier", next(iter(ACIERS_DES_PLAQUES)), options=list(ACIERS_DES_PLAQUES),
                    )
                    materiau_de_la_plaque, epaisseur_courante, fin_de_cle = ACIERS_DES_PLAQUES[acier_des_boulons]
                    epaisseur_de_la_plaque = dimension_ou_defaut(
                        "Épaisseur d'une plaque", f"boulons_t_plaque{fin_de_cle}", COL_1, epaisseur_courante,
                        "Épaisseur de la plaque d'acier.",
                    )
                    plaque_des_boulons = choisir_l_acier(materiau_de_la_plaque, fin_de_cle, COL_1, "boulons")
                    piece_principale = choisir_la_piece("Élément en bois", "boulons_entre_acier", COL_2, "4x6")
                else:
                    piece_laterale = choisir_la_piece(
                        "Élément latéral" if ELEMENTS_DES_BOULONS == 2 else "Éléments latéraux (chacun)",
                        "boulons_lateral", COL_1, "2x6",
                    )
                    piece_principale = choisir_la_piece("Élément principal", "boulons_principal", COL_2, "2x6")

                elements_valides("boulons", piece_principale is not None and (
                    epaisseur_de_la_plaque is not None if BOULONS_AVEC_ACIER else piece_laterale is not None))

            # --- 3. Disposition, dans l'étape « Charge et nombre » : minimums de 12.4.3 par défaut
            with PLACE_DES_ESPACEMENTS:
                minimums = art_12_4_3.espacements_minimaux_charge_parallele(d_F_des_boulons)
                if not BOULONS_AVEC_ACIER:
                    # À un angle, S_P et S_Q de l'élément latéral donnent aussi ceux de l'élément principal
                    minimums |= art_12_4_3.espacements_minimaux_a_un_angle(d_F_des_boulons, ANGLE_DES_BOULONS)
                extremite = "a_L" if BOULONS_EN_TRACTION else "a"
                valeurs_par_defaut_des_boulons = []

                def espacement(nom: str, cle: str, colonne, par_defaut: float, aide: str) -> float | None:
                    """Champ d'un espacement : son minimum s'il est vide, avec une note « par défaut »."""
                    valeur, defaut = iu.champ_avec_defaut(
                        f"{nom} ({{unite}})", "dimension", cle, par_defaut, colonne, min_value=0.0, help=aide)
                    if defaut:
                        valeurs_par_defaut_des_boulons.append(f"{nom.replace('$', '')} : minimum de 12.4.3.")
                    return valeur or None

                with st.expander("Espacements et distances d'extrémité", icon=":material/grid_on:"):
                    st.caption("Vides : les minimums de 12.4.3. Un $S_P$ et une distance d'extrémité plus grands "
                               "augmentent la résistance aux ruptures fragiles. Groupe centré dans la hauteur de "
                               "l'élément. Une file est une rangée de boulons parallèle au fil"
                               + ("." if BOULONS_AVEC_ACIER else " de l'élément latéral."))
                    COL_SP, COL_SQ = st.columns(2)
                    S_P_des_boulons = espacement("$S_P$", "boulons_S_P", COL_SP, minimums["S_P"],
                                                 "Espacement parallèle au fil, entre les boulons d'une file.")
                    S_Q_des_boulons = espacement("$S_Q$", "boulons_S_Q", COL_SQ, minimums["S_Q"],
                                                 "Espacement perpendiculaire au fil, entre les files.")
                    COL_A1, COL_A2 = st.columns(2)
                    a_lateral = None
                    if not BOULONS_AVEC_ACIER:
                        a_lateral = espacement(
                            f"${extremite}$, élément latéral", f"boulons_{extremite}_lateral", COL_A1,
                            minimums[extremite], "Du bout de l'élément au boulon le plus près, parallèlement au fil.")
                    # Élément principal chargé à 90° : pas d'extrémité chargée (tableau 12.16). Sous une charge oblique,
                    # un élément principal en bois est considéré en traction, même si l'élément latéral est comprimé :
                    # choix prudent, car la page ne sait pas de quel côté il est retenu.
                    PRINCIPAL_EN_TRACTION = BOULONS_EN_TRACTION or (not BOULONS_AVEC_ACIER and 0 < ANGLE_DES_BOULONS < 90)
                    extremite_principale = "a_L" if PRINCIPAL_EN_TRACTION and ANGLE_DES_BOULONS < 90 else "a"
                    a_principal = espacement(
                        f"${extremite_principale}$" + ("" if BOULONS_AVEC_ACIER else ", élément principal"),
                        f"boulons_{extremite_principale}_principal", COL_A1 if BOULONS_AVEC_ACIER else COL_A2,
                        minimums[extremite_principale], "Du bout de l'élément au boulon le plus près, parallèlement au fil.")

            # --- 4. Étape « Conditions »
            with CONDITIONS["boulons"]:
                duree_des_boulons = DUREES[st.radio(
                    "Durée d'application de la charge", options=DUREES, index=1, key="boulons_duree_de_la_charge", horizontal=True)]
                charges_des_boulons, SOURCE_KD_DES_BOULONS = (
                    choisir_les_charges_de_K_D("boulons_") if duree_des_boulons == "continue"
                    else (None, "Tableau 5.1")
                )
                K_D_DES_BOULONS = art_5_3.K_D_selon_les_charges(duree_des_boulons, **(charges_des_boulons or {}))
                boulons_milieu_humide = st.checkbox(
                    "Utilisation en milieu humide", key="boulons_milieu_humide",
                    help="Tableaux 12.1 (K_SF) et 6.10 (K_Sv et K_St).",
                )
                boulons_vert = st.checkbox(
                    "Bois vert à la fabrication de l'assemblage (> 19 %)", key="boulons_vert",
                    help="Tableau 12.1 (K_SF). Pris d'office si une pièce est entrée « vert ».",
                )
                boulons_bois_traite = st.checkbox(
                    "Bois traité", key="boulons_bois_traite",
                    help="12.2.1.7.3 : aucune valeur de K_T pour les assemblages.",
                )
                boulons_bois_incise = st.checkbox(
                    "Bois incisé", key="boulons_bois_incise",
                    help="Tableau 6.11 : K_T de f_v et de f_t (ruptures fragiles), 0.75 en milieu sec et 0.85 en milieu "
                    "humide, pour une épaisseur d'au plus 89 mm. Sans « Bois traité », le bois est considéré "
                    "comme traité.",
                )
                boulons_bois_traite = boulons_bois_traite or boulons_bois_incise

            # --- 5. La charge
            N_f_boulons = iu.champ(
                "$N_f$ ({unite})", "force", key="boulons_nf", conteneur=COL_N_F_BOULONS, min_value=0.0,
                placeholder="Charge latérale pondérée", icon=":material/input:",
                help="Charge latérale pondérée totale sur l'assemblage (12.4.4.2).",
            )

            # --- 6. Le calcul
            pieces_des_boulons = [piece_principale] if BOULONS_AVEC_ACIER else [piece_laterale, piece_principale]
            boulons_verifies = None
            n_c_entre = st.session_state.get("boulons_par_file")
            n_R_entre = st.session_state.get("boulons_files")
            with st.container(width=550):
                if None in pieces_des_boulons or None in (S_P_des_boulons, S_Q_des_boulons, a_principal) or (
                        BOULONS_AVEC_ACIER and epaisseur_de_la_plaque is None) or (
                        not BOULONS_AVEC_ACIER and a_lateral is None):
                    st.info("Corrigez l'entrée refusée pour calculer l'assemblage.", icon=":material/info:")
                elif BOULONS_AVEC_ACIER and plaque_des_boulons is None:
                    st.info("Entrez $f_u$ de l'acier pour calculer l'assemblage.", icon=":material/info:")
                else:
                    conditions_des_boulons = dict(
                        bois_vert_a_la_fabrication=boulons_vert or any(p.vert for p, _, _ in pieces_des_boulons),
                        milieu_humide=boulons_milieu_humide, K_D=K_D_DES_BOULONS, source_K_D=SOURCE_KD_DES_BOULONS,
                        bois_traite=boulons_bois_traite,
                    )

                    def element_boulonne(piece, theta: float, a: float, tendu: bool) -> art_12_4_4_2.ElementEnBois:
                        """Élément en bois au complet, selon la pièce choisie."""
                        dimensions, essence, classe = piece
                        return art_12_4_4_2.element_en_bois_de_sciage(
                            dimensions.b, dimensions.d, essence, classe, theta, a, tendu,
                            boulons_milieu_humide, boulons_bois_traite, boulons_bois_incise)

                    # Élément latéral chargé dans son fil (0°) ; élément principal chargé à l'angle entre les pièces
                    principal = element_boulonne(
                        piece_principale, ANGLE_DES_BOULONS, a_principal, PRINCIPAL_EN_TRACTION)
                    if BOULONS_AVEC_ACIER:
                        def verifier_les_boulons(n_c: int, n_R: int):
                            """12.4.4 : bois et plaque(s) d'acier, pour une disposition."""
                            return art_12_4_4_2.verifier_bois_sur_plaques_d_acier(
                                PLAQUES_DES_BOULONS, epaisseur_de_la_plaque, plaque_des_boulons.f_u, principal.t,
                                principal.d, principal.G, d_F_des_boulons, ANGLE_DES_BOULONS, n_c, n_R, a_principal,
                                S_P_des_boulons, S_Q_des_boulons, f_v=principal.f_v, f_t=principal.f_t,
                                categorie=principal.categorie, element_en_traction=BOULONS_EN_TRACTION,
                                acier=plaque_des_boulons.materiau, K_Sv=principal.K_Sv, K_St=principal.K_St,
                                K_Zt=principal.K_Zt, K_T=principal.K_T, N_f=N_f_boulons or None,
                                source_resistances=principal.source_resistances, **conditions_des_boulons)
                    else:
                        lateral = element_boulonne(piece_laterale, 0, a_lateral, BOULONS_EN_TRACTION)

                        def verifier_les_boulons(n_c: int, n_R: int):
                            """12.4.4 : bois sur bois, pour une disposition."""
                            return art_12_4_4_2.verifier_bois_sur_bois(
                                ELEMENTS_DES_BOULONS, lateral, principal, d_F_des_boulons, n_c, n_R,
                                S_P_des_boulons, S_Q_des_boulons, ANGLE_DES_BOULONS,
                                N_f=N_f_boulons or None, **conditions_des_boulons)

                    proposition = art_12_4_4_2.disposition_proposee(
                        verifier_les_boulons, N_f_boulons, n_c_entre, n_R_entre)
                    if proposition is None:
                        # Aucune disposition permise : la raison est celle du plus petit groupe
                        try:
                            verifier_les_boulons(n_c_entre or 1, n_R_entre or 1)
                        except ValueError as error:
                            st.error(str(error), icon=":material/error:")
                    else:
                        n_c_des_boulons, n_R_des_boulons, boulons_verifies = proposition
                        if PRINCIPAL_EN_TRACTION and not BOULONS_EN_TRACTION and ANGLE_DES_BOULONS < 90:
                            boulons_verifies.ajouter_note(
                                "Élément latéral en compression et élément principal considéré en traction (déchirement de "
                                "groupe et traction nette vérifiés), choix prudent sous une charge oblique.")
                        for note in CLASSES_REMPLACEES:
                            boulons_verifies.ajouter_valeur_par_defaut(note)
                        for note in valeurs_par_defaut_des_boulons:
                            # S_P et S_Q sont sans objet avec un seul boulon par file ou une seule file
                            if not (note.startswith("S_P") and n_c_des_boulons == 1
                                    or note.startswith("S_Q") and n_R_des_boulons == 1):
                                boulons_verifies.ajouter_valeur_par_defaut(note)
                        if N_f_boulons and None in (n_c_entre, n_R_entre):
                            boulons_verifies.ajouter_note(
                                "Nombre de boulons proposé par Datum : le plus petit qui suffit pour N_f avec ces "
                                "espacements." if boulons_verifies.verification.respecte else
                                "Aucune disposition essayée par Datum ne suffit pour N_f : la plus résistante est "
                                "donnée.")
                        NOTE[NOM_BOULONS] = boulons_verifies

            with PLACE_DU_NOMBRE_DE_BOULONS.container():
                COL_PAR_FILE, COL_FILES = st.columns(2)
                COL_PAR_FILE.number_input(
                    "Boulons par file", min_value=1, step=1, value=None, key="boulons_par_file",
                    placeholder="Proposé" if boulons_verifies is None else f"Proposé : {n_c_des_boulons}",
                    icon=":material/tag:",
                    help="Une file est parallèle au fil" + ("." if BOULONS_AVEC_ACIER else " de l'élément latéral.")
                    + " Vide : Datum propose le plus petit nombre qui suffit pour N_f.",
                )
                COL_FILES.number_input(
                    "Nombre de files", min_value=1, step=1, value=None, key="boulons_files",
                    placeholder="Proposé" if boulons_verifies is None else f"Proposé : {n_R_des_boulons}",
                    icon=":material/tag:",
                )

            # --- 7. Le résultat
            RESUMES["boulons"] = (
                " · ".join([
                    st.session_state["boulons_assemblage"],
                    *(st.session_state.get(f"{cle}_piece", "") for cle in (
                        ("boulons_entre_acier",) if BOULONS_AVEC_ACIER else ("boulons_lateral", "boulons_principal"))),
                    *([f"angle de {ANGLE_DES_BOULONS}°"] if ANGLE_DES_BOULONS else []),
                ]),
                texte_des_conditions(
                    duree_des_boulons, (True, "milieu humide" if boulons_milieu_humide else "milieu sec"),
                    (boulons_vert, "bois vert"), (boulons_bois_traite, "bois traité"), (boulons_bois_incise, "incisé"),
                ),
                "" if boulons_verifies is None else
                f"{n_c_des_boulons * n_R_des_boulons} boulon{'s' if n_c_des_boulons * n_R_des_boulons > 1 else ''} de "
                f"{st.session_state['boulons_diametre'].split(' (')[0]}",
            )
            if boulons_verifies is not None:
                N_f_MAXIMALE = next(e for e in boulons_verifies.etapes
                                    if e.description == art_12_4_4_2.DESCRIPTION_DE_N_F_MAXIMALE)
                with COL_N_R_BOULONS:
                    st.write(f"$N_f$ maximale : ${valeur_de_l_etape(N_f_MAXIMALE)}$")
                    afficher_verification(boulons_verifies)
                with st.container(width=550):
                    n_F_des_boulons = n_c_des_boulons * n_R_des_boulons
                    texte_de_la_disposition = (
                        f"{n_F_des_boulons} boulon{'s' if n_F_des_boulons > 1 else ''} : {n_R_des_boulons} "
                        f"file{'s' if n_R_des_boulons > 1 else ''} de {n_c_des_boulons}")
                    if boulons_verifies.verification and not boulons_verifies.verification.respecte and None in (
                            n_c_entre, n_R_entre):
                        st.error(f"Aucune disposition essayée ne suffit pour $N_f$. La plus résistante est calculée "
                                 f"({texte_de_la_disposition}). Essayez un plus grand $S_P$ ou une plus grande pièce.",
                                 icon=":material/error:")
                    else:
                        st.markdown(f"**{texte_de_la_disposition}**")
                    # Les deux familles de rupture : N_r (ductile) et la charge permise par les ruptures fragiles
                    N_r_des_boulons = boulons_verifies.etape("N_r")
                    ductile = N_r_des_boulons.valeur <= N_f_MAXIMALE.valeur * (1 + 1e-9)
                    st.caption(
                        ("Rupture ductile (12.4.4.3) qui gouverne." if ductile else
                         "Rupture fragile du bois (12.4.4.4 à 12.4.4.7) qui gouverne : plus d'espacement ou une plus "
                         f"grande pièce aide. Rupture ductile : $N_r = {valeur_de_l_etape(N_r_des_boulons)}$.")
                        + f" $K_D = {cs(K_D_DES_BOULONS)}$."
                    )
                    espacements_par_defaut = [
                        note for note in boulons_verifies.valeurs_par_defaut if note not in CLASSES_REMPLACEES]
                    if espacements_par_defaut:
                        st.caption("Espacements par défaut (minimums de 12.4.3) : " + ", ".join(
                            f"${note.split(' : ')[0].split(',')[0]}$" + (
                                "," + note.split(" : ")[0].split(",")[1] if "," in note.split(" : ")[0] else "")
                            for note in espacements_par_defaut) + ".")
                    if boulons_bois_traite:
                        alerter("boulons", avec_les_symboles(art_12_4_4_2.NOTE_DU_BOIS_TRAITE))
                    if BOULONS_AVEC_ACIER:
                        alerter("boulons", art_12_9_3.NOTE_PLAQUE_NON_VERIFIEE)
                    if ANGLE_DES_BOULONS:
                        alerter("boulons", "Cisaillement de l'élément " + ("" if BOULONS_AVEC_ACIER else "principal ")
                                + "non vérifié près de l'assemblage : à calculer avec la hauteur $d_e$ de la figure "
                                "12.1 (12.2.1.6).")
                apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
                if parcours.calcul_choisi() == "boulons":  # sinon cachés : pas envoyés (rapidité)
                    afficher_la_figure("boulons", (
                        figure(boulons_verifies, apparence.principale, apparence.accent, avec_section=False), 440))
                    with st.expander("Voir plus :", width=650):
                        afficher_voir_plus_des_boulons(boulons_verifies)


# Tire-fond (12.6, issue #61) : même principe proactif. Dès l'ouverture, une plaque d'acier de 6 mm fixée à la face d'un
# 6x6 S-P-F par 4 tire-fond de 1/2 po est calculée. Latéral (12.6.5) et arrachement (12.6.6) en option.
NOM_TIREFOND = "Tire-fond : résistance latérale (12.6.5)"
NOM_TIREFOND_ARRACHEMENT = "Tire-fond : arrachement (12.6.6)"
LATERAL_EN_ACIER = "Plaque d'acier sur bois"
ASSEMBLAGES_A_TIRE_FOND = (LATERAL_EN_ACIER, "Bois sur bois")
# Texte affiché -> diamètre en po ; longueur affichée -> longueur en mm
_NOMS_DES_TIRE_FOND = {0.25: "1/4 po", 0.375: "3/8 po", 0.5: "1/2 po", 0.625: "5/8 po", 0.75: "3/4 po"}
DIAMETRES_DES_TIRE_FOND = {
    f"{_NOMS_DES_TIRE_FOND[po]} ({po * 25.4:.1f} mm)": po for po in art_12_6_3.DIAMETRES_COURANTS_PO}
DIAMETRE_PAR_DEFAUT_DU_TIRE_FOND = list(DIAMETRES_DES_TIRE_FOND)[2]  # 1/2 po
LONGUEUR_PROPOSEE, AUTRE_LONGUEUR = "Proposée", "Autre longueur"
LONGUEURS_DES_TIRE_FOND = {
    f"{po} po ({po * 25.4:.0f} mm)": po * 25.4 for po in art_12_6_3.LONGUEURS_COURANTES_PO}
LARGEUR_DE_PLAQUE_PAR_DEFAUT = 100.0  # mm


def choisir_la_piece_des_tire_fond(nom: str, cle: str, colonne, par_defaut: str):
    """
    Pièce et essence d'un élément assemblé par des tire-fond. Sans classe : 12.6 demande seulement G (tableau A.11) et,
    sous les rondelles, f_cp (tableau 6.4), qui dépendent de l'essence.

    Returns:
        tuple | None: (dimensions de la pièce, groupe d'essences) ; None si la pièce est refusée (message affiché).
    """
    texte = champ_garde(
        colonne.text_input, nom, f"{cle}_piece", par_defaut, icon=":material/straighten:",
        help="Épaisseur (dans le sens du tire-fond) x hauteur. Ex. : 6x6 ; 4x6 vert ; 89 x 140 mm. Même écriture que la "
        "page Bois de sciage.",
    )
    essence = GROUPES_D_ESSENCES[champ_garde(
        colonne.selectbox, "Essence", f"{cle}_bois", BOIS_PAR_DEFAUT, options=list(GROUPES_D_ESSENCES),
        help="Bois MSR ou MEL : choisir son essence. G et f_cp sont alors ceux du bois classé visuellement.",
    )]
    try:
        piece = tableau_A_3.dimensions_de_la_piece(lire_piece(texte))
        if piece.nombre_de_plis != 1:
            raise ValueError("éléments composés non offerts pour les tire-fond : entrer un seul pli")
    except ValueError as error:
        colonne.error(f"« {texte} » : {str(error).rstrip('.')}.", icon=":material/error:")
        return None
    colonne.caption(f"Épaisseur {iu.texte(piece.b, 'dimension')}, hauteur {iu.texte(piece.d, 'dimension')}")
    return piece, essence


def afficher_voir_plus_des_tire_fond(*traces) -> None:
    """« Voir plus » de l'onglet Tire-fond : les étapes des résistances. Le détail complet est dans la note PDF."""
    symboles = ("p_u", "P_u", "q_u", "Q_u", "J_{PL}", "J_G", "P_r", "N_r", "L_t", "y_w", "Y_w", "P_{rw}", "Q_r")
    for trace in traces:
        for etape in trace.etapes:
            if etape.symbole in symboles:
                afficher_une_etape(etape)


if "tirefond" in OUVERTES:
    with ONGLETS["tirefond"]:
        if parcours.calcul_choisi() == "tirefond":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Tire-fond : résistance latérale (12.6.5) et arrachement (12.6.6)", "12.6.5")
        acces.avertir_si_en_test("tirefond")
        rappeler_l_arrachement("tirefond")
        with st.container(horizontal_alignment="center"):
            # Étape « Charge et nombre » : les charges à côté des résistances, puis les tire-fond
            with st.container(width=550):
                TF_ARRACHEMENT = st.toggle(
                    "Vérifier aussi l'arrachement (12.6.6)", key="tirefond_arrachement",
                    help="Charge dans l'axe des tire-fond, posés dans la face de l'élément principal.",
                )
            COL_N_F_TF, COL_N_R_TF = st.columns(2, width=550)
            PLACE_DE_P_FW_TF = st.container(width=550)
            with st.container(width=550):
                # Champs créés plus bas dans leur place : ils dépendent des éléments et du diamètre
                COL_DIAMETRE_TF, COL_LONGUEUR_TF = st.columns(2)
                po = DIAMETRES_DES_TIRE_FOND[COL_DIAMETRE_TF.selectbox(
                    "Diamètre du tire-fond, $d_F$", options=list(DIAMETRES_DES_TIRE_FOND), key="tirefond_diametre",
                    index=list(DIAMETRES_DES_TIRE_FOND).index(DIAMETRE_PAR_DEFAUT_DU_TIRE_FOND),
                    help="Tire-fond ASME B18.2.1 en acier ASTM A307 nuance A ou SAE J429 nuance 1, f_y = 310 MPa "
                    "(12.6.1.1 et 12.6.5.1.2).",
                )]
                d_F_TF, pointe_courante = po * 25.4, art_12_6_3.POINTES_COURANTES[po]
                PLACE_DE_LA_LONGUEUR_TF = COL_LONGUEUR_TF.container()
                PLACE_DU_NOMBRE_TF = st.empty()
                PLACE_DU_SENS_TF = st.empty()
                PLACE_DES_OPTIONS_TF = st.container()

            # --- 1. Étape « Éléments »
            with ELEMENTS["tirefond"]:
                TF_ACIER = (st.segmented_control(
                    "Assemblage", options=ASSEMBLAGES_A_TIRE_FOND, default=LATERAL_EN_ACIER, key="tirefond_assemblage",
                    width="stretch", help="12.6.1.1 : deux éléments. Le tire-fond traverse l'élément latéral (côté tête) et "
                    "se visse dans l'élément principal.",
                ) or LATERAL_EN_ACIER) == LATERAL_EN_ACIER
                COL_1, COL_2 = st.columns(2)
                plaque_TF = piece_laterale_TF = epaisseur_plaque_TF = largeur_plaque_TF = None
                if TF_ACIER:
                    materiau_TF, epaisseur_courante, fin_de_cle = ACIERS_DES_PLAQUES[champ_garde(
                        COL_1.selectbox, "Acier", "tirefond_acier", next(iter(ACIERS_DES_PLAQUES)),
                        options=list(ACIERS_DES_PLAQUES),
                    )]
                    epaisseur_plaque_TF = dimension_ou_defaut(
                        "Épaisseur de la plaque", f"tirefond_t_plaque{fin_de_cle}", COL_1, epaisseur_courante,
                        "Épaisseur de la plaque d'acier.")
                    largeur_plaque_TF = dimension_ou_defaut(
                        "Largeur de la plaque", "tirefond_largeur_plaque", COL_1, LARGEUR_DE_PLAQUE_PAR_DEFAUT,
                        "Perpendiculairement au fil du bois. Sert à J_G (tableau 12.3), à partir de 3 tire-fond par file. "
                        "Champ vide : plus large au besoin, pour toutes les files.")
                    LARGEUR_ENTREE_TF = bool(str(st.session_state.get("tirefond_largeur_plaque") or "").strip())
                    plaque_TF = choisir_l_acier(materiau_TF, fin_de_cle, COL_1, "tirefond")
                else:
                    piece_laterale_TF = choisir_la_piece_des_tire_fond(
                        "Élément latéral (côté tête)", "tirefond_lateral", COL_1, "2x8")
                piece_principale_TF = choisir_la_piece_des_tire_fond(
                    "Élément principal (côté pointe)", "tirefond_principal" if TF_ACIER else "tirefond_principal_bois",
                    COL_2, "6x6" if TF_ACIER else "6x8")
                if not TF_ACIER:
                    st.caption("Les deux éléments ont la même direction de fil.")
                ANGLE_TF = st.number_input(
                    "Angle entre la charge et le fil, $\\theta$ (°)", min_value=0, max_value=90, value=0, step=15,
                    key="tirefond_angle", help="0° : charge parallèle au fil. 90° : perpendiculaire (ex. lambourde fixée à une "
                    "poutre). Entre les deux : N_r de 12.6.5.1.1.",
                )
                elements_valides("tirefond", piece_principale_TF is not None and (
                    None not in (epaisseur_plaque_TF, largeur_plaque_TF) if TF_ACIER else piece_laterale_TF is not None))

            # --- 2. Étape « Conditions »
            with CONDITIONS["tirefond"]:
                duree_TF = DUREES[st.radio(
                    "Durée d'application de la charge", options=DUREES, index=1, key="tirefond_duree_de_la_charge",
                    horizontal=True)]
                charges_TF, SOURCE_KD_TF = (
                    choisir_les_charges_de_K_D("tirefond_") if duree_TF == "continue" else (None, "Tableau 5.1"))
                K_D_TF = art_5_3.K_D_selon_les_charges(duree_TF, **(charges_TF or {}))
                TF_HUMIDE = st.checkbox("Utilisation en milieu humide", key="tirefond_milieu_humide",
                                        help="Tableaux 12.1 (K_SF) et 6.10 (K_Scp, sous les rondelles).")
                TF_VERT = st.checkbox(
                    "Bois vert à la fabrication de l'assemblage (> 19 %)", key="tirefond_vert",
                    help="Tableau 12.1 (K_SF). Pris d'office si une pièce est entrée « vert ».")
                TF_TRAITE_COCHE = st.checkbox(
                    "Bois traité", key="tirefond_bois_traite",
                    help="12.2.1.7.3 : aucune valeur de K_T pour les assemblages.")
                TF_INCISE = st.checkbox(
                    "Bois incisé", key="tirefond_bois_incise",
                    help="Tableau 6.11 : K_T de f_cp sous les rondelles, pour une épaisseur d'au plus 89 mm. Sans « Bois "
                    "traité », le bois est considéré comme traité.")
                TF_TRAITE = TF_TRAITE_COCHE or TF_INCISE

            # --- 3. Les charges
            N_f_TF = iu.champ(
                "$N_f$ ({unite})", "force", key="tirefond_nf", conteneur=COL_N_F_TF, min_value=0.0,
                placeholder="Charge latérale pondérée", icon=":material/input:",
                help="Charge latérale pondérée totale sur l'assemblage (symbole de 12.4.4.2).",
            )
            P_fw_TF = None
            if TF_ARRACHEMENT:
                COL_P_FW_TF, COL_P_R_TF = PLACE_DE_P_FW_TF.columns(2)
                P_fw_TF = iu.champ(
                    "$P_{fw}$ ({unite})", "force", key="tirefond_pfw", conteneur=COL_P_FW_TF, min_value=0.0,
                    placeholder="Charge d'arrachement pondérée", icon=":material/input:",
                    help="Charge d'arrachement pondérée totale sur l'assemblage (12.6.6).",
                )

            # --- 4. Le tire-fond et la disposition : valeurs courantes proposées, à ajuster au besoin
            TF_VALIDE = not ENTREES_REFUSEES["tirefond"]
            tirefond_verifie = arrachement_TF = None
            defauts_TF, defauts_arrachement_TF = [], []  # (nom du champ, source de sa valeur par défaut)
            longueur_TF = longueur_proposee_TF = None
            if TF_VALIDE:
                principale_TF, essence_TF = piece_principale_TF
                epaisseur_laterale_TF = epaisseur_plaque_TF if TF_ACIER else piece_laterale_TF[0].b
            # Le tableau 12.4 commence à 1/2 po : la rondelle d'un tire-fond plus petit est demandée
            RONDELLE_A_ENTRER_TF = not TF_ACIER and d_F_TF < 12.7 - 1e-9
            with PLACE_DES_OPTIONS_TF.expander(
                    "Filet, pointe" + ("" if TF_ACIER else ", rondelle") + " et espacements", icon=":material/grid_on:",
                    expanded=RONDELLE_A_ENTRER_TF and not st.session_state.get("tirefond_rondelle")):
                st.caption("Champs vides : dimensions courantes et espacements minimaux de 12.6.2. Le groupe est centré dans "
                           "la hauteur du bois. Une file est une rangée de tire-fond parallèle au fil."
                           + (" Calcul sans rondelle (12.2.2.4.2)." if TF_ACIER else ""))
                COLS_TIGE, COLS_RONDELLE = st.columns(2), st.columns(2)
                COLS_ESPACEMENTS, COLS_EXTREMITES = st.columns(2), st.columns(2)

            def option_TF(nom: str, cle: str, colonne, par_defaut: float, aide: str, source: str,
                          defauts: list[tuple[str, str]]):
                """Champ facultatif : sa valeur courante s'il est vide, notée « par défaut » dans la trace."""
                valeur, defaut = iu.champ_avec_defaut(
                    f"{nom} ({{unite}})", "dimension", f"tirefond_{cle}", par_defaut, colonne, min_value=0.0, help=aide)
                if defaut:
                    defauts.append((nom, source))
                return valeur or None

            pointe_TF = option_TF(
                "Pointe effilée", "pointe", COLS_TIGE[0], pointe_courante,
                "Longueur de la pointe, qui ne compte pas dans la pénétration (12.6.3.1).",
                "valeur courante du manuel CWC 2021, vol. 1, p. 499", defauts_TF)
            rondelle_TF = None
            if not TF_ACIER:
                aide_rondelle = "Rondelle ronde en acier, exigée entre le bois et la tête (12.2.2.4.1)."
                if RONDELLE_A_ENTRER_TF:  # aucune valeur par défaut : une trop grande rondelle serait non conservatrice
                    epaisseur_courante_rondelle = 0
                    diametre_rondelle = iu.champ(
                        "Diamètre de la rondelle ({unite})", "dimension", key="tirefond_rondelle",
                        conteneur=COLS_RONDELLE[0], min_value=0.0, placeholder="À entrer", help=aide_rondelle)
                else:
                    courante = art_12_6_6.rondelle_courante(d_F_TF)
                    epaisseur_courante_rondelle = courante.epaisseur
                    diametre_rondelle = option_TF(
                        "Diamètre de la rondelle", "rondelle", COLS_RONDELLE[0], courante.dimension_exterieure,
                        aide_rondelle, "tableau 12.4", defauts_TF)
                # L'épaisseur courante suit le diamètre entré : au moins le dixième (12.2.2.4.3)
                epaisseur_rondelle = option_TF(
                    "Épaisseur de la rondelle", "epaisseur_rondelle", COLS_RONDELLE[1],
                    max(epaisseur_courante_rondelle, art_12_6_6.epaisseur_minimale_de_la_rondelle(diametre_rondelle or 0)),
                    "À l'arrachement, au moins le dixième du diamètre (12.2.2.4.3).",
                    "minimum de 12.2.2.4.3" + ("" if RONDELLE_A_ENTRER_TF else " et du tableau 12.4"),
                    defauts_TF)
                if diametre_rondelle and epaisseur_rondelle:
                    rondelle_TF = art_12_6_6.Rondelle(diametre_rondelle, epaisseur_rondelle)
            TF_VALIDE = TF_VALIDE and bool(pointe_TF) and (TF_ACIER or rondelle_TF is not None)

            if TF_VALIDE:
                traversee_TF = epaisseur_laterale_TF + (rondelle_TF.epaisseur if rondelle_TF else 0)
                longueur_proposee_TF = art_12_6_3.longueur_proposee(d_F_TF, pointe_TF, traversee_TF, principale_TF.b)
            with PLACE_DE_LA_LONGUEUR_TF:
                nom_des_longueurs_TF = {valeur: nom for nom, valeur in LONGUEURS_DES_TIRE_FOND.items()}
                choix_TF = st.selectbox(
                    "Longueur", options=[LONGUEUR_PROPOSEE, *LONGUEURS_DES_TIRE_FOND, AUTRE_LONGUEUR], key="tirefond_longueur",
                    format_func=lambda l: f"{l} : {nom_des_longueurs_TF[longueur_proposee_TF]}"
                    if l == LONGUEUR_PROPOSEE and longueur_proposee_TF else l,
                    help="Sous la tête, pointe comprise. « Proposée » : la plus courte qui pénètre de 8 d_F (J_PL = 1.0, "
                    "12.6.5.1.1) sans ressortir de l'élément principal, sinon la plus longue qui n'en ressort pas.",
                )
                longueur_TF = (
                    longueur_proposee_TF if choix_TF == LONGUEUR_PROPOSEE else
                    iu.champ("Longueur entrée ({unite})", "dimension", key="tirefond_longueur_entree", min_value=0.0,
                             placeholder="Longueur") if choix_TF == AUTRE_LONGUEUR
                    else LONGUEURS_DES_TIRE_FOND[choix_TF])
            filet_TF = None
            if TF_ARRACHEMENT and longueur_TF:
                filet_TF = option_TF(
                    "Partie filetée", "filet", COLS_TIGE[1], art_12_6_3.longueur_filetee_courante(longueur_TF),
                    "Longueur filetée, pointe comprise.",
                    "moindre de L / 2 + 12.7 mm et de 152 mm (manuel CWC 2021, vol. 1, p. 499)",
                    defauts_arrachement_TF)

            # Sens de la charge, sans objet à 90° : aucune extrémité n'est chargée (tableau 12.19)
            TF_TRACTION = True
            if ANGLE_TF < 90:
                TF_TRACTION = (champ_garde(
                    PLACE_DU_SENS_TF.segmented_control, "Charge latérale", "tirefond_sens", "Traction",
                    options=SENS_DE_LA_CHARGE, width="stretch",
                    help="Traction : la charge tire l'élément vers son extrémité assemblée, distance $a_L$ du tableau "
                    "12.18. Compression : distance $a$.",
                ) or "Traction") == "Traction"

            # Espacements : les minimums de la norme, ou la rondelle si elle est plus large (bois sur bois, 12.2.2.4.1)
            S_P_TF = S_Q_TF = extremite_TF = extremite_laterale_TF = None
            if TF_VALIDE and longueur_TF and pointe_TF < longueur_TF:
                t_2_TF = art_12_6_3.t_2(longueur_TF, pointe_TF, traversee_TF, principale_TF.b)
                try:
                    minimums_TF = art_12_6_2.espacements_minimaux_de_l_assemblage(
                        d_F_TF, ANGLE_TF, t_2_TF, None if TF_ACIER else epaisseur_laterale_TF, TF_TRACTION)
                except ValueError:
                    # Élément trop mince ou pénétration trop courte : la vérification refuse plus bas, avec sa raison
                    minimums_TF = art_12_6_2.espacements_minimaux_charge_parallele(d_F_TF)
                plancher = rondelle_TF.dimension_exterieure if rondelle_TF else 0
                source_espacement = "minimums de 12.6.2" + (" ou largeur de la rondelle" if plancher else "")
                symbole_extremite = "a_L" if TF_TRACTION and ANGLE_TF < 90 else "a"
                S_P_TF = option_TF("$S_P$", "S_P", COLS_ESPACEMENTS[0], max(minimums_TF["S_P"], plancher),
                                   "Espacement parallèle au fil, entre les tire-fond d'une file.", source_espacement, defauts_TF)
                S_Q_TF = option_TF("$S_Q$", "S_Q", COLS_ESPACEMENTS[1], max(minimums_TF["S_Q"], plancher),
                                   "Espacement perpendiculaire au fil, entre les files.", source_espacement, defauts_TF)
                extremite_TF = option_TF(
                    f"${symbole_extremite}$" + ("" if TF_ACIER else ", élément principal"),
                    f"{symbole_extremite}_principal", COLS_EXTREMITES[0], minimums_TF[symbole_extremite],
                    "Du bout de l'élément au tire-fond le plus près, parallèlement au fil.", "minimums de 12.6.2", defauts_TF)
                if not TF_ACIER:
                    extremite_laterale_TF = option_TF(
                        f"${symbole_extremite}$, élément latéral", f"{symbole_extremite}_lateral", COLS_EXTREMITES[1],
                        minimums_TF[symbole_extremite],
                        "Du bout de l'élément au tire-fond le plus près, parallèlement au fil.", "minimums de 12.6.2", defauts_TF)

            # --- 5. Le calcul
            n_c_TF, n_R_TF = (st.session_state.get(f"tirefond_{cle}") for cle in ("par_file", "files"))
            proposition_TF, calculs_TF, nombre_entre_TF = None, {}, None not in (n_c_TF, n_R_TF)
            with st.container(width=550):
                if longueur_TF is None and TF_VALIDE:
                    st.info("Entrez la longueur du tire-fond.", icon=":material/info:")
                elif TF_VALIDE and pointe_TF >= longueur_TF:
                    st.error("12.6.3.1 : la pointe effilée doit être plus courte que le tire-fond.", icon=":material/error:")
                elif RONDELLE_A_ENTRER_TF and not st.session_state.get("tirefond_rondelle"):
                    st.info("Entrez le diamètre de la rondelle : le tableau 12.4 n'en donne pas sous 1/2 po.",
                            icon=":material/info:")
                elif not TF_VALIDE or None in (S_P_TF, S_Q_TF, extremite_TF) or (
                        not TF_ACIER and extremite_laterale_TF is None) or (TF_ARRACHEMENT and filet_TF is None):
                    st.info("Corrigez l'entrée refusée pour calculer l'assemblage.", icon=":material/info:")
                elif TF_ACIER and plaque_TF is None:
                    st.info("Entrez $f_u$ de l'acier pour calculer l'assemblage.", icon=":material/info:")
                else:
                    conditions_TF = dict(
                        bois_vert_a_la_fabrication=TF_VERT or principale_TF.vert or (
                            not TF_ACIER and piece_laterale_TF[0].vert),
                        milieu_humide=TF_HUMIDE, K_D=K_D_TF, source_K_D=SOURCE_KD_TF, S_P=S_P_TF, S_Q=S_Q_TF)
                    G_TF = tableau_A_11.G(essence_TF)

                    def largeur_de_la_plaque_TF(n_R: int) -> float:
                        """
                        Largeur entrée, sinon 100 mm ou, si le groupe en demande plus, la largeur des files plus 1.5 d_F de
                        chaque côté, aux 10 mm supérieurs : une valeur que l'utilisateur n'a pas entrée n'écarte jamais une
                        disposition.
                        """
                        if LARGEUR_ENTREE_TF:
                            return largeur_plaque_TF
                        return max(LARGEUR_DE_PLAQUE_PAR_DEFAUT, math.ceil(((n_R - 1) * S_Q_TF + 3 * d_F_TF) / 10) * 10)

                    def lateral_TF(n_c: int, n_R: int):
                        """12.6.5 : charge latérale, pour une disposition."""
                        if TF_ACIER:
                            return art_12_6_5.verifier_plaque_d_acier_sur_bois(
                                d_F_TF, longueur_TF, pointe_TF, epaisseur_plaque_TF, plaque_TF.f_u, principale_TF.b,
                                principale_TF.d, G_TF, ANGLE_TF, n_c, n_R, extremite_TF, element_en_traction=TF_TRACTION,
                                largeur_de_la_plaque=largeur_de_la_plaque_TF(n_R), acier=plaque_TF.materiau, N_f=N_f_TF or None,
                                **conditions_TF)
                        laterale, essence_laterale = piece_laterale_TF
                        return art_12_6_5.verifier_bois_sur_bois(
                            d_F_TF, longueur_TF, pointe_TF, rondelle_TF.epaisseur,
                            art_12_6_5.ElementEnBois(laterale.b, laterale.d, tableau_A_11.G(essence_laterale),
                                                     extremite_laterale_TF, TF_TRACTION),
                            art_12_6_5.ElementEnBois(principale_TF.b, principale_TF.d, G_TF, extremite_TF, TF_TRACTION),
                            ANGLE_TF, n_c, n_R, N_f=N_f_TF or None, **conditions_TF)

                    def en_arrachement_TF(n_c: int, n_R: int):
                        """12.6.6 : arrachement, pour une disposition."""
                        return art_12_6_6.verifier_resistance_a_l_arrachement(
                            d_F_TF, longueur_TF, filet_TF, pointe_TF,
                            art_12_6_6.PlaqueDAcier(epaisseur_plaque_TF) if TF_ACIER else
                            art_12_6_6.element_lateral_en_bois_de_sciage(
                                piece_laterale_TF[0].b, piece_laterale_TF[0].d, piece_laterale_TF[1], TF_HUMIDE, TF_TRAITE,
                                TF_INCISE),
                            principale_TF.b, principale_TF.d, art_12_6_6.ESSENCES_DE_12_6_3_2[essence_TF], G_TF, n_c, n_R,
                            rondelle=rondelle_TF, P_fw=P_fw_TF or None, **conditions_TF)

                    # Les deux calculs avec la même disposition ; si l'un est refusé partout, l'autre est donné seul et la
                    # raison du refus est affichée (jamais ignoré en silence)
                    calculs_TF = {NOM_TIREFOND: (lateral_TF, N_f_TF)}
                    if TF_ARRACHEMENT:
                        calculs_TF[NOM_TIREFOND_ARRACHEMENT] = (en_arrachement_TF, P_fw_TF)
                    essais = [tuple(calculs_TF)]
                    if TF_ARRACHEMENT:
                        # Seul : d'abord celui qui a une charge
                        essais += [(nom,) for nom in sorted(calculs_TF, key=lambda nom: not calculs_TF[nom][1])]
                    for noms in essais:
                        proposition_TF = disposition_proposee(
                            lambda n_c, n_R, noms=noms: [calculs_TF[nom][0](n_c, n_R) for nom in noms],
                            any(calculs_TF[nom][1] for nom in noms), n_c_TF, n_R_TF)
                        if proposition_TF:
                            break
                    if proposition_TF:
                        n_c_TF, n_R_TF, traces_TF = proposition_TF
                        NOTE.update(zip(noms, traces_TF))
                        tirefond_verifie = NOTE.get(NOM_TIREFOND)
                        arrachement_TF = NOTE.get(NOM_TIREFOND_ARRACHEMENT)
                    for nom, (calculer, _) in calculs_TF.items():
                        if nom in NOTE:
                            continue
                        try:  # la raison du refus : celle de la disposition affichée, sinon du plus petit groupe
                            calculer(n_c_TF or 1, n_R_TF or 1)
                        except ValueError as error:
                            st.error(f"{nom.split(' : ')[1].capitalize()} : calcul refusé. {error}", icon=":material/error:")
                            ALERTES["tirefond"].append(f"Calcul refusé : {nom.split(' : ')[1]}.")

                    # Seulement les charges vraiment vérifiées : jamais celle d'un calcul refusé
                    CHARGES_VERIFIEES_TF = [
                        symbole for symbole, trace in (("N_f", tirefond_verifie), ("P_fw", arrachement_TF))
                        if trace is not None and trace.verification is not None]

                    def sert(nom: str) -> bool:
                        """S_P et S_Q sont sans objet avec un seul tire-fond par file ou une seule file."""
                        return not (nom == "$S_P$" and n_c_TF == 1 or nom == "$S_Q$" and n_R_TF == 1)

                    for trace, defauts in (
                        (tirefond_verifie, [d for d in defauts_TF if d[0] != "Diamètre de la rondelle"]),
                        # L'arrachement ne vérifie pas les distances d'extrémité
                        (arrachement_TF, [d for d in defauts_TF if not d[0].startswith("$a")] + defauts_arrachement_TF),
                    ):
                        if trace is None:
                            continue
                        # Une note par source, ex. « S_P, S_Q, a_L : minimums de 12.6.2. »
                        for source in dict.fromkeys(source for _, source in defauts):
                            noms_par_defaut = [nom.replace("$", "") for nom, s in defauts if s == source and sert(nom)]
                            if noms_par_defaut:
                                trace.ajouter_valeur_par_defaut(f"{' ; '.join(noms_par_defaut)} : {source}.")
                        if trace is tirefond_verifie and TF_ACIER and n_c_TF > 2 and not LARGEUR_ENTREE_TF:
                            trace.ajouter_valeur_par_defaut(
                                f"Largeur de la plaque d'acier : {iu.texte(largeur_de_la_plaque_TF(n_R_TF), 'dimension')}.")
                        if CHARGES_VERIFIEES_TF and not nombre_entre_TF:
                            trace.ajouter_note(
                                f"Nombre de tire-fond proposé par Datum : le plus petit qui suffit pour "
                                f"{' et '.join(CHARGES_VERIFIEES_TF)}, avec ces espacements." if all(
                                    t.verification.respecte for t in traces_TF if t.verification) else
                                "Aucune disposition essayée par Datum ne suffit : la plus résistante est donnée.")
                        if len(CHARGES_VERIFIEES_TF) == 2:
                            trace.ajouter_note(art_12_6_6.NOTE_SANS_INTERACTION)

            with PLACE_DU_NOMBRE_TF.container():
                for colonne, nom, cle, nombre in zip(
                        st.columns(2), ("Tire-fond par file", "Nombre de files"), ("par_file", "files"), (n_c_TF, n_R_TF)):
                    colonne.number_input(
                        nom, min_value=1, step=1, value=None, key=f"tirefond_{cle}", icon=":material/tag:",
                        placeholder=f"Proposé : {nombre}" if proposition_TF else "Proposé",
                        help="Une file est parallèle au fil. Vide : Datum propose le plus petit nombre qui suffit pour les "
                        "charges entrées.",
                    )

            # --- 6. Le résultat
            n_F_TF = n_c_TF * n_R_TF if proposition_TF else 0
            texte_du_tire_fond = (
                f"{st.session_state['tirefond_diametre'].split(' (')[0]} x "
                f"{(nom_des_longueurs_TF.get(longueur_TF) or iu.texte(longueur_TF, 'dimension')).split(' (')[0]}"
                if longueur_TF else "")
            RESUMES["tirefond"] = (
                " + ".join([
                    f"{iu.texte(epaisseur_plaque_TF, 'dimension') if epaisseur_plaque_TF else ''} acier".strip()
                    if TF_ACIER else st.session_state.get("tirefond_lateral_piece", ""),
                    st.session_state.get("tirefond_principal_piece" if TF_ACIER else "tirefond_principal_bois_piece", ""),
                ]) + (f" · charge à {ANGLE_TF}° du fil" if ANGLE_TF else ""),
                texte_des_conditions(
                    duree_TF, (True, "milieu humide" if TF_HUMIDE else "milieu sec"), (TF_VERT, "bois vert"),
                    (TF_TRAITE, "bois traité"), (TF_INCISE, "incisé")),
                f"{n_F_TF} tire-fond de {texte_du_tire_fond}" if proposition_TF else "",
            )
            if tirefond_verifie is not None:
                with COL_N_R_TF:
                    afficher_resistance_et_verification(
                        tirefond_verifie, art_12_6_5.symbole_de_la_resistance(tirefond_verifie))
            if arrachement_TF is not None:
                with COL_P_R_TF:
                    afficher_resistance_et_verification(
                        arrachement_TF, art_12_6_6.symbole_de_la_resistance(arrachement_TF))
            if proposition_TF:
                with st.container(width=550):
                    texte_de_la_disposition = (f"{n_F_TF} tire-fond de {texte_du_tire_fond} : {n_R_TF} "
                                               f"file{'s' if n_R_TF > 1 else ''} de {n_c_TF}")
                    if not nombre_entre_TF and any(t.verification and not t.verification.respecte for t in traces_TF):
                        st.error("Aucune disposition essayée ne suffit. La plus résistante est calculée "
                                 f"({texte_de_la_disposition}). Essayez un plus gros tire-fond, une plus grande pièce"
                                 + (" ou une autre plaque (épaisseur, largeur)." if TF_ACIER else "."),
                                 icon=":material/error:")
                    else:
                        st.markdown(f"**{texte_de_la_disposition}**")
                    par_defaut_TF = [nom for nom, _ in defauts_TF + defauts_arrachement_TF if sert(nom)]
                    st.caption(f"$K_D = {cs(K_D_TF)}$."
                               + (f" Par défaut : {' ; '.join(par_defaut_TF)}." if par_defaut_TF else ""))
                    # Entré à la main. À l'arrachement, le calcul est refusé (surface d'appui) ; en latéral, c'est signalé
                    if rondelle_TF and any(
                            nombre > 1 and espacement < rondelle_TF.dimension_exterieure - 1e-9
                            for nombre, espacement in ((n_c_TF, S_P_TF), (n_R_TF, S_Q_TF))):
                        alerter("tirefond", "Les rondelles se chevauchent : augmentez $S_P$ ou $S_Q$, ou choisissez une "
                                "rondelle plus petite.")
                    if TF_TRAITE:
                        alerter("tirefond", avec_les_symboles(art_12_4_4_2.NOTE_DU_BOIS_TRAITE))
                    if TF_ACIER:
                        alerter("tirefond", art_12_9_3.NOTE_PLAQUE_NON_VERIFIEE)
                    if ANGLE_TF and tirefond_verifie is not None:
                        alerter("tirefond", "Cisaillement du bois non vérifié près de l'assemblage : à calculer avec la "
                                "hauteur $d_e$ de la figure 12.1 (12.2.1.6).")
                    if len(CHARGES_VERIFIEES_TF) == 2:
                        alerter("tirefond", art_12_6_6.NOTE_SANS_INTERACTION)
                apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
                if parcours.calcul_choisi() == "tirefond":  # sinon cachés : pas envoyés (rapidité)
                    afficher_la_figure("tirefond", *(
                        (figure(trace, apparence.principale, apparence.accent, avec_section=False),
                         440 if trace is tirefond_verifie else 330) for trace in traces_TF))
                    with st.expander("Voir plus :", width=650):
                        afficher_voir_plus_des_tire_fond(*traces_TF)


# --- fin du parcours : résultat, même assemblage avec une autre attache, résumé et note de calcul PDF ---
# Entrées qui décrivent l'assemblage et non l'attache : même fin de clé pour les clous et les vis (« clous_angle » et
# « vis_angle »). Les boulons demandent des pièces avec leur classe : seules les conditions et la charge sont reprises.
_FINS_DES_MATERIAUX = [fin for _, _, fin in MATERIAUX_COTE_TETE.values()]
ENTREES_DES_ELEMENTS = [
    "nombre_d_elements", "materiau_cote_tete", "t_principal", "t_central", "t_pointe", "bois_lateral", "bois_principal",
    "bois_cote_pointe", "angle", "largeur_de_la_face", "largeur_continue", "chevauchement",
    *(f"{champ}{fin}" for champ in ("t_tete", "nuance", "f_u") for fin in _FINS_DES_MATERIAUX),
]
ENTREES_DES_CONDITIONS = [
    "duree_de_la_charge", "kd_charges", "kd_p_l", "kd_s", "kd_l", "milieu_humide", "vert", "bois_traite",
]
ATTACHES_AVEC_LEURS_PIECES = {"boulons", "tirefond"}  # leurs pièces (b x d) ne viennent pas des clous ni des vis
ENTREES_DE_LA_POSE = ["categorie_d_essences", "categorie_d_essences_defaut", "fil_de_bout", "biais", "pose_en_biais"]


def reprendre_l_assemblage(source: str, cible: str, conditions_reelles: dict[str, bool]) -> None:
    """
    Rappel (on_click) : même assemblage avec une autre attache. Recopie les entrées de « source » dans les champs de
    « cible », puis ouvre la première étape qui reste à faire. Le choix de l'attache et de son nombre n'est pas repris
    (un clou n'est pas une vis).

    Args:
        source (str): Attache choisie (ex. « clous »).
        cible (str): Attache à ouvrir (ex. « vis »).
        conditions_reelles (dict[str, bool]): Conditions de « source » qui viennent d'ailleurs que de leur case (ex.
            pièce boulonnée entrée « 4x6 vert » : bois vert), à cocher pour « cible ». Fin de la clé -> valeur.
    """
    avec_les_elements = not ATTACHES_AVEC_LEURS_PIECES & {source, cible}
    # Arrachement : repris avec sa charge entre deux attaches qui le vérifient
    avec_l_arrachement = {source, cible} <= set(ATTACHES_AVEC_ARRACHEMENT)
    etat = st.session_state
    en_attente = etat.get(memoire_des_entrees.CLE_EN_ATTENTE, {})
    for fin in [
        *(ENTREES_DES_ELEMENTS + ENTREES_DE_LA_POSE if avec_les_elements else []), *ENTREES_DES_CONDITIONS, "nf",
        *(("arrachement", "pfw") if avec_l_arrachement else ()), *(("bois_incise",) if ATTACHES_AVEC_LEURS_PIECES == {source, cible}
                                                              else ()),
    ]:
        # Champ caché par un autre choix (ex. f_u d'une plaque) : Streamlit l'a oublié, sa copie (champ_garde()) le remplace
        cle, copie = f"{source}_{fin}", f"_{source}_garde_{source}_{fin}"
        valeurs = [etat[cle] if cle in etat else etat.get(copie)] * 2
        # Dimension ou force : avec sa valeur métrique, pour que « 5 » entré en kN ne soit pas relu en lb
        valeurs += [etat.get(cle_du_champ) for cle_du_champ in iu.cles_d_un_champ(cle)[1:]]
        cle_cible = f"{cible}_{fin}"
        for cle_a_ecrire, valeur in zip(
            (cle_cible, f"_{cible}_garde_{cible}_{fin}", *iu.cles_d_un_champ(cle_cible)[1:]), valeurs
        ):
            if valeur is None:
                etat.pop(cle_a_ecrire, None)  # jamais l'ancienne entrée d'un autre assemblage
            else:
                etat[cle_a_ecrire] = valeur
            # Entrée lue dans le navigateur et pas encore remise : elle remplacerait celle qui vient d'être reprise
            en_attente.pop(cle_a_ecrire, None)
    # Conditions du passage précédent : en ajouter seulement, car une case cochée en même temps que le clic est déjà
    # recopiée plus haut (la décocher serait non conservateur)
    for fin, valeur in conditions_reelles.items():
        if valeur:
            etat[f"{cible}_{fin}"] = True
    if etat.get(f"{source}_bois_incise"):
        etat[f"{cible}_bois_traite"] = True  # incisé : considéré comme traité (issue #210)
    # Transmis d'une reprise à l'autre (vis, puis clous, puis boulons)
    etat[f"assemblages_arrachement_laisse_{cible}"] = not avec_l_arrachement and arrachement_laisse(source)
    # Une étape est confirmée pour « cible » seulement si elle l'était pour « source » et si tous ses champs ont été
    # repris. Conditions : vrai des clous vers les vis seulement (les clous ont aussi J_B et J_D ; les boulons, le bois
    # incisé) ; sinon, l'étape s'ouvre, déjà remplie, pour voir les champs qui restent.
    reprises = [parcours.PIECE] if avec_les_elements else []
    if (source, cible) == ("clous", "vis"):
        reprises.append(parcours.CONDITIONS)
    parcours.choisir_le_calcul(cible, tuple(e for e in reprises if parcours.etape_faite(e, source)))


# Vérifications de la page, dans l'ordre des onglets : (nom dans NOTE, onglet, vérification prévue)
VERIFICATIONS_DE_LA_PAGE = [
    # Clous (12.9.3) : charge pondérée sur l'assemblage N_f (symbole de 12.4.4.2, choix de Gabriel du
    # 17 déc. 2026) comparée à N_r ; symboles de verifier_resistance_laterale()
    (NOM_CLOUS, "clous",
     VerificationPrevue("Résistance latérale des clous et des pointes", "12.9.3", "N_f", "N_r", "kN", "force")),
    (NOM_VIS, "vis",
     VerificationPrevue("Résistance latérale des vis à bois", "12.11.3", "N_f", "N_r", "kN", "force")),
    # Boulons (12.4.4) : la résistance est la charge N_f maximale selon les exigences a) à d), jamais N_r seule
    # (non conservateur si une rupture fragile gouverne). Sans symbole dans la norme : trouvée par sa description.
    (NOM_BOULONS, "boulons",
     VerificationPrevue("Résistance latérale des boulons", "12.4.4", "N_f", "", "kN", "force",
                        description_resistance=art_12_4_4_2.DESCRIPTION_DE_N_F_MAXIMALE)),
    # Tire-fond (12.6.5.1.1) : P_r, Q_r ou N_r selon l'angle de la charge
    (NOM_TIREFOND, "tirefond", VerificationPrevue(
        "Résistance latérale des tire-fond", "12.6.5", "N_f",
        art_12_6_5.symbole_de_la_resistance(NOTE[NOM_TIREFOND]) if NOM_TIREFOND in NOTE else "N_r", "kN", "force")),
]
if "tirefond" in OUVERTES and TF_ARRACHEMENT:
    VERIFICATIONS_DE_LA_PAGE.append((NOM_TIREFOND_ARRACHEMENT, "tirefond", VerificationPrevue(
        "Résistance à l'arrachement des tire-fond", "12.6.6", "P_{fw}",
        art_12_6_6.symbole_de_la_resistance(NOTE[NOM_TIREFOND_ARRACHEMENT]) if NOM_TIREFOND_ARRACHEMENT in NOTE else "P_{rw}",
        "kN", "force")))
if "vis" in OUVERTES and ARRACHEMENT_DEMANDE:
    # Arrachement : ligne ajoutée seulement s'il est demandé. La résistance affichée est la moindre des deux
    # (12.11.4.1), avec son symbole P_rw ou P_pt.
    VERIFICATIONS_DE_LA_PAGE.insert(2, (NOM_VIS_ARRACHEMENT, "vis", VerificationPrevue(
        "Résistance à l'arrachement des vis à bois", "12.11.4", "P_{fw}",
        art_12_11_4.symbole_de_la_resistance(NOTE[NOM_VIS_ARRACHEMENT]) if NOM_VIS_ARRACHEMENT in NOTE else "P_{rw}",
        "kN", "force",
    )))
VERIFICATIONS_OFFERTES = [v for v in VERIFICATIONS_DE_LA_PAGE if v[1] in ONGLETS]
LIGNES_DU_RESUME = parcours.lignes_du_resume(VERIFICATIONS_OFFERTES, NOTE)
CHOISIE = parcours.calcul_choisi()
if CHOISIE:
    elements, conditions, attaches = RESUMES[CHOISIE]
    ETAPE_ELEMENTS.resumer(elements)
    ETAPE_CONDITIONS.resumer(conditions)
    ETAPE_CHARGE.resumer(" · ".join(filter(None, [parcours.charge_entree(LIGNES_DU_RESUME), attaches])))
for etape in (ETAPE_ELEMENTS, ETAPE_CONDITIONS, ETAPE_CHARGE):
    etape.boutons()
ALERTES_A_RAPPELER = tuple(dict.fromkeys(ALERTES.get(CHOISIE, [])))
parcours.barre_du_resultat(LIGNES_DU_RESUME, ONGLETS_POSSIBLES, ALERTES_A_RAPPELER)
parcours.panneau_du_resultat(
    RESULTAT_A_DROITE, LIGNES_DU_RESUME, ONGLETS_POSSIBLES, FIGURES.get(CHOISIE, []), ALERTES_A_RAPPELER)

with ETAPES_A_GAUCHE.container(key="parcours_fin"):
    # Une attache qui a déjà sa charge montre son propre résultat (ses entrées ne sont jamais écrasées) ; sinon, un
    # bouton reprend l'assemblage, au lieu d'un résultat calculé avec d'autres éléments
    CONDITIONS_REELLES = {}
    if CHOISIE == "boulons":
        # Bois vert écrit dans une pièce (ex. « 4x6 vert ») et bois incisé, considéré comme traité (issue #210)
        CONDITIONS_REELLES = {
            "vert": boulons_vert or any(piece is not None and piece[0].vert for piece in pieces_des_boulons),
            "bois_traite": boulons_bois_traite,
        }
    elif CHOISIE == "tirefond":
        CONDITIONS_REELLES = {
            "vert": TF_VERT or any(p is not None and p[0].vert for p in (piece_principale_TF, piece_laterale_TF)),
            "bois_traite": TF_TRAITE,
        }

    def la_charge_reprise(cible: str) -> str:
        """L'arrachement suit seulement entre deux attaches qui le vérifient (les vis et les tire-fond)."""
        if {CHOISIE, cible} <= set(ATTACHES_AVEC_ARRACHEMENT) or not arrachement_laisse(CHOISIE):
            return "même charge"
        return "même charge latérale, sans l'arrachement"

    parcours.autres_resistances(
        LIGNES_DU_RESUME, ATTACHES, OFFERTS, titre="Avec une autre attache",
        reprises={
            cible: (
                f"mêmes conditions et {la_charge_reprise(cible)}, pièces à choisir"
                if ATTACHES_AVEC_LEURS_PIECES & {CHOISIE, cible}
                else f"mêmes éléments, mêmes conditions et {la_charge_reprise(cible)}",
                reprendre_l_assemblage, (CHOISIE, cible, CONDITIONS_REELLES),
            )
            for cible in OFFERTS if CHOISIE and cible != CHOISIE and not a_sa_charge(cible)
        },
    )
    PLACE_DU_RESUME = st.container()
    interface_note.resume_et_note(
        VERIFICATIONS_DE_LA_PAGE, NOTE, ONGLETS, interface_note.place_de_l_en_tete(),
        titre_par_defaut="Assemblage", prefixe="assemblages_", place_du_resume=PLACE_DU_RESUME, onglet_affiche=CHOISIE,
    )

# À la toute fin, tous les champs créés : une dimension refusée rouvre son étape, pour que son message soit visible
if ENTREES_REFUSEES.get(CHOISIE):
    parcours.garder_ouverte(parcours.PIECE)
