"""
Page Streamlit : résistance au feu d'une pièce en bois de sciage (CSA O86:19, annexe B informative, p. 344 à 351).

Page à part, parce que l'annexe B n'est pas dans le chapitre 6 du bois de sciage (demande de Gabriel, 1er janv. 2027),
avec le même parcours guidé que les autres outils (interface_parcours.py) : l'élément (poutre, poteau ou traction), la
pièce, l'exposition, puis les faces exposées et la charge.

La pièce a les mêmes champs que celle de la page Bois de sciage (interface_piece.py), mais ses propres entrées. Un bouton
reprend la pièce de cette page en un clic. Les trois éléments partagent la pièce et l'exposition ; les faces exposées
changent d'un élément à l'autre (une poutre est protégée sur le dessus par son plancher), donc elles sont à la dernière
étape, qui s'ouvre à chaque changement d'élément.

Aucune logique de calcul ici : le moteur (moteur/) fait tout.
"""

# IMPORTS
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
    avec_les_symboles,
    champ_garde,
    valeur_de_l_etape,
)
from interface_piece import (
    K_S_K_T_K_H,
    champ_de_K_e,
    choisir,
    choisir_les_degres_de_retenue,
    etape_de_la_piece,
    milieu_humide_traite_incise,
    source_du_K_e,
)
from moteur.commun.figures import largeur_de_la_vue, section_au_feu
from moteur.commun.piece import lire_piece
from moteur.commun.resume import VerificationPrevue
from moteur.normes.csa_o86_19.annexe_B_resistance_au_feu_des_elements_en_bois_de_grande_section_transversale import (  # noqa: E501
    art_B_3_coefficients_influant_sur_la_resistance as art_B_3,
    art_B_6_resistance_de_la_section_effective as art_B_6,
)
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage import art_6_4_coefficients_de_correction as art_6_4
from moteur.normes.csa_o86_19.ch_6_bois_de_sciage.art_6_3_resistances_prevues_et_modules_d_elasticite import (  # noqa: E501
    source_de_f_v,
    tableau_des_resistances,
)

# CODE
POUTRE, POTEAU, TIRANT = "feu_poutre", "feu_poteau", "feu_tirant"
# Éléments : identifiant -> (nom, article de l'icône). Mêmes icônes que les calculs du chapitre 6.
ELEMENTS = {
    POUTRE: ("Poutre", "6.5.3"),
    POTEAU: ("Poteau", "6.5.5"),
    TIRANT: ("Traction", "6.5.8"),
}
# Faces exposées par défaut : (faces latérales, faces parmi le dessus et le dessous). Poutre : dessus protégé par le
# plancher (note de B.6.1, p. 350).
FACES_PAR_DEFAUT = {POUTRE: (2, 1), POTEAU: (2, 2), TIRANT: (2, 2)}
# Plus petite pièce carrée qui donne un résultat pour les trois éléments après 60 min de feu (184 mm >= 180 mm, B.6.2) :
# un résultat dès l'ouverture, alors que la pièce par défaut de la page Bois de sciage (2-2x6) est trop mince.
PIECE_PAR_DEFAUT = "8x8"
DUREE_PAR_DEFAUT = 60  # min
LONGUEUR_PAR_DEFAUT = 3000.0  # mm, poteau courant
NOM_FLEXION = "Résistance au feu, flexion (B.6.3)"
NOM_CISAILLEMENT = "Résistance au feu, cisaillement (B.6.3)"
NOM_COMPRESSION = "Résistance au feu, compression parallèle au fil (B.6.3)"
NOM_TRACTION = "Résistance au feu, traction parallèle au fil (B.6.3)"
# La charge spécifiée n'a pas de symbole dans la norme (B.7) : symbole vide
VERIFICATIONS = [
    (NOM_FLEXION, POUTRE,
     VerificationPrevue("Résistance au feu : flexion", "B.6.3", "", "M_r", "kN·m", "moment", "flexion")),
    (NOM_CISAILLEMENT, POUTRE,
     VerificationPrevue("Résistance au feu : cisaillement", "B.6.3", "", "V_r", "kN", "force", "cisaillement")),
    (NOM_COMPRESSION, POTEAU,
     VerificationPrevue("Résistance au feu : compression", "B.6.3", "", "P_r", "kN", "force", "compression")),
    (NOM_TRACTION, TIRANT,
     VerificationPrevue("Résistance au feu : traction", "B.6.3", "", "T_r", "kN", "force", "traction")),
]
AIDE_DE_LA_CHARGE = "Charges spécifiées dues à la gravité (D + L), **non pondérées** (B.1.4 et B.7)."


# --- pièce de la page Bois de sciage, reprise en un clic ---
def entrees_du_bois_de_sciage() -> dict:
    """
    Entrées de la page Bois de sciage à reprendre : pièce, matériau, milieu et traitement, longueur et K_e du poteau. Les
    entraxes des appuis latéraux ne sont pas repris : un appui intermédiaire ne compte que s'il résiste au feu autant que
    le poteau (B.3.7).

    Returns:
        dict: Clé du champ de cette page -> valeur ; vide si la page Bois de sciage n'a pas été ouverte ou si sa pièce ne
            se calcule pas au feu (plusieurs plis, B.1.5) ou est illisible.
    """
    connues = memoire_des_entrees.entrees_connues(st.session_state)
    try:
        if lire_piece(connues.get("piece") or "").nombre_de_plis > 1:
            return {}
    except ValueError:
        return {}
    reprises = {
        f"feu_{cle}": valeur for cle, valeur in connues.items()
        if cle == "piece" or cle.startswith("materiau_")
        or cle in ("coef_milieu_humide", "coef_bois_traite", "coef_bois_incise")
    }
    # Copies des champs pas toujours affichés (champ_garde()) : ex. charges appliquées sur la grande face
    reprises |= {
        cle.replace("_materiau_garde_", "_feu_garde_feu_", 1): valeur
        for cle, valeur in connues.items() if cle.startswith("_materiau_garde_")
    }
    if str(connues.get("cpa_L") or "").strip():
        # Avec sa valeur métrique : « 8 » entré en pieds n'est jamais relu en mètres
        for source, cible in zip(iu.cles_d_un_champ("cpa_L"), iu.cles_d_un_champ("feu_L")):
            if source in connues:
                reprises[cible] = connues[source]
    for axe in ("b", "d"):
        for nom in (f"degre_selon_{axe}", f"K_e_selon_{axe}"):
            if f"cpa_{nom}" in connues:
                reprises[f"feu_{nom}"] = connues[f"cpa_{nom}"]
    return reprises


def reprendre_le_bois_de_sciage(reprises: dict) -> None:
    """Rappel (on_click) : met les entrées de la page Bois de sciage dans les champs de celle-ci."""
    en_attente = st.session_state.get(memoire_des_entrees.CLE_EN_ATTENTE, {})
    for cle, valeur in reprises.items():
        st.session_state[cle] = valeur
        en_attente.pop(cle, None)  # entrée du navigateur pas encore remise : elle effacerait la reprise


# ---- en-tête ----
config.configurer_page("Résistance au feu")
if not acces.permis("feu"):  # page ouverte par son adresse, sans accès
    st.info("Aucune vérification n'est encore offerte à ce compte.", icon=":material/info:")
    st.stop()
config.choisir_edition()  # une seule pour l'instant : CSA O86:19 (issue #72)
iu.choisir_systemes(bouton_sur_cellulaire=False)  # il est dans la barre du résultat (interface_parcours.py)
st.header(
    "Résistance au feu", anchor=False,
    help="Annexe B (informative) de CSA O86:19, éléments en bois de grande section transversale.",
)

OFFERTS = list(ELEMENTS)
NOMS = {cle: nom for cle, (nom, _) in ELEMENTS.items()}
parcours.commencer(OFFERTS, parcours.PAGE_FEU)
ETAPES_A_GAUCHE, RESULTAT_A_DROITE = parcours.colonnes()
parcours.grille_des_calculs(
    {"Bois de sciage au feu (annexe B)": OFFERTS}, ELEMENTS, ETAPES_A_GAUCHE, titre="Quel élément est exposé au feu ?"
)
CHOISI = parcours.calcul_choisi()
# Élément déjà ouvert : ses faces exposées ont été vues (voir verifier()). Gardé dans le navigateur comme les champs ; la clé
# existe toujours, sinon elle ne serait pas remise après un rafraîchissement (memoire_des_entrees.separer()).
for cle in OFFERTS:
    st.session_state.setdefault(f"{cle}_deja_vu", False)
    if cle == CHOISI:
        st.session_state[f"{cle}_deja_vu"] = True

# --- étape Pièce ---
PIECE = etape_de_la_piece(ETAPES_A_GAUCHE, prefixe="feu_", piece_par_defaut=PIECE_PAR_DEFAUT)
REPRISES = entrees_du_bois_de_sciage()
if REPRISES and any(cle in st.session_state and st.session_state[cle] != valeur for cle, valeur in REPRISES.items()):
    PIECE.haut.button(  # en haut de l'étape : avant de ressaisir la pièce
        f"Reprendre la pièce de la page Bois de sciage ({REPRISES['feu_piece']})",
        key="bouton_feu_reprendre", icon=":material/park:", on_click=reprendre_le_bois_de_sciage, args=(REPRISES,),
        help="""Pièce, essence, classe, milieu et traitement, avec la longueur et $K_e$ de la compression parallèle. Les
        appuis latéraux ne sont pas repris (B.3.6 et B.3.7).""",
    )
PLACES_DU_REFUS = [PIECE.etape.corps.container()]
PIECE.etape.boutons()
width, depth = PIECE.dimensions.largeur_d_un_pli, PIECE.dimensions.d  # mm
CATEGORIE, RESISTANCES = PIECE.categorie, PIECE.resistances
SOURCE, SOURCE_F_V = tableau_des_resistances(CATEGORIE), source_de_f_v(CATEGORIE, PIECE.essence)

# --- étape Exposition : durée du feu, milieu et traitement ---
ETAPE_EXPOSITION = parcours.Etape(parcours.CONDITIONS, "Combien de temps et dans quel milieu ?", ETAPES_A_GAUCHE)
with ETAPE_EXPOSITION.corps.container(horizontal_alignment="center"):
    DUREE = st.number_input(
        "Durée d'exposition au feu, $t$ (min)", min_value=1, max_value=240, value=DUREE_PAR_DEFAUT, step=15,
        key="feu_duree", width=550,
    )
    HUMIDE, TRAITE, INCISE = milieu_humide_traite_incise(*st.columns(2, width=550), prefixe="feu_")
    st.caption(
        f"Au feu (B.3) : $\\phi = {art_B_3.phi():.1f}$, $K_D = {art_B_3.K_D():.2f}$, $K_H = {art_B_3.K_H():.1f}$ et "
        f"$K_{{fi}} = {art_B_3.K_fi(art_B_3.BOIS_ET_PLATELAGE):.1f}$, peu importe la durée de la charge.",
        width=550,
    )
PLACES_DU_REFUS.append(ETAPE_EXPOSITION.corps.container())
ETAPE_EXPOSITION.resumer(" · ".join([
    f"{DUREE} min", "milieu humide" if HUMIDE else "milieu sec",
    "traité et incisé" if INCISE else "traité" if TRAITE else "non traité",
]))
ETAPE_EXPOSITION.boutons()
# K_S et K_T de la pièce ; K_H est celui du feu (B.3.4), donc aucun cas de système ici
CHOIX_6_4 = dict(
    milieu_humide=HUMIDE, traite=TRAITE, incise=INCISE, face_etroite=min(width, depth), cas=None, msr=False
)

# --- étape Faces et charge : un conteneur par élément, celui de la grille est affiché ---
ETAPE_DONNEES = parcours.Etape(parcours.DONNEES, "Faces exposées et charge", ETAPES_A_GAUCHE)
PLACES_DU_REFUS.append(ETAPE_DONNEES.corps.container())
ONGLETS = parcours.onglets(ETAPE_DONNEES.corps, OFFERTS, NOMS)
NOTE = {}  # traces du moteur, pour le résumé et la note PDF
FIGURES = []  # figure de l'élément choisi : (SVG, largeur en pixels)
RAISONS = {}  # élément -> pourquoi il n'est pas calculé
FACES_CHOISIES = {}  # élément -> faces_exposees()
ALERTES = []  # avertissements de l'élément choisi, rappelés avec le résultat


def faces_exposees(element: str) -> tuple[int, int]:
    """
    Faces exposées d'un élément. Une clé par élément : chacun a ses faces par défaut et retrouve celles qui étaient
    choisies quand on y revient.

    Returns:
        tuple[int, int]: Faces latérales exposées, puis faces exposées parmi le dessus et le dessous.
    """
    nom = element.removeprefix("feu_")
    laterales, dessus_dessous = FACES_PAR_DEFAUT[element]
    return (
        champ_garde(
            st.radio, "Faces latérales exposées (de part et d'autre de $b$)", key=f"feu_faces_laterales_{nom}",
            defaut=laterales, options=(0, 1, 2), horizontal=True, width=550,
        ),
        champ_garde(
            st.radio, "Dessus et dessous exposés (de part et d'autre de $d$)", key=f"feu_faces_dessus_dessous_{nom}",
            defaut=dessus_dessous, options=(0, 1, 2), horizontal=True, width=550,
            help="""1 : ex. dessous exposé et dessus protégé par un plancher. Une face est protégée
            seulement si elle l'est pendant toute la durée d'exposition (note de B.6.1).""",
        ),
    )


def raison_du_refus(faces: tuple[int, int]) -> tuple[str, str | None]:
    """
    Pourquoi la pièce ne se calcule pas au feu avec ces faces exposées.

    Returns:
        tuple[str, str | None]: La raison (« » : la pièce se calcule) et la plus petite pièce à proposer, s'il y en a une.
    """
    if PIECE.dimensions.nombre_de_plis > 1:
        return (
            "Élément composé de plusieurs plis : peut ne pas être visé par l'annexe B (B.1.5, p. 345). "
            "Les plis peuvent se séparer pendant le feu. Calcul non offert.", None
        )
    if faces == (0, 0):
        return "Choisissez au moins une face exposée au feu.", None
    exposition = (DUREE, *faces)
    if art_B_6.section_initiale_suffisante(art_B_3.BOIS_ET_PLATELAGE, width, depth, *exposition):
        return "", None
    # Pièce trop mince : dire ce qu'il faudrait et le proposer en un clic. Exactement 70 mm est accepté entre deux
    # faces exposées (« au moins ») ; sinon « plus de » (B.6.2).
    minimums = art_B_6.dimensions_initiales_minimales(art_B_3.BOIS_ET_PLATELAGE, *exposition)
    comparaison = "au moins" if 2 in faces else "plus de"
    exigences = " et ".join(
        f"${symbole}$ : {comparaison} {iu.texte_du_minimum(minimum)}"
        for symbole, minimum in zip(("b", "d"), minimums) if minimum > 0
    )
    return (
        f"Pièce trop mince pour {DUREE} min de feu. Il faut {exigences} (B.6.2 et note du tableau B.2).",
        art_B_6.plus_petite_piece_nominale(*minimums),
    )


def afficher_le_refus(raison: str, piece_proposee: str | None) -> None:
    """La raison du refus et la pièce proposée, dans chaque étape : visibles peu importe celle qui est ouverte."""
    for numero, place in enumerate(PLACES_DU_REFUS):
        with place.container(horizontal_alignment="center"):
            st.info(raison, width=650, icon=":material/local_fire_department:")
            if piece_proposee and CATEGORIE in ("MSR", "MEL"):
                # Pas de bouton : la pièce proposée (plus de 38 mm) resterait classée MSR ou MEL
                st.caption(
                    f"Le bois {CATEGORIE} a 38 mm de largeur (tableaux 6.8 et 6.9). Pour une pièce plus "
                    f"large (ex. {piece_proposee}), choisissez du bois classé visuellement."
                )
            elif piece_proposee:
                st.button(
                    f"Prendre une pièce {piece_proposee}", key=f"bouton_feu_piece_proposee_{numero}",
                    on_click=choisir, args=("feu_piece", piece_proposee), icon=":material/straighten:",
                )


def verifier(element: str, faces: tuple[int, int], nom: str, symbole: str, verification, **entrees) -> None:
    """Calcule une vérification, l'affiche et la met dans la note ; refus : message du moteur."""
    try:
        # K_D, K_H et phi du feu viennent du moteur (B.3) ; K_Z est celui de la section d'origine (B.3.5)
        trace = verification(
            b=width, d=depth, t=DUREE, nombre_de_faces_exposees_selon_la_largeur=faces[0],
            nombre_de_faces_exposees_selon_la_hauteur=faces[1], **entrees,
        )
    except ValueError as error:
        # Ex. d/b de la section effective trop grand (6.5.3.2), C_C > 50, MSR de moins de 64 mm
        refuser(element, str(error))
        return
    if not st.session_state.get(f"{element}_deja_vu"):
        # Élément jamais ouvert (liste des autres éléments) : ses faces exposées n'ont pas encore été vues
        trace.ajouter_valeur_par_defaut(
            f"Faces exposées par défaut : {faces[0]} face{'s' * (faces[0] > 1)} de côté et {faces[1]} parmi le dessus et "
            "le dessous. À confirmer."
        )
    NOTE[nom] = trace
    afficher_resistance_et_verification(trace, symbole)


def refuser(element: str, raison: str) -> None:
    """Calcul refusé : le message dans l'étape et avec le résultat."""
    st.error(raison, width=650, icon=":material/error:")
    RAISONS.setdefault(element, raison)
    if element == CHOISI:
        ALERTES.append(raison)


def donnees_de_la_poutre(faces: tuple[int, int]) -> None:
    """Poutre : flexion selon l'axe fort et cisaillement."""
    col1, col2 = st.columns(2, width=550)
    with col1:
        moment = iu.champ(
            "Moment dû aux charges spécifiées ({unite})", "moment", key="feu_moment", min_value=0.0,
            placeholder="Non pondéré", help=AIDE_DE_LA_CHARGE,
        )
        with st.expander("Supports latéraux ($K_L$)"):
            st.caption("Seulement s'ils ont au moins la même résistance au feu que la poutre (B.3.6).")
            supports = {
                nom: champ_garde(st.toggle, libelle, key=f"feu_{cle}", defaut=defaut)
                for nom, libelle, cle, defaut in (
                    ("support_lateral_aux_appuis", "Support latéral aux appuis", "support_lateral_aux_appuis", True),
                    ("pannes_ou_tirants", "Pannes ou tirants", "pannes_ou_tirants", False),
                    ("rive_comprimee_maintenue", "Rive supérieure maintenue", "rive_superieure_maintenue", False),
                    ("entretoises_ou_entremises", "Entremises", "entremises", False),
                    ("rive_tendue_maintenue", "Rive inférieure maintenue", "rive_inferieure_maintenue", False),
                )
            }
        # La flexion au feu est codée selon l'axe fort seulement : à plat, M_r serait trop élevé. Poutres et longerons
        # entrés à plat (ex. 12x8) : charge aussi sur la grande face, f_b serait à corriger (tableau 6.6, note *, p. 53)
        if PIECE.charges_sur_la_grande_face:
            refuser(POUTRE, "Flexion à plat (charges sur la grande face) : pas encore offerte au feu.")
        else:
            K_Sb, K_T, _ = K_S_K_T_K_H(art_6_4.FLEXION, **CHOIX_6_4)
            verifier(
                POUTRE, faces, NOM_FLEXION, "M_r", art_B_6.verifier_flexion_au_feu, f_b=RESISTANCES.f_b, K_Sb=K_Sb,
                K_T=K_T, K_Zb=art_6_4.K_Z(art_6_4.FLEXION, width, depth, CATEGORIE),
                moment_du_aux_charges_specifiees=moment, source_resistances=SOURCE, **supports,
            )
    with col2:
        cisaillement = iu.champ(
            "Cisaillement dû aux charges spécifiées ({unite})", "force", key="feu_cisaillement", min_value=0.0,
            placeholder="Non pondéré", help=AIDE_DE_LA_CHARGE,
        )
        K_Sv, K_T, _ = K_S_K_T_K_H(art_6_4.CISAILLEMENT_LONGITUDINAL, **CHOIX_6_4)
        verifier(
            POUTRE, faces, NOM_CISAILLEMENT, "V_r", art_B_6.verifier_cisaillement_au_feu, f_v=RESISTANCES.f_v,
            K_Sv=K_Sv, K_T=K_T, K_Zv=art_6_4.K_Z(art_6_4.CISAILLEMENT_LONGITUDINAL, width, depth, CATEGORIE),
            effort_tranchant_du_aux_charges_specifiees=cisaillement, source_resistances=SOURCE_F_V,
        )


def donnees_du_poteau(faces: tuple[int, int]) -> None:
    """Poteau : compression parallèle au fil."""
    degres = choisir_les_degres_de_retenue("feu_")
    col1, col2 = st.columns(2, width=550)
    appuis, K_e = {}, {}
    with col1:
        L, L_par_defaut = iu.champ_avec_defaut(
            "Longueur du poteau, $L$ ({unite})", "longueur", key="feu_L", defaut=LONGUEUR_PAR_DEFAUT, min_value=1.0,
        )
        for axe in ("b", "d"):
            colonne_l, colonne_k = st.columns([2, 1])
            appuis[axe], _ = iu.champ_avec_defaut(
                f"Entraxe des appuis latéraux, $L_{{({axe})}}$ ({{unite}})", "longueur", key=f"feu_L_{axe}",
                defaut=L or LONGUEUR_PAR_DEFAUT, conteneur=colonne_l, min_value=1.0,
                help=f"Flambage selon {axe}. Vide : $L$. Un appui intermédiaire ne compte que s'il a au "
                "moins la même résistance au feu que le poteau (B.3.7).",
            )
            K_e[axe] = champ_de_K_e(colonne_k, axe, degres[axe], "feu_")
    with col2:
        compression = iu.champ(
            "Compression due aux charges spécifiées ({unite})", "force", key="feu_compression", min_value=0.0,
            placeholder="Non pondérée", help=AIDE_DE_LA_CHARGE,
        )
        if None in (L, *appuis.values()):
            return  # texte illisible : message sous le champ, jamais la valeur par défaut à la place
        if any(iu.depasse(appui, L) for appui in appuis.values()):
            # Impossible, comme à la page Bois de sciage : K_Zc serait trop grand (issue #210)
            refuser(
                POTEAU, "Un entraxe des appuis latéraux est plus grand que la longueur du poteau, "
                f"$L$ = {iu.texte(L, 'longueur')}. Corrigez la longueur ou l'entraxe pour calculer $P_r$.",
            )
            return
        K_Sc, K_T, _ = K_S_K_T_K_H(art_6_4.COMPRESSION_PARALLELE, **CHOIX_6_4)
        K_SE, _, _ = K_S_K_T_K_H(art_6_4.MODULE_D_ELASTICITE, **CHOIX_6_4)
        verifier(
            POTEAU, faces, NOM_COMPRESSION, "P_r", art_B_6.verifier_compression_au_feu,
            L=L, L_selon_b=appuis["b"], L_selon_d=appuis["d"], K_e_selon_b=K_e["b"], K_e_selon_d=K_e["d"],
            source_K_e_selon_b=source_du_K_e(degres["b"]), source_K_e_selon_d=source_du_K_e(degres["d"]),
            f_c=RESISTANCES.f_c, E=RESISTANCES.E,  # E moyen, pas E_05 (B.3.8 et B.6.4)
            K_Sc=K_Sc, K_T=K_T, K_SE=K_SE, compression_due_aux_charges_specifiees=compression,
            source_resistances=SOURCE,
        )
        if L_par_defaut and NOM_COMPRESSION in NOTE:
            NOTE[NOM_COMPRESSION].ajouter_valeur_par_defaut(
                f"Longueur du poteau par défaut (non entrée) : {iu.texte(L, 'longueur')}. À confirmer."
            )


def donnees_du_tirant(faces: tuple[int, int]) -> None:
    """Élément en traction parallèle au fil."""
    traction = iu.champ(
        "Traction due aux charges spécifiées ({unite})", "force", key="feu_traction", min_value=0.0, width=550,
        placeholder="Non pondérée", help=AIDE_DE_LA_CHARGE,
    )
    K_St, K_T, _ = K_S_K_T_K_H(art_6_4.TRACTION_PARALLELE, **CHOIX_6_4)
    verifier(
        TIRANT, faces, NOM_TRACTION, "T_r", art_B_6.verifier_traction_au_feu, f_t=RESISTANCES.f_t, K_St=K_St, K_T=K_T,
        K_Zt=art_6_4.K_Z(art_6_4.TRACTION_PARALLELE, width, depth, CATEGORIE),
        traction_due_aux_charges_specifiees=traction, source_resistances=SOURCE,
        categorie=CATEGORIE,  # refus du MSR de moins de 64 mm de hauteur (tableau 6.8)
    )


DONNEES_DE_L_ELEMENT = {POUTRE: donnees_de_la_poutre, POTEAU: donnees_du_poteau, TIRANT: donnees_du_tirant}

for element, onglet in ONGLETS.items():
    with onglet, st.container(horizontal_alignment="center"):
        if element == CHOISI:  # les autres sont cachés (rapidité)
            afficher_titre_de_l_onglet(f"{NOMS[element]} au feu (annexe B)", ELEMENTS[element][1])
            acces.avertir_si_en_test("feu")
            st.caption(
                """Résistance qui reste après l'exposition au feu, comparée aux charges **spécifiées** (non pondérées)
                dues à la gravité. Assemblages (B.9) et plaques de plâtre (B.8) non calculés.""",
                width=550,
            )
        faces = FACES_CHOISIES[element] = faces_exposees(element)
        if element == CHOISI and any(faces):
            # Affichée même si la pièce est trop mince : elle montre ce que le feu enlève
            svg = section_au_feu(*faces)
            FIGURES.append((svg, round(440 / 360 * largeur_de_la_vue(svg))))
            with st.container(key="parcours_figure_1", horizontal_alignment="center"):
                st.image(svg, width=FIGURES[0][1])
        raison, piece_proposee = raison_du_refus(faces)
        if raison:
            RAISONS[element] = raison
            if element == CHOISI:
                afficher_le_refus(raison, piece_proposee)
            continue
        DONNEES_DE_L_ELEMENT[element](faces)
        traces = {nom: NOTE[nom] for nom, celui_ci, _ in VERIFICATIONS if celui_ci == element and nom in NOTE}
        if element != CHOISI or not traces:
            continue
        # Notes toujours visibles (ex. excentricité, décision de Gabriel, PR #204), sans doublon entre la flexion et le
        # cisaillement
        notes = list(dict.fromkeys(note for trace in traces.values() for note in trace.notes))
        ALERTES.extend(note for note in notes if note.startswith("Une seule des deux faces opposées"))
        if notes:
            st.warning(
                "**Notes (annexe B)**\n\n" + "\n".join(f"- {avec_les_symboles(note)}" for note in notes),
                width=650, icon=":material/assignment:",
            )
        for nom, trace in traces.items():
            with st.expander(f"Voir plus : {nom}", width=650):
                # Détail tiré de la trace, étape par étape (mêmes valeurs que la note PDF). Un seul texte pour toutes
                # les étapes : plus rapide qu'un élément Streamlit par étape
                st.markdown("\n\n".join(
                    f"{etape.article} {avec_les_symboles(etape.description)} : "
                    f"${etape.formule} = {etape.substitution} = {valeur_de_l_etape(etape)}$"
                    for etape in trace.etapes
                ))

# --- résultat, toujours visible ---
LIGNES_DU_RESUME = parcours.lignes_du_resume(VERIFICATIONS, NOTE)
if CHOISI:
    nombre_de_faces = sum(FACES_CHOISIES[CHOISI])
    pluriel = "s" * (nombre_de_faces > 1)
    ETAPE_DONNEES.resumer(
        f"{nombre_de_faces} face{pluriel} exposée{pluriel} · {parcours.charge_entree(LIGNES_DU_RESUME)}"
    )
ETAPE_DONNEES.boutons()
parcours.barre_du_resultat(LIGNES_DU_RESUME, NOMS, tuple(ALERTES), RAISONS)
parcours.panneau_du_resultat(RESULTAT_A_DROITE, LIGNES_DU_RESUME, NOMS, FIGURES, tuple(ALERTES), RAISONS)

# --- fin du parcours : les autres éléments avec la même pièce, le résumé et la note PDF ---
with ETAPES_A_GAUCHE.container(key="parcours_fin"):
    parcours.autres_resistances(
        LIGNES_DU_RESUME, ELEMENTS, OFFERTS, titre="La même pièce, comme autre élément", raisons=RAISONS
    )
    PLACE_DU_RESUME = st.container()
    interface_note.resume_et_note(
        # Une pièce n'a d'habitude qu'un rôle : l'élément choisi et ceux dont la charge est entrée, pas les autres
        [v for v in VERIFICATIONS if v[1] == (CHOISI or POUTRE) or (v[0] in NOTE and NOTE[v[0]].verification)],
        NOTE,
        ONGLETS,
        interface_note.place_de_l_en_tete(),
        titre_par_defaut=PIECE.dimensions.nom_court(),
        prefixe="feu_",
        place_du_resume=PLACE_DU_RESUME,
        onglet_affiche=CHOISI,
    )
