"""Page Streamlit : calcul des éléments en bois de sciage (CSA O86:19, chapitre 6)."""

# IMPORTS
import streamlit as st
import acces
import config
import interface_note
import interface_parcours as parcours
import interface_unites as iu
from interface_commune import (
    afficher_resistance_et_verification,
    afficher_titre_de_l_onglet,
    afficher_verification,
    avec_les_symboles,
    champ_garde,
    choisir_les_charges_de_K_D,
    show_verification,
    valeur_de_l_etape,
)
from moteur.commun.nombres import cs
from moteur.commun.figures import (
    figure,
    figure_avant_le_calcul,
    icones_des_degres_de_retenue,
    largeur_de_la_vue,
    section_au_feu,
    section_de_l_element,
)
from moteur.commun.piece import lire_piece
from moteur.commun.resume import VerificationPrevue
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_6_resistance_de_la_section_effective as art_B_6,
)
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale.art_B_3_coefficients_influant_sur_la_resistance import (  # noqa: E501
    BOIS_ET_PLATELAGE,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as art_5_3,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import art_6_2_materiaux as art_6_2
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import (
    art_6_3_resistances_prevues_et_modules_d_elasticite as art_6_3,
    art_6_4_coefficients_de_correction as art_6_4,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    classes,
    largeur_des_tableaux_6_8_et_6_9,
    resistances_prevues,
    source_de_f_cp,
    source_de_f_v,
    tableau_des_resistances,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_5_calcul_des_resistances import (
    art_6_5_3_resistance_au_moment_de_flexion as art_6_5_3,
    art_6_5_4_resistance_au_cisaillement as art_6_5_4,
    art_6_5_5_resistance_a_la_compression_parallele_au_fil as art_6_5_5,
    art_6_5_6_resistance_a_la_compression_perpendiculaire_au_fil as art_6_5_6,
    art_6_5_7_resistance_a_la_compression_oblique_par_rapport_au_fil as art_6_5_7,
    art_6_5_8_resistance_a_la_traction_parallele_au_fil as art_6_5_8,
    art_6_5_9_resistance_a_la_flexion_et_a_la_charge_axiale_combinees as art_6_5_9,
)
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.art_A_6_bois_de_sciage import (  # noqa: E501
    art_A_6_5_5_1_coefficient_de_longueur_effective as art_A_6_5_5_1,
    art_A_6_5_5_3_elements_en_compression_assembles_avec_cales_d_espacement as art_A_6_5_5_3,
    art_A_6_5_6_compression_perpendiculaire_au_fil as art_A_6_5_6,
    art_A_6_5_9_flexion_et_compression_combinees as art_A_6_5_9,
)
from moteur.normes.csa_o86_19.annexe_A_renseignements_supplementaires_et_autres_methodes.tableaux import (  # noqa: E501
    tableau_A_3_dimensions_minimales_apres_rabotage_du_bois_d_oeuvre as tableau_A_3,
    tableau_A_11_valeurs_de_densite as tableau_A_11,
)


# CODE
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


# ---- en-tête ----
config.configurer_page("Bois de sciage")
EDITION = config.choisir_edition()  # une seule pour l'instant : CSA O86:19 (issue #72)
# Unités (retour #10, PR #99) : saisie libre dans chaque champ (ex. 8 pi 38 mm, 5 kN, 1124 lb) ;
# unité par défaut des nombres sans unité dans la barre latérale ; charges et résistances dans l'unité choisie, dimensions dans les deux.
# Les calculs restent en métrique.
iu.choisir_systemes(bouton_sur_cellulaire=False)  # il est dans la barre du résultat (interface_parcours.py)
st.header(
    "Bois de sciage",
    anchor=False,
    help="""Les méthodes et les données de calcul ne s'appliquent qu'au bois de charpente
    conforme à CSA O141""",
)

# --- parcours guidé (interface_parcours.py) : calcul, pièce, conditions, puis données et charge ---
# Calculs de la page : identifiant (acces.py) -> (nom, article de l'icône)
CALCULS = {
    "flexion": ("Moment de flexion", "6.5.3"),
    "cisaillement": ("Cisaillement", "6.5.4.3"),
    "compression_parallele": ("Compression parallèle au fil", "6.5.5"),
    "compression_perpendiculaire": ("Compression perpendiculaire au fil", "6.5.6.2"),
    "compression_oblique": ("Compression oblique par rapport au fil", "6.5.7"),
    "traction": ("Traction parallèle au fil", "6.5.8"),
    "flexion_et_charge_axiale": ("Flexion et charge axiale combinées", "6.5.9"),
    "feu": ("Résistance au feu", "B.6.3"),
}
ONGLETS_POSSIBLES = {cle: nom for cle, (nom, _) in CALCULS.items()}
# Calculs offerts au compte connecté (acces.py, ACCES_GROUPE_LANTIER.md ; issue #56)
OFFERTS = [cle for cle in ONGLETS_POSSIBLES if acces.permis(cle)]
parcours.commencer(OFFERTS)
# Sur un ordinateur : les étapes à gauche, le résultat et la figure toujours visibles à droite
ETAPES_A_GAUCHE, RESULTAT_A_DROITE = parcours.colonnes()
# Le feu est à l'annexe B, pas au chapitre 6 : famille à part (demande de Gabriel, 1er janv. 2027)
parcours.grille_des_calculs(
    {
        "Bois de sciage (chapitre 6)": [cle for cle in OFFERTS if cle != "feu"],
        "Résistance au feu (annexe B)": [cle for cle in OFFERTS if cle == "feu"],
    },
    CALCULS,
    ETAPES_A_GAUCHE,
)

# --- étape Pièce : section, essence et classe ---
ETAPE_PIECE = parcours.Etape(
    parcours.PIECE,
    "Quelle pièce ?",
    ETAPES_A_GAUCHE,
    aide=""" Les calculs reposent sur l'utilisation de bois d'œuvre classé suivant les Règles
    de classification pour le bois d'œuvre canadien de la NLGA et identifié au moyen de
    l'estampille d'une association ou d'un organisme indépendant de classement, conformément
    à CSA O141""",
)

with ETAPE_PIECE.corps.container(horizontal_alignment="center"):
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
            value="2-2x6",  # pièce par défaut de toute la page (décision de Gabriel, 29 déc. 2026, issue #209)
            key="piece",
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
            key="materiau_msr_mel",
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
                key="materiau_charpente_legere",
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
            key="materiau_charges_sur_la_grande_face",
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
        key="materiau_groupe_d_essences",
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
            key="materiau_groupe_msr",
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
        key=f"materiau_classe_{CATEGORY}_{specie[SPECIE]}",
        help=f"Si aucune classe n'est sélectionnée, '{classe_par_defaut}' est utilisé par défaut",
    )
    if not grade:
        grade = classe_par_defaut


# --- résistances prévues, à la fin de l'étape Pièce ---
# --- calculer les résultats de résistances prévues ---
# 6.3, tableaux 6.4 à 6.9, avec le tableau 6.6 (note *) pour les poutres chargées sur leur grande face
# (nouveau moteur, étape 7). Le tuple garde l'ordre de l'ancienne fonction specified_strengths, utilisé
# plus bas par indice : f_b, f_v, f_c, f_cp, f_t, E et E_05 (MPa).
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

with ETAPE_PIECE.corps.container(horizontal_alignment="center"):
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


CLASSEMENT = f"{msr_mel} {grade}" if MSR or MEL else grade
ETAPE_PIECE.resumer(f"{DIMENSIONS.nom_court()} · {GROUPE_D_ESSENCES} · {CLASSEMENT}")
ETAPE_PIECE.boutons()


# --- étape Conditions : coefficients de correction ---
ETAPE_CONDITIONS = parcours.Etape(parcours.CONDITIONS, "Dans quelles conditions ?", ETAPES_A_GAUCHE)

with ETAPE_CONDITIONS.corps.container(horizontal_alignment="center"):
    # --- inputs pour déterminer les coefficients ---
    col1, col2 = st.columns(2, vertical_alignment="bottom", width=550)
    duration = {
        "Courte (≤ 7 jours)": "courte",
        "Normale": "normale",
        "Continue (permanente)": "continue",
    }
    DURATION = col1.radio(
        label="Durée d'application de la charge :",
        options=("Courte (≤ 7 jours)", "Normale", "Continue (permanente)"),
        index=1,
        horizontal=False,
        key="coef_duree_de_la_charge",
    )
    wet = col1.checkbox(
        "Utilisation en milieu humide",
        key="coef_milieu_humide",
    )
    treated = col2.checkbox(
        "Bois traité",
        help="""Dans le cas du bois d'œuvre traité par ignifugation ou avec d'autres produits
        chimiques qui réduisent la résistance, les résistances et la rigidité doivent être
        basées sur des résultats d'essais documentés qui doivent tenir compte de l'effet du
        temps, de la température et de la teneur en humidité""",
        key="coef_bois_traite",
    )
    incised = col2.checkbox(
        "Bois incisé",
        key="coef_bois_incise",
        help="L'incision sert au traitement : le bois incisé est toujours considéré comme traité (tableau 6.11).",
    )
    # Le tableau 6.11 (p. 62) ne donne K_T que pour le bois « traité [...], incisé ». L'incision sert au
    # traitement : incisé sans « Bois traité » est donc pris comme traité, plutôt que K_T = 1.00, non
    # conservateur (décision de Gabriel, 27 déc. 2026, issue #210).
    if incised and not treated:
        treated = True
        col2.caption("Incisé, donc considéré comme traité ($K_T$, tableau 6.11)")
    group = col2.checkbox(
        "3 éléments ou + @ ≤ 2 pi c/c",
        key="coef_cas_1",
        help="""Cas 1 - Système d'éléments de charpente rapprochés comme les
        fermes à ossature légère, les éléments de charpente composés et les éléments de
        charpente en bois lamellé-collé. Peut aussi s'appliquer à certains systèmes
        traditionnels de solives et de chevrons où les détails de charpente ne satisfont pas
        au cas 2""",
    )
    subfloor = col2.checkbox(
        "Revêtement ou sous-plancher",
        key="coef_cas_2",
        help="""Cas 2 - Système d'éléments revêtus d'un contreplaqué ou d'un panneau OSB d'au
        moins 9,5 mm d'épaisseur, ou de bois d'au moins 17 mm d'épaisseur combiné à un
        recouvrement de panneaux tel qu'une sous-finition ou un parquet de bois. Le revêtement
        ou le sous-plancher est fixé aux éléments de charpente de manière à procurer une
        rigidité minimale équivalente à celle obtenue à l'aide de clous ordinaires de 2 po
        espacés de 150 mm aux rives des panneaux de revêtement et de 300 mm aux autres
        endroits""",
    )
    # K_D par les charges (5.3.2.2, issue #58) : en option, pour une durée continue
    CHARGES = None  # None : K_D du tableau 5.1
    SOURCE_KD = "Tableau 5.1"
    if duration[DURATION] == "continue":
        with st.container(width=550):
            CHARGES, SOURCE_KD = choisir_les_charges_de_K_D()

    PLIS = True
    if built_up == 1:
        PLIS = False

    # --- coefficients de correction : appels directs au nouveau moteur (étape 7) ---
    # K_D (5.3.2) : le même pour toutes les propriétés ; tableau 5.1, ou 5.3.2.2 si les charges sont
    # entrées (CHARGES, issue #58).
    K_D_DE_LA_PIECE = art_5_3.K_D_selon_les_charges(duration[DURATION], **(CHARGES or {}))
    # Cas du tableau 6.12 (6.4.4) : le même pour toutes les propriétés. Une pièce de 2 plis ou plus
    # prend toujours la colonne « Poutres composées » (6.4.4.3, issue #7).
    CAS_DE_SYSTEME = art_6_4.cas_de_systeme(group, subfloor, PLIS)
    # Face étroite d'un pli, mm : choisit la colonne de K_S (tableau 6.10 : <= 89 mm ou > 89 mm) et
    # l'épaisseur du bois incisé de K_T (tableau 6.11 : au plus 89 mm).
    FACE_ETROITE = min(width, depth)
    # Choix de la pièce pour K_S, K_T et K_H (K_S_K_T_K_H) : les mêmes pour toutes les propriétés.
    CHOIX_6_4 = dict(
        milieu_humide=wet,
        traite=treated,
        incise=incised,
        face_etroite=FACE_ETROITE,
        cas=CAS_DE_SYSTEME,
        # 6.4.4 : la sous-colonne MSR du cas 2 (tableau 6.12) ne vise que le MSR.
        msr=CATEGORY == "MSR",
    )

    # --- afficher les résultats des coefficients ---
    with st.expander("Coefficients de correction ($K_D$, $K_S$, $K_T$, $K_H$, $K_Z$)", width=650):
        prop_options = {
            "Flexion": art_6_4.FLEXION,
            "Cisaillement par fissuration": art_6_4.CISAILLEMENT_PAR_FISSURATION,
            "Cisaillement longitudinal": art_6_4.CISAILLEMENT_LONGITUDINAL,
            "Compression parallèle au fil": art_6_4.COMPRESSION_PARALLELE,
            "Compression perpendiculaire au fil": art_6_4.COMPRESSION_PERPENDICULAIRE,
            "Traction parallèle au fil": art_6_4.TRACTION_PARALLELE,
            "Module d'élasticité": art_6_4.MODULE_D_ELASTICITE,
        }
        PROP_KEY = st.segmented_control(
            """Pour consultation uniquement, les bons coefficients sont utilisés automatiquement
            dans les calculs""",
            options=prop_options,
            width="stretch",
            default="Flexion",
            key="coef_propriete_affichee",
            help="Si aucune propriété n'est sélectionné, 'Flexion' est sélectionné par défaut",
        )
        if not PROP_KEY:
            PROP_KEY = "Flexion"

        # --- calculer les coefficients (nouveau moteur, art_5_3 et art_6_4) ---
        propriete_affichee = prop_options[PROP_KEY]
        K_S_affiche, K_T_affiche, K_H_affiche = K_S_K_T_K_H(propriete_affichee, **CHOIX_6_4)

        # Coefficient de dimensions : symbole et valeur (nombre) ou renvoi à l'article qui le donne
        # (décision de l'utilisateur, PR #173). Aucun calcul n'utilise cet affichage.
        if propriete_affichee == art_6_4.COMPRESSION_PARALLELE:
            # 6.5.5.2.4 (p. 69) : Pr = ϕ Fc A KZc KC. K_Zc dépend de d et de L (longueur de l'élément) :
            # il est calculé dans l'onglet Compression parallèle au fil, pour chaque axe de flambage.
            symbole_K_Z, K_Z_affiche = "$K_{Zc}$", "voir 6.5.5.2.4"
        elif propriete_affichee == art_6_4.COMPRESSION_PERPENDICULAIRE:
            # 6.5.6.4 (p. 72) : K_Zcp du tableau 6.15, selon le rapport largeur/hauteur de l'élément :
            # il est calculé dans l'onglet Compression perpendiculaire au fil.
            symbole_K_Z, K_Z_affiche = "$K_{Zcp}$", "voir 6.5.6.4"
        elif propriete_affichee == art_6_4.CISAILLEMENT_PAR_FISSURATION:
            # 6.5.4.4.1 (p. 66) : Ff = ff (KD KH KSf KT) et Fr = ϕ Ff Ag KN : aucun coefficient de
            # dimensions dans la résistance au cisaillement par fissuration.
            symbole_K_Z, K_Z_affiche = "$K_Z$", "sans objet"
        else:
            # Flexion, cisaillement longitudinal, traction et module d'élasticité : tableau 6.13 (6.4.5).
            symbole_K_Z = "$K_Z$"
            K_Z_affiche = art_6_4.K_Z(propriete_affichee, width, depth, CATEGORY)

        # (description, symbole, valeur) : la valeur est un nombre ou un texte (renvoi, « sans objet »)
        display_coefficients = [
            ("Coefficient de durée d'application de la charge", "$K_D$", K_D_DE_LA_PIECE),
            ("Coefficient de conditions d'utilisation", "$K_S$", K_S_affiche),
            ("Coefficient de traitement", "$K_T$", K_T_affiche),
            ("Coefficient de système", "$K_H$", K_H_affiche),
            ("Coefficient de dimensions", symbole_K_Z, K_Z_affiche),
        ]
        for description, symbole, valeur in display_coefficients:
            col1, col2 = st.columns([3, 1])
            col1.markdown(f"{description} :")
            if isinstance(valeur, str):
                # Renvoi à l'article ou « sans objet » : « $K_{Zc}$ : voir 6.5.5.2.4 »
                col2.markdown(f"{symbole} : {valeur}")
            else:
                # Nombre : « $K_D$ $=1.15$ » (affichage inchangé)
                col2.markdown(f"{symbole} $={valeur}$")


ETAPE_CONDITIONS.resumer(
    " · ".join(
        [
            f"durée {duration[DURATION]}",
            "milieu humide" if wet else "milieu sec",
            "traité et incisé" if incised else "traité" if treated else "non traité",
            # Système choisi (tableau 6.12), sauf pour un élément composé, réglé par le nombre de plis
            *({art_6_4.CAS_1: ["système, cas 1"], art_6_4.CAS_2: ["système, cas 2"]}.get(CAS_DE_SYSTEME, [])),
        ]
    )
)
ETAPE_CONDITIONS.boutons()


# --- étape Données et charge : un conteneur par calcul, celui de la grille est affiché ---
ETAPE_DONNEES = parcours.Etape(parcours.DONNEES, "Données et charge", ETAPES_A_GAUCHE)
# Vérifications pour la note de calcul PDF (issue #50) : traces du nouveau moteur, mêmes entrées
NOTE = {}
SOURCE = tableau_des_resistances(CATEGORY)  # tableau des résistances prévues (6.3)
# MSR et MEL : f_v et parfois f_cp viennent du tableau 6.4, selon l'essence (6.3.2)
SOURCE_F_V = source_de_f_v(CATEGORY, ESSENCE)
SOURCE_F_CP = source_de_f_cp(CATEGORY, resistances.E, ESSENCE)


# Figures affichées dans les onglets, par vérification : (SVG, largeur en pixels). Celles du calcul choisi sont
# reprises à droite sur un ordinateur (parcours.panneau_du_resultat())
FIGURES = {}


def afficher_figures(calcul: str, *noms: str, echelle: float = 440 / 360) -> None:
    """
    Figures schématiques des vérifications (issue #62), traits noirs et accent du compte. La figure est
    affichée dès l'ouverture de l'onglet, avant d'entrer les valeurs (retours #9, #13 et #14) : elle
    ne montre que des symboles. L'article est entre parenthèses à la fin du nom (ex. « (6.5.3) »).

    La section de l'élément (b, d) n'est pas répétée dans chaque onglet : elle est dans « Pièce »
    (retour #12). Les figures de 6.5.6 la gardent, avec la largeur d'appui b. Toutes les figures sont
    à la même échelle (pixels par unité du SVG), pour que le texte ait la même taille.

    Seules les figures du calcul choisi sont dessinées : les autres onglets sont cachés (rapidité).

    Args:
        calcul (str): Identifiant du calcul de l'onglet (ex. « flexion »).
        *noms (str): Noms des vérifications.
        echelle (float, optional): Pixels par unité du SVG. Default to 440 / 360.
    """
    if calcul != parcours.calcul_choisi():
        return
    apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
    for nom in noms:
        if nom in NOTE:
            svg = figure(NOTE[nom], apparence.principale, apparence.accent, avec_section=False)
        else:
            article = nom.rsplit("(", 1)[-1].rstrip(")")
            svg = figure_avant_le_calcul(
                article, built_up, apparence.principale, apparence.accent, avec_section=False
            )
        if svg:
            FIGURES[nom] = (svg, round(echelle * largeur_de_la_vue(svg)))
            with st.container(key=f"parcours_figure_{len(FIGURES)}", horizontal_alignment="center"):
                st.image(svg, width=FIGURES[nom][1])


def _choisir(cle: str, valeur: int | bool | None) -> None:
    st.session_state[cle] = valeur


def choisir_les_degres_de_retenue() -> dict[str, str | None]:
    """
    Choix du degré de retenue aux extrémités pour le flambage selon b et selon d (tableau A.4, annexe A
    informative, p. 303-304 ; issue #90) : une rangée des 7 icônes du tableau, avec un bouton sous
    chacune (son K_e) et « Autre » pour entrer K_e. Streamlit n'accepte pas d'image dans une liste.
    Par défaut : translation fixe et rotation libre aux deux extrémités (K_e = 1.00).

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
        cle = f"cpa_degre_selon_{axe}"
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
                        on_click=_choisir,
                        args=(cle, i),
                        width="stretch",
                    )
            with st.container(width=68, height="stretch", vertical_alignment="bottom"):
                st.button(
                    "Autre",
                    key=f"bouton_{cle}_autre",
                    help="Entrer $K_e$",
                    type="primary" if st.session_state[cle] is None else "secondary",
                    on_click=_choisir,
                    args=(cle, None),
                    width="stretch",
                )
        choix[axe] = None if st.session_state[cle] is None else degres[st.session_state[cle]]
    return choix


def source_du_K_e(degre_de_retenue: str | None) -> str:
    """Source de K_e pour la note de calcul (issue #90) : tableau A.4, ou None pour « Autre »."""
    return "Tableau A.4" if degre_de_retenue is not None else "Entré par l'utilisateur"


ONGLETS = parcours.onglets(ETAPE_DONNEES.corps, OFFERTS, ONGLETS_POSSIBLES)
if not OFFERTS:
    st.info(
        "Aucune vérification n'est encore offerte à ce compte.", width=650, icon=":material/info:"
    )

# Plis fixés par défaut : hypothèse de la flexion, reprise dans 6.5.9 (qui utilise M_r). Vide une fois confirmée.
HYPOTHESES_DE_FLEXION = []


def confirmer_les_plis_fixes(hauteur: float) -> None:
    """
    Rappel (on_click, on_change) : l'utilisateur dit lui-même que les plis sont fixés (ou qu'ils ne le sont pas). On garde
    la hauteur d de la pièce, en mm : des plis fixés à au plus 4 d le sont aussi pour une pièce plus haute, mais pas
    nécessairement pour une pièce moins haute (4 d plus petit), qui redemande donc la confirmation.
    """
    st.session_state["flex_plis_confirmes_pour_d"] = float(hauteur) if st.session_state.get("flex_plis_fixes_ensemble") else 0.0


if "flexion" in ONGLETS:
    with ONGLETS["flexion"]:
        if parcours.calcul_choisi() == "flexion":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Moment de flexion (6.5.3)", "6.5.3")
        acces.avertir_si_en_test("flexion")
        kd = K_D_DE_LA_PIECE
        ksb, kt, kh = K_S_K_T_K_H(art_6_4.FLEXION, **CHOIX_6_4)
        kzb = art_6_4.K_Z(art_6_4.FLEXION, width, depth, CATEGORY)

        # Flexion à plat (axe faible, issue #124) : charges sur la grande face, S = d b² / 6 et K_L = 1
        # (6.5.3.2.1) ; élément composé : somme des M_r des plis seuls (décision de l'utilisateur)
        # Pièce déjà entrée à plat (ex. 12x6, 6x2) : la bascule n'est pas offerte. S = b d² / 6 est déjà celui de
        # l'axe faible ; S = d b² / 6 serait celui de l'axe fort, donc M_r trop grande (non conservateur).
        with st.container(horizontal_alignment="center"):
            # champ_garde : après un détour par une pièce entrée à plat, la bascule retrouve son choix (sinon M_r de
            # l'axe fort, non conservateur)
            A_PLAT = not ENTREE_A_PLAT and champ_garde(
                st.toggle,
                "Flexion à plat (axe faible)",
                key="flex_a_plat",
                defaut=False,
                help="""Charges appliquées sur la grande face : le moment agit selon l'axe faible
                ($S = d \\cdot b^2 / 6$). Aucun support latéral n'est requis ($K_L = 1$, 6.5.3.2.1).
                Élément composé : somme des résistances des plis calculés seuls.""",
                width=550,
            )
        # À plat, un élément composé garde le K_H « Poutres composées » du tableau 6.12, comme selon
        # l'axe fort (décision de l'utilisateur, 30 novembre 2026)
        # Poutres et longerons chargés sur leur grande face : f_b du tableau 6.6 corrigé (note *, p. 53) ;
        # sans ce choix, f_b serait trop élevé (non conservateur). C'est le cas de la flexion à plat d'une
        # pièce sur chant (ex. 6x12). Une pièce entrée à plat (ex. 12x6) a déjà la correction d'office (SIDE,
        # dans « Pièce »). Dimensions d'un pli : les plis sont côte à côte.
        GRANDE_FACE_MANQUANTE = (
            CATEGORY == "Beam" and not SIDE
            and art_6_3.flexion_sur_la_grande_face(width, depth, a_plat=A_PLAT)
        )

        with st.container(horizontal_alignment="center"):
            col1, col2 = st.columns(2, width=550)
            with col1:
                # Supports latéraux (6.5.3.2) : seulement selon l'axe fort ; à plat, K_L = 1
                LATERAL = TIE_ROD = COMP_EDGE = BLOCK = TEN_EDGE = PLIES_FASTENED = False
                if A_PLAT:
                    st.caption("À plat : $K_L = 1$ sans support latéral (6.5.3.2.1).", width=550)
                elif built_up > 1:
                    # Poutre composée : seule la fixation des plis compte (6.5.3.2.4) ; les supports latéraux de
                    # 6.5.3.2.3 ne s'y appliquent pas, donc ils ne sont pas offerts.
                    # Fixés par défaut (décision de Gabriel, 1er janv. 2027) : un résultat dès l'ouverture, marqué
                    # « valeur par défaut » tant que l'utilisateur ne l'a pas confirmé.
                    # champ_garde : « non fixés » est retrouvé après un détour par un pli ou par la flexion à plat
                    PLIES_FASTENED = champ_garde(
                        st.toggle,
                        f"Plis fixés à au plus 4d = {iu.texte(4 * depth, 'dimension')} c/c",
                        # Nouvelle clé (0.44.0) : l'ancienne, « flex_plis_fixes », est gardée à « non » dans les
                        # navigateurs, car c'était sa valeur par défaut ; elle cacherait la nouvelle valeur par défaut.
                        key="flex_plis_fixes_ensemble",
                        defaut=True,
                        help="""6.5.3.2.4 : poutre composée dont les plis sont solidement attachés
                        les uns aux autres à intervalles ne dépassant pas quatre fois la hauteur.
                        Les supports latéraux (6.5.3.2.3) ne s'appliquent pas aux poutres composées.""",
                        on_change=confirmer_les_plis_fixes,
                        args=(depth,),
                    )
                else:
                    # champ_garde : les choix sont retrouvés après un détour par une poutre composée ou à plat
                    LATERAL = champ_garde(
                        st.toggle,
                        "Support latéral aux appuis",
                        help="""Support latéral assuré aux points d'appui afin d'empêcher le déplacement
                        latéral et la rotation""",
                        defaut=True,
                        key="flex_support_lateral_aux_appuis",
                    )
                    TIE_ROD = champ_garde(
                        st.toggle,
                        "Pannes ou tirants",
                        help="Alignement maintenu à l'aide de pannes ou de tirants",
                        defaut=False,
                        key="flex_pannes_ou_tirants",
                    )
                    COMP_EDGE = champ_garde(
                        st.toggle,
                        "Rive supérieure maintenue",
                        help="""Rive comprimée maintenu par fixation directe du platelage ou par des
                        solives dont l'espacement ne dépasse pas """ + iu.texte(610, "dimension"),
                        defaut=subfloor,
                        # La valeur par défaut suit « Revêtement ou sous-plancher » : une clé par valeur
                        # de cette case, pour reprendre la nouvelle valeur par défaut quand elle change.
                        key=f"flex_rive_superieure_maintenue_{subfloor}",
                    )
                    BLOCK = champ_garde(
                        st.toggle,
                        "Entremises",
                        help=f"""Présence d'entretoises ou d'entremises dont l'espacement ne dépasse pas
                        huit fois la hauteur de la section de l'élément -> $8 \\cdot d =$
                        {iu.texte(8 * depth, "dimension")} c/c""",
                        defaut=False,
                        key="flex_entremises",
                    )
                    TEN_EDGE = champ_garde(
                        st.toggle,
                        "Rive inférieure maintenue",
                        help="Rive en tension maintenue",
                        defaut=False,
                        key="flex_rive_inferieure_maintenue",
                    )

            with col2:
                mf = iu.champ(
                    "$M_f$ ({unite})",
                    "moment",
                    key="flex_mf",
                    min_value=0.0,
                    width=550,
                    placeholder="Moment pondéré",
                    icon=":material/input:",
                )
                if GRANDE_FACE_MANQUANTE:
                    st.error(
                        "Cette flexion vient de charges sur la grande face de la pièce : activez « Charges "
                        "appliquées sur la grande face » dans « Pièce » (poutres et longerons, "
                        "tableau 6.6, p. 53).",
                        width=650, icon=":material/error:",
                    )
                else:
                    # M_r et la trace du nouveau moteur (6.5.3) ; K_L selon 7.5.6.4 (à venir) : erreur
                    try:
                        NOTE["Flexion (6.5.3)"] = art_6_5_3.verifier_flexion(
                            b=width * built_up, d=depth, f_b=compute_resistance[0], plis=built_up,
                            K_D=kd, K_H=kh, K_Sb=ksb, K_T=kt, K_Zb=kzb,
                            support_lateral_aux_appuis=LATERAL, pannes_ou_tirants=TIE_ROD,
                            rive_comprimee_maintenue=COMP_EDGE, entretoises_ou_entremises=BLOCK,
                            rive_tendue_maintenue=TEN_EDGE, plis_fixes_a_au_plus_4d=PLIES_FASTENED,
                            M_f=mf, source_resistances=SOURCE, source_K_D=SOURCE_KD,
                            axe=art_6_5_3.AXE_FAIBLE if A_PLAT else art_6_5_3.AXE_FORT,
                        )
                    except ValueError as error:
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        # M_r en N·mm dans la trace, affiché en kN·m (1 kN·m = 1 000 000 N·mm)
                        mr = NOTE["Flexion (6.5.3)"].etape("M_r").valeur / 1e6
                        st.write(f"$M_r = {iu.latex_significatif(mr, 'moment')}$")
                        if PLIES_FASTENED and depth < st.session_state.setdefault("flex_plis_confirmes_pour_d", 0.0):
                            # Pièce moins haute que celle confirmée : 4 d est plus petit, donc à confirmer de nouveau
                            st.session_state["flex_plis_confirmes_pour_d"] = 0.0
                        if PLIES_FASTENED and not st.session_state["flex_plis_confirmes_pour_d"]:
                            HYPOTHESES_DE_FLEXION.append(
                                "Plis fixés ensemble à intervalles d'au plus 4 d = "
                                f"{iu.texte(4 * depth, 'dimension')} (6.5.3.2.4), par défaut. À confirmer."
                            )
                            NOTE["Flexion (6.5.3)"].ajouter_valeur_par_defaut(HYPOTHESES_DE_FLEXION[0])
                        # Vérification 5.1.2 du moteur : M_f / M_r, avec M_r = m_r / 1e6 kN·m
                        afficher_verification(NOTE["Flexion (6.5.3)"])
            if HYPOTHESES_DE_FLEXION:
                # Même avertissement que les autres calculs, avec un bouton pour confirmer
                with st.container(width=550):
                    st.warning(f"**Valeurs par défaut utilisées**\n\n- {HYPOTHESES_DE_FLEXION[0]}", icon=":material/warning:")
                    st.button(
                        "Confirmer : les plis sont fixés", key="bouton_confirmer_les_plis", icon=":material/check:",
                        on_click=confirmer_les_plis_fixes, args=(depth,),
                    )
        with st.container(horizontal_alignment="center"):
            afficher_figures("flexion", "Flexion (6.5.3)")

if "cisaillement" in ONGLETS:
    with ONGLETS["cisaillement"]:
        if parcours.calcul_choisi() == "cisaillement":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Cisaillement (6.5.4)", "6.5.4.3")
        acces.avertir_si_en_test("cisaillement")
        kd = K_D_DE_LA_PIECE
        ksv, kt, kh = K_S_K_T_K_H(art_6_4.CISAILLEMENT_LONGITUDINAL, **CHOIX_6_4)
        kzv = art_6_4.K_Z(art_6_4.CISAILLEMENT_LONGITUDINAL, width, depth, CATEGORY)
        with st.container(horizontal_alignment="center"):
            col1, col2 = st.columns(2, width=550)
            with col1:
                # d_n <= 0.25 d (6.5.4.4.2, p. 66) : borne métrique exacte, arrondie vers le bas en impérial
                quart_de_d = 0.25 * depth
                notch_depth = iu.champ(
                    "Profondeur de l'entaille, $d_n$ ({unite})",
                    "dimension",
                    key="cis_d_n",
                    min_value=0.0,
                    max_value=quart_de_d,
                    placeholder="Optionnel",
                    help=f"Ne doit pas dépasser $0.25 \\cdot d$ = {iu.texte(quart_de_d, 'dimension')} (6.5.4.4.2)",
                    icon=":material/height:",
                )
                notch_length = iu.champ(
                    "Longueur de l'entaille, $e$ ({unite})",
                    "dimension",
                    key="cis_e",
                    min_value=0.0,
                    placeholder="Optionnel",
                    icon=":material/arrow_range:",
                )

            with col2:
                vf = iu.champ(
                    "$V_f$ ({unite})",
                    "force",
                    key="cis_vf",
                    min_value=0.0,
                    width=550,
                    placeholder="Cisaillement pondéré",
                    icon=":material/input:",
                )

                # Entaille refusée (texte illisible, d_n > 0.25 d...) ou incomplète : rien n'est calculé. V_r
                # de la section sans entaille serait trop grande (non conservateur : A_n = b (d - d_n),
                # 6.5.4.3) et la fissuration à l'entaille (6.5.4.4) demande d_n et e.
                if iu.saisie_refusee("cis_d_n", notch_depth) or iu.saisie_refusee("cis_e", notch_length):
                    st.info("Corrigez l'entaille pour calculer $V_r$.", width=650, icon=":material/info:")
                elif notch_depth and not notch_length:
                    st.info(
                        "Entrez la longueur de l'entaille, $e$ (plus de 0), pour calculer $V_r$ et $F_r$.",
                        width=650, icon=":material/info:",
                    )
                elif notch_length and notch_depth is None:
                    st.info(
                        "Entrez la profondeur de l'entaille, $d_n$, pour calculer $V_r$ et $F_r$.",
                        width=650, icon=":material/info:",
                    )
                else:
                    # Résistances calculées par le nouveau moteur seulement (issue #98) : l'onglet, le
                    # Résumé et la note PDF affichent donc les mêmes valeurs.
                    entaille = bool(notch_depth)  # d_n > 0 : e est entrée (vérifié plus haut)
                    cisaillement = art_6_5_4.verifier_cisaillement(
                        b=width * built_up, d=depth, f_v=compute_resistance[1], plis=built_up,
                        d_n=notch_depth or 0,  # vide ou 0 : aucune entaille
                        K_D=kd, K_H=kh, K_Sv=ksv, K_T=kt, K_Zv=kzv,
                        V_f=vf, source_resistances=SOURCE_F_V, source_K_D=SOURCE_KD,
                    )
                    NOTE["Cisaillement (6.5.4.3)"] = cisaillement
                    afficher_resistance_et_verification(cisaillement, "V_r")
                    if entaille:
                        # Cisaillement par fissuration : K_H de la ligne « Autre propriété » du tableau 6.12
                        # (1.00), K_Sf du tableau 6.10 (décision de l'utilisateur, issue #98).
                        kd_f = K_D_DE_LA_PIECE
                        ksf, kt_f, kh_f = K_S_K_T_K_H(art_6_4.CISAILLEMENT_PAR_FISSURATION, **CHOIX_6_4)
                        fissuration = art_6_5_4.verifier_cisaillement_par_fissuration(
                            b=width * built_up, d=depth, d_n=notch_depth, e=notch_length, plis=built_up,
                            K_D=kd_f, K_H=kh_f, K_Sf=ksf, K_T=kt_f, V_f=vf, source_K_D=SOURCE_KD,
                        )
                        NOTE["Cisaillement par fissuration à l'entaille (6.5.4.4)"] = fissuration
                        afficher_resistance_et_verification(fissuration, "F_r")
        with st.container(horizontal_alignment="center"):
            afficher_figures(
                "cisaillement",
                "Cisaillement (6.5.4.3)", "Cisaillement par fissuration à l'entaille (6.5.4.4)"
            )

# Type d'élément en compression parallèle, pour une pièce de 2 pièces ou plus (issue #115) : plis côte à
# côte (élément composé, 6.5.5.4, issue #32) ou pièces séparées par des cales d'espacement (6.5.5.3),
# calculées par l'annexe A.6.5.5.3 ou seules par 6.5.5.2, sans gain des cales (réponse de l'utilisateur,
# question 3 de l'issue #115). Identifiant -> (texte du bouton, nom de la vérification, titre de la trace).
# Le nom finit par l'article entre parenthèses, qui choisit la figure.
COMPOSE, CALES_ANNEXE, CALES_PIECES_SEULES = "compose", "cales_annexe", "cales_pieces_seules"
TYPES_D_ELEMENT_EN_COMPRESSION = {
    COMPOSE: (
        "Plis côte à côte (6.5.5.4)",
        "Compression parallèle au fil, élément composé (6.5.5.4)",
        "Résistance à la compression parallèle au fil, élément composé",
    ),
    CALES_ANNEXE: (
        "Cales d'espacement, annexe A.6.5.5.3",
        "Compression parallèle au fil, cales d'espacement (A.6.5.5.3)",
        "Résistance à la compression parallèle au fil, élément avec cales d'espacement",
    ),
    CALES_PIECES_SEULES: (
        "Cales d'espacement, pièces seules (6.5.5.3)",
        "Compression parallèle au fil, cales d'espacement, pièces seules (6.5.5.3)",
        "Résistance à la compression parallèle au fil, élément avec cales d'espacement (pièces seules)",
    ),
}
# Le bouton du type est dans l'onglet Compression, plus bas ; sa valeur est déjà dans st.session_state au
# début de chaque exécution, ce qui donne le nom de la vérification au résumé et à la note dès maintenant.
# Par défaut (et si l'onglet n'est pas offert au compte) : plis côte à côte.
TYPE_EN_COMPRESSION = (
    None if built_up == 1 else st.session_state.get("cpa_type_d_element", COMPOSE)
)
# Nom de la vérification de compression parallèle dans la note : élément simple (6.5.5) ou le nom du
# type d'élément choisi. L'article entre parenthèses choisit la figure.
NOM_COMPRESSION_PARALLELE = (
    "Compression parallèle au fil (6.5.5)"
    if TYPE_EN_COMPRESSION is None
    else TYPES_D_ELEMENT_EN_COMPRESSION[TYPE_EN_COMPRESSION][1]
)

# Valeurs par défaut de la compression, champs vides (application proactive, issue #209) : un résultat est
# affiché dès l'ouverture, ex. un poteau de 8 pi. L_(b) et L_(d) vides prennent L : aucun appui latéral, le cas
# prudent (décision de Gabriel, 29 déc. 2026). Le 2-2x6 par défaut a C_C = 2438.4 mm / 76 mm = 32.1 ; un 2x6
# seul a C_C = 2438.4 mm / 38 mm = 64.2 > 50 : calcul refusé (6.5.5.2.2) tant que L_(b) n'est pas entrée.
# Les hypothèses sont toujours écrites dans l'onglet (avertissement) et dans la note de calcul.
LONGUEUR_PAR_DEFAUT = 2438.4  # mm (8 pi)
LONGUEUR_D_APPUI_PAR_DEFAUT = 89.0  # mm (3 1/2 po : appui sur un 2x4 à plat)
# Hypothèses par défaut de l'onglet Compression parallèle, reprises dans 6.5.9 (qui utilise P_r)
HYPOTHESES_DE_COMPRESSION = []

if "compression_parallele" in ONGLETS:
    with ONGLETS["compression_parallele"]:
        if parcours.calcul_choisi() == "compression_parallele":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Compression parallèle au fil (6.5.5)", "6.5.5")
        acces.avertir_si_en_test("compression_parallele")
        with st.container(horizontal_alignment="center"):
            kd = K_D_DE_LA_PIECE
            ksc, kt, kh = K_S_K_T_K_H(art_6_4.COMPRESSION_PARALLELE, **CHOIX_6_4)
            kse, _, _ = K_S_K_T_K_H(art_6_4.MODULE_D_ELASTICITE, **CHOIX_6_4)
            e05 = compute_resistance[6]
            # Élément simple (6.5.5.2) : résultat du nouveau moteur, affiché dans « Voir plus »
            element_simple = None

            # Pièce de 2 pièces ou plus : plis côte à côte (6.5.5.4) ou cales d'espacement (6.5.5.3),
            # issue #115. Les pièces sont celles de la boîte « Pièce » (ex. 2-2x6 : 2 pièces de 2x6).
            if built_up > 1:
                st.radio(
                    "Type d'élément",
                    options=list(TYPES_D_ELEMENT_EN_COMPRESSION),
                    format_func=lambda choix: TYPES_D_ELEMENT_EN_COMPRESSION[choix][0],
                    key="cpa_type_d_element",
                    width=550,
                    help="""Plis côte à côte, cloués, boulonnés ou à anneaux fendus (6.5.5.4) ; ou pièces
                    séparées par des cales d'espacement (6.5.5.3), calculées par l'annexe A.6.5.5.3 (gain
                    des cales, conditions A ou B) ou chacune seule par 6.5.5.2 (sans gain des cales).""",
                )
            cales_annexe = TYPE_EN_COMPRESSION == CALES_ANNEXE

            # Degré de retenue aux extrémités pour chaque axe (tableau A.4, annexe A informative ;
            # issue #90, retour #16) : une rangée d'icônes, avec un bouton (K_e) sous chacune et
            # « Autre » pour entrer K_e. Par défaut : translation fixe et rotation libre aux deux
            # extrémités (K_e = 1.00). Aucun avertissement avec « Autre » : choix de l'ingénieur.
            # L'annexe A.6.5.5.3 n'utilise pas K_e : C_C se calcule avec la « distance réelle » entre
            # les points de support latéral (A.6.5.5.3.5.3), la retenue est dans K_E (A.6.5.5.3.3).
            degres = None if cales_annexe else choisir_les_degres_de_retenue()

            # Élément composé de plusieurs plis (6.5.5.4, issue #32) : l'ingénieur choisit le type
            # d'assemblage (6.5.5.4.2 à 6.5.5.4.4), qui donne le coefficient de réduction (0.60, 0.75 ou
            # 0.80). Décision de l'utilisateur : Datum ne vérifie pas l'assemblage (espacements,
            # pénétration, rangées) ; les exigences de la norme sont affichées en notes sous le calcul.
            assemblage = None
            if TYPE_EN_COMPRESSION == COMPOSE:
                assemblage = st.radio(
                    "Assemblage des plis (6.5.5.4)",
                    options=list(art_6_5_5.ASSEMBLAGES),
                    format_func=lambda choix: (
                        f"{art_6_5_5.ASSEMBLAGES[choix][1]} ({art_6_5_5.ASSEMBLAGES[choix][0]})"
                    ),
                    horizontal=True,
                    key="cpa_assemblage",
                    width=550,
                    help="""Clous ou pointes : 60 % (6.5.5.4.2) ; boulons : 75 % (6.5.5.4.3) ; anneaux
                    fendus et boulons : 80 % (6.5.5.4.4) de la résistance de l'élément massif
                    équivalent, pour le flambage selon $b$ seulement (6.5.5.4.6). Les exigences
                    d'assemblage ne sont pas vérifiées par Datum.""",
                )
            compose = None  # trace de 6.5.5.4 (élément composé)

            col1, col2 = st.columns(2, width=550)
            with col1:
                options_de_L = dict(
                    libelle="Longueur de l'élément, $L$ ({unite})",
                    nom_grandeur="longueur",
                    key="cpa_L",
                    min_value=1.0,
                    help="Longueur réelle de l'élément, utilisée pour $K_{Zc}$ (6.5.5.2.4)",
                    icon=":material/straighten:",
                )
                if cales_annexe:
                    # Cales d'espacement (annexe) : la géométrie n'a pas de valeur courante, tout est requis
                    length, L_par_defaut = iu.champ(placeholder="Requis", **options_de_L), False
                else:
                    length, L_par_defaut = iu.champ_avec_defaut(defaut=LONGUEUR_PAR_DEFAUT, **options_de_L)
                # Entraxe vide, selon b ou d : aucun appui latéral sur la longueur L
                entraxe_par_defaut = length or LONGUEUR_PAR_DEFAUT  # L refusée : rien n'est calculé de toute façon
                axes_par_defaut = set()  # axes dont l'entraxe est la valeur par défaut
                # Entraxe des appuis latéraux et K_e de chaque axe (6.5.5.1 : L_e = K_e L)
                entraxes = {}
                for axe, nom, icone in (
                    ("b", "largeur", ":material/fit_page_width:"),
                    ("d", "hauteur", ":material/fit_page_height:"),
                ):
                    if cales_annexe:
                        # Annexe A.6.5.5.3 : « distance réelle entre les points de support latéral »
                        # (A.6.5.5.3.5.3 selon b, A.6.5.5.3.5.5 selon d), sans K_e
                        L_selon_axe = iu.champ(
                            f"Distance réelle entre les supports latéraux, flambage selon ${axe}$, "
                            f"$L_{{({axe})}}$ ({{unite}})",
                            "longueur",
                            key=f"cpa_L_selon_{axe}",
                            min_value=1.0,
                            placeholder="Requis",
                            help=(
                                "Distance réelle entre les points de support latéral (A.6.5.5.3.5.3 : "
                                "élément assemblé, entre les cales) ; L de la figure A.2"
                                if axe == "b"
                                else "Distance réelle entre les points de support latéral, pièces "
                                "seules (A.6.5.5.3.5.5)"
                            ),
                            icon=icone,
                        )
                        entraxes[axe] = (L_selon_axe, None)
                        continue
                    colonne_l, colonne_k = st.columns([2, 1])
                    L_selon_axe, par_defaut = iu.champ_avec_defaut(
                        f"Entraxe des appuis latéraux, flambage selon ${axe}$, "
                        f"$L_{{({axe})}}$ ({{unite}})",
                        "longueur",
                        key=f"cpa_L_selon_{axe}",
                        defaut=entraxe_par_defaut,
                        conteneur=colonne_l,
                        min_value=1.0,
                        help=f"""Entraxe des appuis latéraux pour le flambage selon la
                        {nom} ${axe}$ (6.5.5.1)""",
                        icon=icone,
                    )
                    if par_defaut:
                        axes_par_defaut.add(axe)
                    if degres[axe] is None:  # « Autre » : K_e entré par l'utilisateur
                        K_e_selon_axe = colonne_k.number_input(
                            f"$K_{{e({axe})}}$",
                            min_value=0.10,
                            value=1.00,
                            step=0.05,
                            format="%.2f",
                            key=f"cpa_K_e_selon_{axe}",
                            help="Coefficient de longueur effective, $L_e = K_e L$ (6.5.5.1)",
                        )
                    else:
                        K_e_selon_axe = art_A_6_5_5_1.K_e(degres[axe])
                        colonne_k.number_input(
                            f"$K_{{e({axe})}}$",
                            value=K_e_selon_axe,
                            format="%.2f",
                            disabled=True,
                            help=f"Tableau A.4 : {degres[axe]}",
                        )
                    entraxes[axe] = (L_selon_axe, K_e_selon_axe)
                # Pas de L_b ni de L_d : L_b est la longueur d'appui dans la norme (6.5.6)
                (L_selon_b, K_e_selon_b), (L_selon_d, K_e_selon_d) = entraxes["b"], entraxes["d"]
                if cales_annexe:
                    # Pas de longueur effective dans l'annexe : la distance réelle sert telle quelle
                    le_b, le_d = L_selon_b, L_selon_d
                else:
                    le_b = art_6_5_5.L_e(K_e_selon_b, L_selon_b) if L_selon_b is not None else None
                    le_d = art_6_5_5.L_e(K_e_selon_d, L_selon_d) if L_selon_d is not None else None
                # Un entraxe plus grand que l'élément est impossible : L ou l'entraxe est mal entré. Si c'est L,
                # K_Zc serait trop grand (6.5.5.2.4, non conservateur) : calcul refusé (issue #210).
                # depasse() laisse l'arrondi des unités (ex. L = 2438 mm et L_(d) = 8 pi = 2438.4 mm).
                entraxes_trop_grands = [
                    f"$L_{{({axe})}}$ = {iu.texte(L_selon_axe, 'longueur')}"
                    for axe, L_selon_axe in (("b", L_selon_b), ("d", L_selon_d))
                    if length is not None and L_selon_axe is not None and iu.depasse(L_selon_axe, length)
                ]
                # Hypothèses à écrire dans l'onglet et dans la note (textes sans LaTeX : même texte aux deux)
                if L_par_defaut:
                    HYPOTHESES_DE_COMPRESSION.append(
                        f"Longueur de l'élément par défaut (non entrée) : {iu.texte(length, 'longueur')}."
                    )
                for axe, dimension in (("b", "largeur"), ("d", "hauteur")):
                    if axe in axes_par_defaut:
                        HYPOTHESES_DE_COMPRESSION.append(
                            f"Aucun appui latéral supposé pour le flambage selon la {dimension} {axe} (non entré) : "
                            f"entraxe de {iu.texte(entraxe_par_defaut, 'longueur')}."
                        )

                # Annexe A.6.5.5.3 : épaisseur des cales (d de K_Zc hors tout, réponse de l'utilisateur,
                # question 4) et position des connecteurs des cales d'extrémité, qui donne la condition
                # A ou B (A.6.5.5.3.3, question 2). Pas de symbole dans la norme.
                epaisseur_des_cales = distance_des_connecteurs = None
                if cales_annexe:
                    epaisseur_des_cales = iu.champ(
                        "Épaisseur des cales ({unite})",
                        "dimension",
                        key="cpa_epaisseur_des_cales",
                        min_value=1.0,
                        placeholder="Requis",
                        help="""Vide entre deux pièces. A.6.5.5.3.2 c) : au moins l'épaisseur des pièces
                        (ou entre la moitié et l'épaisseur, avec une cale plus longue).""",
                        icon=":material/view_column:",
                    )
                    distance_des_connecteurs = iu.champ(
                        "Centre des connecteurs des cales d'extrémité, depuis l'extrémité ({unite})",
                        "longueur",
                        key="cpa_distance_des_connecteurs",
                        min_value=1.0,
                        placeholder="Requis",
                        help="""A.6.5.5.3.3 : condition A si au plus L / 20 ($K_E$ = 2.50), condition B
                        entre L / 20 et L / 10 ($K_E$ = 3.00) ; au-delà de L / 10, calcul refusé. L est la
                        distance entre les supports latéraux, $L_{(b)}$ (figure A.2).""",
                        icon=":material/radio_button_checked:",
                    )

            with col2:
                pf = iu.champ(
                    "$P_f$ ({unite})",
                    "force",
                    key="cpa_pf",
                    min_value=0.0,
                    width=550,
                    placeholder="Charge axiale pondérée",
                    icon=":material/input:",
                )
                if length is None or le_b is None or le_d is None:
                    st.info(
                        # Hors de l'annexe, un champ vide a une valeur par défaut : ici, une valeur est refusée
                        "Spécifiez $L$, $L_{(b)}$ et $L_{(d)}$ pour calculer $P_r$" if cales_annexe
                        else "Corrigez $L$, $L_{(b)}$ ou $L_{(d)}$ pour calculer $P_r$",
                        width=650,
                        icon=":material/info:",
                    )
                elif entraxes_trop_grands:
                    st.error(
                        f"{' et '.join(entraxes_trop_grands)} : plus grand que la longueur de l'élément, "
                        f"$L$ = {iu.texte(length, 'longueur')}"
                        f"{' (valeur par défaut)' if L_par_defaut else ''}. Corrigez la longueur ou l'entraxe des "
                        "appuis latéraux pour calculer $P_r$.",
                        width=650,
                        icon=":material/error:",
                    )
                elif cales_annexe and (epaisseur_des_cales is None or distance_des_connecteurs is None):
                    st.info(
                        "Spécifiez l'épaisseur des cales et la position des connecteurs pour calculer $P_r$",
                        width=650,
                        icon=":material/info:",
                    )
                elif TYPE_EN_COMPRESSION in (CALES_ANNEXE, CALES_PIECES_SEULES):
                    # Cales d'espacement (6.5.5.3, issue #115) : nouveau moteur seulement. Les pièces
                    # sont calculées seules (A.6.5.5.3.5.5 ou 6.5.5.3) avec le K_H du tableau 6.12 d'une
                    # pièce seule (réponse de l'utilisateur, question 5) : la colonne « Poutres
                    # composées » ne s'applique pas à des pièces séparées par des cales.
                    kh_piece_seule = art_6_4.K_H(
                        art_6_4.COMPRESSION_PARALLELE,
                        # Pièce seule : jamais la colonne « Poutres composées » (poutre_composee=False).
                        art_6_4.cas_de_systeme(group, subfloor, poutre_composee=False),
                        msr=CATEGORY == "MSR",
                    )
                    try:
                        if cales_annexe:
                            compose = art_A_6_5_5_3.verifier_compression_element_avec_cales_d_espacement(
                                largeur_d_une_piece=width, nombre_de_pieces=built_up, d=depth,
                                epaisseur_des_cales=epaisseur_des_cales, L=length,
                                L_selon_b=L_selon_b, L_selon_d=L_selon_d,
                                f_c=compute_resistance[2], E_05=e05,
                                distance_des_connecteurs=distance_des_connecteurs,
                                K_D=kd, K_H=kh_piece_seule, K_Sc=ksc, K_T=kt, K_SE=kse,
                                # Constante du tableau A.5 (information) : le tableau dépend du groupe
                                # d'essences seulement, donc aussi connue pour le MSR et le MEL
                                groupe_d_essences=ESSENCE,
                                P_f=pf, source_resistances=SOURCE, source_K_D=SOURCE_KD,
                            )
                        else:
                            compose = art_6_5_5.verifier_compression_pieces_seules_avec_cales_d_espacement(
                                largeur_d_une_piece=width, nombre_de_pieces=built_up, d=depth, L=length,
                                L_selon_b=L_selon_b, L_selon_d=L_selon_d,
                                K_e_selon_b=K_e_selon_b, K_e_selon_d=K_e_selon_d,
                                source_K_e_selon_b=source_du_K_e(degres["b"]),
                                source_K_e_selon_d=source_du_K_e(degres["d"]),
                                f_c=compute_resistance[2], E_05=e05,
                                K_D=kd, K_H=kh_piece_seule, K_Sc=ksc, K_T=kt, K_SE=kse, P_f=pf,
                                source_resistances=SOURCE, source_K_D=SOURCE_KD,
                            )
                    except ValueError as error:
                        # Ex. C_C > 80 (A.6.5.5.3.5.3), C_C d'une pièce > 50 (6.5.5.2.2) ou connecteurs
                        # à plus de L / 10 (A.6.5.5.3.3) : calcul refusé
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        NOTE[NOM_COMPRESSION_PARALLELE] = compose
                        afficher_resistance_et_verification(compose, "P_r")
                elif built_up == 1:
                    # Élément simple (6.5.5.2) : nouveau moteur seulement (étape 7), comme les éléments
                    # composés ; l'onglet, le Résumé et la note PDF affichent donc les mêmes valeurs.
                    try:
                        element_simple = art_6_5_5.verifier_compression_parallele_au_fil(
                            b=width, d=depth, L=length,
                            L_selon_b=L_selon_b, L_selon_d=L_selon_d,
                            K_e_selon_b=K_e_selon_b, K_e_selon_d=K_e_selon_d,
                            # K_e du tableau A.4 ou entré (« Autre ») ; issue #90
                            source_K_e_selon_b=source_du_K_e(degres["b"]),
                            source_K_e_selon_d=source_du_K_e(degres["d"]),
                            f_c=compute_resistance[2], E_05=e05,
                            K_D=kd, K_H=kh, K_Sc=ksc, K_T=kt, K_SE=kse, P_f=pf,
                            source_resistances=SOURCE, source_K_D=SOURCE_KD,
                        )
                    except ValueError as error:
                        # Ex. C_C > 50 (6.5.5.2.2) : calcul refusé
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        NOTE[NOM_COMPRESSION_PARALLELE] = element_simple
                        afficher_resistance_et_verification(element_simple, "P_r")
                else:
                    # Élément composé de 2 plis ou plus (6.5.5.4, issue #32) : nouveau moteur seulement,
                    # comme l'onglet Compression perpendiculaire (issue #98) ; l'onglet, le Résumé et
                    # la note PDF affichent donc les mêmes valeurs. K_H vient de la colonne « Poutres
                    # composées » du tableau 6.12 (1.00 en compression, décision #7).
                    try:
                        compose = art_6_5_5.verifier_compression_parallele_element_compose(
                            largeur_d_un_pli=width, nombre_de_plis=built_up, d=depth, L=length,
                            L_selon_b=L_selon_b, L_selon_d=L_selon_d,
                            K_e_selon_b=K_e_selon_b, K_e_selon_d=K_e_selon_d,
                            source_K_e_selon_b=source_du_K_e(degres["b"]),
                            source_K_e_selon_d=source_du_K_e(degres["d"]),
                            f_c=compute_resistance[2], E_05=e05, assemblage=assemblage,
                            K_D=kd, K_H=kh, K_Sc=ksc, K_T=kt, K_SE=kse, P_f=pf,
                            source_resistances=SOURCE, source_K_D=SOURCE_KD,
                        )
                    except ValueError as error:
                        # Ex. plus de 5 plis ou plis de moins de 38 mm (6.5.5.4.1 : calcul refusé),
                        # ou C_C > 50 (6.5.5.2.2)
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        NOTE[NOM_COMPRESSION_PARALLELE] = compose
                        afficher_resistance_et_verification(compose, "P_r")

            trace_de_la_compression = compose or element_simple
            if trace_de_la_compression is not None and HYPOTHESES_DE_COMPRESSION:
                st.warning(
                    "**Valeurs par défaut utilisées**\n\n"
                    + "\n".join(f"- {hypothese}" for hypothese in HYPOTHESES_DE_COMPRESSION),
                    width=650,
                    icon=":material/warning:",
                )

            if compose is not None:
                # Notes de la trace : exigences d'assemblage que l'ingénieur doit faire respecter
                # (décision de l'utilisateur, issue #32). Toujours visibles, pas dans « Voir plus ».
                st.warning(
                    f"**Notes ({compose.article})**\n\n" + "\n".join(f"- {note}" for note in compose.notes),
                    width=650,
                    icon=":material/assignment:",
                )
                with st.expander("Voir plus :", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in compose.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )

            if element_simple is not None:
                with st.expander("Voir plus :", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in element_simple.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )

            if trace_de_la_compression is not None:
                # Dans la note PDF aussi. Ajoutées après l'affichage des notes de la norme plus haut, pour ne
                # pas écrire les hypothèses deux fois dans l'onglet.
                for hypothese in HYPOTHESES_DE_COMPRESSION:
                    trace_de_la_compression.ajouter_valeur_par_defaut(hypothese)
        with st.container(horizontal_alignment="center"):
            afficher_figures("compression_parallele", NOM_COMPRESSION_PARALLELE)

if "compression_perpendiculaire" in ONGLETS:
    with ONGLETS["compression_perpendiculaire"]:
        if parcours.calcul_choisi() == "compression_perpendiculaire":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Compression perpendiculaire au fil (6.5.6)", "6.5.6.3")
        acces.avertir_si_en_test("compression_perpendiculaire")
        with st.container(horizontal_alignment="center"):
            kd = K_D_DE_LA_PIECE
            kscp, kt, _ = K_S_K_T_K_H(art_6_4.COMPRESSION_PERPENDICULAIRE, **CHOIX_6_4)
            member_width = built_up * width

            # --- résistance prévue fcp : tableaux 6.4 à 6.9, ou densité G en option (A.6.5.6) ---
            fcp = compute_resistance[3]
            col1, col2 = st.columns(2, width=550)
            with col1:
                use_density = st.checkbox(
                    "$f_{cp}$ à partir de la densité $G$",
                    key="cp_use_density",
                    help="""Option (annexe A.6.5.6, informative). Par défaut, $f_{cp}$ vient des
                    tableaux 6.4 à 6.9""",
                )
            if use_density:
                # G du tableau A.11 (p. 330). MSR et MEL : selon la classe E pour l'É-P-S, valeur du bois
                # classé visuellement pour les autres essences (note * du tableau).
                G_PROPOSEE = (
                    tableau_A_11.G_du_bois_classe_mecaniquement(ESSENCE, resistances.E)
                    if CATEGORY in ("MSR", "MEL")
                    else tableau_A_11.G(ESSENCE)
                )
                # G suit le bois choisi tant que l'utilisateur ne l'a pas entrée à la main. Sinon, le champ
                # garderait la densité du bois précédent (ex. 0.42 pour l'É-P-S au lieu de 0.35 pour les
                # essences nordiques : non conservateur). « cp_density_a_la_main » dit si elle a été entrée
                # à la main : comparer les valeurs ne suffit pas, parce qu'une ancienne densité peut être
                # remise après un changement de page (memoire_des_entrees.py).
                st.session_state.setdefault("cp_density_a_la_main", False)
                if not st.session_state["cp_density_a_la_main"] or "cp_density" not in st.session_state:
                    st.session_state["cp_density"] = G_PROPOSEE
                with col1:
                    density = st.number_input(
                        "Densité moyenne du bois anhydre, $G$",
                        min_value=0.30,
                        max_value=0.80,
                        # Valeur proposée : G du tableau A.11 (G_PROPOSEE, plus haut)
                        step=0.01,
                        key="cp_density",
                        on_change=_choisir,
                        args=("cp_density_a_la_main", True),
                        help="Valeur proposée selon le tableau A.11",
                    )
                with col2:
                    nlga = st.checkbox(
                        "Densité marquée NLGA (sans la limite de tolérance de 0,9)",
                        key="cp_nlga",
                    )
                fcp_table = fcp
                # A.6.5.6 : f_cp (MPa) à partir de G ; la limite de tolérance de 0,9 ne s'applique
                # pas à une densité marquée NLGA
                fcp = art_A_6_5_6.f_cp(density, limite_de_tolerance=not nlga)
                # Comparés tels qu'affichés : pas d'avertissement pour deux valeurs identiques à l'écran (ex.
                # essences nordiques, G = 0.35 : 3.50 MPa et 3.50 MPa, issue #210)
                if fcp > fcp_table and iu.texte(fcp, "contrainte") != iu.texte(fcp_table, "contrainte"):
                    st.warning(
                        f"""$f_{{cp}}$ calculé à partir de $G$ ({iu.texte(fcp, "contrainte")}) est plus
                        élevé que la valeur des tableaux 6.4 à 6.9 ({iu.texte(fcp_table, "contrainte")}) :
                        non conservateur.""",
                        width=550,
                        icon=":material/warning:",
                    )
            else:
                # Option décochée : la densité entrée à la main est oubliée, G sera proposée de nouveau
                st.session_state["cp_density_a_la_main"] = False
            SOURCE_FCP = "A.6.5.6 (densité G)" if use_density else SOURCE_F_CP

            col1, col2 = st.columns(2, width=550)
            with col1:
                # Préremplie avec la largeur de l'élément, mise à jour quand l'élément change (retour #15)
                if st.session_state.get("cp_largeur_element") != member_width:
                    st.session_state["cp_largeur_element"] = member_width
                    iu.remplir("cp_bearing_width", float(member_width))
                bearing_width_input = iu.champ(
                    "Largeur d'appui, $b$ ({unite})",
                    "dimension",
                    key="cp_bearing_width",
                    min_value=1.0,
                    placeholder=f"Largeur de l'élément = {iu.texte(member_width, 'dimension')}",
                    help="Par défaut, la largeur de l'élément. Si vide, la largeur de l'élément est utilisée.",
                    icon=":material/fit_page_width:",
                )
                bearing_width = member_width
                # Valeur refusée (ex. texte illisible) : aucun calcul. Prendre la largeur de l'élément
                # donnerait une surface d'appui trop grande (non conservateur, 6.5.6.2).
                LARGEUR_D_APPUI_REFUSEE = iu.saisie_refusee("cp_bearing_width", bearing_width_input)
                if bearing_width_input is not None:
                    # b ne peut pas dépasser la largeur de l'élément : le calcul utilise au plus la
                    # largeur exacte de l'élément (ex. « 1.5 po » = 38.1 mm donne b = 38 mm pour un 2x)
                    bearing_width = min(bearing_width_input, member_width)
                    # Avertissement seulement si b dépasse vraiment la pièce, au-delà de l'arrondi de
                    # l'unité par défaut (interface_unites.depasse()) : au mm près en métrique, 1/32 po
                    # (0.79 mm) en impérial (ex. « 1.5 po » = 38.1 mm sur un 2x : sans message)
                    if iu.depasse(bearing_width_input, member_width):
                        st.warning(
                            "La largeur d'appui est limitée à la largeur de l'élément "
                            f"({iu.texte(member_width, 'dimension')}).",
                            icon=":material/warning:",
                        )
                # Vide : 89 mm, écrit sous le champ et dans la note (issue #209)
                support_length, L_b_par_defaut = iu.champ_avec_defaut(
                    "Longueur d'appui, $L_b$ ({unite})",
                    "dimension",
                    key="cp_support_length",
                    defaut=LONGUEUR_D_APPUI_PAR_DEFAUT,
                    min_value=1.0,
                    help="Longueur d'appui parallèle au fil (6.5.6.2)",
                    icon=":material/arrow_range:",
                )
                support_far = st.checkbox(
                    f"Appui à au moins {iu.texte(75, 'dimension')} de l'extrémité",
                    key="cp_support_far",
                    help=(
                        "Condition a) de 6.5.6.5 pour $K_B$. Pour $Q'_r$, seules les conditions de la plus "
                        "petite longueur d'appui ($L_{b1}$) comptent (6.5.6.3)"
                    ),
                )
                support_low_bending = st.checkbox(
                    "Appui hors des fortes contraintes de flexion",
                    key="cp_support_low_bending",
                    help=(
                        "Condition b) de 6.5.6.5 pour $K_B$. Pour $Q'_r$, seules les conditions de la plus "
                        "petite longueur d'appui ($L_{b1}$) comptent (6.5.6.3)"
                    ),
                )
                near_load = st.checkbox(
                    "Charge à moins de $d$ du centre de l'appui",
                    key="cp_near_load",
                    help=f"""Charge appliquée à une distance du centre de l'appui inférieure ou égale
                    à la hauteur de l'élément, $d$ = {iu.texte(depth, "dimension")} (6.5.6.3)""",
                )
                if near_load:
                    load_length = iu.champ(
                        "Longueur d'appui de la charge ({unite})",
                        "dimension",
                        key="cp_load_length",
                        min_value=1.0,
                        placeholder="Requis",
                        help="Longueur d'appui de la charge, parallèle au fil (6.5.6.3.2)",
                        icon=":material/arrow_range:",
                    )
                    load_far = st.checkbox(
                        f"Charge à au moins {iu.texte(75, 'dimension')} de l'extrémité",
                        key="cp_load_far",
                        help=(
                            "Condition a) de 6.5.6.5 pour $K_B$. Pour $Q'_r$, seules les conditions de la plus "
                            "petite longueur d'appui ($L_{b1}$) comptent (6.5.6.3)"
                        ),
                    )
                    load_low_bending = st.checkbox(
                        "Charge hors des fortes contraintes de flexion",
                        key="cp_load_low_bending",
                        help=(
                            "Condition b) de 6.5.6.5 pour $K_B$. Pour $Q'_r$, seules les conditions de la plus "
                            "petite longueur d'appui ($L_{b1}$) comptent (6.5.6.3)"
                        ),
                    )

            details = []
            with col2:
                rf = iu.champ(
                    "$R_f$ ({unite})",
                    "force",
                    key="cp_rf",
                    min_value=0.0,
                    width=550,
                    placeholder="Réaction pondérée à l'appui",
                    icon=":material/input:",
                )
                if LARGEUR_D_APPUI_REFUSEE:
                    st.info(
                        "Corrigez la largeur d'appui $b$ pour faire le calcul.",
                        width=650,
                        icon=":material/info:",
                    )
                elif support_length is None:
                    st.info(
                        "Corrigez la longueur d'appui pour calculer $Q_r$",
                        width=650,
                        icon=":material/info:",
                    )
                else:
                    # Résistances calculées par le nouveau moteur seulement (comme l'onglet
                    # Cisaillement, issue #98) : l'onglet, le Résumé et la note PDF affichent donc les
                    # mêmes valeurs. Le détail (« Voir plus ») est tiré de la même trace.
                    appui = (
                        art_6_5_6.verifier_compression_perpendiculaire_au_fil(
                            b=bearing_width, d=depth, L_b=support_length, f_cp=fcp,
                            K_D=kd, K_Scp=kscp, K_T=kt,
                            loin_de_l_extremite=support_far,
                            hors_fortes_contraintes_de_flexion=support_low_bending,
                            R_f=rf, largeur_element=member_width,
                            source_resistances=SOURCE_FCP, source_K_D=SOURCE_KD,
                            plis=built_up,
                        )
                    )
                    NOTE["Compression perpendiculaire au fil (6.5.6.2)"] = appui
                    NOTE_DE_LA_LONGUEUR_D_APPUI = (
                        "Longueur d'appui par défaut (non entrée) : "
                        f"{iu.texte(support_length, 'dimension')}. À confirmer."
                    )
                    if L_b_par_defaut:
                        appui.ajouter_valeur_par_defaut(NOTE_DE_LA_LONGUEUR_D_APPUI)
                        # Même avertissement que l'onglet Compression parallèle
                        st.warning(
                            f"**Valeurs par défaut utilisées**\n\n- {NOTE_DE_LA_LONGUEUR_D_APPUI}",
                            width=650,
                            icon=":material/warning:",
                        )
                    afficher_resistance_et_verification(appui, "Q_r")
                    A_b = appui.etape("A_b").valeur  # mm²
                    Q_r_en_kN = appui.etape("Q_r").valeur / 1000  # N / 1000 = kN
                    details.append(
                        f"Appui : $A_b = {iu.latex(bearing_width, 'dimension')} \\cdot "
                        f"{iu.latex(support_length, 'dimension')} = {iu.latex_significatif(A_b, 'aire')}$, "
                        f"$K_B = {appui.etape('K_B').valeur:.4f}$, "
                        f"$Q_r = {iu.latex_significatif(Q_r_en_kN, 'force')}$"
                    )

                if near_load:
                    pf_near = iu.champ(
                        "$P_f$ ({unite}) près de l'appui",
                        "force",
                        key="cp_pf",
                        min_value=0.0,
                        width=550,
                        placeholder="Charge pondérée près de l'appui",
                        icon=":material/input:",
                    )
                    if LARGEUR_D_APPUI_REFUSEE:
                        pass  # message affiché plus haut, comme pour Q_r
                    elif support_length is None or load_length is None:
                        st.info(
                            "Spécifiez les deux longueurs d'appui pour calculer $Q'_r$",
                            width=650,
                            icon=":material/info:",
                        )
                    else:
                        # Nouveau moteur seulement, comme l'appui ci-dessus (issue #98)
                        pres_de_l_appui = (
                            art_6_5_6.verifier_compression_perpendiculaire_pres_d_un_appui(
                                b=bearing_width, d=depth, L_b_appui=support_length,
                                L_b_charge=load_length, f_cp=fcp, K_D=kd, K_Scp=kscp, K_T=kt,
                                appui_loin_de_l_extremite=support_far,
                                appui_hors_fortes_contraintes_de_flexion=support_low_bending,
                                charge_loin_de_l_extremite=load_far,
                                charge_hors_fortes_contraintes_de_flexion=load_low_bending,
                                P_f=pf_near, largeur_element=member_width,
                                source_resistances=SOURCE_FCP, source_K_D=SOURCE_KD,
                                plis=built_up,
                            )
                        )
                        NOTE["Compression perpendiculaire près d'un appui (6.5.6.3)"] = pres_de_l_appui
                        if L_b_par_defaut:
                            pres_de_l_appui.ajouter_valeur_par_defaut(NOTE_DE_LA_LONGUEUR_D_APPUI)
                        afficher_resistance_et_verification(pres_de_l_appui, "Q'_r")
                        A_b_prime = pres_de_l_appui.etape("A'_b").valeur  # mm²
                        # K_B de la longueur d'appui moyenne A'_b / b (PR #160) ; la valeur seulement,
                        # comme l'appui ci-dessus (le détail du calcul est dans la trace et la note)
                        K_B_pres = pres_de_l_appui.etape("K_B")
                        Q_r_prime_en_kN = pres_de_l_appui.etape("Q'_r").valeur / 1000  # N / 1000 = kN
                        details.append(
                            f"Charge près de l'appui : $A'_b = {iu.latex_significatif(A_b_prime, 'aire')}$, "
                            f"$K_B = {K_B_pres.valeur:.4f}$, "
                            f"$Q'_r = {iu.latex_significatif(Q_r_prime_en_kN, 'force')}$"
                        )

            afficher_figures(
                "compression_perpendiculaire",
                "Compression perpendiculaire au fil (6.5.6.2)",
                "Compression perpendiculaire près d'un appui (6.5.6.3)",
            )

            if details:
                # details n'est rempli que si Q_r est calculé (Q'_r exige aussi L_b à l'appui) : la
                # trace « appui » existe donc ici ; F_cp et K_Zcp viennent de cette trace
                F_cp = appui.etape("F_{cp}").valeur  # MPa
                K_Zcp = appui.etape("K_{Zcp}").valeur
                with st.expander("Voir plus :", width=650):
                    st.markdown(
                        f"$F_{{cp}} = f_{{cp}} (K_D K_{{Scp}} K_T) = {fcp:.2f} \\cdot "
                        f"({kd} \\cdot {kscp} \\cdot {kt}) = {iu.latex_significatif(F_cp, 'contrainte')}$"
                    )
                    st.markdown(
                        f"$K_{{Zcp}} = {K_Zcp:.4f}$ (largeur/hauteur = "
                        f"{member_width}/{depth} = {member_width / depth:.2f})"
                    )
                    for line in details:
                        st.markdown(line)

# Compression oblique (6.5.7, issue #122) : même nom dans NOTE, le Résumé et la note PDF
NOM_COMPRESSION_OBLIQUE = "Compression oblique par rapport au fil (6.5.7)"

# Valeurs par défaut de l'embrèvement, champs vides (application proactive, comme la compression, issue #209) :
# un résultat est affiché dès l'ouverture. La norme n'en donne pas (6.5.7 ne traite pas des embrèvements) : ce
# sont des proportions courantes, qui suivent la hauteur d de la pièce choisie. Ex. 8x8 (d = 184 mm) : entaille
# de 184 mm / 4 = 46 mm et L_b = 184 mm. Toujours écrites dans l'onglet et dans la note, « à confirmer ».
# - L : LONGUEUR_PAR_DEFAUT (8 pi), la même que dans l'onglet Compression parallèle ;
# - profondeur totale de l'entaille : le quart de d ;
# - L_b : égale à d, soit un embrèvement simple et une pièce secondaire de même hauteur que la pièce principale.
#   Le bout d'une pièce secondaire de hauteur d, appuyé complètement, couvre d / sin θ à l'horizontale (ex.
#   140 mm / sin 45° = 198 mm) ; d est la valeur à θ = 90°, la plus petite, donc prudente pour un embrèvement
#   simple. Embrèvement double : L_b s'arrête au coin le plus profond et peut être plus petite que d si θ ou
#   l'entaille sont grands (ex. d = 140 mm, entaille de 70 mm, θ = 60° : 140 mm / sin 60° - 70 mm / tan 60° =
#   121 mm). L'hypothèse affichée nomme donc l'embrèvement simple ;
# - θ : 45°, le milieu des angles courants (30° à 60°).
PART_DE_LA_HAUTEUR_ENTAILLEE_PAR_DEFAUT = 1 / 4  # profondeur de l'entaille / d, sans unité
THETA_PAR_DEFAUT = 45.0  # degrés

if "compression_oblique" in ONGLETS:
    with ONGLETS["compression_oblique"]:
        if parcours.calcul_choisi() == "compression_oblique":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet(NOM_COMPRESSION_OBLIQUE, "6.5.7")
        acces.avertir_si_en_test("compression_oblique")
        # Embrèvement (simple ou double) : pièce principale entaillée, appui de la pièce secondaire.
        # Modèle validé par l'utilisateur (issue #122, PR #142) : voir la docstring du module
        # art_6_5_7_... du moteur. Aucune logique de calcul ici.
        with st.container(horizontal_alignment="center"):
            # Coefficients de 6.4 : K_D, K_Sc, K_T et K_H de la compression parallèle (F_c de P_r) et
            # K_Scp de la compression perpendiculaire (F_cp de Q_r). K_T : le même pour les deux
            # (« autres propriétés », tableau 6.11). K_H : tableau 6.12, ligne de la compression
            # parallèle, selon le cas de système choisi dans la page (réponse de l'utilisateur,
            # 2 décembre, PR #144 : le K_H du tableau plutôt que 1.00).
            kd = K_D_DE_LA_PIECE
            ksc, kt, kh_oblique = K_S_K_T_K_H(art_6_4.COMPRESSION_PARALLELE, **CHOIX_6_4)
            kscp, _, _ = K_S_K_T_K_H(art_6_4.COMPRESSION_PERPENDICULAIRE, **CHOIX_6_4)
            col1, col2 = st.columns(2, width=550)
            with col1:
                # Noms propres à cet onglet : les variables de la page sont communes à tous les onglets, ex.
                # L_par_defaut (Compression parallèle) est relue par l'onglet Résistance au feu
                longueur_de_la_piece, longueur_de_la_piece_par_defaut = iu.champ_avec_defaut(
                    "Longueur de la pièce principale, $L$ ({unite})",
                    "longueur",
                    key="cob_L",
                    defaut=LONGUEUR_PAR_DEFAUT,
                    min_value=1.0,
                    help="Longueur réelle de la pièce entaillée, utilisée pour $K_{Zc}$ (6.5.5.2.4)",
                    icon=":material/straighten:",
                )
                # Pas de symbole dans la norme pour la profondeur de l'entaille (règle de la PR #87)
                profondeur_de_l_entaille, profondeur_de_l_entaille_par_defaut = iu.champ_avec_defaut(
                    "Profondeur totale de l'entaille ({unite})",
                    "dimension",
                    key="cob_profondeur",
                    defaut=depth * PART_DE_LA_HAUTEUR_ENTAILLEE_PAR_DEFAUT,
                    min_value=1.0,
                    help="""Somme des hauteurs des surfaces qui portent, mesurées perpendiculairement
                    au fil de la pièce principale (embrèvement double : les deux surfaces). Sert à la
                    surface de $P_r$.""",
                    icon=":material/height:",
                )
                longueur_d_appui_oblique, longueur_d_appui_oblique_par_defaut = iu.champ_avec_defaut(
                    "Longueur d'appui, $L_b$ ({unite})",
                    "dimension",
                    key="cob_L_b",
                    defaut=depth,
                    min_value=1.0,
                    help="""Longueur horizontale des seules surfaces qui portent, d'une limite de
                    l'appui à l'autre, mesurée parallèlement au fil (tableau 6.16). Embrèvement double :
                    jusqu'au coin le plus profond. Sert à la surface de $Q_r$.""",
                    icon=":material/arrow_range:",
                )
                # θ en degrés : pas de grandeur à convertir (même valeur en métrique et en impérial)
                theta = st.number_input(
                    "Angle entre les pièces, $\\theta$ (°)",
                    min_value=0.0,
                    max_value=90.0,
                    value=None,
                    step=1.0,
                    key="cob_theta",
                    placeholder=f"{THETA_PAR_DEFAUT:g}",
                    help="""Angle entre la pièce secondaire (direction de la charge) et le fil de la
                    pièce principale : plus de 0° et au plus 90° (90° : compression perpendiculaire,
                    $N_r = Q_r$).""",
                )
                # Champ vide : θ par défaut, avec la même ligne que les autres champs (champ_avec_defaut())
                theta_par_defaut = theta is None
                if theta_par_defaut:
                    theta = THETA_PAR_DEFAUT
                    st.caption(f"= {theta:g}°, par défaut")
                loin_de_l_extremite = st.checkbox(
                    f"Appui à au moins {iu.texte(75, 'dimension')} de l'extrémité",
                    key="cob_loin_de_l_extremite",
                    help="Condition a) de 6.5.6.5 pour $K_B$",
                )
                hors_fortes_contraintes = st.checkbox(
                    "Appui hors des fortes contraintes de flexion",
                    key="cob_hors_fortes_contraintes",
                    help="Condition b) de 6.5.6.5 pour $K_B$",
                )

            # Hypothèses à écrire dans l'onglet et dans la note (textes sans LaTeX : même texte aux deux)
            hypotheses_de_l_embrevement = []
            if longueur_de_la_piece_par_defaut:
                hypotheses_de_l_embrevement.append(
                    "Longueur de la pièce principale par défaut (non entrée) : "
                    f"{iu.texte(longueur_de_la_piece, 'longueur')}. À confirmer."
                )
            if profondeur_de_l_entaille_par_defaut:
                hypotheses_de_l_embrevement.append(
                    "Profondeur totale de l'entaille par défaut (non entrée) : "
                    f"{iu.texte(profondeur_de_l_entaille, 'dimension')}, le quart de la hauteur d. À confirmer."
                )
            if longueur_d_appui_oblique_par_defaut:
                hypotheses_de_l_embrevement.append(
                    "Longueur d'appui par défaut (non entrée) : "
                    f"{iu.texte(longueur_d_appui_oblique, 'dimension')}, pour un embrèvement simple et une "
                    "pièce secondaire de même hauteur que la pièce principale. À confirmer."
                )
            if theta_par_defaut:
                hypotheses_de_l_embrevement.append(
                    f"Angle entre les pièces par défaut (non entré) : {theta:g}°. À confirmer."
                )

            oblique = None
            with col2:
                # P_f : « charge de compression axiale pondérée » (3.2, p. 35), ici celle de la pièce
                # secondaire (décision de l'utilisateur, 11 déc. 2026)
                charge_axiale = iu.champ(
                    "Charge axiale pondérée de la pièce secondaire, $P_f$ ({unite})",
                    "force",
                    key="cob_charge",
                    min_value=0.0,
                    width=550,
                    placeholder="Charge pondérée, au complet",
                    icon=":material/input:",
                )
                if None in (longueur_de_la_piece, profondeur_de_l_entaille, longueur_d_appui_oblique):
                    # Un champ vide a une valeur par défaut : None veut dire une saisie refusée, jamais
                    # remplacée par la valeur par défaut
                    st.info(
                        "Corrigez $L$, la profondeur de l'entaille ou $L_b$ pour calculer $N_r$",
                        width=650,
                        icon=":material/info:",
                    )
                else:
                    try:
                        oblique = art_6_5_7.verifier_compression_oblique_embrevement(
                            # b = largeur totale, tous les plis compris (3.2, issue #95) : une
                            # pièce principale de plusieurs plis est permise (réponse de
                            # l'utilisateur, 2 décembre, PR #144) ; le moteur ajoute alors la note
                            # sur l'assemblage des plis
                            b=width * built_up, d=depth, L=longueur_de_la_piece,
                            profondeur_de_l_entaille=profondeur_de_l_entaille, L_b=longueur_d_appui_oblique,
                            theta=theta, f_c=compute_resistance[2], f_cp=compute_resistance[3],
                            # K_H du tableau 6.12 (compression parallèle), voir plus haut
                            K_D=kd, K_H=kh_oblique, K_Sc=ksc, K_Scp=kscp, K_T=kt,
                            loin_de_l_extremite=loin_de_l_extremite,
                            hors_fortes_contraintes_de_flexion=hors_fortes_contraintes,
                            piece_principale_de_plusieurs_plis=built_up > 1,
                            charge_axiale=charge_axiale,
                            source_resistances=SOURCE, source_f_cp=SOURCE_F_CP, source_K_D=SOURCE_KD,
                        )
                    except ValueError as error:
                        # Ex. entaille aussi profonde que la pièce, θ = 0° : aucun calcul, jamais
                        # de valeur devinée
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        NOTE[NOM_COMPRESSION_OBLIQUE] = oblique
                        afficher_resistance_et_verification(oblique, "N_r")

            if oblique is not None:
                if hypotheses_de_l_embrevement:
                    # Même avertissement que l'onglet Compression parallèle
                    st.warning(
                        "**Valeurs par défaut utilisées**\n\n"
                        + "\n".join(f"- {hypothese}" for hypothese in hypotheses_de_l_embrevement),
                        width=650,
                        icon=":material/warning:",
                    )
                with st.expander("Voir plus :", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    st.markdown(
                        f"$K_D = {kd}$, $K_H = {kh_oblique}$, $K_{{Sc}} = {ksc}$, $K_{{Scp}} = {kscp}$, "
                        f"$K_T = {kt}$"
                    )
                    for etape in oblique.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )
                    for note in oblique.notes:
                        st.caption(note)
                # Note PDF et « † » du Résumé. Ajoutées après l'affichage des notes du moteur, pour ne pas
                # écrire les hypothèses deux fois dans l'onglet.
                for hypothese in hypotheses_de_l_embrevement:
                    oblique.ajouter_valeur_par_defaut(hypothese)
        with st.container(horizontal_alignment="center"):
            afficher_figures("compression_oblique", NOM_COMPRESSION_OBLIQUE)

if "traction" in ONGLETS:
    with ONGLETS["traction"]:
        if parcours.calcul_choisi() == "traction":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Traction parallèle au fil (6.5.8)", "6.5.8")
        acces.avertir_si_en_test("traction")
        # Coefficients de la traction parallèle au fil (6.4) : K_D (5.3.2), K_St (tableau 6.10),
        # K_T (tableau 6.11), K_H (tableau 6.12 ; au cas 2, « — » au tableau : 1.00, issue #7) et
        # K_Zt (tableau 6.13 ; 1.00 pour la charpente légère, le MSR et le MEL, 6.4.5.2 et 6.4.5.3).
        kd = K_D_DE_LA_PIECE
        kst, kt, kh = K_S_K_T_K_H(art_6_4.TRACTION_PARALLELE, **CHOIX_6_4)
        kzt = art_6_4.K_Z(art_6_4.TRACTION_PARALLELE, width, depth, CATEGORY)
        # b = largeur totale de l'élément, tous les plis compris (3.2, issue #95)
        b_total = width * built_up
        with st.container(horizontal_alignment="center"):
            col1, col2 = st.columns(2, width=550)
            with col1:
                # Section nette A_n (5.3.8, décision de l'utilisateur, PR #107) : par défaut, aucune
                # réduction (A_n = A_g = b d). Sinon, l'utilisateur indique ce qui est retiré de b, de d
                # ou des deux et A_n = (b - réduction de b) (d - réduction de d) : la section résiduelle.
                REDUCTION = st.toggle(
                    "Réduction de la section (5.3.8)",
                    key="trac_reduction",
                    help="""Matériau enlevé par perçage, rainurage, embrèvement, entaillage ou une autre
                    opération (5.3.8.1). Indiquez ce qui est retiré de la largeur b, de la hauteur d ou
                    des deux : la section nette est la section résiduelle. Elle doit valoir au moins
                    75 % de la section brute (5.3.8.2).""",
                )
                reduction_de_b, reduction_de_d = 0.0, 0.0
                REDUCTION_REFUSEE = False
                if REDUCTION:
                    # Champs vides = aucune réduction sur cette dimension (0 mm). Les bornes (moins que
                    # b et moins que d) sont aussi vérifiées par le moteur.
                    reduction_de_b = iu.champ(
                        "Réduction de la largeur $b$ ({unite})",
                        "dimension",
                        key="trac_reduction_b",
                        min_value=0.0,
                        placeholder="0",
                        help=f"Partie retirée de b = {iu.texte(b_total, 'dimension')} (largeur totale, "
                        "tous les plis compris).",
                        icon=":material/width:",
                    )
                    reduction_de_d = iu.champ(
                        "Réduction de la hauteur $d$ ({unite})",
                        "dimension",
                        key="trac_reduction_d",
                        min_value=0.0,
                        placeholder="0",
                        help=f"Partie retirée de d = {iu.texte(depth, 'dimension')}.",
                        icon=":material/height:",
                    )
                    # Valeur refusée (ex. texte illisible) : aucun calcul. La prendre pour 0 mm donnerait
                    # T_r de la section brute, trop grande (non conservateur, 5.3.8).
                    REDUCTION_REFUSEE = (
                        iu.saisie_refusee("trac_reduction_b", reduction_de_b)
                        or iu.saisie_refusee("trac_reduction_d", reduction_de_d)
                    )
                    # Champ vide : aucune réduction sur cette dimension (0 mm)
                    reduction_de_b, reduction_de_d = reduction_de_b or 0.0, reduction_de_d or 0.0

            with col2:
                tf = iu.champ(
                    "$T_f$ ({unite})",
                    "force",
                    key="trac_tf",
                    min_value=0.0,
                    width=550,
                    placeholder="Traction pondérée",
                    icon=":material/input:",
                )
                # Nouveau moteur seulement (comme les onglets Cisaillement et Compression
                # perpendiculaire, issue #98) : l'onglet, le Résumé et la note PDF affichent les mêmes
                # valeurs. f_t vient du tableau 6.4 à 6.9 de la classe choisie (MSR : colonne
                # « 64 à 184 mm » du tableau 6.8 pour les hauteurs de 64 mm et plus, issue #31 ; moins de 64 mm :
                # refusé par le moteur, PR #120).
                if REDUCTION_REFUSEE:
                    traction = None
                    st.info("Corrigez la réduction de la section pour calculer $T_r$.", width=650,
                            icon=":material/info:")
                else:
                    try:
                        traction = art_6_5_8.verifier_traction(
                            b=b_total, d=depth, f_t=compute_resistance[4], plis=built_up,
                            reduction_de_b=reduction_de_b, reduction_de_d=reduction_de_d,
                            K_D=kd, K_H=kh, K_St=kst, K_T=kt, K_Zt=kzt,
                            T_f=tf, source_resistances=SOURCE, source_K_D=SOURCE_KD,
                            # Catégorie : refus du MSR de moins de 64 mm de hauteur (tableau 6.8, PR #120)
                            categorie=CATEGORY,
                        )
                    except ValueError as error:
                        # Ex. section nette inférieure à 75 % de la section brute (5.3.8.2), ou MSR de
                        # moins de 64 mm de hauteur (tableau 6.8) : aucun
                        # calcul, jamais de valeur devinée
                        traction = None
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        NOTE["Traction parallèle au fil (6.5.8)"] = traction
                        afficher_resistance_et_verification(traction, "T_r")

            if traction is not None:
                with st.expander("Voir plus :", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    st.markdown(
                        f"$K_D = {kd}$, $K_H = {kh}$, $K_{{St}} = {kst}$, $K_T = {kt}$, "
                        f"$K_{{Zt}} = {kzt}$"
                    )
                    for etape in traction.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )
        with st.container(horizontal_alignment="center"):
            afficher_figures("traction", "Traction parallèle au fil (6.5.8)")

# Flexion et charge axiale combinées (6.5.9, issue #124). Même nom dans NOTE, que l'équation soit celle
# de 6.5.9 ou celle de l'annexe A.6.5.9 (une seule ligne dans le résumé, comme la compression parallèle).
NOM_FLEXION_ET_CHARGE_AXIALE = "Flexion et charge axiale combinées (6.5.9)"
NOM_TRACTION = "Traction parallèle au fil (6.5.8)"
COMPRESSION_ET_FLEXION, TRACTION_ET_FLEXION = "Compression", "Traction"

if "flexion_et_charge_axiale" in ONGLETS:
    with ONGLETS["flexion_et_charge_axiale"]:
        if parcours.calcul_choisi() == "flexion_et_charge_axiale":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Flexion et charge axiale combinées (6.5.9)", "6.5.9")
        acces.avertir_si_en_test("flexion_et_charge_axiale")
        # Décision 5 de l'issue #124 : les charges et les résistances sont reprises des autres onglets
        # (M_f et M_r : Moment de flexion ; P_f et P_r : Compression parallèle ; T_f et T_r : Traction).
        # L'axe du moment suit l'onglet Moment de flexion (« Flexion à plat » = axe faible, décision 2).
        flexion_et_axiale = None  # trace de 6.5.9 ou de A.6.5.9
        with st.container(horizontal_alignment="center"):
            CHARGE_AXIALE = st.radio(
                "Charge axiale",
                [COMPRESSION_ET_FLEXION, TRACTION_ET_FLEXION],
                horizontal=True,
                key="fca_charge_axiale",
                width=550,
            )
            ANNEXE_A_6_5_9 = False
            delta_L = None
            if CHARGE_AXIALE == COMPRESSION_ET_FLEXION:
                # Décision 6 de l'issue #124 : l'équation détaillée de l'annexe A.6.5.9 est offerte en
                # option, avec la flèche latérale Δ_L entrée par l'ingénieur
                ANNEXE_A_6_5_9 = st.toggle(
                    "Équation détaillée de l'annexe (A.6.5.9)",
                    key="fca_annexe",
                    width=550,
                    help="""A.6.5.9 (informative) : seul le moment additionnel $P_f \\Delta_L$ dû à la
                    flèche latérale est amplifié, pas $M_f$. $\\Delta_L$ = flèche latérale calculée
                    pour les combinaisons de charges de tenue en service.""",
                )
                if ANNEXE_A_6_5_9:
                    delta_L = iu.champ(
                        "Flèche latérale, $\\Delta_L$ ({unite})",
                        "dimension",
                        key="fca_delta_L",
                        min_value=0.0,
                        width=550,
                        placeholder="Combinaisons de tenue en service",
                        icon=":material/height:",
                    )

            # Traces des autres onglets (None si l'onglet n'est pas offert ou si le calcul n'est pas fait)
            r_flexion = NOTE.get("Flexion (6.5.3)")
            r_axiale = (
                NOTE.get(NOM_COMPRESSION_PARALLELE) if CHARGE_AXIALE == COMPRESSION_ET_FLEXION
                else NOTE.get(NOM_TRACTION)
            )
            onglet_axial = (
                "Compression parallèle au fil" if CHARGE_AXIALE == COMPRESSION_ET_FLEXION
                else "Traction parallèle au fil"
            )
            symboles_axiaux = ("P_f", "P_r") if CHARGE_AXIALE == COMPRESSION_ET_FLEXION else ("T_f", "T_r")
            # Ce qui manque, dans l'ordre des onglets : on ne devine jamais une charge ni une résistance
            manquants = []
            onglets_requis = (
                {"flexion", "compression_parallele"} if CHARGE_AXIALE == COMPRESSION_ET_FLEXION
                else {"flexion", "traction"}
            )
            if not onglets_requis <= set(ONGLETS):
                manquants.append("les calculs Moment de flexion et " + onglet_axial + " (non offerts)")
            else:
                if r_flexion is None or r_flexion.verification is None:
                    manquants.append("$M_f$ et $M_r$ (calcul « Moment de flexion »)")
                if r_axiale is None or r_axiale.verification is None:
                    manquants.append(
                        f"${symboles_axiaux[0]}$ et ${symboles_axiaux[1]}$ (calcul « {onglet_axial} »)"
                    )
            if CHARGE_AXIALE == COMPRESSION_ET_FLEXION and TYPE_EN_COMPRESSION in (
                CALES_ANNEXE, CALES_PIECES_SEULES
            ):
                st.error(
                    "Éléments avec cales d'espacement : la flexion et la compression combinées ne sont pas "
                    "encore offertes.",
                    width=650, icon=":material/error:",
                )
            elif manquants:
                st.info("Calculez d'abord : " + " ; ".join(manquants) + ".", width=650, icon=":material/info:")
                # Un bouton par calcul à faire (les calculs n'ont plus d'onglets) ; pièce et conditions sont gardées
                with st.container(horizontal=True, width=650):
                    for calcul, trace in (
                        ("flexion", r_flexion),
                        ("compression_parallele" if CHARGE_AXIALE == COMPRESSION_ET_FLEXION else "traction", r_axiale),
                    ):
                        if calcul in ONGLETS and (trace is None or trace.verification is None):
                            st.button(
                                f"Ouvrir « {ONGLETS_POSSIBLES[calcul]} »", key=f"bouton_requis_{calcul}",
                                on_click=parcours.choisir_le_calcul, args=(calcul,),
                            )
            elif ANNEXE_A_6_5_9 and delta_L is None:
                st.info("Spécifiez $\\Delta_L$ pour l'équation de l'annexe.", width=650, icon=":material/info:")
            else:
                # Charges pondérées des vérifications des onglets (kN, kN·m) ; résistances des traces
                # (N, N·mm), comme les reçoivent les fonctions de 6.5.9 et de A.6.5.9
                M_f = r_flexion.verification.charge
                M_r = r_flexion.etape("M_r").valeur
                charge_axiale = r_axiale.verification.charge
                resistance_axiale = r_axiale.etape(symboles_axiaux[1]).valeur
                try:
                    if CHARGE_AXIALE == TRACTION_ET_FLEXION:
                        flexion_et_axiale = art_6_5_9.verifier_flexion_et_traction(
                            T_f=charge_axiale, T_r=resistance_axiale, M_f=M_f, M_r=M_r,
                        )
                    else:
                        # P_E (6.5.9) : flambage dans le plan du moment. Axe fort : le plan de d, donc
                        # L_(d) et K_e(d) ; axe faible (à plat) : le plan de b, donc L_(b) et K_e(b)
                        # (onglet Compression parallèle). K_SE et le K_T du module d'élasticité
                        # (décision 1 de l'issue #124).
                        axe = art_6_5_9.AXE_FAIBLE if A_PLAT else art_6_5_9.AXE_FORT
                        dans_le_plan = "b" if A_PLAT else "d"
                        L_dans_le_plan = L_selon_b if A_PLAT else L_selon_d
                        K_e_dans_le_plan = K_e_selon_b if A_PLAT else K_e_selon_d
                        kse_moe, kt_moe, _ = K_S_K_T_K_H(art_6_4.MODULE_D_ELASTICITE, **CHOIX_6_4)
                        donnees_communes = dict(
                            b=width * built_up, d=depth, axe=axe, L=L_dans_le_plan, K_e=K_e_dans_le_plan,
                            E_05=compute_resistance[6], P_f=charge_axiale, P_r=resistance_axiale,
                            M_f=M_f, M_r=M_r, K_SE=kse_moe, K_T=kt_moe, plis=built_up,
                            source_E_05=SOURCE, source_K_e=source_du_K_e(degres[dans_le_plan]),
                            assemblage=assemblage if built_up > 1 else None,
                        )
                        if ANNEXE_A_6_5_9:
                            flexion_et_axiale = art_A_6_5_9.verifier_flexion_et_compression_detaillee(
                                Delta_L=delta_L, **donnees_communes
                            )
                        else:
                            flexion_et_axiale = art_6_5_9.verifier_flexion_et_compression(**donnees_communes)
                except ValueError as error:
                    flexion_et_axiale = None
                    st.error(str(error), width=650, icon=":material/error:")
                else:
                    NOTE[NOM_FLEXION_ET_CHARGE_AXIALE] = flexion_et_axiale
                    for hypothese in HYPOTHESES_DE_FLEXION:  # M_r vient du calcul Moment de flexion
                        flexion_et_axiale.ajouter_valeur_par_defaut(hypothese)
                    if CHARGE_AXIALE == COMPRESSION_ET_FLEXION:
                        # P_r et P_E viennent des longueurs de l'onglet Compression parallèle : mêmes hypothèses
                        for hypothese in HYPOTHESES_DE_COMPRESSION:
                            flexion_et_axiale.ajouter_valeur_par_defaut(hypothese)
                    v = flexion_et_axiale.verification
                    if v.motif:
                        # P_f >= P_E : non conforme, sans ratio (décision 4 de l'issue #124)
                        st.error(v.message(), width=650, icon=":material/error:")
                    else:
                        st.write(f"Équation d'interaction : ${cs(v.ratio)} \\leq 1$")
                        show_verification(v.message())

            if flexion_et_axiale is not None:
                if flexion_et_axiale.notes:
                    # Exigences d'assemblage des éléments composés (6.5.5.4), toujours visibles
                    st.warning(
                        f"**Notes ({flexion_et_axiale.article})**\n\n"
                        + "\n".join(f"- {note}" for note in flexion_et_axiale.notes),
                        width=650,
                    )
                with st.expander("Voir plus :", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in flexion_et_axiale.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )
        with st.container(horizontal_alignment="center"):
            afficher_figures("flexion_et_charge_axiale", NOM_FLEXION_ET_CHARGE_AXIALE)


# Résistance au feu (annexe B, issue #30). Type d'élément -> (faces latérales exposées et faces exposées parmi
# le dessus et le dessous, par défaut). Poutre : dessus protégé par le plancher (note de B.6.1, p. 350).
POUTRE_AU_FEU, POTEAU_AU_FEU, TIRANT_AU_FEU = "poutre", "poteau", "tirant"
TYPES_D_ELEMENT_AU_FEU = {
    POUTRE_AU_FEU: ("Poutre", 2, 1),
    POTEAU_AU_FEU: ("Poteau", 2, 2),
    TIRANT_AU_FEU: ("Traction", 2, 2),
}
DUREE_AU_FEU_PAR_DEFAUT = 60  # min
LONGUEUR_AU_FEU_PAR_DEFAUT = 3000.0  # mm, poteau courant, si aucune longueur n'est entrée
NOM_FLEXION_AU_FEU = "Résistance au feu, flexion (B.6.3)"
NOM_CISAILLEMENT_AU_FEU = "Résistance au feu, cisaillement (B.6.3)"
NOM_COMPRESSION_AU_FEU = "Résistance au feu, compression parallèle au fil (B.6.3)"
NOM_TRACTION_AU_FEU = "Résistance au feu, traction parallèle au fil (B.6.3)"
# Vérifications de chaque type d'élément, pour le résumé et la note : seulement celles du type choisi.
# La charge spécifiée n'a pas de symbole dans la norme (B.7) : symbole vide.
VERIFICATIONS_AU_FEU = {
    POUTRE_AU_FEU: [
        (NOM_FLEXION_AU_FEU, "feu",
         VerificationPrevue("Résistance au feu : flexion", "B.6.3", "", "M_r", "kN·m", "moment", "flexion")),
        (NOM_CISAILLEMENT_AU_FEU, "feu",
         VerificationPrevue(
             "Résistance au feu : cisaillement", "B.6.3", "", "V_r", "kN", "force", "cisaillement"
         )),
    ],
    POTEAU_AU_FEU: [
        (NOM_COMPRESSION_AU_FEU, "feu",
         VerificationPrevue("Résistance au feu : compression", "B.6.3", "", "P_r", "kN", "force", "compression")),
    ],
    TIRANT_AU_FEU: [
        (NOM_TRACTION_AU_FEU, "feu",
         VerificationPrevue("Résistance au feu : traction", "B.6.3", "", "T_r", "kN", "force", "traction")),
    ],
}
# Le choix du type est dans l'onglet ; sa valeur est déjà dans st.session_state au début du passage
TYPE_AU_FEU = st.session_state.get("feu_type_d_element") or POUTRE_AU_FEU


def longueur_au_feu(libelle: str, cle: str, par_defaut: float, aide: str) -> float | None:
    """
    Champ de longueur de l'onglet Résistance au feu : vide, il prend la valeur par défaut, écrite en gris
    dans le champ et dessous (même principe que les épaisseurs de l'onglet Clous).

    Args:
        libelle (str): Libellé du champ, avec « {unite} ».
        cle (str): Clé du champ.
        par_defaut (float): Longueur utilisée si le champ est vide, mm.
        aide (str): Aide du champ.

    Returns:
        float | None: Longueur, mm ; None si le texte entré est illisible ou refusé (aucun calcul : jamais
            la valeur par défaut à la place d'une valeur entrée).
    """
    valeur = iu.champ(
        libelle, "longueur", key=cle, min_value=1.0, placeholder=iu.texte(par_defaut, "longueur"), help=aide
    )
    if not str(st.session_state.get(cle, "")).strip():
        st.caption(f"= {iu.texte(par_defaut, 'longueur')}, par défaut")
        return par_defaut
    return valeur


if "feu" in ONGLETS:
    with ONGLETS["feu"]:
        if parcours.calcul_choisi() == "feu":  # les autres titres sont cachés (rapidité)
            afficher_titre_de_l_onglet("Résistance au feu (annexe B)", "B.6.3")
        acces.avertir_si_en_test("feu")
        with st.container(horizontal_alignment="center"):
            st.caption(
                """Annexe B (informative) : résistance qui reste après l'exposition au feu, comparée aux charges
                **spécifiées** (non pondérées) dues à la gravité. Assemblages (B.9) et plaques de plâtre (B.8)
                non calculés.""",
                width=550,
            )
            # --- 1. L'élément, la durée et les faces exposées (valeurs par défaut : résultat dès l'ouverture)
            st.radio(
                "Type d'élément",
                options=list(TYPES_D_ELEMENT_AU_FEU),
                format_func=lambda choix: TYPES_D_ELEMENT_AU_FEU[choix][0],
                horizontal=True,
                key="feu_type_d_element",
                width=550,
                help="Poutre : flexion (axe fort) et cisaillement. Poteau : compression parallèle au fil.",
            )
            _, faces_laterales_par_defaut, faces_dessus_dessous_par_defaut = TYPES_D_ELEMENT_AU_FEU[TYPE_AU_FEU]
            duree_d_exposition = st.number_input(
                "Durée d'exposition au feu, $t$ (min)",
                min_value=1,
                max_value=240,
                value=DUREE_AU_FEU_PAR_DEFAUT,
                step=15,
                key="feu_duree",
                width=550,
            )
            # Une clé par type d'élément : chaque type a ses faces exposées par défaut et retrouve celles
            # qui étaient choisies quand on y revient (champ_garde)
            faces_laterales = champ_garde(
                st.radio,
                "Faces latérales exposées (de part et d'autre de $b$)",
                key=f"feu_faces_laterales_{TYPE_AU_FEU}",
                defaut=faces_laterales_par_defaut,
                options=(0, 1, 2),
                horizontal=True,
                width=550,
            )
            faces_dessus_dessous = champ_garde(
                st.radio,
                "Dessus et dessous exposés (de part et d'autre de $d$)",
                key=f"feu_faces_dessus_dessous_{TYPE_AU_FEU}",
                defaut=faces_dessus_dessous_par_defaut,
                options=(0, 1, 2),
                horizontal=True,
                width=550,
                help="""1 : ex. dessous exposé et dessus protégé par un plancher. Une face est protégée
                seulement si elle l'est pendant toute la durée d'exposition (note de B.6.1).""",
            )

            # Figure selon les faces choisies : une seule pour toutes les vérifications de l'onglet, affichée même si
            # la pièce est trop mince (elle montre ce que le feu enlève)
            if faces_laterales or faces_dessus_dessous:
                svg_au_feu = section_au_feu(faces_laterales, faces_dessus_dessous)
                st.image(svg_au_feu, width=round(440 / 360 * largeur_de_la_vue(svg_au_feu)))

            # --- 2. Les entrées propres au type d'élément, puis le résultat
            # Coefficients : K_D, K_H et phi du feu viennent du moteur (B.3) ; K_S et K_T restent ceux de la
            # page ; K_Z est celui de la section d'origine (B.3.5).
            resultats_au_feu = []  # (nom dans NOTE, trace, symbole de la résistance)
            donnees_au_feu = dict(
                b=width, d=depth, t=duree_d_exposition,
                nombre_de_faces_exposees_selon_la_largeur=faces_laterales,
                nombre_de_faces_exposees_selon_la_hauteur=faces_dessus_dessous,
            )
            AIDE_CHARGE_SPECIFIEE = """Charges spécifiées dues à la gravité (D + L), **non pondérées** (B.1.4 et
            B.7)."""

            def verifier_au_feu(nom: str, symbole: str, verification, **entrees) -> None:
                """Calcule une vérification au feu, l'affiche et la met dans la note ; refus : message du moteur."""
                try:
                    trace = verification(**donnees_au_feu, **entrees)
                except ValueError as error:
                    # Ex. d/b de la section effective trop grand (6.5.3.2), C_C > 50, MSR de moins de 64 mm
                    st.error(str(error), width=650, icon=":material/error:")
                else:
                    NOTE[nom] = trace
                    resultats_au_feu.append((nom, trace, symbole))
                    afficher_resistance_et_verification(trace, symbole)

            piece_assez_grande = False
            if built_up > 1:
                st.info(
                    "Élément composé de plusieurs plis : peut ne pas être visé par l'annexe B (B.1.5, p. 345). "
                    "Les plis peuvent se séparer pendant le feu. Calcul non offert.",
                    width=650, icon=":material/info:",
                )
            elif faces_laterales == 0 and faces_dessus_dessous == 0:
                st.info("Choisissez au moins une face exposée au feu.", width=650, icon=":material/info:")
            else:
                minimums = art_B_6.dimensions_initiales_minimales(
                    BOIS_ET_PLATELAGE, duree_d_exposition, faces_laterales, faces_dessus_dessous
                )
                piece_assez_grande = art_B_6.section_initiale_suffisante(
                    BOIS_ET_PLATELAGE, width, depth, duree_d_exposition, faces_laterales, faces_dessus_dessous
                )
                if not piece_assez_grande:
                    # Pièce trop mince (ex. 2x6) : dire ce qu'il faudrait et le proposer en un clic. Exactement
                    # 70 mm est accepté entre deux faces exposées (« au moins ») ; sinon « plus de » (B.6.2).
                    comparaison = "au moins" if 2 in (faces_laterales, faces_dessus_dessous) else "plus de"
                    exigences = " et ".join(
                        f"${symbole}$ : {comparaison} {iu.texte_du_minimum(minimum)}"
                        for symbole, minimum in zip(("b", "d"), minimums) if minimum > 0
                    )
                    # Information et non erreur : la pièce par défaut de la page (2-2x6) est déjà dans ce cas
                    st.info(
                        f"Pièce trop mince pour {duree_d_exposition} min de feu. Il faut {exigences} "
                        "(B.6.2 et note du tableau B.2).",
                        width=650, icon=":material/local_fire_department:",
                    )
                    piece_proposee = art_B_6.plus_petite_piece_nominale(*minimums)
                    if piece_proposee and CATEGORY in ("MSR", "MEL"):
                        # Pas de bouton : la pièce proposée (plus de 38 mm) resterait classée MSR ou MEL
                        st.caption(
                            f"Le bois {CATEGORY} a 38 mm de largeur (tableaux 6.8 et 6.9). Pour une pièce plus "
                            f"large (ex. {piece_proposee}), choisissez du bois classé visuellement."
                        )
                    elif piece_proposee:
                        st.button(
                            f"Prendre une pièce {piece_proposee}",
                            key="bouton_feu_piece_proposee",
                            on_click=_choisir,
                            args=("piece", piece_proposee),
                            icon=":material/straighten:",
                            help="Change la pièce de toute la page, à l'étape « Pièce ».",
                        )

            if piece_assez_grande and TYPE_AU_FEU == POUTRE_AU_FEU:
                col1, col2 = st.columns(2, width=550)
                with col1:
                    moment_specifie = iu.champ(
                        "Moment dû aux charges spécifiées ({unite})", "moment", key="feu_moment", min_value=0.0,
                        placeholder="Non pondéré", help=AIDE_CHARGE_SPECIFIEE,
                    )
                    with st.expander("Supports latéraux ($K_L$)"):
                        # Entrées propres au feu, pas celles de l'onglet Moment de flexion : un support
                        # intermédiaire ne compte que s'il résiste au feu autant que la poutre (B.3.6)
                        st.caption("Seulement s'ils ont au moins la même résistance au feu que la poutre (B.3.6).")
                        # champ_garde : ces bascules disparaissent si la pièce devient trop mince ou si le type
                        # d'élément change ; elles gardent la valeur choisie
                        supports_au_feu = {
                            nom: champ_garde(st.toggle, libelle, key=f"feu_{cle}", defaut=defaut)
                            for nom, libelle, cle, defaut in (
                                ("support_lateral_aux_appuis", "Support latéral aux appuis",
                                 "support_lateral_aux_appuis", True),
                                ("pannes_ou_tirants", "Pannes ou tirants", "pannes_ou_tirants", False),
                                ("rive_comprimee_maintenue", "Rive supérieure maintenue",
                                 "rive_superieure_maintenue", False),
                                ("entretoises_ou_entremises", "Entremises", "entremises", False),
                                ("rive_tendue_maintenue", "Rive inférieure maintenue",
                                 "rive_inferieure_maintenue", False),
                            )
                        }
                    # La flexion au feu est codée selon l'axe fort seulement : à plat, M_r serait trop élevé.
                    # Poutres et longerons entrés à plat (ex. 12x8) : charge aussi sur la grande face, donc
                    # f_b serait à corriger (note * du tableau 6.6, p. 53)
                    if SIDE or ("flexion" in ONGLETS and A_PLAT) or (CATEGORY == "Beam" and width > depth):
                        st.error(
                            "Flexion à plat (charges sur la grande face) : pas encore offerte au feu.",
                            width=650, icon=":material/error:",
                        )
                    else:
                        ksb, kt, _ = K_S_K_T_K_H(art_6_4.FLEXION, **CHOIX_6_4)
                        verifier_au_feu(
                            NOM_FLEXION_AU_FEU, "M_r", art_B_6.verifier_flexion_au_feu,
                            f_b=compute_resistance[0], K_Sb=ksb, K_T=kt,
                            K_Zb=art_6_4.K_Z(art_6_4.FLEXION, width, depth, CATEGORY),
                            moment_du_aux_charges_specifiees=moment_specifie, source_resistances=SOURCE,
                            **supports_au_feu,
                        )
                with col2:
                    cisaillement_specifie = iu.champ(
                        "Cisaillement dû aux charges spécifiées ({unite})", "force", key="feu_cisaillement",
                        min_value=0.0, placeholder="Non pondéré", help=AIDE_CHARGE_SPECIFIEE,
                    )
                    ksv, kt, _ = K_S_K_T_K_H(art_6_4.CISAILLEMENT_LONGITUDINAL, **CHOIX_6_4)
                    verifier_au_feu(
                        NOM_CISAILLEMENT_AU_FEU, "V_r", art_B_6.verifier_cisaillement_au_feu,
                        f_v=compute_resistance[1], K_Sv=ksv, K_T=kt,
                        K_Zv=art_6_4.K_Z(art_6_4.CISAILLEMENT_LONGITUDINAL, width, depth, CATEGORY),
                        effort_tranchant_du_aux_charges_specifiees=cisaillement_specifie,
                        source_resistances=SOURCE_F_V,
                    )

            elif piece_assez_grande and TYPE_AU_FEU == POTEAU_AU_FEU:
                # L et K_e suivent l'onglet Compression parallèle, pour ne pas montrer ici un poteau différent.
                # Les entraxes des appuis latéraux ne sont pas repris : au feu, un appui intermédiaire ne
                # compte que s'il résiste au feu autant que le poteau (B.3.7). Par défaut : L au complet.
                compression_offerte = "compression_parallele" in ONGLETS
                # L vide dans l'onglet Compression : sa valeur par défaut (8 pi) n'est pas reprise, le poteau au feu
                # garde la sienne (3 m, plus longue donc plus prudente).
                longueur_connue = length if compression_offerte and not L_par_defaut else None
                K_e_au_feu = (K_e_selon_b, K_e_selon_d) if compression_offerte else (1.0, 1.0)
                source_K_e_au_feu = (
                    (source_du_K_e(degres["b"]), source_du_K_e(degres["d"])) if compression_offerte
                    else ("Par défaut", "Par défaut")
                )
                col1, col2 = st.columns(2, width=550)
                with col1:
                    L_au_feu = longueur_au_feu(
                        "Longueur du poteau, $L$ ({unite})", "feu_L",
                        longueur_connue or LONGUEUR_AU_FEU_PAR_DEFAUT,
                        "Vide : longueur du calcul « Compression parallèle au fil », si elle est entrée.",
                    )
                    appuis_au_feu = {}
                    for axe in ("b", "d"):
                        appuis_au_feu[axe] = longueur_au_feu(
                            f"Entraxe des appuis latéraux, $L_{{({axe})}}$ ({{unite}})", f"feu_L_{axe}",
                            L_au_feu or LONGUEUR_AU_FEU_PAR_DEFAUT,
                            f"Flambage selon {axe}. Vide : $L$. Un appui intermédiaire ne compte que s'il a au "
                            "moins la même résistance au feu que le poteau (B.3.7).",
                        )
                with col2:
                    compression_specifiee = iu.champ(
                        "Compression due aux charges spécifiées ({unite})", "force", key="feu_compression",
                        min_value=0.0, placeholder="Non pondérée", help=AIDE_CHARGE_SPECIFIEE,
                    )
                    st.caption(
                        f"$K_{{e(b)}} = {K_e_au_feu[0]:.2f}$ et $K_{{e(d)}} = {K_e_au_feu[1]:.2f}$"
                        + (" (calcul « Compression parallèle au fil »)" if compression_offerte else "")
                    )
                    # L de l'onglet Compression refusée (texte illisible) et champ vide ici : ne pas calculer
                    # avec la longueur par défaut, qui n'est pas celle que l'utilisateur voulait entrer
                    longueur_refusee = (
                        compression_offerte and length is None
                        and bool(str(st.session_state.get("cpa_L") or "").strip())
                        and not str(st.session_state.get("feu_L") or "").strip()
                    )
                    if longueur_refusee:
                        st.info(
                            "Corrigez $L$ dans le calcul « Compression parallèle au fil » ou entrez-la ici.",
                            width=650, icon=":material/info:",
                        )
                    elif L_au_feu is not None and any(
                        appui is not None and iu.depasse(appui, L_au_feu) for appui in appuis_au_feu.values()
                    ):
                        # Impossible, comme dans l'onglet Compression : K_Zc serait trop grand (issue #210)
                        st.error(
                            "Un entraxe des appuis latéraux est plus grand que la longueur du poteau, "
                            f"$L$ = {iu.texte(L_au_feu, 'longueur')}. Corrigez la longueur ou l'entraxe pour "
                            "calculer $P_r$.",
                            width=650, icon=":material/error:",
                        )
                    elif None not in (L_au_feu, *appuis_au_feu.values()):
                        ksc, kt, _ = K_S_K_T_K_H(art_6_4.COMPRESSION_PARALLELE, **CHOIX_6_4)
                        kse, _, _ = K_S_K_T_K_H(art_6_4.MODULE_D_ELASTICITE, **CHOIX_6_4)
                        verifier_au_feu(
                            NOM_COMPRESSION_AU_FEU, "P_r", art_B_6.verifier_compression_au_feu,
                            L=L_au_feu, L_selon_b=appuis_au_feu["b"], L_selon_d=appuis_au_feu["d"],
                            K_e_selon_b=K_e_au_feu[0], K_e_selon_d=K_e_au_feu[1],
                            source_K_e_selon_b=source_K_e_au_feu[0], source_K_e_selon_d=source_K_e_au_feu[1],
                            f_c=compute_resistance[2],
                            E=compute_resistance[5],  # E moyen, pas E_05 (B.3.8 et B.6.4)
                            K_Sc=ksc, K_T=kt, K_SE=kse,
                            compression_due_aux_charges_specifiees=compression_specifiee,
                            source_resistances=SOURCE,
                        )
                        # Longueur entrée nulle part : écrite dans les notes et marquée « † » dans le Résumé
                        L_au_feu_par_defaut = (
                            longueur_connue is None and not str(st.session_state.get("feu_L") or "").strip()
                        )
                        if L_au_feu_par_defaut and NOM_COMPRESSION_AU_FEU in NOTE:
                            NOTE[NOM_COMPRESSION_AU_FEU].ajouter_valeur_par_defaut(
                                "Longueur du poteau par défaut (non entrée) : "
                                f"{iu.texte(L_au_feu, 'longueur')}. À confirmer."
                            )

            elif piece_assez_grande:
                traction_specifiee = iu.champ(
                    "Traction due aux charges spécifiées ({unite})", "force", key="feu_traction", min_value=0.0,
                    width=550, placeholder="Non pondérée", help=AIDE_CHARGE_SPECIFIEE,
                )
                kst, kt, _ = K_S_K_T_K_H(art_6_4.TRACTION_PARALLELE, **CHOIX_6_4)
                verifier_au_feu(
                    NOM_TRACTION_AU_FEU, "T_r", art_B_6.verifier_traction_au_feu,
                    f_t=compute_resistance[4], K_St=kst, K_T=kt,
                    K_Zt=art_6_4.K_Z(art_6_4.TRACTION_PARALLELE, width, depth, CATEGORY),
                    traction_due_aux_charges_specifiees=traction_specifiee, source_resistances=SOURCE,
                    categorie=CATEGORY,  # refus du MSR de moins de 64 mm de hauteur (tableau 6.8)
                )

            if resultats_au_feu:
                # Notes toujours visibles (ex. excentricité, décision de Gabriel, PR #204), sans doublon entre
                # la flexion et le cisaillement
                notes_au_feu = dict.fromkeys(note for _, trace, _ in resultats_au_feu for note in trace.notes)
                if notes_au_feu:
                    st.warning(
                        "**Notes (annexe B)**\n\n" + "\n".join(f"- {avec_les_symboles(note)}" for note in notes_au_feu),
                        width=650, icon=":material/assignment:",
                    )
                for nom, trace, _ in resultats_au_feu:
                    with st.expander(f"Voir plus : {nom}", width=650):
                        # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF). Un seul texte
                        # pour toutes les étapes : plus rapide qu'un élément Streamlit par étape
                        st.markdown("\n\n".join(
                            f"{etape.article} {avec_les_symboles(etape.description)} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                            for etape in trace.etapes
                        ))


# --- note de calcul PDF (issue #50) ---
# Vérifications de la page, dans l'ordre des onglets : (nom dans NOTE, onglet, vérification prévue).
# La vérification prévue (resume.VerificationPrevue) donne l'article et les symboles de la norme de la
# charge pondérée et de la résistance pondérée : le tableau « Résumé » et la page résumé de la note
# affichent ainsi une ligne pour chaque vérification, même si elle n'est pas encore faite
# (datum-retours #22). Les symboles sont ceux des fonctions de vérification du moteur (Verification).
VERIFICATIONS_DE_LA_PAGE = [
    ("Flexion (6.5.3)", "flexion",
     VerificationPrevue("Résistance au moment de flexion", "6.5.3", "M_f", "M_r", "kN·m", "moment")),
    ("Cisaillement (6.5.4.3)", "cisaillement",
     VerificationPrevue("Résistance au cisaillement", "6.5.4.3", "V_f", "V_r", "kN", "force")),
    ("Cisaillement par fissuration à l'entaille (6.5.4.4)", "cisaillement",
     VerificationPrevue(
         "Résistance au cisaillement par fissuration à l'entaille", "6.5.4.4", "V_f", "F_r", "kN", "force"
     )),
    # Compression parallèle : une seule ligne, celle de la pièce choisie (PR #114) : élément simple (6.5.5)
    # ou élément composé de plusieurs plis (6.5.5.4). Même nom que la trace (NOM_COMPRESSION_PARALLELE),
    # pour que NOTE.get(nom) la trouve ; titres et articles de la trace (verifier_compression_parallele_...).
    # Pour 2 pièces ou plus : titre et article du type d'élément choisi (6.5.5.4, A.6.5.5.3 ou 6.5.5.3,
    # issue #115), tirés de TYPES_D_ELEMENT_EN_COMPRESSION.
    (NOM_COMPRESSION_PARALLELE, "compression_parallele",
     VerificationPrevue("Résistance à la compression parallèle au fil", "6.5.5", "P_f", "P_r", "kN", "force")
     if TYPE_EN_COMPRESSION is None
     else VerificationPrevue(
         TYPES_D_ELEMENT_EN_COMPRESSION[TYPE_EN_COMPRESSION][2],
         NOM_COMPRESSION_PARALLELE.rsplit("(", 1)[-1].rstrip(")"), "P_f", "P_r", "kN", "force",
     )),
    ("Compression perpendiculaire au fil (6.5.6.2)", "compression_perpendiculaire",
     VerificationPrevue(
         "Compression perpendiculaire au fil à l'appui", "6.5.6.2", "R_f", "Q_r", "kN", "force"
     )),
    ("Compression perpendiculaire près d'un appui (6.5.6.3)", "compression_perpendiculaire",
     VerificationPrevue(
         "Compression perpendiculaire au fil près d'un appui", "6.5.6.3", "P_f", "Q'_r", "kN", "force"
     )),
    # Compression oblique (issue #122) : charge axiale de la pièce secondaire = P_f (3.2), comme dans
    # verifier_compression_oblique_embrevement() (décision de l'utilisateur, 11 déc. 2026)
    (NOM_COMPRESSION_OBLIQUE, "compression_oblique",
     VerificationPrevue(
         "Résistance à la compression oblique par rapport au fil", "6.5.7", "P_f", "N_r", "kN", "force"
     )),
    # Traction : même nom que dans NOTE (onglet Traction) ; symboles de verifier_traction() (T_f, T_r)
    ("Traction parallèle au fil (6.5.8)", "traction",
     VerificationPrevue("Résistance à la traction parallèle au fil", "6.5.8", "T_f", "T_r", "kN", "force")),
    # Flexion et charge axiale combinées (issue #124) : équation d'interaction, sans unité (membre de
    # gauche comparé à 1) ; mêmes symboles vides que verification_de_l_equation_d_interaction()
    (NOM_FLEXION_ET_CHARGE_AXIALE, "flexion_et_charge_axiale",
     VerificationPrevue("Flexion et charge axiale combinées", "6.5.9", "", "", "")),
    # Résistance au feu : seulement les vérifications du type d'élément choisi (onglet Résistance au feu)
    *VERIFICATIONS_AU_FEU[TYPE_AU_FEU],
]
# Seulement les vérifications offertes au compte
VERIFICATIONS_OFFERTES = [v for v in VERIFICATIONS_DE_LA_PAGE if v[1] in ONGLETS]
# Vérifications que l'utilisateur n'a pas demandées. Entaille : si elle est entrée, mais incomplète, V_r n'est pas
# calculée non plus (voir l'onglet Cisaillement), donc rien n'est « Conforme » à tort.
PAS_DEMANDEES = {"Cisaillement par fissuration à l'entaille (6.5.4.4)"}
if not st.session_state.get("cp_near_load"):
    PAS_DEMANDEES.add("Compression perpendiculaire près d'un appui (6.5.6.3)")
LIGNES_DU_RESUME = parcours.lignes_du_resume(VERIFICATIONS_OFFERTES, NOTE, frozenset(PAS_DEMANDEES))
ETAPE_DONNEES.resumer(parcours.charge_entree(LIGNES_DU_RESUME))
ETAPE_DONNEES.boutons()
parcours.barre_du_resultat(LIGNES_DU_RESUME, ONGLETS_POSSIBLES)
parcours.panneau_du_resultat(
    RESULTAT_A_DROITE,
    LIGNES_DU_RESUME,
    ONGLETS_POSSIBLES,
    # Figures du calcul choisi, dans l'ordre de la page
    [FIGURES[nom] for nom, calcul, _ in VERIFICATIONS_OFFERTES if calcul == parcours.calcul_choisi() and nom in FIGURES],
)

# Fin du parcours : les autres résistances de la pièce, le résumé, l'en-tête de la note, puis la note PDF
FIN = ETAPES_A_GAUCHE.container(key="parcours_fin")
with FIN:
    parcours.autres_resistances(LIGNES_DU_RESUME, CALCULS, OFFERTS)
    PLACE_DU_RESUME = st.container()
    # Résumé, commentaires, en-tête et note PDF : communs à toutes les pages de calcul (interface_note.py)
    interface_note.resume_et_note(
        VERIFICATIONS_DE_LA_PAGE,
        NOTE,
        ONGLETS,
        interface_note.place_de_l_en_tete(),
        # Titre par défaut : la pièce calculée, ex. « 2x6 », « 3-2x6 » ou « 38x235 mm » (datum-retours #7 et
        # #20), tiré de la boîte « Pièce »
        titre_par_defaut=DIMENSIONS.nom_court(),
        place_du_resume=PLACE_DU_RESUME,
        onglet_affiche=parcours.calcul_choisi(),
    )
