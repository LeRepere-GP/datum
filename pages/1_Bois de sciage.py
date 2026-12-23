"""Page Streamlit : calcul des éléments en bois de sciage (CSA O86:19, chapitre 6)."""

# IMPORTS
import streamlit as st
import acces
import config
import interface_unites as iu
import datetime
from moteur.commun.nombres import cs
from moteur.commun.figures import (
    figure,
    figure_avant_le_calcul,
    icone_de_l_article,
    icones_des_degres_de_retenue,
    modes_de_rupture_des_clous,
    largeur_de_la_vue,
    section_de_l_element,
)
from moteur.commun.note_de_calcul import (
    EnTete,
    formater_ligne_du_resume,
    nom_du_pdf,
    produire_pdf,
)
from moteur.commun.piece import lire_piece
from moteur.commun.resume import (
    CHARGE_MANQUANTE,
    CONFORME,
    NON_CALCULE,
    NON_CONFORME,
    VerificationPrevue,
    resume_des_verifications_offertes,
)
from moteur.normes.csa_o86_19.ch_5_conception_generale import (
    art_5_3_conditions_et_coefficients_influant_sur_la_resistance as art_5_3,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import art_6_2_materiaux as art_6_2
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import (
    art_6_4_coefficients_de_correction as art_6_4,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    classes,
    resistances_prevues,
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
    tableau_A_21_et_A_22_dimensions_des_clous_et_des_pointes as tableau_A_21_A_22,
)
from moteur.normes.csa_o86_19.ch_12_assemblages import art_12_2_exigences_generales as art_12_2
from moteur.normes.csa_o86_19.ch_12_assemblages.art_12_9_clous_et_pointes import (
    art_12_9_2_configuration_des_assemblages as art_12_9_2,
    art_12_9_3_resistance_laterale as art_12_9_3,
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


# Message affiché quand aucune charge pondérée n'est entrée (même texte que l'ancienne fonction
# limit_states_design, retirée avec general_design.py)
MESSAGE_SANS_CHARGE = "Spécifiez une charge pour vérifier l'état limite"


def show_verification(message: str) -> None:
    """Affiche le résultat de la vérification à l'état limite avec la bonne couleur."""
    if message.startswith("État limite respecté"):
        st.success(message, width=650, icon=":material/check_circle:")
    elif message.startswith("État limite dépassé"):
        st.error(message, width=650, icon=":material/error:")
    else:
        st.info(message, width=650, icon=":material/info:")


def afficher_verification(resultat) -> None:
    """
    Affiche la vérification à l'état limite (5.1.2) tirée de la trace du nouveau moteur. Sans charge
    pondérée entrée, le moteur ne fait pas de vérification : un message invite à entrer la charge.
    """
    if resultat.verification is None:
        show_verification(MESSAGE_SANS_CHARGE)
    else:
        show_verification(resultat.verification.message())


def afficher_resistance_et_verification(resultat, symbole: str) -> None:
    """
    Affiche la résistance pondérée (en N dans la trace, affichée en kN) et la vérification, tirées de la
    trace du nouveau moteur (issue #98). Mêmes chiffres significatifs que le Résumé et la note PDF.
    """
    etape = resultat.etape(symbole)
    assert etape.unite == "N", f"{symbole} : unité {etape.unite!r} inattendue (N attendu)"
    st.write(f"${symbole} = {iu.latex_significatif(etape.valeur / 1000, 'force')}$")
    afficher_verification(resultat)


def valeur_de_l_etape(etape) -> str:
    """
    Résultat d'une étape de la trace pour l'affichage (« Voir plus ») : les forces sont en N dans la trace
    et affichées en kN, avec l'impérial ; les autres valeurs avec leur grandeur, ou sans unité.
    """
    if etape.unite == "N":
        return iu.latex_significatif(etape.valeur / 1000, "force")  # N / 1000 = kN
    if etape.grandeur is not None:
        return iu.latex_significatif(etape.valeur, etape.grandeur)
    return f"{cs(etape.valeur)} {etape.unite}".strip()


# ---- en-tête ----
config.configurer_page("Bois de sciage")
EDITION = config.choisir_edition()  # une seule pour l'instant : CSA O86:19 (issue #72)
# Unités (retour #10, PR #99) : saisie libre dans chaque champ (ex. 8 pi 38 mm, 5 kN, 1124 lb) ;
# unité par défaut des nombres sans unité dans la barre latérale ; résultats dans les deux unités.
# Les calculs restent en métrique.
iu.choisir_systemes()
st.title(config.TITLE, anchor=False)
st.caption(config.SOUS_TITRE)
st.header(
    "Bois de Sciage",
    anchor=False,
    help="""Les méthodes et les données de calcul ne s'appliquent qu'au bois de charpente
    conforme à CSA O141""",
)


# --- en-tête de la note de calcul (datum-retours #21) ---
# L'en-tête de la note (client, projet, adresse, dossier, date, ingénieur, OIQ, titre) est en haut de
# la page, pour être rempli en premier, dans une section qu'on peut replier une fois remplie. Ici, on
# réserve seulement sa place : les champs sont créés plus bas (section « Note de calcul »), parce que
# le titre par défaut dépend de la pièce choisie dans « Matériaux », qui n'est pas encore lue ici.
# Streamlit affiche les champs à la place réservée, même s'ils sont créés plus loin dans le script.
EN_TETE_DE_LA_NOTE = None
if acces.permis("note_pdf"):
    with st.container(horizontal_alignment="center"):
        EN_TETE_DE_LA_NOTE = st.expander(
            "En-tête de la note de calcul", expanded=True, icon=":material/description:", width=650
        )

# --- section matériaux ---
st.divider()
st.subheader(
    "Matériaux",
    anchor=False,
    help=""" Les calculs reposent sur l'utilisation de bois d'œuvre classé suivant les Règles
    de classification pour le bois d'œuvre canadien de la NLGA, et identifié au moyen de 
    l'estampille d'une association ou d'un organisme indépendant de classement, conformément 
    à CSA O141""",
)

with st.container(horizontal_alignment="center"):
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
            value="2x6",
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
            label="Bois classé mécaniquement?",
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

    # --- calcul pour déterminer la catégorie (6.2.2, tableau 6.3) ---
    # Grande face de plus de 412 mm : avertissement, puis catégorie « Beam » (comportement conservé)
    try:
        CATEGORY = art_6_2.categorie_de_bois(
            width, depth, msr=MSR, mel=MEL, charpente_legere=LIGHT_FRAMING
        )
    except ValueError as error:
        if min(width, depth) < 38 or max(width, depth) <= art_6_2.DIMENSION_MAXIMALE:
            st.error(str(error), icon=":material/error:")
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
    SIDE = False
    if CATEGORY == "Beam":
        SIDE = st.toggle(
            "Charges appliquées sur la grande face",
            help="""
            Les résistances prévues des poutres et des longerons sont fondées sur des charges
            appliquées sur leur face étroite. Si les charges sont appliquées sur leur grande face,
            la résistance prévue en flexion à la fibre extrême et le module d'élasticité prévu 
            doivent être multipliés par des coefficients de correction (CSA O86 - Tableau 6.6)
            """,
            width=550,
            key="materiau_charges_sur_la_grande_face",
        )

    # --- choix de la classe ou essence de bois ---
    if MSR or MEL:
        st.caption(
            """Le groupe d'essences S-P-F est utilisé par défaut pour caractériser le bois classé 
            mécaniquement""",
            width=550,
        )
    specie = {
        "Courant": "courant",
        "Normal": "normal",
        "Rare": "rare",
        "D Fir-L (N)": "df",
        "Hem-Fir (N)": "hf",
        "S-P-F": "spf",
        "N. Species": "ns",
    }
    if MSR:
        SPECIE = st.segmented_control(
            label="Groupe:",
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
        SPECIE = st.segmented_control(
            label="Groupe d'essences:",
            options=("D Fir-L (N)", "Hem-Fir (N)", "S-P-F", "N. Species"),
            default="S-P-F",
            width=650,
            key="materiau_groupe_d_essences",
            help="Si aucune essence n'est sélectionnée, le groupe 'S-P-F' est utilisé par défaut",
        )
        if not SPECIE:
            SPECIE = "S-P-F"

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
        st.stop()
    # Une seule classe offerte : on la prend par défaut (issue #166). Sinon, la deuxième de la liste,
    # comme avant.
    classe_par_defaut = grade_options[0] if len(grade_options) == 1 else grade_options[1]
    grade = st.segmented_control(
        label="Classe:",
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


# --- section résistances prévues ---
st.divider()
st.subheader("Résistances prévues et modules d'élasticité", anchor=False)

# --- calculer les résultats de résistances prévues ---
# 6.3, tableaux 6.4 à 6.9, avec le tableau 6.6 (note *) pour les poutres chargées sur leur grande face
# (nouveau moteur, étape 7). Le tuple garde l'ordre de l'ancienne fonction specified_strengths, utilisé
# plus bas par indice : f_b, f_v, f_c, f_cp, f_t, E et E_05 (MPa).
resistances = resistances_prevues(CATEGORY, specie[SPECIE], grade, charges_sur_grande_face=SIDE)
compute_resistance = (
    resistances.f_b,
    resistances.f_v,
    resistances.f_c,
    resistances.f_cp,
    resistances.f_t,
    resistances.E,
    resistances.E_05,
)

with st.container(horizontal_alignment="center"):
    # --- afficher les résultats de résistances prévues ---
    with st.expander("Voir plus:", width=650):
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
            col1.text(f"{display_resistance[i][0]}:")
            col2.markdown(
                f"{display_resistance[i][1]} $= {iu.latex(compute_resistance[i], 'contrainte')}$"
            )


# --- section coefficients ---
st.divider()
st.subheader("Coefficients de correction", anchor=False)

with st.container(horizontal_alignment="center"):
    # --- inputs pour déterminer les coefficients ---
    col1, col2 = st.columns(2, vertical_alignment="bottom", width=550)
    duration = {
        "Courte (≤ 7 jours)": "courte",
        "Normale": "normale",
        "Continue (permanente)": "continue",
    }
    DURATION = col1.radio(
        label="Durée d'application de la charge:",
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
    )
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
            if st.checkbox(
                "Calculer $K_D$ à partir des charges (5.3.2.2)",
                key="kd_charges",
                help="""Si la charge spécifiée de durée continue, P_L, est plus grande que la charge
                spécifiée de durée normale, P_s, K_D = 1.0 - 0.50 log(P_L / P_s) >= 0.65, où
                P_s = max(S ; L ; S + 0.5 L ; 0.5 S + L). Sans charges : K_D = 0.65 (tableau 5.1).""",
            ):
                AIDE_UNITE = """Toute unité cohérente convient pour les trois charges (ex. kN/m) :
                seul le rapport P_L / P_s compte."""
                c1, c2, c3 = st.columns(3)
                # Seul le rapport P_L / P_s compte : aucune conversion, l'unité n'est qu'un repère
                PRESSION = iu.unite("pression")
                p_l = c1.number_input(
                    f"$P_L$ ({PRESSION})", min_value=0.0, value=None, key="kd_p_l",
                    help="Charge spécifiée de durée d'application continue (ex. charge permanente). "
                    + AIDE_UNITE,
                )
                neige = c2.number_input(
                    f"$S$ ({PRESSION})", min_value=0.0, value=None, key="kd_s",
                    help="Charge de neige spécifiée. " + AIDE_UNITE,
                )
                surcharge = c3.number_input(
                    f"$L$ ({PRESSION})", min_value=0.0, value=None, key="kd_l",
                    help="Surcharge spécifiée. " + AIDE_UNITE,
                )
                if p_l is None or not (neige or surcharge):
                    st.info(
                        "Entrez $P_L$ et au moins $S$ ou $L$. En attendant : $K_D$ = 0.65 "
                        "(tableau 5.1).",
                        icon=":material/info:",
                    )
                else:
                    # Charges spécifiées pour 5.3.2.2 (symboles de la norme : P_L, S et L)
                    CHARGES = {"P_L": p_l, "S": neige or 0.0, "L": surcharge or 0.0}
                    SOURCE_KD = "5.3.2.2"
                    p_s = art_5_3.P_s(CHARGES["S"], CHARGES["L"])
                    kd_charges = art_5_3.K_D_selon_les_charges("continue", **CHARGES)
                    st.write(f"$P_s = {p_s:.2f}$ {PRESSION} ; $K_D = {kd_charges:.3f}$")
                    if p_l <= p_s:
                        st.warning(
                            "$P_L \\leq P_s$ : la charge de durée continue ne domine pas. "
                            "$K_D$ = 1.00 (5.3.2.2 ne s'applique pas) ; la durée normale convient.",
                            icon=":material/warning:",
                        )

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
    with st.expander("Voir plus:", width=650):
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
            col1.markdown(f"{description}:")
            if isinstance(valeur, str):
                # Renvoi à l'article ou « sans objet » : « $K_{Zc}$ : voir 6.5.5.2.4 »
                col2.markdown(f"{symbole} : {valeur}")
            else:
                # Nombre : « $K_D$ $=1.15$ » (affichage inchangé)
                col2.markdown(f"{symbole} $={valeur}$")


# --- section calcul des résistances ---
st.divider()
st.subheader("Calcul des résistances", anchor=False)
# Vérifications pour la note de calcul PDF (issue #50) : traces du nouveau moteur, mêmes entrées
NOTE = {}
SOURCE = tableau_des_resistances(CATEGORY)  # tableau des résistances prévues (6.3)


def afficher_figures(*noms: str, echelle: float = 440 / 360) -> None:
    """
    Figures schématiques des vérifications (issue #62), dans les couleurs du compte. La figure est
    affichée dès l'ouverture de l'onglet, avant d'entrer les valeurs (retours #9, #13 et #14) : elle
    ne montre que des symboles. L'article est entre parenthèses à la fin du nom (ex. « (6.5.3) »).

    La section de l'élément (b, d) n'est pas répétée dans chaque onglet : elle est dans « Matériaux »
    (retour #12). Les figures de 6.5.6 la gardent, avec la largeur d'appui b. Toutes les figures sont
    à la même échelle (pixels par unité du SVG), pour que le texte ait la même taille.
    """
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
            st.image(svg, width=round(echelle * largeur_de_la_vue(svg)))


def afficher_titre_de_l_onglet(titre: str, article: str) -> None:
    """
    Titre d'un onglet, précédé d'une seule petite icône (issue #89, retour de la PR #91), dans les
    couleurs du compte. Streamlit n'accepte pas d'image dans le nom d'un onglet : l'icône va en haut
    de l'onglet. Un article sans icône n'en affiche pas.
    """
    apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
    svg = icone_de_l_article(article, apparence.principale, apparence.accent)
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if svg:
            st.image(svg, width=44)
        st.markdown(f"**{titre}**")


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

    rangees, par_rangee = valeur("Rangées de clous"), valeur("Clous par rangée")
    n_F = int(next(d.valeur for d in resultat.donnees if d.symbole == "n_F"))
    if rangees is None:
        # Face plus étroite que 2 e : aucune rangée possible
        st.error(f"Face trop étroite : il faut au moins 2 $e$ = {iu.texte(2 * resultat.etape('e').valeur, 'dimension')} "
                 "pour une rangée de clous (tableau 12.25).", icon=":material/error:", width=550)
        return
    longueur = iu.texte(valeur("Longueur de chevauchement minimale"), "dimension")
    disposition = (
        f"{int(rangees)} rangée{'s' if rangees > 1 else ''} de {int(par_rangee)} clou{'s' if par_rangee > 1 else ''}"
        + (f" ({n_F} clous)" if rangees * par_rangee != n_F else "")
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
    else:
        st.success(f"Disposition proposée : {disposition}, chevauchement d'au moins {longueur}.",
                   icon=":material/grid_on:", width=550)
    st.caption(espacements, width=550)


def _choisir(cle: str, valeur: int | None) -> None:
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


# Onglets offerts au compte connecté (acces.py, ACCES_GROUPE_LANTIER.md ; issue #56)
ONGLETS_POSSIBLES = {
    "flexion": "Moment de flexion",
    "cisaillement": "Cisaillement",
    "compression_parallele": "Compression parallèle au fil",
    "compression_perpendiculaire": "Compression perpendiculaire au fil",
    "compression_oblique": "Compression oblique par rapport au fil",
    "traction": "Traction parallèle au fil",
    "flexion_et_charge_axiale": "Flexion et charge axiale combinée",
    "clous": "Clous",  # assemblages cloués (12.9), dernier onglet : chapitre 12 après le chapitre 6
}
OFFERTS = [cle for cle in ONGLETS_POSSIBLES if acces.permis(cle)]
ONGLETS = dict(zip(OFFERTS, st.tabs([ONGLETS_POSSIBLES[cle] for cle in OFFERTS]))) if OFFERTS else {}
if not OFFERTS:
    st.info(
        "Aucune vérification n'est encore offerte à ce compte.", width=650, icon=":material/info:"
    )

if "flexion" in ONGLETS:
    with ONGLETS["flexion"]:
        afficher_titre_de_l_onglet("Moment de flexion (6.5.3)", "6.5.3")
        acces.avertir_si_en_test("flexion")
        kd = K_D_DE_LA_PIECE
        ksb, kt, kh = K_S_K_T_K_H(art_6_4.FLEXION, **CHOIX_6_4)
        kzb = art_6_4.K_Z(art_6_4.FLEXION, width, depth, CATEGORY)

        # Flexion à plat (axe faible, issue #124) : charges sur la grande face, S = d b² / 6 et K_L = 1
        # (6.5.3.2.1) ; élément composé : somme des M_r des plis seuls (décision de l'utilisateur)
        with st.container(horizontal_alignment="center"):
            A_PLAT = st.toggle(
                "Flexion à plat (axe faible)",
                key="flex_a_plat",
                help="""Charges appliquées sur la grande face : le moment agit selon l'axe faible
                ($S = d \\cdot b^2 / 6$). Aucun support latéral n'est requis ($K_L = 1$, 6.5.3.2.1).
                Élément composé : somme des résistances des plis calculés seuls.""",
                width=550,
            )
        # À plat, un élément composé garde le K_H « Poutres composées » du tableau 6.12, comme selon
        # l'axe fort (décision de l'utilisateur, 30 novembre 2026)
        # Poutres et longerons à plat : f_b du tableau 6.6 corrigé pour les charges sur la grande face
        # (note * du tableau 6.6, p. 53) ; sans ce choix, f_b serait trop élevé (non conservateur)
        GRANDE_FACE_MANQUANTE = A_PLAT and CATEGORY == "Beam" and not SIDE

        with st.container(horizontal_alignment="center"):
            col1, col2 = st.columns(2, width=550)
            with col1:
                # Supports latéraux (6.5.3.2) : seulement selon l'axe fort ; à plat, K_L = 1
                LATERAL = TIE_ROD = COMP_EDGE = BLOCK = TEN_EDGE = PLIES_FASTENED = False
                if A_PLAT:
                    st.caption("À plat : $K_L = 1$ sans support latéral (6.5.3.2.1).", width=550)
                else:
                    LATERAL = st.toggle(
                        "Support latéral aux appuis",
                        help="""Support latéral assuré aux points d'appui afin d'empêcher le déplacement
                        latéral et la rotation""",
                        value=True,
                        key="flex_support_lateral_aux_appuis",
                    )
                    TIE_ROD = st.toggle(
                        "Pannes ou tirants",
                        help="Alignement maintenu à l'aide de pannes ou de tirants",
                        key="flex_pannes_ou_tirants",
                    )
                    COMP_EDGE = st.toggle(
                        "Rive supérieure maintenue",
                        help="""Rive comprimée maintenu par fixation directe du platelage ou par des
                        solives dont l'espacement ne dépasse pas """ + iu.texte(610, "dimension"),
                        value=subfloor,
                        # La valeur par défaut suit « Revêtement ou sous-plancher » : une clé par valeur
                        # de cette case, pour reprendre la nouvelle valeur par défaut quand elle change.
                        key=f"flex_rive_superieure_maintenue_{subfloor}",
                    )
                    BLOCK = st.toggle(
                        "Entremises",
                        help=f"""Présence d'entretoises ou d'entremises dont l'espacement ne dépasse pas
                        huit fois la hauteur de la section de l'élément -> $8 \\cdot d =$
                        {iu.texte(8 * depth, "dimension")} c/c""",
                        key="flex_entremises",
                    )
                    TEN_EDGE = st.toggle(
                        "Rive inférieure maintenue",
                        help="Rive en tension maintenue",
                        key="flex_rive_inferieure_maintenue",
                    )
                    if built_up > 1:
                        PLIES_FASTENED = st.toggle(
                            f"Plis fixés à au plus 4d = "
                            f"{iu.texte(4 * depth, 'dimension')} c/c",
                            help="""6.5.3.2.4 : poutre composée dont les plis sont solidement attachés
                            les uns aux autres à intervalles ne dépassant pas quatre fois la hauteur.
                            Les supports latéraux ci-dessus (6.5.3.2.3) ne s'appliquent pas aux poutres
                            composées.""",
                            key="flex_plis_fixes",
                        )

            with col2:
                mf = iu.champ(
                    "$M_f: ({unite})$",
                    "moment",
                    key="flex_mf",
                    min_value=0.0,
                    width=550,
                    placeholder="Moment pondéré",
                    icon=":material/input:",
                )
                if GRANDE_FACE_MANQUANTE:
                    st.error(
                        "Poutres et longerons à plat : activez « Charges appliquées sur la grande face » "
                        "(tableau 6.6, p. 53).",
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
                        # Vérification 5.1.2 du moteur : M_f / M_r, avec M_r = m_r / 1e6 kN·m
                        afficher_verification(NOTE["Flexion (6.5.3)"])
        with st.container(horizontal_alignment="center"):
            afficher_figures("Flexion (6.5.3)")

if "cisaillement" in ONGLETS:
    with ONGLETS["cisaillement"]:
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
                    "$V_f: ({unite})$",
                    "force",
                    key="cis_vf",
                    min_value=0.0,
                    width=550,
                    placeholder="Cisaillement pondéré",
                    icon=":material/input:",
                )

                # Résistances calculées par le nouveau moteur seulement (issue #98) : l'onglet, le
                # Résumé et la note PDF affichent donc les mêmes valeurs.
                entaille = bool(notch_depth and notch_length)
                cisaillement = art_6_5_4.verifier_cisaillement(
                    b=width * built_up, d=depth, f_v=compute_resistance[1], plis=built_up,
                    d_n=notch_depth if entaille else 0,
                    K_D=kd, K_H=kh, K_Sv=ksv, K_T=kt, K_Zv=kzv,
                    V_f=vf, source_resistances=SOURCE, source_K_D=SOURCE_KD,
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

if "compression_parallele" in ONGLETS:
    with ONGLETS["compression_parallele"]:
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
                length = iu.champ(
                    "Longueur de l'élément, $L$ ({unite})",
                    "longueur",
                    key="cpa_L",
                    min_value=1.0,
                    placeholder="Requis",
                    help="Longueur réelle de l'élément, utilisée pour $K_{Zc}$ (6.5.5.2.4)",
                    icon=":material/straighten:",
                )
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
                    L_selon_axe = iu.champ(
                        f"Entraxe des appuis latéraux, flambage selon ${axe}$, "
                        f"$L_{{({axe})}}$ ({{unite}})",
                        "longueur",
                        key=f"cpa_L_selon_{axe}",
                        conteneur=colonne_l,
                        min_value=1.0,
                        placeholder="Requis",
                        help=f"""Entraxe des appuis latéraux pour le flambage selon la
                        {nom} ${axe}$ (6.5.5.1)""",
                        icon=icone,
                    )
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
                    "$P_f: ({unite})$",
                    "force",
                    key="cpa_pf",
                    min_value=0.0,
                    width=550,
                    placeholder="Charge axiale pondérée",
                    icon=":material/input:",
                )
                if length is None or le_b is None or le_d is None:
                    st.info(
                        "Spécifiez $L$, $L_{(b)}$ et $L_{(d)}$ pour calculer $P_r$",
                        width=650,
                        icon=":material/info:",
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
                                # Constante du tableau A.5 (information) : groupes D.Fir-L, Hem-Fir,
                                # S-P-F et Northern seulement ; autres (MSR, MEL) : non calculée
                                groupe_d_essences=(
                                    specie[SPECIE] if specie[SPECIE] in art_A_6_5_5_3.TABLEAU_A_5 else None
                                ),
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

            if compose is not None:
                # Notes de la trace : exigences d'assemblage que l'ingénieur doit faire respecter
                # (décision de l'utilisateur, issue #32). Toujours visibles, pas dans « Voir plus ».
                st.warning(
                    f"**Notes ({compose.article})**\n\n" + "\n".join(f"- {note}" for note in compose.notes),
                    width=650,
                    icon=":material/assignment:",
                )
                with st.expander("Voir plus:", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in compose.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )

            if element_simple is not None:
                with st.expander("Voir plus:", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in element_simple.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )
        with st.container(horizontal_alignment="center"):
            afficher_figures(NOM_COMPRESSION_PARALLELE)

if "compression_perpendiculaire" in ONGLETS:
    with ONGLETS["compression_perpendiculaire"]:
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
                with col1:
                    density = st.number_input(
                        "Densité moyenne du bois anhydre, $G$",
                        min_value=0.30,
                        max_value=0.80,
                        # Valeur proposée : G du tableau A.11 (E en MPa pour le MSR et le MEL)
                        value=tableau_A_11.G(specie[SPECIE], compute_resistance[5]),
                        step=0.01,
                        key="cp_density",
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
                if fcp > fcp_table:
                    st.warning(
                        f"""$f_{{cp}}$ calculé à partir de $G$ ({iu.texte(fcp, "contrainte")}) est plus
                        élevé que la valeur des tableaux 6.4 à 6.9 ({iu.texte(fcp_table, "contrainte")}) :
                        non conservateur.""",
                        width=550,
                        icon=":material/warning:",
                    )
            SOURCE_FCP = "A.6.5.6 (densité G)" if use_density else SOURCE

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
                support_length = iu.champ(
                    "Longueur d'appui, $L_b$ ({unite})",
                    "dimension",
                    key="cp_support_length",
                    min_value=1.0,
                    placeholder="Requis",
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
                    "$R_f: ({unite})$",
                    "force",
                    key="cp_rf",
                    min_value=0.0,
                    width=550,
                    placeholder="Réaction pondérée à l'appui",
                    icon=":material/input:",
                )
                if support_length is None:
                    st.info(
                        "Spécifiez la longueur d'appui pour calculer $Q_r$",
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
                        "$P_f: ({unite})$ près de l'appui",
                        "force",
                        key="cp_pf",
                        min_value=0.0,
                        width=550,
                        placeholder="Charge pondérée près de l'appui",
                        icon=":material/input:",
                    )
                    if support_length is None or load_length is None:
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
                "Compression perpendiculaire au fil (6.5.6.2)",
                "Compression perpendiculaire près d'un appui (6.5.6.3)",
            )

            if details:
                # details n'est rempli que si Q_r est calculé (Q'_r exige aussi L_b à l'appui) : la
                # trace « appui » existe donc ici ; F_cp et K_Zcp viennent de cette trace
                F_cp = appui.etape("F_{cp}").valeur  # MPa
                K_Zcp = appui.etape("K_{Zcp}").valeur
                with st.expander("Voir plus:", width=650):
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

if "compression_oblique" in ONGLETS:
    with ONGLETS["compression_oblique"]:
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
                longueur_de_la_piece = iu.champ(
                    "Longueur de la pièce principale, $L$ ({unite})",
                    "longueur",
                    key="cob_L",
                    min_value=1.0,
                    placeholder="Requis",
                    help="Longueur réelle de la pièce entaillée, utilisée pour $K_{Zc}$ (6.5.5.2.4)",
                    icon=":material/straighten:",
                )
                # Pas de symbole dans la norme pour la profondeur de l'entaille (règle de la PR #87)
                profondeur_de_l_entaille = iu.champ(
                    "Profondeur totale de l'entaille ({unite})",
                    "dimension",
                    key="cob_profondeur",
                    min_value=1.0,
                    placeholder="Requis",
                    help="""Somme des hauteurs des surfaces qui portent, mesurées perpendiculairement
                    au fil de la pièce principale (embrèvement double : les deux surfaces). Sert à la
                    surface de $P_r$.""",
                    icon=":material/height:",
                )
                longueur_d_appui = iu.champ(
                    "Longueur d'appui, $L_b$ ({unite})",
                    "dimension",
                    key="cob_L_b",
                    min_value=1.0,
                    placeholder="Requis",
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
                    placeholder="Requis",
                    help="""Angle entre la pièce secondaire (direction de la charge) et le fil de la
                    pièce principale : plus de 0° et au plus 90° (90° : compression perpendiculaire,
                    $N_r = Q_r$).""",
                )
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
                if None in (longueur_de_la_piece, profondeur_de_l_entaille, longueur_d_appui, theta):
                    st.info(
                        "Spécifiez $L$, la profondeur de l'entaille, $L_b$ et $\\theta$ pour calculer "
                        "$N_r$",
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
                            profondeur_de_l_entaille=profondeur_de_l_entaille, L_b=longueur_d_appui,
                            theta=theta, f_c=compute_resistance[2], f_cp=compute_resistance[3],
                            # K_H du tableau 6.12 (compression parallèle), voir plus haut
                            K_D=kd, K_H=kh_oblique, K_Sc=ksc, K_Scp=kscp, K_T=kt,
                            loin_de_l_extremite=loin_de_l_extremite,
                            hors_fortes_contraintes_de_flexion=hors_fortes_contraintes,
                            piece_principale_de_plusieurs_plis=built_up > 1,
                            charge_axiale=charge_axiale,
                            source_resistances=SOURCE, source_K_D=SOURCE_KD,
                        )
                    except ValueError as error:
                        # Ex. entaille aussi profonde que la pièce, θ = 0° : aucun calcul, jamais
                        # de valeur devinée
                        st.error(str(error), width=650, icon=":material/error:")
                    else:
                        NOTE[NOM_COMPRESSION_OBLIQUE] = oblique
                        afficher_resistance_et_verification(oblique, "N_r")

            if oblique is not None:
                with st.expander("Voir plus:", width=650):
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
        with st.container(horizontal_alignment="center"):
            afficher_figures(NOM_COMPRESSION_OBLIQUE)

if "traction" in ONGLETS:
    with ONGLETS["traction"]:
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
                    ) or 0.0
                    reduction_de_d = iu.champ(
                        "Réduction de la hauteur $d$ ({unite})",
                        "dimension",
                        key="trac_reduction_d",
                        min_value=0.0,
                        placeholder="0",
                        help=f"Partie retirée de d = {iu.texte(depth, 'dimension')}.",
                        icon=":material/height:",
                    ) or 0.0

            with col2:
                tf = iu.champ(
                    "$T_f: ({unite})$",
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
                with st.expander("Voir plus:", width=650):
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
            afficher_figures("Traction parallèle au fil (6.5.8)")

# Flexion et charge axiale combinées (6.5.9, issue #124). Même nom dans NOTE, que l'équation soit celle
# de 6.5.9 ou celle de l'annexe A.6.5.9 (une seule ligne dans le résumé, comme la compression parallèle).
NOM_FLEXION_ET_CHARGE_AXIALE = "Flexion et charge axiale combinées (6.5.9)"
NOM_TRACTION = "Traction parallèle au fil (6.5.8)"
COMPRESSION_ET_FLEXION, TRACTION_ET_FLEXION = "Compression", "Traction"

if "flexion_et_charge_axiale" in ONGLETS:
    with ONGLETS["flexion_et_charge_axiale"]:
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
                manquants.append("les onglets Moment de flexion et " + onglet_axial + " (non offerts)")
            else:
                if r_flexion is None or r_flexion.verification is None:
                    manquants.append("$M_f$ et $M_r$ (onglet Moment de flexion)")
                if r_axiale is None or r_axiale.verification is None:
                    manquants.append(
                        f"${symboles_axiaux[0]}$ et ${symboles_axiaux[1]}$ (onglet {onglet_axial})"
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
                with st.expander("Voir plus:", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in flexion_et_axiale.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )
        with st.container(horizontal_alignment="center"):
            afficher_figures(NOM_FLEXION_ET_CHARGE_AXIALE)


# Clous et pointes, résistance latérale (12.9.3). Premier onglet conçu selon le principe de l'application
# proactive (CLAUDE.md, section « Rapidité ») : dès l'ouverture, un assemblage cloué courant est déjà
# calculé avec des valeurs par défaut sensées (2 éléments, chacun d'un pli de la pièce, clou de 3 po,
# 4 clous, même bois que la pièce) ; l'utilisateur n'ajuste que ce qui diffère (ex. le nombre de clous).
# Dès que N_f est entrée, Datum propose le nombre de clous requis (datum-retours #36).
NOM_CLOUS = "Clous : résistance latérale (12.9.3)"
# Clou proposé par défaut : clou ordinaire en fil d'acier de 3 po (calibre 9, tableau A.21), courant
# pour assembler deux pièces de 38 mm (pénétration d'environ 38 mm dans la 2e pièce, plus que 5 d_F)
CLOU_PAR_DEFAUT = ("calibre 9", "3")
# Nombre de clous affiché tant que N_f et le nombre de clous sont vides (rien à dimensionner)
NOMBRE_DE_CLOUS_PAR_DEFAUT = 4
CATEGORIES_D_ESSENCES_DES_CLOUS = art_12_9_2.CATEGORIES_D_ESSENCES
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
        # Colonne du tableau 12.25 et bois vert à la fabrication : ils suivent la pièce de « Matériaux »
        # (groupe d'essences, « vert ») tant que l'utilisateur ne les a pas changés à la main (même
        # principe que le titre de la note). Sinon, un changement d'essence garderait l'ancienne colonne
        # (ex. 16 d_F au lieu de 20 d_F pour le sapin de Douglas : non conservateur).
        for cle, propose_par_la_piece in (
            ("clous_categorie_d_essences", art_12_9_2.categorie_d_essences_par_defaut(specie[SPECIE])),
            ("clous_vert", DIMENSIONS.vert),
        ):
            if st.session_state.get(cle) in (None, st.session_state.get(f"{cle}_defaut")):
                st.session_state[cle] = propose_par_la_piece
            st.session_state[f"{cle}_defaut"] = propose_par_la_piece
        # Épaisseur proposée de chaque élément : un pli de la pièce choisie dans « Matériaux » (mm)
        EPAISSEUR_PAR_DEFAUT = width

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
                noms_des_epaisseurs = (
                    [("clous_t_tete", "côté tête"), ("clous_t_central", "central"), ("clous_t_pointe", "côté pointe")]
                    if TROIS else [("clous_t_tete", "côté tête"), ("clous_t_principal", "principal (côté pointe)")]
                )
                epaisseurs = []
                EPAISSEUR_INVALIDE = False
                for colonne, (cle, nom) in zip(st.columns(len(noms_des_epaisseurs)), noms_des_epaisseurs):
                    epaisseur = iu.champ(
                        f"Élément {nom} ({{unite}})", "dimension", key=cle, conteneur=colonne, min_value=0.0,
                        placeholder=iu.texte(EPAISSEUR_PAR_DEFAUT, "dimension"),
                        help="Épaisseur de l'élément, dans le sens du clou. Vide : un pli de la pièce "
                        "(« Matériaux »).",
                    )
                    if not str(st.session_state.get(cle, "")).strip():
                        # Champ vide : un pli de la pièce (la valeur proposée, écrite en gris dans le champ)
                        epaisseur = EPAISSEUR_PAR_DEFAUT
                    elif not epaisseur:
                        # Texte illisible, hors des bornes ou 0 : message sous le champ (iu.champ) et aucun
                        # calcul (jamais l'épaisseur par défaut à la place d'une valeur entrée)
                        EPAISSEUR_INVALIDE = True
                    epaisseurs.append(epaisseur)

                # Face clouée et chevauchement : la disposition des clous est proposée selon la largeur de
                # la face (vide : d de la pièce) ; la longueur de chevauchement, si elle est entrée, vérifie
                # que les n_F clous y entrent (12.9.2.1, tableau 12.25)
                c1, c2 = st.columns(2)
                largeur_de_la_face = iu.champ(
                    "Largeur de la face ({unite})", "dimension", key="clous_largeur_de_la_face", conteneur=c1,
                    min_value=0.0, placeholder=iu.texte(depth, "dimension"),
                    help="Largeur de la face clouée, perpendiculaire au fil (la plus petite des éléments). "
                    "Vide : d de la pièce (« Matériaux »).",
                )
                if not str(st.session_state.get("clous_largeur_de_la_face", "")).strip():
                    largeur_de_la_face = depth
                elif not largeur_de_la_face:
                    EPAISSEUR_INVALIDE = True  # texte illisible : aucun calcul (comme une épaisseur)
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

                # --- 4. Conditions moins courantes, repliées : bois vert, espacements et coefficients J
                with st.expander("Conditions de clouage", icon=":material/tune:"):
                    vert_a_la_fabrication = st.checkbox(
                        "Bois vert à la fabrication de l'assemblage (> 19 %)",
                        key="clous_vert",  # proposé : bois vert si la pièce est entrée « vert » (plus haut)
                        help="Tableau 12.1 (K_SF). Le milieu humide est celui des « Coefficients de "
                        "correction ».",
                    )
                    categorie_d_essences = st.segmented_control(
                        "Espacements (tableau 12.25)",
                        options=CATEGORIES_D_ESSENCES_DES_CLOUS,
                        key="clous_categorie_d_essences",
                        help="Colonne du tableau 12.25, selon la densité du bois. Essences nordiques : la "
                        "1re colonne est proposée, la plus prudente (le thuya géant peut en faire partie).",
                    ) or art_12_9_2.categorie_d_essences_par_defaut(specie[SPECIE])
                    fil_de_bout = st.checkbox("Clouage en fil de bout ($J_E$ = 0.67)", key="clous_fil_de_bout")
                    biais = st.checkbox(
                        "Clouage en biais ($J_A$ = 0.83)", key="clous_biais",
                        help="Clous amorcés au tiers environ de leur longueur depuis l'extrémité d'un élément "
                        "et enfoncés à un angle de 30° environ par rapport au fil (12.9.3.1).",
                    )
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
                art_12_2.CHARGES_LATERALES, bois_vert_a_la_fabrication=vert_a_la_fabrication, milieu_humide=wet
            )
            entrees_des_clous = dict(
                nombre_d_elements=nombre_d_elements,
                epaisseur_de_l_element_cote_tete=epaisseurs[0],
                epaisseur_de_l_element_principal=epaisseurs[1],
                epaisseur_de_l_element_cote_pointe=epaisseurs[2] if TROIS else None,
                # G du tableau A.11, selon le groupe d'essences de la pièce (E en MPa pour le MSR et le MEL)
                G=tableau_A_11.G(specie[SPECIE], compute_resistance[5]),
                categorie_d_essences=categorie_d_essences,
                K_D=K_D_DE_LA_PIECE,
                K_SF=K_SF_clous,
                clouage_en_fil_de_bout=fil_de_bout,
                clouage_en_biais=biais,
                clous_rivetes=rivetes and not TROIS,
                diaphragme_ou_mur_de_refend=diaphragme,
                N_f=N_f_clous,
                source_K_D=SOURCE_KD,
                largeur_de_la_face=largeur_de_la_face,
                longueur_de_chevauchement=longueur_de_chevauchement,
            )
            # Nombre de clous entré par l'utilisateur, lu avant la création de son champ (plus bas). Vide :
            # le plus petit nombre tel que N_f <= N_r, ou NOMBRE_DE_CLOUS_PAR_DEFAUT sans charge N_f.
            n_F_entre = st.session_state.get("clous_n_F_entre")
            NOMBRE_A_PROPOSER = n_F_entre is None and bool(N_f_clous)
            n_F_entre_ou_par_defaut = n_F_entre or NOMBRE_DE_CLOUS_PAR_DEFAUT

            def verifier_le_clou(clou):
                """Trace d'un clou choisi, avec le nombre de clous entré ou proposé (ValueError : refusé)."""
                if NOMBRE_A_PROPOSER:
                    return art_12_9_3.verifier_avec_le_nombre_requis(clou, **entrees_des_clous)
                return art_12_9_3.verifier_resistance_laterale(clou, n_F=n_F_entre_ou_par_defaut, **entrees_des_clous)

            if not A_LA_MAIN:
                # Clou proposé : le clou de 3 po s'il convient, sinon le premier qui convient (None : aucun).
                # Une épaisseur entrée illisible : rien n'est calculé, ni clou proposé ni N_r.
                # Nombre de clous proposé aussi : un autre clou est proposé si les clous n'entrent pas.
                if EPAISSEUR_INVALIDE:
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
                             else "Proposé" if EPAISSEUR_INVALIDE else "Proposé : aucun clou ne convient")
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
                        if treated:
                            # 12.2.1.7.3 : pas de K_T pour les assemblages ; les éléments traités par
                            # ignifugation ou avec un produit qui réduit la résistance demandent des essais
                            # (avertissement visible sans refuser le calcul : décision de Gabriel, PR #190)
                            st.warning(
                                "Bois traité : 12.2.1.7.3 ne donne pas de $K_T$ pour les assemblages. Si le "
                                "traitement est ignifuge ou réduit la résistance, la résistance doit venir "
                                "d'essais documentés (4.3.2) : la $N_r$ affichée ne s'applique pas.",
                                icon=":material/warning:",
                            )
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
                        mode = next(
                            e.article.split()[-1] for e in clous_verifies.etapes
                            if e.description.startswith("Mode de rupture") and e.valeur == n_u_clous
                        )
                        st.caption(
                            f"Mode de rupture qui gouverne : {mode} (12.9.3.2). "
                            f"$K_D = {cs(K_D_DE_LA_PIECE)}$, $K_{{SF}} = {cs(K_SF_clous)}$."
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
                afficher_figures(NOM_CLOUS)
                apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
                svg_des_modes = modes_de_rupture_des_clous(clous_verifies, accent=apparence.accent)
                with st.container(width=550):
                    st.caption("Modes de rupture de 12.9.3.2 : celui qui gouverne est encadré (rotules "
                               "plastiques en points, bois écrasé en gris).")
                st.image(svg_des_modes, width=round(440 / 360 * largeur_de_la_vue(svg_des_modes) * 0.8))
                with st.expander("Voir plus:", width=650):
                    # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF)
                    for etape in clous_verifies.etapes:
                        st.markdown(
                            f"{etape.article} {etape.description} : "
                            f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                        )
                    for note in clous_verifies.notes:
                        st.caption(note)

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
    # Clous (12.9.3) : charge pondérée sur l'assemblage N_f (symbole de 12.4.4.2, choix de Gabriel du
    # 17 déc. 2026) comparée à N_r ; symboles de verifier_resistance_laterale()
    (NOM_CLOUS, "clous",
     VerificationPrevue("Résistance latérale des clous et des pointes", "12.9.3", "N_f", "N_r", "kN", "force")),
]
# Onglet de chaque vérification (accès du compte, avertissement « en test », commentaire de l'onglet)
FONCTION_DE_LA_VERIFICATION = {nom: onglet for nom, onglet, _ in VERIFICATIONS_DE_LA_PAGE}
# Vérifications offertes au compte (onglet offert, acces.py) : les autres sont absentes du résumé
# (décision de l'utilisateur, datum-retours #22)
OFFERTES = [(nom, prevue) for nom, onglet, prevue in VERIFICATIONS_DE_LA_PAGE if onglet in ONGLETS]
# Seulement les vérifications faites (charge pondérée entrée) : pas de page inutile dans la note
FAITES = {nom: r for nom, r in NOTE.items() if r.verification is not None}
# Statut affiché dans le tableau « Résumé » (couleurs de Streamlit) ; les deux derniers en gris : la
# vérification n'est pas faite
STATUT_AFFICHE = {
    CONFORME: ":green[✔ Conforme]",
    NON_CONFORME: ":red[✖ Non conforme]",
    CHARGE_MANQUANTE: ":gray[Charge manquante]",
    NON_CALCULE: ":gray[Non calculé]",
}
if acces.permis("note_pdf") and OFFERTES:
    # Résumé de toutes les vérifications offertes (issue #85, simplifié par datum-retours #22) : mêmes
    # lignes et mêmes valeurs que la page résumé de la note PDF. Colonnes : article, charge et
    # résistance pondérées en métrique seulement (même avec la bascule en impérial), ratio et statut.
    # La vérification qui gouverne (ratio le plus élevé) est en gras.
    st.divider()
    st.subheader("Résumé", anchor=False)
    # Cellulaire : le tableau a 5 colonnes de mots qui ne se coupent pas (ex. « Conforme »,
    # « Résistance ») ; avec la police et les marges par défaut, il dépasse l'écran (environ 400 px pour
    # 360 px) et la colonne Statut est coupée. Sur un petit écran seulement, texte et marges plus petits.
    st.html(
        """<style>
        @media (max-width: 640px) {
            .st-key-tableau_du_resume table { font-size: 0.8rem; }
            .st-key-tableau_du_resume :is(th, td) { padding: 0.25rem 0.3rem; }
        }
        </style>"""
    )
    with st.container(horizontal_alignment="center", key="tableau_du_resume"):
        # NOTE.get(nom) : None si la vérification n'est pas calculée (« Non calculé »)
        lignes = resume_des_verifications_offertes([("", prevue, NOTE.get(nom)) for nom, prevue in OFFERTES])
        tableau = [
            "| Article | Charge pondérée | Résistance pondérée | Ratio | Statut |",
            "|---|---|---|--:|---|",
        ]
        for ligne in lignes:
            l = formater_ligne_du_resume(ligne)  # textes en métrique, « — » si la valeur manque
            gras = "**" if l["gouverne"] else ""
            cellules = [
                l["article"],
                # « symbole = valeur », ou « — » seul si la valeur n'est pas connue
                # Sans symbole (équation d'interaction de 6.5.9, sans unité) : la valeur seule
                l["charge"] if l["charge"] == "—" or not l["symbole_charge"]
                else f"${l['symbole_charge']}$ = {l['charge']}",
                l["resistance"] if l["resistance"] == "—" or not l["symbole_resistance"]
                else f"${l['symbole_resistance']}$ = {l['resistance']}",
                l["ratio"],
                STATUT_AFFICHE[l["statut"]],
            ]
            tableau.append("| " + " | ".join(f"{gras}{c}{gras}" for c in cellules) + " |")
        st.markdown("\n".join(tableau), width=900)
        st.caption("En gras : la vérification qui gouverne (ratio le plus élevé).", width=900)

# Une boîte de commentaires par onglet (datum-retours #21, décision de l'utilisateur : un par onglet,
# ex. un seul pour le cisaillement, même avec l'entaille). Elle est ajoutée à la fin de chaque onglet qui
# a au moins une vérification. Le commentaire est une donnée de la note, pas du calcul : il n'entre pas
# dans la trace (Resultat).
COMMENTAIRE_DE_L_ONGLET = {}
if acces.permis("note_pdf"):
    for onglet in dict.fromkeys(FONCTION_DE_LA_VERIFICATION.values()):  # onglets, sans doublon, en ordre
        if onglet in ONGLETS:
            with ONGLETS[onglet], st.container(horizontal_alignment="center"):
                COMMENTAIRE_DE_L_ONGLET[onglet] = st.text_area(
                    "Commentaires pour la note",
                    key=f"note_commentaire_{onglet}",
                    width=650,
                    help="Facultatif. Imprimé à la fin de la page de cette vérification dans la note "
                    "de calcul, sous le titre « Commentaires ».",
                )

if EN_TETE_DE_LA_NOTE is not None:
    # Champs de l'en-tête, affichés en haut de la page (place réservée avant « Matériaux »,
    # datum-retours #21). Toujours créés, même avant le premier calcul : ils se remplissent en premier.
    # Une rangée de 2 colonnes par paire de champs : sur un cellulaire, les colonnes s'empilent et
    # les champs restent dans l'ordre de lecture (Client, Projet, Adresse, Dossier…).
    with EN_TETE_DE_LA_NOTE:
        col1, col2 = st.columns(2)
        client = col1.text_input("Client", key="note_client")
        projet = col2.text_input("Projet", key="note_projet")
        col1, col2 = st.columns(2)
        adresse = col1.text_input("Adresse du projet", key="note_adresse")
        dossier = col2.text_input("Numéro de dossier", key="note_dossier")
        # Liste des ingénieurs du compte ; un autre nom peut être tapé (datum-retours #6)
        INGENIEURS = config.ingenieurs_du_compte(st.session_state.get("compte", ""))
        OIQ_PAR_NOM = dict(INGENIEURS)
        col1, col2 = st.columns(2)
        ingenieur = col1.selectbox(
            "Ingénieur",
            options=[nom for nom, _ in INGENIEURS],
            index=None,
            accept_new_options=True,
            placeholder="Choisir ou taper un nom",
            key="note_ingenieur",
        )
        oiq = col2.text_input(
            "Numéro OIQ",
            value=OIQ_PAR_NOM.get(ingenieur, ""),
            key=f"note_oiq_{ingenieur}",  # se remplit quand l'ingénieur change
        )
        col1, col2 = st.columns(2)
        date = col1.date_input("Date", value=datetime.date.today(), format="YYYY-MM-DD")
        # Titre par défaut : la pièce calculée, ex. « 2x6 », « 3-2x6 » ou « 38x235 mm » (datum-retours #7
        # et #20), tiré de la boîte « Pièce ». Il suit la pièce choisie, sauf s'il a été modifié à la main.
        titre_par_defaut = DIMENSIONS.nom_court()
        if st.session_state.get("note_titre") in (None, st.session_state.get("note_titre_defaut")):
            st.session_state["note_titre"] = titre_par_defaut
        st.session_state["note_titre_defaut"] = titre_par_defaut
        titre = col2.text_input(
            "Titre",
            key="note_titre",
            help="Titre de chaque page ; aussi dans le nom du fichier PDF",
        )

if acces.permis("note_pdf"):
    st.divider()
    st.subheader("Note de calcul (PDF)", anchor=False)
    with st.container(horizontal_alignment="center"):
        if not FAITES:
            st.info(
                "Entrez la charge pondérée d'au moins une vérification pour produire la note de "
                "calcul.",
                width=650,
                icon=":material/info:",
            )
        else:
            with st.container(width=650):
                # Commentaires généraux : restent en bas, près du bouton (datum-retours #21)
                commentaires = st.text_area(
                    "Commentaires généraux",
                    help="En bas à gauche de la première page, à côté de la vérification et du sceau",
                    key="note_commentaires_generaux",
                )
            with st.container(width=650):
                acces.avertir_si_en_test("note_pdf")
                st.markdown("Vérifications à inclure :")
                choix = [nom for nom in FAITES if st.checkbox(nom, value=True, key=f"note_{nom}")]
                if choix:
                    # Commentaire de chaque onglet sur la page de sa première vérification incluse
                    # (datum-retours #21) : un onglet à deux vérifications (ex. cisaillement et
                    # entaille) n'imprime pas son commentaire deux fois.
                    resultats_de_la_note = []
                    onglets_deja_commentes = set()
                    for nom in choix:
                        onglet = FONCTION_DE_LA_VERIFICATION[nom]
                        commentaire = (
                            "" if onglet in onglets_deja_commentes else COMMENTAIRE_DE_L_ONGLET.get(onglet, "")
                        )
                        onglets_deja_commentes.add(onglet)
                        resultats_de_la_note.append((titre, FAITES[nom], acces.en_test(onglet), commentaire))
                    # Page résumé de la note (datum-retours #22) : mêmes lignes que le tableau « Résumé »
                    # (vérifications offertes, « Charge manquante », « Non calculé »), sauf une
                    # vérification faite mais décochée ci-dessus : elle n'est pas dans la note, donc
                    # pas dans son résumé non plus.
                    resume_de_la_note = [
                        (titre, prevue, NOTE.get(nom))
                        for nom, prevue in OFFERTES
                        if nom not in FAITES or nom in choix
                    ]
                    pdf = produire_pdf(
                        resultats_de_la_note,
                        EnTete(client, projet, adresse, dossier, str(date), ingenieur or "", oiq),
                        # Apparence du compte, sans options pour la changer (datum-retours #8)
                        config.apparence_du_compte(st.session_state.get("compte", "")),
                        commentaires,
                        verifications_offertes=resume_de_la_note,
                    )
                    st.download_button(
                        "Télécharger la note de calcul (PDF)",
                        data=pdf,
                        file_name=nom_du_pdf(titre, str(date), dossier),  # AAAAMMJJ_dossier_titre.pdf
                        mime="application/pdf",
                        icon=":material/download:",
                        type="primary",
                    )
