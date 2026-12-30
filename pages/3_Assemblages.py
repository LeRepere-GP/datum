"""
Page Streamlit : calcul des assemblages (CSA O86:19, chapitre 12), datum-retours #30.

Un onglet par type d'attache : les clous et les pointes (12.9) d'abord, puis les autres attaches du
chapitre 12. Chaque élément de l'assemblage a ses propres entrées (épaisseur et bois), sans passer par la
pièce de la page Bois de sciage. Aucune logique de calcul ici : le moteur (moteur/) fait tous les calculs.
"""

# IMPORTS
import streamlit as st

import acces
import config
import interface_note
import interface_unites as iu
from interface_commune import (
    afficher_resistance_et_verification,
    afficher_titre_de_l_onglet,
    champ_garde,
    choisir_les_charges_de_K_D,
    valeur_de_l_etape,
)
from moteur.commun.figures import figure, largeur_de_la_vue, modes_de_rupture_des_clous
from moteur.commun.nombres import cs
from moteur.commun.resume import VerificationPrevue
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_11_valeurs_de_densite as tableau_A_11,
    tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes as tableau_A_21_A_22,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as art_5_3,
)
from moteur.normes.csa_o86_19.ch_12_assemblages import art_12_2_exigences_generales as art_12_2
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art_12_9_2,
    art_12_9_3_resistance_laterale as art_12_9_3,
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


def choisir_l_acier(materiau: str, cle: str, colonne) -> art_12_9_3.Plaque | None:
    """
    Nuance de l'acier de la plaque, avec les f_u de la note de 12.9.3.2 (p. 259), ou f_u entrée à la main.

    Args:
        materiau (str): Acier de art_12_9_3.Plaque (CSA S16 ou CSA S136).
        cle (str): Fin de la clé des champs (une nuance gardée par sorte d'acier).
        colonne: Colonne de la page où placer les champs.

    Returns:
        Plaque | None: La plaque, ou None tant que f_u n'est pas entrée.
    """
    nuances = art_12_9_3.F_U_DE_LA_NOTE[materiau]
    nuance = champ_garde(
        colonne.selectbox, "Nuance de l'acier", f"clous_nuance{cle}", next(iter(nuances)),
        options=[*nuances, AUTRE_NUANCE],
        help="Résistance ultime en traction $f_u$ de la note de 12.9.3.2.",
    )
    if nuance != AUTRE_NUANCE:
        colonne.caption(f"$f_u$ = {iu.texte(nuances[nuance], 'contrainte')}")
        return art_12_9_3.Plaque(materiau, nuances[nuance])
    f_u = champ_garde(
        colonne.number_input, "$f_u$ (MPa)", f"clous_f_u{cle}", None, min_value=0.0, value=None, step=10.0,
        placeholder="Résistance ultime",
        help="Résistance ultime en traction minimale prévue de l'acier, selon la norme de l'acier.",
    )
    return art_12_9_3.Plaque(materiau, f_u) if f_u else None


def G_du_bois(bois: str) -> float:
    """Densité G du tableau A.11 pour un bois de la liste (ESSENCES)."""
    essence, E = ESSENCES[bois]
    return tableau_A_11.G(essence, E)


def afficher_la_disposition_des_clous(resultat) -> None:
    """
    Disposition proposée des clous (12.9.2.1, tableau 12.25), tirée de la trace : une phrase claire au lieu
    d'un tableau des espacements (demande de Gabriel, 17 déc. 2026). En erreur si les n_F clous n'entrent
    pas dans la face ou dans la longueur de chevauchement entrée, avec le nombre maximal de clous.
    """
    def valeur(debut: str):
        return next((e.valeur for e in resultat.etapes if e.description.startswith(debut)), None)

    def texte(symbole: str) -> str:
        return iu.texte(resultat.etape(symbole).valeur, "dimension")

    for note in (art_12_9_3.NOTE_SANS_DISPOSITION, art_12_9_3.NOTE_SANS_DISPOSITION_AU_BOUT):
        if note in resultat.notes:
            # Fil de bout ou bout d'une pièce sur l'autre : pas de chevauchement, donc aucune disposition (12.9.2.1)
            if note == art_12_9_3.NOTE_SANS_DISPOSITION_AU_BOUT:
                # a fixe t_1 et t_2 : N_r vaut seulement pour des clous placés à cette distance (issue #221)
                st.info(f"Placer les clous à $a$ = {texte('a')} de l'extrémité de la pièce de bout. $N_r$ vaut pour "
                        "cette distance : plus loin, $t_2$ diminue.", icon=":material/straighten:", width=550)
            st.caption(note, width=550)
            return
    def donnee(debut: str):
        return next((d.valeur for d in resultat.donnees if d.description.startswith(debut)), None)

    rangees, par_rangee = donnee("Rangées de clous"), donnee("Clous par rangée")
    n_F = int(next(d.valeur for d in resultat.donnees if d.symbole == "n_F"))
    angle = any(d.description == "Angle entre les pièces" for d in resultat.donnees)
    if angle:
        afficher_la_disposition_a_angle(resultat, n_F)
        return
    if rangees is None:
        # Face plus étroite que 2 e : aucune rangée possible
        st.error(f"Face trop étroite : il faut au moins 2 $e$ = {iu.texte(2 * resultat.etape('e').valeur, 'dimension')} "
                 "pour une rangée de clous (tableau 12.25).", icon=":material/error:", width=550)
        return
    longueur = iu.texte(valeur("Longueur de chevauchement minimale"), "dimension")
    disposition = (
        f"{int(rangees)} rangée{'s' if rangees > 1 else ''} de {int(par_rangee)} clou{'s' if par_rangee > 1 else ''}"
        + texte_des_clous_restants(n_F, rangees * par_rangee, valeur("Clous décalés"),
                                   donnee("Clous de chaque rangée"))
    )
    # Les valeurs du tableau 12.25 sont des minimums à respecter (« Espacement minimum ») : chacune est
    # écrite avec « ≥ » pour que ce soit clair à la pose, pas un seul mot à la fin (datum-retours #37)
    espacements = (
        f"Espacements minimaux (tableau 12.25) : $S_P$ ≥ {texte('S_P')}, $S_Q$ ≥ {texte('S_Q')}, "
        f"$a$ ≥ {texte('a')}, $e$ ≥ {texte('e')}."
    )
    maximum = valeur("Nombre maximal de clous")
    if maximum is not None and n_F > maximum:
        st.error(
            f"Les {n_F} clous n'entrent pas dans le chevauchement : "
            f"{f'{int(maximum)} clous au plus' if maximum else 'aucun clou ne respecte a aux deux bouts'}. "
            f"Il faut un chevauchement d'au moins {longueur} ({disposition}).", icon=":material/error:", width=550,
        )
    elif not art_12_9_3.les_clous_entrent(resultat):
        # Le groupe de clous est toujours centré sur l'axe des éléments (règle de Gabriel, 24 déc. 2026)
        st.warning(
            f"{n_F} clous ne peuvent pas être centrés sur l'axe des éléments dans ce chevauchement. Prendre "
            f"{n_F + 1} clous, ou un chevauchement d'au moins {longueur} ({disposition}).",
            icon=":material/warning:", width=550,
        )
    else:
        st.success(f"Disposition proposée : {disposition}, chevauchement d'au moins {longueur}.",
                   icon=":material/grid_on:", width=550)
    st.caption(espacements, width=550)


def texte_des_clous_restants(n_F: int, places: int, clous_decales: int | None,
                             de_chaque_rangee: str | None = None) -> str:
    """
    Suite de « 3 rangées de 2 clous » : clous décalés entre les files, ou total si des places sont vides (avec
    les clous de chaque rangée s'ils sont donnés, ex. « 5 clous : 2, 1 et 2 »).
    """
    if clous_decales:
        return (f" et {int(clous_decales)} clou{'s' if clous_decales > 1 else ''} "
                f"décalé{'s' if clous_decales > 1 else ''} entre les files")
    if places == n_F:
        return ""
    return f" ({n_F} clous : {de_chaque_rangee})" if de_chaque_rangee else f" ({n_F} clous)"


def afficher_la_disposition_a_angle(resultat, n_F: int) -> None:
    """
    Disposition proposée des clous de pièces à un angle (figure 12.16), tirée de la trace : même phrase que
    pour des pièces alignées, avec le dépassement de l'élément incliné au lieu du chevauchement.
    """
    def etape(debut: str):
        return next((e.valeur for e in resultat.etapes if e.description.startswith(debut)), None)

    def donnee(debut: str):
        return next((d.valeur for d in resultat.donnees if d.description.startswith(debut)), None)

    maximum = etape("Nombre maximal de clous") or 0
    if n_F > maximum:
        st.error(
            f"Les {n_F} clous n'entrent pas à la rencontre des deux pièces : {int(maximum)} au plus "
            "(tableau 12.25)." if maximum else
            "Face trop étroite : il faut au moins 2 $e$ dans chaque pièce (tableau 12.25).",
            icon=":material/error:", width=550,
        )
    else:
        rangees, par_rangee = donnee("Rangées de clous"), donnee("Clous par rangée")
        depassement = etape("Dépassement minimal")
        if not art_12_9_3.les_clous_entrent(resultat):
            # Groupe centré sur l'axe des deux pièces : la disposition proposée a un clou de plus
            st.warning(f"{n_F} clous ne peuvent pas être centrés sur l'axe des deux pièces. Prendre {n_F + 1} clous.",
                       icon=":material/warning:", width=550)
            n_F += 1
        st.success(
            f"Disposition proposée : {rangees} rangée{'s' if rangees > 1 else ''} de {par_rangee} "
            f"clou{'s' if par_rangee > 1 else ''}"
            + texte_des_clous_restants(n_F, rangees * par_rangee, etape("Clous décalés"))
            + (f". L'élément incliné dépasse l'autre d'au moins {iu.texte(depassement, 'dimension')}"
               if depassement else "") + ".",
            icon=":material/grid_on:", width=550,
        )
    st.caption("Espacements minimaux (tableau 12.25) : " + ", ".join(
        f"${s}$ ≥ {iu.texte(resultat.etape(s).valeur, 'dimension')}" for s in ("S_P", "S_Q", "a", "e")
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


def etapes_des_modes(resultat) -> list:
    """Étapes de la trace qui donnent les modes de rupture de 12.9.3.2, dans l'ordre de la norme."""
    return [e for e in resultat.etapes if e.description.startswith("Mode de rupture")]


# ---- en-tête ----
config.configurer_page("Assemblages")
# Attaches offertes au compte connecté (acces.py, ACCES_GROUPE_LANTIER.md) : une seule pour l'instant
ONGLETS_POSSIBLES = {"clous": "Clous"}
OFFERTS = [cle for cle in ONGLETS_POSSIBLES if acces.permis(cle)]
if not OFFERTS:
    # Le menu ne montre la page qu'aux comptes qui y ont accès ; cette garde couvre un accès direct.
    st.info("Cette page n'est pas offerte à votre compte.", icon=":material/lock:")
    st.stop()
EDITION = config.choisir_edition()  # une seule pour l'instant : CSA O86:19 (issue #72)
iu.choisir_systemes()  # unités par défaut des champs, dans la barre latérale
st.title(config.TITLE, anchor=False)
st.caption(config.SOUS_TITRE)
st.header("Assemblages", anchor=False)
EN_TETE_DE_LA_NOTE = interface_note.place_de_l_en_tete()
st.divider()

NOTE = {}  # traces des vérifications (nom -> Resultat), pour le résumé et la note PDF
ONGLETS = dict(zip(OFFERTS, st.tabs([ONGLETS_POSSIBLES[cle] for cle in OFFERTS])))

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


def _prendre_le_clou(choix: int | str) -> None:
    """Bouton « Prendre le clou proposé » : la liste revient au choix « Proposé »."""
    st.session_state["clous_clou"] = choix


if "clous" in ONGLETS:
    with ONGLETS["clous"]:
        afficher_titre_de_l_onglet("Clous et pointes : résistance latérale (12.9.3)", "12.9.3")
        acces.avertir_si_en_test("clous")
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
            # --- 1. Le nombre de clous : vide = proposé par Datum. Le champ est placé ici, mais créé plus
            # bas : le nombre proposé, écrit en gris dans le champ, dépend de N_f et de l'assemblage.
            with st.container(width=550):
                PLACE_DU_NOMBRE_DE_CLOUS = st.empty()

            # --- 2. Le clou : liste des tableaux A.21 et A.22, ou entré à la main (12.9.1)
            with st.container(width=550):
                A_LA_MAIN = st.toggle(
                    "Clou absent de la liste",
                    key="clous_a_la_main",
                    help="""Entrer le diamètre et la longueur d'un clou qui n'est pas dans la liste. Il doit
                    respecter 12.9.1 : clou ou pointe rond ordinaire en fil d'acier, ou clou ordinaire
                    vrillé, de CSA B111 ou ASTM F1667.""",
                )
                # La liste des clous est placée ici, mais créée plus bas (le clou proposé dépend de
                # l'assemblage entré plus bas) : Streamlit l'affiche à la place réservée
                PLACE_DE_LA_LISTE = st.empty()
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

                # --- 3. L'assemblage : 2 ou 3 éléments (12.9.3.2) et leurs épaisseurs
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

                # Face clouée et chevauchement : la disposition des clous est proposée selon la largeur de
                # la face (vide : 140 mm, un 2x6) ; la longueur de chevauchement, si elle est entrée,
                # vérifie que les n_F clous y entrent (12.9.2.1, tableau 12.25)
                # Angle entre les pièces (datum-retours #35, figure 12.16) : change la disposition et la figure,
                # jamais N_r
                # Plaque : aucun fil, donc pas d'angle (la figure 12.16 montre deux pièces de bois)
                angle = 0 if AVEC_PLAQUE else champ_garde(
                    st.number_input, "Angle entre les pièces (°)", "clous_angle", 0, min_value=0, max_value=90, step=15,
                    help="Angle entre les fils des deux pièces, de 0° (alignées) à 90°. Il change la "
                    "disposition des clous (figure 12.16), pas $N_r$.",
                )
                c1, c2 = st.columns(2)
                largeur_de_la_face = iu.champ(
                    "Largeur, élément incliné ({unite})" if angle else "Largeur de la face ({unite})", "dimension", key="clous_largeur_de_la_face", conteneur=c1,
                    min_value=0.0, placeholder=iu.texte(LARGEUR_DE_LA_FACE_PAR_DEFAUT, "dimension"),
                    help="Largeur de la face clouée, perpendiculaire au fil (la plus petite des éléments). "
                    "Vide : 140 mm (2x6 sec).",
                )
                if not str(st.session_state.get("clous_largeur_de_la_face", "")).strip():
                    largeur_de_la_face = LARGEUR_DE_LA_FACE_PAR_DEFAUT
                elif not largeur_de_la_face:
                    EPAISSEUR_INVALIDE = True  # texte illisible : aucun calcul (comme une épaisseur)
                largeur_continue = longueur_de_chevauchement = None
                if angle:
                    # À un angle, les largeurs des deux pièces limitent les clous : pas de chevauchement
                    largeur_continue = iu.champ(
                        "Largeur, élément continu ({unite})", "dimension", key="clous_largeur_continue",
                        conteneur=c2, min_value=0.0, placeholder=iu.texte(LARGEUR_DE_LA_FACE_PAR_DEFAUT, "dimension"),
                        help="Largeur de la pièce qui passe tout droit, perpendiculaire à son fil. L'élément "
                        "incliné est chargé dans son fil. Vide : 140 mm (2x6 sec).",
                    )
                    if not str(st.session_state.get("clous_largeur_continue", "")).strip():
                        largeur_continue = LARGEUR_DE_LA_FACE_PAR_DEFAUT
                    elif not largeur_continue:
                        EPAISSEUR_INVALIDE = True
                else:
                    longueur_de_chevauchement = iu.champ(
                        "Chevauchement ({unite})", "dimension", key="clous_chevauchement", conteneur=c2,
                        min_value=0.0, placeholder="Proposé",
                        help="Longueur où les éléments se chevauchent, le long du fil. Vide : Datum propose la "
                        "longueur minimale pour les n_F clous.",
                    )
                    if not str(st.session_state.get("clous_chevauchement", "")).strip():
                        longueur_de_chevauchement = None
                    elif not longueur_de_chevauchement:
                        EPAISSEUR_INVALIDE = True

                # --- 4. Conditions moins courantes, repliées : K_D, K_SF, traitement, espacements et
                # coefficients J
                with st.expander("Durée de la charge et conditions", icon=":material/tune:"):
                    # K_D (12.2.1.7.1, 5.3.2) : tableau 5.1, ou 5.3.2.2 si les charges sont entrées
                    DUREE = DUREES[st.radio(
                        "Durée d'application de la charge", options=DUREES, index=1, key="clous_duree_de_la_charge"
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

            # --- 5. La charge N_f à côté de la résistance N_r, pour les comparer (datum-retours #34)
            COL_CHARGE, COL_RESISTANCE = st.columns(2, width=550)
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
                            st.warning(
                                "Bois traité : 12.2.1.7.3 ne donne pas de $K_T$ pour les assemblages. Si le "
                                "traitement est ignifuge ou réduit la résistance, la résistance doit venir "
                                "d'essais documentés (4.3.2) : la $N_r$ affichée ne s'applique pas.",
                                icon=":material/warning:",
                            )
                        if AVEC_PLAQUE:
                            # N_r ne couvre que les clous : le dire clairement (décision de Gabriel, 23 déc. 2026)
                            st.warning(art_12_9_3.NOTE_PLAQUE_NON_VERIFIEE, icon=":material/warning:")
                        with COL_RESISTANCE:  # à côté du champ N_f
                            afficher_resistance_et_verification(clous_verifies, "N_r")
                        if NOMBRE_A_PROPOSER:
                            # Proposition écrite près de N_f : le champ du nombre de clous est plus haut
                            # (hors de l'écran sur un cellulaire)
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
                        afficher_la_disposition_des_clous(clous_verifies)

            # Champ du nombre de clous, à sa place réservée en haut. Vide : le nombre proposé est écrit en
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

            if clous_verifies is not None:
                # Figure de l'assemblage (élévation et disposition proposée) et modes de rupture de 12.9.3.2
                apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
                svg = figure(clous_verifies, apparence.principale, apparence.accent, avec_section=False)
                st.image(svg, width=round(440 / 360 * largeur_de_la_vue(svg)))
                svg_des_modes = modes_de_rupture_des_clous(clous_verifies, accent=apparence.accent)
                with st.container(width=550):
                    st.caption("Modes de rupture de 12.9.3.2 : celui qui gouverne est encadré (rotules "
                               "plastiques en points, bois écrasé en gris).")
                st.image(svg_des_modes, width=round(440 / 360 * largeur_de_la_vue(svg_des_modes) * 0.8))
                with st.expander("Voir plus :", width=650):
                    afficher_voir_plus_des_clous(clous_verifies, ETAPE_DU_MODE)


# --- résumé et note de calcul PDF ---
# Vérifications de la page, dans l'ordre des onglets : (nom dans NOTE, onglet, vérification prévue)
VERIFICATIONS_DE_LA_PAGE = [
    # Clous (12.9.3) : charge pondérée sur l'assemblage N_f (symbole de 12.4.4.2, choix de Gabriel du
    # 17 déc. 2026) comparée à N_r ; symboles de verifier_resistance_laterale()
    (NOM_CLOUS, "clous",
     VerificationPrevue("Résistance latérale des clous et des pointes", "12.9.3", "N_f", "N_r", "kN", "force")),
]
interface_note.resume_et_note(
    VERIFICATIONS_DE_LA_PAGE, NOTE, ONGLETS, EN_TETE_DE_LA_NOTE,
    titre_par_defaut="Assemblage", prefixe="assemblages_",
)
