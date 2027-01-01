"""
Pièce en bois de sciage : champs communs à la page Bois de sciage (chapitre 6) et à la page Résistance au feu (annexe B).

Les deux pages calculent une pièce du chapitre 6 : même saisie libre, mêmes catégories, mêmes classes et mêmes refus, donc
un seul code. Chaque page a ses propres entrées : un préfixe de clé par page (« » pour Bois de sciage, « feu_ » pour
le feu).

Aucune logique de calcul ici : les valeurs viennent du moteur (6.2, 6.3, 6.4, tableaux A.3 et A.4).
"""

from dataclasses import dataclass

import streamlit as st

import config
import interface_parcours as parcours
import interface_unites as iu
from interface_commune import champ_garde
from moteur.commun.figures import icones_des_degres_de_retenue, largeur_de_la_vue, section_de_l_element
from moteur.commun.piece import lire_piece
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_6_bois_de_sciage import (  # noqa: E501
    art_A_6_5_5_1_coefficient_de_longueur_effective as art_A_6_5_5_1,
)
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_3_dimensions_minimales_apres_rabotage_du_bois_d_oeuvre as tableau_A_3,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import art_6_2_materiaux as art_6_2
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import art_6_4_coefficients_de_correction as art_6_4
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    classes,
    largeur_des_tableaux_6_8_et_6_9,
    resistances_prevues,
)


@dataclass(frozen=True)
class PieceDeSciage:
    """
    Pièce choisie à l'étape « Pièce ».

    Args:
        etape (parcours.Etape): Étape, dont l'appelant ajoute les boutons à la fin.
        haut: Conteneur en haut de l'étape, sous son titre (vide : chaque page y met ce qu'elle veut).
        dimensions: Dimensions nettes, du tableau A.3 (dimensions_de_la_piece()).
        categorie (str): Catégorie du tableau 6.3 (code du moteur, ex. « Lumber », « MSR »).
        essence (str): Groupe d'essences (code du moteur, ex. « spf »).
        charges_sur_la_grande_face (bool): Poutre ou longeron chargé sur sa grande face (tableau 6.6, note *).
        entree_a_plat (bool): Largeur d'un pli plus grande que d (ex. 12x6).
        resistances: Résistances prévues et modules d'élasticité (6.3), MPa.
    """

    etape: parcours.Etape
    haut: object
    dimensions: object
    categorie: str
    essence: str
    charges_sur_la_grande_face: bool
    entree_a_plat: bool
    resistances: object


def etape_de_la_piece(dans, prefixe: str = "", piece_par_defaut: str = "2-2x6") -> PieceDeSciage:
    """
    Étape « Pièce » : section, essence et classe. Une entrée refusée arrête la page (st.stop()) avec la raison.

    Args:
        dans: Conteneur des étapes (parcours.colonnes()).
        prefixe (str, optional): Préfixe des clés des champs, propre à la page. Default to "" (page Bois de sciage).
        piece_par_defaut (str, optional): Pièce à l'ouverture. Default to « 2-2x6 » (page Bois de sciage, décision de
            Gabriel, 29 déc. 2026, issue #209).

    Returns:
        PieceDeSciage: La pièce. L'appelant termine l'étape par « etape.boutons() ».
    """
    etape = parcours.Etape(
        parcours.PIECE,
        "Quelle pièce ?",
        dans,
        aide=""" Les calculs reposent sur l'utilisation de bois d'œuvre classé suivant les Règles
        de classification pour le bois d'œuvre canadien de la NLGA et identifié au moyen de
        l'estampille d'une association ou d'un organisme indépendant de classement, conformément
        à CSA O141""",
    )
    haut = etape.corps.container()

    with etape.corps.container(horizontal_alignment="center"):
        # --- inputs pour déterminer la catégorie ---
        col1, col2 = st.columns(
            2,
            gap="medium",
            width=550,
        )

        with col1:
            # Pièce en texte libre (datum-retours #20) : une seule boîte remplace les anciens champs (bois vert,
            # dimensions brutes, largeur, hauteur et nombre de plis ; retirés, décision de l'utilisateur).
            # Lecture du texte : moteur/commun/piece.py ; dimensions nettes : tableau A.3
            # (dimensions_de_la_piece()). Aucune logique de calcul ici.
            texte_de_la_piece = st.text_input(
                "Pièce",
                value=piece_par_defaut,
                key=f"{prefixe}piece",
                icon=":material/straighten:",
                help="""Plis (facultatif), largeur x hauteur, puis « vert » ou « brut » au besoin.
                Ex. : 2x10 ; 2 2x6 ou 2-2x6 (2 plis) ; 4x4 vert ; 5 1/4 x 8 7/16 ; 2x6 brut ; 89 x 140 mm.
                Dimensions entières du tableau A.3 : nominales. Dimensions non entières ou absentes du
                tableau A.3 : brutes. En mm : dimensions réelles. Plis : de 1 à 5.""",
            )
            try:
                DIMENSIONS = tableau_A_3.dimensions_de_la_piece(lire_piece(texte_de_la_piece))
            except ValueError as error:
                # Texte refusé : message avec la raison et rien n'est calculé (jamais de valeur devinée)
                st.error(f"« {texte_de_la_piece} » : {error}.", icon=":material/error:")
                parcours.garder_ouverte(parcours.PIECE)
                st.stop()
            # Ce que Datum a compris, toujours affiché sous la boîte (décision de l'utilisateur, #20)
            st.caption(
                f"Compris : {DIMENSIONS.description()} : "
                + (
                    f"b = {DIMENSIONS.nombre_de_plis} × {iu.texte(DIMENSIONS.largeur_d_un_pli, 'dimension')} "
                    f"= {iu.texte(DIMENSIONS.b, 'dimension')}"
                    if DIMENSIONS.nombre_de_plis > 1
                    else f"b = {iu.texte(DIMENSIONS.b, 'dimension')}"
                )
                + f", d = {iu.texte(DIMENSIONS.d, 'dimension')}."
            )
            # Mêmes noms qu'avant pour la suite de la page : width = largeur nette d'un pli (mm), depth = d (mm),
            # built_up = nombre de plis
            width, depth, built_up = DIMENSIONS.largeur_d_un_pli, DIMENSIONS.d, DIMENSIONS.nombre_de_plis

        with col2:
            if built_up == 1:
                st.metric("Largeur nette de l'élément, $b$", iu.texte(width, "dimension"))
            else:
                st.metric(
                    "Largeur nette de l'élément, $b$",
                    f"{built_up}*{width:g} = {iu.texte(built_up * width, 'dimension')}",
                )

            st.metric("Hauteur nette de l'élément, $d$", iu.texte(depth, "dimension"))
            # Section de l'élément (b, d et les plis), affichée ici une seule fois plutôt que dans chaque
            # onglet de calcul (retour #12) ; même échelle que les figures des onglets
            apparence_du_compte = config.apparence_du_compte(st.session_state.get("compte", ""))
            svg_de_la_section = section_de_l_element(
                built_up, apparence_du_compte.principale, apparence_du_compte.accent
            )
            st.image(svg_de_la_section, width=round(440 * largeur_de_la_vue(svg_de_la_section) / 360))
            msr_mel = col2.segmented_control(
                label="Bois classé mécaniquement ?",
                options=("MSR", "MEL"),
                width="stretch",
                key=f"{prefixe}materiau_msr_mel",
                help="""Bois de charpente classé mécaniquement par résistance (MSR) et
                bois de charpente évalué par machine (MEL)""",
            )
            MSR, MEL = False, False
            if msr_mel == "MSR":
                MSR = True
            elif msr_mel == "MEL":
                MEL = True
            LIGHT_FRAMING = False
            if not (MSR or MEL) and art_6_2.admet_charpente_legere(width, depth):
                LIGHT_FRAMING = col2.toggle(
                    "Charpente légère (Const., Std.)",
                    key=f"{prefixe}materiau_charpente_legere",
                    help="""Tableau 6.3 : une section de 38 à 89 mm x 38 à 89 mm peut prendre les classes
                    du tableau 6.4 (structure choisie, n° 1/n° 2, n° 3/montant), utilisées par défaut, ou
                    celles du tableau 6.5 (Construction, Standard).""",
                )

        # MSR et MEL : résistances données pour 38 mm de largeur seulement (tableaux 6.8 et 6.9). Au-delà, refus de
        # tout calcul (décision de Gabriel, 27 déc. 2026, issue #214) : un 8x8 « MSR » donnait M_r = 24.4 kN·m au
        # lieu de 11.7 kN·m. width est la largeur d'un pli : les éléments composés de plis de 38 mm restent permis.
        if (MSR or MEL) and not largeur_des_tableaux_6_8_et_6_9(width, depth):
            st.error(
                f"Bois {msr_mel} de plus de 38 mm de largeur : les tableaux 6.8 et 6.9 (p. 57 à 59) donnent des "
                "résistances pour 38 mm de largeur seulement. Choisissez du bois classé visuellement (désactivez "
                f"« {msr_mel} ») ou une pièce de 38 mm de largeur.",
                icon=":material/error:",
            )
            parcours.garder_ouverte(parcours.PIECE)
            st.stop()

        # --- calcul pour déterminer la catégorie (6.2.2, tableau 6.3) ---
        # Grande face de plus de 412 mm : avertissement, puis catégorie « Beam » (comportement conservé)
        try:
            CATEGORY = art_6_2.categorie_de_bois(
                width, depth, msr=MSR, mel=MEL, charpente_legere=LIGHT_FRAMING
            )
        except ValueError as error:
            if min(width, depth) < 38 or max(width, depth) <= art_6_2.DIMENSION_MAXIMALE:
                st.error(str(error), icon=":material/error:")
                parcours.garder_ouverte(parcours.PIECE)
                st.stop()
            col1.warning(str(error), width=550, icon=":material/person_alert:")
            CATEGORY = "Beam"
            MSR, MEL = False, False

        # --- afficher le résultat de la catégorie ---
        with col2.expander("Catégorie", expanded=True):
            category = {
                "Light": "Charpente légère",
                "Beam": "Poutres et longerons",
                "Post": "Poteaux et bois carrés",
                "Lumber": "Montants, solives et madriers",
                "MEL": "MEL",
                "MSR": "MSR",
            }
            st.text(category[CATEGORY])

        # --- inputs pour déterminer les résistances prévues ---
        # Pièce entrée à plat (ex. 12x6 ou 6x2, largeur d'un pli > d) : tout se calcule dans cette orientation, sans
        # rien à cocher (décision de Gabriel, 29 déc. 2026, PR #208). Pour les poutres et longerons, la charge est
        # alors sur la grande face : la correction du tableau 6.6 (note *, p. 53) est appliquée d'office.
        ENTREE_A_PLAT = width > depth
        SIDE = CATEGORY == "Beam" and ENTREE_A_PLAT
        if SIDE:
            st.caption(
                "Pièce entrée à plat : charges sur la grande face, $f_b$ et $E$ corrigés d'office (tableau 6.6, p. 53)."
            )
        elif CATEGORY == "Beam":
            # champ_garde : la bascule disparaît pour une pièce entrée à plat ; revenue, elle retrouve son choix (sinon
            # f_b non corrigé, non conservateur)
            SIDE = champ_garde(
                st.toggle,
                "Charges appliquées sur la grande face",
                help="""
                Les résistances prévues des poutres et des longerons sont fondées sur des charges
                appliquées sur leur face étroite. Si les charges sont appliquées sur leur grande face,
                la résistance prévue en flexion à la fibre extrême et le module d'élasticité prévu 
                doivent être multipliés par des coefficients de correction (CSA O86 - Tableau 6.6)
                """,
                width=550,
                key=f"{prefixe}materiau_charges_sur_la_grande_face",
                defaut=False,
            )

        # --- choix du groupe d'essences et de la classe ---
        # Codes du moteur (6.3) : groupes d'essences, puis groupes de classes du MSR et du MEL
        specie = {
            "Courant": "courant",
            "Normal": "normal",
            "Rare": "rare",
            "D Fir-L (N)": "df",
            "Hem-Fir (N)": "hf",
            "S-P-F": "spf",
            "N. Species": "ns",
        }
        # Le même champ pour tout le bois de sciage : l'essence choisie reste la même si on passe du bois
        # classé visuellement au MSR ou au MEL (décision de Gabriel, 26 déc. 2026, issue #180).
        GROUPE_D_ESSENCES = st.segmented_control(
            label="Groupe d'essences :",
            options=("D Fir-L (N)", "Hem-Fir (N)", "S-P-F", "N. Species"),
            default="S-P-F",
            width=650,
            key=f"{prefixe}materiau_groupe_d_essences",
            help="Si aucune essence n'est sélectionnée, le groupe 'S-P-F' est utilisé par défaut",
        )
        if not GROUPE_D_ESSENCES:
            GROUPE_D_ESSENCES = "S-P-F"
        ESSENCE = specie[GROUPE_D_ESSENCES]  # code du moteur : "df", "hf", "spf" ou "ns"

        # SPECIE : groupe des classes offertes. Bois classé visuellement : le groupe d'essences (tableaux 6.4
        # à 6.7). MSR et MEL : les tableaux 6.8 et 6.9 ont les mêmes classes pour toutes les essences.
        if MSR or MEL:
            st.caption(
                """L'essence change $f_v$ et $f_{cp}$ du bois classé mécaniquement (6.3.2, tableaux 6.4, 6.8
                et 6.9). Les autres résistances dépendent seulement de la classe. Vérifier auprès du
                fournisseur que la classe est offerte dans cette essence.""",
                width=650,
            )
        if MSR:
            SPECIE = st.segmented_control(
                label="Groupe :",
                options=("Courant", "Normal", "Rare"),
                default="Courant",
                width=650,
                key=f"{prefixe}materiau_groupe_msr",
                help="Si aucun Groupe n'est sélectionné, 'Courant' est utilisé par défaut",
            )
            if not SPECIE:
                SPECIE = "Courant"
        elif MEL:
            SPECIE = "Normal"
        else:
            SPECIE = GROUPE_D_ESSENCES

        # --- choix du grade ---
        # Classes offertes pour la catégorie et le groupe d'essences, dans l'ordre des tableaux 6.4 à 6.9
        # (nouveau moteur, 6.3, étape 7 de la feuille de route). La classe par défaut est la deuxième de
        # la liste, comme avant (ex. « n1-n2 » pour le S-P-F des montants, solives et madriers ; « std »
        # pour la charpente légère).
        grade_options = classes(CATEGORY, specie[SPECIE])
        if not grade_options:
            # Aucune classe dans la base pour cette catégorie et ce groupe d'essences (issue #166) : on
            # arrête la page avec un message clair au lieu d'une erreur IndexError. Les 20 combinaisons
            # actuelles de la base ont toutes au moins 2 classes ; ce cas protège un ajout futur.
            st.error(
                "Aucune classe n'est offerte pour cette catégorie et ce groupe d'essences "
                f"({CATEGORY}, {specie[SPECIE]}). Choisir un autre groupe d'essences."
            )
            parcours.garder_ouverte(parcours.PIECE)
            st.stop()
        # Une seule classe offerte : on la prend par défaut (issue #166). Sinon, la deuxième de la liste,
        # comme avant.
        classe_par_defaut = grade_options[0] if len(grade_options) == 1 else grade_options[1]
        grade = st.segmented_control(
            label="Classe :",
            options=grade_options,
            default=classe_par_defaut,
            width=650,
            # Clé propre à la catégorie et au groupe d'essences : les classes offertes en dépendent. Un
            # changement de catégorie ou d'essence donne un nouveau champ, qui reprend la classe par défaut
            # (comme avant l'ajout de la clé).
            key=f"{prefixe}materiau_classe_{CATEGORY}_{specie[SPECIE]}",
            help=f"Si aucune classe n'est sélectionnée, '{classe_par_defaut}' est utilisé par défaut",
        )
        if not grade:
            grade = classe_par_defaut


    # --- résistances prévues, à la fin de l'étape Pièce ---
    # --- calculer les résultats de résistances prévues ---
    # 6.3, tableaux 6.4 à 6.9, avec le tableau 6.6 (note *) pour les poutres chargées sur leur grande face
    # (nouveau moteur, étape 7). Le tuple donne l'ordre de l'affichage, plus bas : f_b, f_v, f_c, f_cp, f_t, E et E_05 (MPa).
    # MSR et MEL : le groupe d'essences choisit f_v et f_cp (6.3.2, notes des tableaux 6.8 et 6.9).
    resistances = resistances_prevues(
        CATEGORY, specie[SPECIE], grade, charges_sur_grande_face=SIDE, groupe_d_essences=ESSENCE
    )
    compute_resistance = (
        resistances.f_b,
        resistances.f_v,
        resistances.f_c,
        resistances.f_cp,
        resistances.f_t,
        resistances.E,
        resistances.E_05,
    )

    with etape.corps.container(horizontal_alignment="center"):
        # --- afficher les résultats de résistances prévues ---
        with st.expander("Résistances prévues et modules d'élasticité", width=650):
            display_resistance = [
                (
                    "Flexion",
                    "$f_b$",
                ),
                (
                    "Cisaillement longitudinal",
                    "$f_v$",
                ),
                (
                    "Compression parallèle au fil",
                    "$f_c$",
                ),
                (
                    "Compression perpendiculaire au fil",
                    "$f_{cp}$",
                ),
                (
                    "Traction parallèle au fil",
                    "$f_t$",
                ),
                (
                    "Module d'élasticité",
                    "$E$",
                ),
                (
                    "Module d'élasticité pour les calculs des éléments en compression",
                    "$E_{05}$",
                ),
            ]
            for i in range(0, int(len(compute_resistance))):
                col1, col2 = st.columns([3, 1])
                col1.text(f"{display_resistance[i][0]} :")
                col2.markdown(
                    f"{display_resistance[i][1]} $= {iu.latex(compute_resistance[i], 'contrainte')}$"
                )

    classement = f"{msr_mel} {grade}" if MSR or MEL else grade
    etape.resumer(f"{DIMENSIONS.nom_court()} · {GROUPE_D_ESSENCES} · {classement}")
    return PieceDeSciage(
        etape=etape,
        haut=haut,
        dimensions=DIMENSIONS,
        categorie=CATEGORY,
        essence=ESSENCE,
        charges_sur_la_grande_face=SIDE,
        entree_a_plat=ENTREE_A_PLAT,
        resistances=resistances,
    )


def choisir(cle: str, valeur: int | str | bool | None) -> None:
    """Rappel (on_click) : donne une valeur à un champ."""
    st.session_state[cle] = valeur


def milieu_humide_traite_incise(colonne_du_milieu, colonne_du_traitement, prefixe: str = "") -> tuple[bool, bool, bool]:
    """
    Cases du milieu humide (tableau 6.10), du bois traité et du bois incisé (tableau 6.11).

    Args:
        colonne_du_milieu, colonne_du_traitement: Conteneurs des cases.
        prefixe (str, optional): Préfixe des clés, propre à la page. Default to "" (page Bois de sciage).

    Returns:
        tuple[bool, bool, bool]: Milieu humide, bois traité, bois incisé.
    """
    wet = colonne_du_milieu.checkbox(
        "Utilisation en milieu humide",
        key=f"{prefixe}coef_milieu_humide",
    )
    treated = colonne_du_traitement.checkbox(
        "Bois traité",
        help="""Dans le cas du bois d'œuvre traité par ignifugation ou avec d'autres produits
        chimiques qui réduisent la résistance, les résistances et la rigidité doivent être
        basées sur des résultats d'essais documentés qui doivent tenir compte de l'effet du
        temps, de la température et de la teneur en humidité""",
        key=f"{prefixe}coef_bois_traite",
    )
    incised = colonne_du_traitement.checkbox(
        "Bois incisé",
        key=f"{prefixe}coef_bois_incise",
        help="L'incision sert au traitement : le bois incisé est toujours considéré comme traité (tableau 6.11).",
    )
    # Le tableau 6.11 (p. 62) ne donne K_T que pour le bois « traité [...], incisé ». L'incision sert au
    # traitement : incisé sans « Bois traité » est donc pris comme traité, plutôt que K_T = 1.00, non
    # conservateur (décision de Gabriel, 27 déc. 2026, issue #210).
    if incised and not treated:
        treated = True
        colonne_du_traitement.caption("Incisé, donc considéré comme traité ($K_T$, tableau 6.11)")
    return wet, treated, incised


def K_S_K_T_K_H(
    propriete: str,
    *,
    milieu_humide: bool,
    traite: bool,
    incise: bool,
    face_etroite: float,
    cas: str | None,
    msr: bool,
) -> tuple[float, float, float]:
    """
    6.4.2 à 6.4.4 : K_S (tableau 6.10), K_T (tableau 6.11) et K_H (tableau 6.12) de la pièce entrée.

    Regroupe les trois appels au nouveau moteur (art_6_4). Aucun calcul ici : chaque coefficient vient
    de sa fonction de art_6_4. Les choix de la section « Coefficients de correction » sont passés en
    paramètres (CHOIX_6_4, plus bas dans la page) : la fonction ne lit aucune variable de la page.

    Args:
        propriete (str): Propriété de art_6_4 (ex. art_6_4.FLEXION).
        milieu_humide (bool): Utilisation en milieu humide (tableaux 6.10 et 6.11).
        traite (bool): Bois traité (tableau 6.11).
        incise (bool): Bois incisé (tableau 6.11).
        face_etroite (float): Face étroite d'un pli, mm (colonne du tableau 6.10 ; épaisseur du bois
            incisé du tableau 6.11).
        cas (str | None): Cas du tableau 6.12 (art_6_4.cas_de_systeme), None : K_H = 1.00.
        msr (bool): Bois MSR (sous-colonne MSR du cas 2, tableau 6.12).

    Returns:
        tuple[float, float, float]: K_S, K_T et K_H (sans unité).
    """
    return (
        art_6_4.K_S(propriete, milieu_humide, face_etroite),
        art_6_4.K_T(propriete, traite, incise, face_etroite, milieu_humide),
        art_6_4.K_H(propriete, cas, msr=msr),
    )


def choisir_les_degres_de_retenue(prefixe: str = "cpa_") -> dict[str, str | None]:
    """
    Choix du degré de retenue aux extrémités pour le flambage selon b et selon d (tableau A.4, annexe A
    informative, p. 303-304 ; issue #90) : une rangée des 7 icônes du tableau, avec un bouton sous
    chacune (son K_e) et « Autre » pour entrer K_e. Streamlit n'accepte pas d'image dans une liste.
    Par défaut : translation fixe et rotation libre aux deux extrémités (K_e = 1.00).

    Args:
        prefixe (str, optional): Préfixe des clés des champs, propre au calcul. Default to "cpa_" (compression
            parallèle de la page Bois de sciage).

    Returns:
        dict[str, str | None]: Degré de retenue choisi pour chaque axe ("b", "d"), texte exact du
            tableau A.4 ; None pour « Autre » (K_e entré par l'utilisateur).
    """
    degres = art_A_6_5_5_1.degres_de_retenue()
    apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
    icones = icones_des_degres_de_retenue(apparence.principale, apparence.accent)
    par_defaut = degres.index("Translation fixe et rotation libre aux deux extrémités")
    choix = {}
    for axe, nom in (("b", "largeur"), ("d", "hauteur")):
        cle = f"{prefixe}degre_selon_{axe}"
        st.session_state.setdefault(cle, par_defaut)
        st.markdown(f"Conditions d'appui, flambage selon la {nom} ${axe}$ (tableau A.4)", width=650)
        # Une case par icône (icône centrée au-dessus de son bouton) ; les cases passent à la ligne sur
        # un écran étroit (cellulaire), au lieu de s'empiler en colonne comme st.columns
        with st.container(horizontal=True, wrap=True, gap="small", width=650):
            for i, (degre, svg) in enumerate(zip(degres, icones)):
                with st.container(width=68, horizontal_alignment="center", gap="small"):
                    st.image(svg, width=56)
                    st.button(
                        f"{art_A_6_5_5_1.K_e(degre):.2f}",
                        key=f"bouton_{cle}_{i}",  # « bouton_ » : jamais gardé (memoire_des_entrees.py)
                        help=degre,
                        type="primary" if st.session_state[cle] == i else "secondary",
                        on_click=choisir,
                        args=(cle, i),
                        width="stretch",
                    )
            with st.container(width=68, height="stretch", vertical_alignment="bottom"):
                st.button(
                    "Autre",
                    key=f"bouton_{cle}_autre",
                    help="Entrer $K_e$",
                    type="primary" if st.session_state[cle] is None else "secondary",
                    on_click=choisir,
                    args=(cle, None),
                    width="stretch",
                )
        choix[axe] = None if st.session_state[cle] is None else degres[st.session_state[cle]]
    return choix


def source_du_K_e(degre_de_retenue: str | None) -> str:
    """Source de K_e pour la note de calcul (issue #90) : tableau A.4, ou None pour « Autre »."""
    return "Tableau A.4" if degre_de_retenue is not None else "Entré par l'utilisateur"


def champ_de_K_e(conteneur, axe: str, degre_de_retenue: str | None, prefixe: str = "cpa_") -> float:
    """
    K_e d'un axe de flambage (tableau A.4), en lecture seule ; entré par l'utilisateur pour « Autre ».

    Args:
        conteneur: Conteneur du champ.
        axe (str): « b » ou « d ».
        degre_de_retenue (str | None): Choix de choisir_les_degres_de_retenue() ; None : « Autre ».
        prefixe (str, optional): Préfixe des clés. Default to "cpa_" (page Bois de sciage).

    Returns:
        float: K_e (sans unité).
    """
    if degre_de_retenue is None:  # « Autre » : K_e entré par l'utilisateur
        return conteneur.number_input(
            f"$K_{{e({axe})}}$",
            min_value=0.10,
            value=1.00,
            step=0.05,
            format="%.2f",
            key=f"{prefixe}K_e_selon_{axe}",
            help="Coefficient de longueur effective, $L_e = K_e L$ (6.5.5.1)",
        )
    K_e = art_A_6_5_5_1.K_e(degre_de_retenue)
    conteneur.number_input(
        f"$K_{{e({axe})}}$", value=K_e, format="%.2f", disabled=True, help=f"Tableau A.4 : {degre_de_retenue}"
    )
    return K_e
