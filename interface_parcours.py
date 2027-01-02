"""
Parcours guidé d'une page de calcul (choix de Gabriel, 1er janv. 2027 : version « A, avec la liste de C à la
fin ») : des étapes dans l'ordre logique, une seule ouverte à la fois, et le résultat toujours visible (à droite sur
un ordinateur, au bas de l'écran sur un cellulaire).

Les étapes d'une page : le calcul (grille de boutons, tous visibles), la pièce, les conditions, puis les
données et la charge du calcul choisi. Chaque étape a trois états :
- ouverte : ses champs sont affichés, avec un bouton pour continuer ;
- faite : repliée en une ligne qui montre ses valeurs, avec un bouton « Modifier » ;
- à venir : seulement son nom, pour que rien ne soit caché.

Les champs d'une étape repliée sont cachés par le navigateur (CSS « display: none »), jamais retirés de la
page. C'est voulu : Streamlit oublie la valeur d'un champ retiré (il reprendrait sa valeur par défaut, parfois
non conservatrice) et toutes les vérifications restent calculées, ce qui permet la liste des autres résistances
de la pièce sans rien ressaisir.

Aucune logique de calcul ici.
"""

import base64
import functools

import streamlit as st

import acces
import config
import interface_unites as iu
from moteur.commun.figures import icone_de_l_article
from moteur.commun.resultat import Resultat
from moteur.commun.resume import (
    CHARGE_MANQUANTE,
    CONFORME,
    FLECHE_MANQUANTE,
    NON_CALCULE,
    NON_CONFORME,
    LigneDuResume,
    VerificationPrevue,
    resume_des_verifications_offertes,
)
from moteur.commun.note_de_calcul import formater_ligne_du_resume

# Étapes d'une page, dans l'ordre : identifiant -> nom affiché. Mêmes identifiants pour toutes les pages (mêmes
# styles et mêmes boutons), noms propres à chaque page. « PIECE » : ce qui est calculé (pièce ou éléments assemblés).
CALCUL, PIECE, CONDITIONS, DONNEES = "calcul", "piece", "conditions", "donnees"
PAGE_BOIS_DE_SCIAGE, PAGE_ASSEMBLAGES = "", "assemblages_"
NOMS_DES_ETAPES = {
    PAGE_BOIS_DE_SCIAGE: {CALCUL: "Calcul", PIECE: "Pièce", CONDITIONS: "Conditions", DONNEES: "Données et charge"},
    PAGE_ASSEMBLAGES: {CALCUL: "Attache", PIECE: "Éléments", CONDITIONS: "Conditions", DONNEES: "Charge et nombre"},
}
# Pages où chaque calcul a ses propres entrées (ex. les éléments cloués ne sont pas les éléments boulonnés) : les étapes
# faites sont alors notées calcul par calcul, pour ne jamais présenter comme confirmées des entrées jamais vues.
PAGES_AUX_ENTREES_SEPAREES = {PAGE_ASSEMBLAGES}
ETAPES = (CALCUL, PIECE, CONDITIONS, DONNEES)

# État du parcours dans st.session_state, une série de clés par page (préfixe de la page, celui de ses champs :
# memoire_des_entrees.py). Textes et vrai/faux seulement : ils sont gardés dans le navigateur comme les champs, donc
# un rafraîchissement de la page revient à la même étape.
CLE_DE_LA_PAGE = "_parcours_page"  # préfixe de la page affichée (jamais gardé : récrit par commencer())
CLE_DU_CALCUL = "parcours_calcul"  # identifiant du calcul choisi (ex. « flexion »), "" : aucun
CLE_DE_L_ETAPE = "parcours_etape"  # étape ouverte, "" : toutes repliées
CLE_DES_ETAPES_FAITES = "parcours_faites"  # étapes faites, séparées par des virgules
CLE_TERMINE = "parcours_termine"  # True dès que le parcours a été terminé une fois
CLE_DES_ONGLETS = "parcours_onglets"  # st.tabs des calculs : barre cachée, onglet choisi par la grille

STATUTS = {
    CONFORME: ":green[**Conforme**]",
    NON_CONFORME: ":red[**Non conforme**]",
    CHARGE_MANQUANTE: "Charge à entrer",
    FLECHE_MANQUANTE: "Flèche à entrer",
    NON_CALCULE: "Données à entrer",
}


def _page() -> str:
    """Préfixe de la page affichée (ex. PAGE_ASSEMBLAGES)."""
    return st.session_state.get(CLE_DE_LA_PAGE, PAGE_BOIS_DE_SCIAGE)


def _cle(nom: str) -> str:
    """Clé de l'état du parcours pour la page affichée (ex. « assemblages_parcours_calcul »)."""
    return f"{_page()}{nom}"


def _cle_des_faites(calcul: str | None = None) -> str:
    """Clé des étapes faites ; une par calcul si la page a des entrées séparées. « calcul » : None = calcul choisi."""
    cle = _cle(CLE_DES_ETAPES_FAITES)
    if _page() not in PAGES_AUX_ENTREES_SEPAREES:
        return cle
    return f"{cle}_{st.session_state.get(_cle(CLE_DU_CALCUL), '') if calcul is None else calcul}"


def nom_de_l_etape(etape: str) -> str:
    """Nom affiché d'une étape, dans la page affichée."""
    return NOMS_DES_ETAPES[_page()][etape]


def _faites(calcul: str | None = None) -> list[str]:
    """Étapes faites, dans l'ordre de la page."""
    gardees = st.session_state.get(_cle_des_faites(calcul), "").split(",")
    return [etape for etape in ETAPES if etape in gardees]


def _noter_faite(etape: str, faite: bool = True) -> None:
    """Ajoute l'étape aux étapes faites, ou l'en retire."""
    faites = set(_faites()) - {etape} | ({etape} if faite else set())
    st.session_state[_cle_des_faites()] = ",".join(e for e in ETAPES if e in faites)


def _ouvrir_la_suivante() -> None:
    """Ouvre la première étape pas encore faite ; si toutes sont faites, tout est replié."""
    st.session_state[_cle(CLE_DE_L_ETAPE)] = next((e for e in ETAPES if e not in _faites()), "")
    if not st.session_state[_cle(CLE_DE_L_ETAPE)]:
        st.session_state[_cle(CLE_TERMINE)] = True


def choisir_le_calcul(calcul: str, etapes_reprises: tuple[str, ...] | None = None) -> None:
    """
    Rappel (on_click) d'un calcul de la grille ou de la liste des autres résistances. La pièce et les
    conditions déjà faites sont gardées : seules les données du nouveau calcul s'ouvrent.

    Args:
        calcul (str): Identifiant du calcul.
        etapes_reprises (tuple[str, ...] | None, optional): Entrées reprises d'un autre calcul (pages aux entrées
            séparées) : seules ces étapes sont confirmées, celles d'avant ne le sont plus. Default to None (rien de
            repris : les étapes déjà faites le restent).
    """
    st.session_state[_cle(CLE_DU_CALCUL)] = calcul
    _noter_faite(CALCUL)
    if etapes_reprises is not None:
        for etape in (PIECE, CONDITIONS):
            _noter_faite(etape, etape in etapes_reprises)
    _noter_faite(DONNEES, False)
    _ouvrir_la_suivante()


def _continuer(*etapes: str) -> None:
    """Rappel du bouton « Continuer » : note les étapes comme faites et ouvre la suivante."""
    for etape in etapes:
        _noter_faite(etape)
    _ouvrir_la_suivante()


def _modifier(etape: str) -> None:
    """Rappel du bouton « Modifier » d'une étape repliée."""
    st.session_state[_cle(CLE_DE_L_ETAPE)] = etape


def garder_ouverte(etape: str) -> None:
    """
    Étape dont une entrée est refusée, juste avant st.stop() : elle n'est plus faite et se rouvre, pour que le message
    d'erreur soit visible. Sans ceci, « Continuer » cliqué juste après une pièce illisible repliait l'étape Pièce, et la
    page restait vide, sans message. L'étape Calcul peut rester ouverte : on peut changer de calcul avant de corriger.
    """
    _noter_faite(etape, False)
    if st.session_state[_cle(CLE_DE_L_ETAPE)] not in (CALCUL, etape):
        st.session_state[_cle(CLE_DE_L_ETAPE)] = etape
        st.rerun()


def commencer(calculs_offerts: list[str], page: str = PAGE_BOIS_DE_SCIAGE) -> None:
    """
    Prépare l'état du parcours et cache les étapes qui ne sont pas ouvertes. À appeler avant la première
    étape : une page qui s'arrête plus bas (st.stop(), ex. pièce refusée) garde ainsi le bon affichage.

    Args:
        calculs_offerts (list[str]): Identifiants des calculs offerts au compte (acces.py).
        page (str, optional): Page affichée (ex. PAGE_ASSEMBLAGES). Default to la page Bois de sciage.
    """
    etat = st.session_state
    etat[CLE_DE_LA_PAGE] = page
    for cle, defaut in ((CLE_DU_CALCUL, ""), (CLE_DE_L_ETAPE, CALCUL), (CLE_TERMINE, False)):
        etat.setdefault(_cle(cle), defaut)
    for calcul in ("", *calculs_offerts):  # un calcul ouvert avant un rafraîchissement le redevient (deja_ouvert())
        etat.setdefault(_cle_des_faites(calcul), "")
    # Calcul gardé dans le navigateur, mais plus offert au compte (ou étape inconnue) : retour au choix
    if etat[_cle(CLE_DU_CALCUL)] not in calculs_offerts or etat[_cle(CLE_DE_L_ETAPE)] not in (*ETAPES, ""):
        etat[_cle(CLE_DU_CALCUL)], etat[_cle(CLE_DE_L_ETAPE)] = "", CALCUL
        _noter_faite(CALCUL, False)

    ouverte, faites = etat[_cle(CLE_DE_L_ETAPE)], _faites()
    caches = []
    for etape in ETAPES:
        if etape == ouverte:
            caches.append(f".st-key-parcours_{etape}_ligne")
        else:
            caches.append(f".st-key-parcours_{etape}_corps")
            if etape not in faites:  # à venir : son nom seulement
                caches.append(f".st-key-bouton_parcours_modifier_{etape}")
    if not etat[_cle(CLE_TERMINE)]:
        caches.append(".st-key-parcours_fin")  # autres résistances, résumé et note : à la fin
    st.html(
        "<style>"
        # Streamlit met chaque conteneur dans un « stLayoutWrapper » : caché aussi, sinon il laisse un espace vide
        + ", ".join(f'{c}, [data-testid="stLayoutWrapper"]:has(> {c})' for c in caches)
        + " { display: none !important; }"
        + "".join(
            f".st-key-parcours_{etape}_ligne {{ border-style: dashed !important; opacity: 0.75; }}"
            for etape in ETAPES if etape not in faites
        )
        + _CSS
        + "</style>"
    )
    # Étape qui vient de s'ouvrir : l'amener en haut de l'écran (ou le haut de la page, une fois tout replié). Le
    # script n'est exécuté de nouveau que si son texte change, donc seulement quand l'étape ou le calcul change,
    # jamais pendant une saisie.
    if ouverte != CALCUL:
        st.html(_SCRIPT_DEFILEMENT % (etat[_cle(CLE_DU_CALCUL)], ouverte), unsafe_allow_javascript=True)


def commencer_sans_etapes() -> None:
    """
    Page de quelques champs seulement (ex. Tenue en service) : même disposition que le parcours guidé (colonnes(), résultat
    toujours visible), sans étapes à replier. Tout tient à l'écran : des « Continuer » ajouteraient des clics pour rien.
    """
    st.html(f"<style>{_CSS}</style>")


def calcul_choisi() -> str:
    """Identifiant du calcul choisi (ex. « flexion »), "" si aucun."""
    return st.session_state[_cle(CLE_DU_CALCUL)]


def etape_faite(etape: str, calcul: str) -> bool:
    """True si l'utilisateur a confirmé cette étape pour ce calcul."""
    return etape in _faites(calcul)


def deja_ouvert(calcul: str) -> bool:
    """Page aux entrées séparées : True si le calcul est choisi ou a déjà été ouvert (donc peut avoir des entrées)."""
    return calcul == calcul_choisi() or bool(_faites(calcul))


def colonnes():
    """
    Les deux colonnes de la page sur un ordinateur, l'usage principal (Gabriel, 1er janv. 2027) : les étapes à
    gauche, le résultat à droite, qui reste à l'écran pendant le défilement. Sur un écran étroit (cellulaire),
    la colonne de droite est cachée et le résultat est dans la barre du bas (voir _CSS).

    Returns:
        tuple: (conteneur des étapes, conteneur du résultat).
    """
    with st.container(key="parcours_colonnes"):
        gauche, droite = st.columns([1.65, 1], gap="medium")
    return gauche, droite.container(key="parcours_panneau", border=True)


# Une ligne repliée : le résumé à gauche et « Modifier » à droite, sur une seule rangée même sur un cellulaire
# (st.columns s'empile). La grille : trois boutons par rangée sur un cellulaire, cinq sur un ordinateur.
_CSS = """
[class*="st-key-parcours_"][class*="_ligne"] { padding: 0.35rem 0.9rem !important; }
.st-key-parcours_onglets [role="tablist"] { display: none !important; }
[class*="st-key-parcours_grille_"] {
    display: grid !important; grid-template-columns: repeat(auto-fill, minmax(98px, 1fr)); gap: 0.5rem;
}
[class*="st-key-parcours_grille_"] > div, [class*="st-key-bouton_calcul_"] button { width: 100% !important; }
[class*="st-key-bouton_calcul_"] button {
    height: 100%; min-height: 96px; padding: 54px 4px 8px; line-height: 1.2; align-items: flex-start;
    background-repeat: no-repeat; background-position: center 6px; background-size: 46px 46px;
}
[class*="st-key-bouton_calcul_"] button p { font-size: 0.86rem; white-space: normal; }
/* Texte à gauche, bouton à droite */
[class*="st-key-parcours_"][class*="_ligne"] > :first-child {
    flex: 1 1 0 !important; min-width: 0;
}
/* Largeur et hauteur nettes : plus petites, pour que l'étape Pièce tienne mieux sur un cellulaire */
.st-key-parcours_piece_corps [data-testid="stMetricValue"] { font-size: 1.15rem; }
/* Barre du résultat : séparée de la page, sans grande marge vide dessous */
[data-testid="stBottomBlockContainer"] {
    padding-top: 0.7rem; padding-bottom: 0.9rem; border-top: 1px solid rgba(49, 51, 63, 0.25);
}
/* Écran étroit : une seule colonne (les étapes) et la barre du bas */
@media (max-width: 1099px) {
    .st-key-parcours_colonnes > div > [data-testid="stHorizontalBlock"]:first-child > [data-testid="stColumn"]:last-child,
    .st-key-parcours_colonnes > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child { display: none; }
    .st-key-parcours_colonnes > div > [data-testid="stHorizontalBlock"]:first-child > [data-testid="stColumn"]:first-child,
    .st-key-parcours_colonnes > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
        flex: 1 1 100%; width: 100%; min-width: 100%;
    }
}
/* Ordinateur : page plus large et panneau du résultat qui suit le défilement, au lieu de la barre du bas ; la
   figure est dans le panneau, donc pas répétée dans l'étape */
@media (min-width: 1100px) {
    [data-testid="stMainBlockContainer"] { max-width: 1320px !important; padding: 3.5rem 2rem 2rem !important; }
    [data-testid="stBottom"], [class*="st-key-parcours_figure_"] { display: none !important; }
    [data-testid="stColumn"]:has(.st-key-parcours_panneau) > [data-testid="stVerticalBlock"] { height: 100%; }
    [data-testid="stLayoutWrapper"]:has(> .st-key-parcours_panneau) { position: sticky; top: 4.5rem; }
    .st-key-parcours_panneau { max-height: calc(100vh - 6rem); overflow-y: auto; }
    .st-key-parcours_panneau [data-testid="stMarkdownContainer"] p { font-size: 1.1rem; }
}
/* Autres résistances : texte à gauche, flèche à droite */
[class*="st-key-bouton_ouvrir_"] button, [class*="st-key-bouton_ouvrir_"] button > div {
    width: 100%; justify-content: space-between; text-align: left;
}
"""

_SCRIPT_DEFILEMENT = """<script>
// %s, %s
setTimeout(() => {
  const corps = [...document.querySelectorAll('[class*="st-key-parcours_"][class*="_corps"]')]
    .find((e) => e.offsetParent !== null);
  if (corps) { corps.style.scrollMarginTop = "4.5rem"; corps.scrollIntoView({ block: "start" }); }
  else { document.querySelector('[data-testid="stMain"]')?.scrollTo(0, 0); }
}, 150);
</script>"""


class Etape:
    """
    Une étape de la page : sa ligne repliée et son contenu. « corps » est le conteneur des champs (avec son
    titre) ; la ligne est remplie par resumer(), une fois les champs lus.
    """

    def __init__(self, etape: str, titre: str, dans, aide: str | None = None):
        """
        Args:
            etape (str): Identifiant (ex. PIECE).
            titre (str): Titre affiché en haut de l'étape ouverte.
            dans: Conteneur des étapes (colonnes()).
            aide (str | None, optional): Info-bulle du titre. Default to None.
        """
        self.etape = etape
        with dans.container(
            key=f"parcours_{etape}_ligne", border=True, horizontal=True, wrap=False, vertical_alignment="center"
        ):
            self._ligne = st.empty()
            self._ligne.markdown(f"**{nom_de_l_etape(etape)}**")
            st.button(
                "Modifier", key=f"bouton_parcours_modifier_{etape}", type="tertiary", icon=":material/edit:",
                on_click=_modifier, args=(etape,),
            )
        self.corps = dans.container(key=f"parcours_{etape}_corps", border=True)
        self.corps.subheader(titre, anchor=False, help=aide)

    def resumer(self, texte: str) -> None:
        """Valeurs de l'étape, sur sa ligne repliée (seulement une fois l'étape faite)."""
        if self.etape in _faites():
            self._ligne.markdown(f"**{nom_de_l_etape(self.etape)}** : {texte}")

    def boutons(self) -> None:
        """Bouton « Continuer » (ou « Terminé ») à la fin de l'étape et raccourci vers la charge."""
        reste = [e for e in ETAPES if e not in _faites() and e != self.etape]
        with self.corps.container(horizontal=True):
            st.button(
                "Continuer" if reste else "Terminé", key=f"bouton_parcours_continuer_{self.etape}", type="primary",
                on_click=_continuer, args=(self.etape,),
            )
            # Utilisateur pressé : garder la pièce et les conditions par défaut et passer aux données du calcul
            if CONDITIONS in reste:
                st.button(
                    "Garder le reste par défaut", key=f"bouton_parcours_defaut_{self.etape}",
                    on_click=_continuer, args=(self.etape, PIECE, CONDITIONS),
                )


@functools.lru_cache(maxsize=64)
def _icone_en_css(article: str, principale: str, accent: str) -> str | None:
    """Icône d'un article, en image de fond CSS (gardée en mémoire : la grille est refaite à chaque passage)."""
    svg = icone_de_l_article(article, principale, accent)
    return f'url("data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}")' if svg else None


def grille_des_calculs(
    familles: dict[str, list[str]], calculs: dict[str, tuple[str, str]], dans,
    titre: str = "Que voulez-vous calculer ?",
) -> None:
    """
    Étape « Calcul » : tous les calculs offerts, en boutons avec leur icône, séparés par partie de la norme
    (demande de Gabriel, 1er janv. 2027 : aucun calcul caché par un défilement horizontal).

    Args:
        familles (dict[str, list[str]]): Nom de la famille (ex. « Bois de sciage (chapitre 6) ») -> identifiants.
        calculs (dict[str, tuple[str, str]]): Identifiant -> (nom affiché, article de l'icône).
        dans: Conteneur des étapes (colonnes()).
        titre (str, optional): Titre de l'étape.
    """
    etape = Etape(CALCUL, titre, dans)
    apparence = config.apparence_du_compte(st.session_state.get("compte", ""))
    choisi = st.session_state[_cle(CLE_DU_CALCUL)]
    if choisi:
        etape.resumer(calculs[choisi][0])
    # Grille repliée : pas envoyée (rapidité). Elle n'a que des boutons, donc aucune valeur à garder.
    if st.session_state[_cle(CLE_DE_L_ETAPE)] != CALCUL:
        return
    styles = []
    with etape.corps:
        for numero, (famille, identifiants) in enumerate(familles.items()):
            if not identifiants:
                continue
            st.markdown(f"**{famille}**")
            with st.container(key=f"parcours_grille_{numero}"):
                for cle in identifiants:
                    nom, article = calculs[cle]
                    fond = _icone_en_css(article, apparence.principale, apparence.accent)
                    # L'icône est l'image de fond du bouton : toute la tuile se touche, pas seulement le texte
                    styles.append(
                        f".st-key-bouton_calcul_{cle} button {{ background-image: {fond}; }}"
                        if fond else f".st-key-bouton_calcul_{cle} button {{ padding-top: 8px; align-items: center; }}"
                    )
                    if cle == choisi:
                        styles.append(
                            f".st-key-bouton_calcul_{cle} button {{ border: 2px solid {apparence.accent}; }}"
                        )
                    st.button(nom, key=f"bouton_calcul_{cle}", on_click=choisir_le_calcul, args=(cle,))
        st.html("<style>" + "".join(styles) + "</style>")


def onglets(corps, offerts: list[str], noms: dict[str, str]) -> dict:
    """
    Un conteneur par calcul offert (st.tabs, barre d'onglets cachée) : celui choisi dans la grille est affiché.

    Args:
        corps: Conteneur de l'étape « Données et charge ».
        offerts (list[str]): Identifiants des calculs offerts au compte, dans l'ordre.
        noms (dict[str, str]): Identifiant -> nom.

    Returns:
        dict: Identifiant -> conteneur ; vide si aucun calcul n'est offert.
    """
    if not offerts:
        return {}
    st.session_state[CLE_DES_ONGLETS] = noms[st.session_state[_cle(CLE_DU_CALCUL)] or offerts[0]]
    return dict(zip(offerts, corps.tabs([noms[cle] for cle in offerts], key=CLE_DES_ONGLETS, on_change="rerun")))


def champs_par_calcul(etape: Etape, offerts: list[str]) -> dict:
    """
    Page aux entrées séparées : un conteneur par calcul dans une étape, seul celui du calcul choisi est affiché. Les
    autres sont cachés par le navigateur, jamais retirés (voir le début du fichier).

    Args:
        etape (Etape): Étape (ex. les éléments assemblés).
        offerts (list[str]): Identifiants des calculs offerts au compte.

    Returns:
        dict: Identifiant -> conteneur.
    """
    caches = [f".st-key-parcours_{etape.etape}_{cle}" for cle in offerts if cle != calcul_choisi()]
    if caches:
        etape.corps.html(
            "<style>" + ", ".join(f'{c}, [data-testid="stLayoutWrapper"]:has(> {c})' for c in caches)
            + " { display: none !important; }</style>"
        )
    return {
        cle: etape.corps.container(key=f"parcours_{etape.etape}_{cle}", horizontal_alignment="center").container(width=550)
        for cle in offerts
    }


def lignes_du_resume(
    verifications: list[tuple[str, str, VerificationPrevue]],
    traces: dict[str, Resultat],
    facultatives: frozenset[str] = frozenset(),
) -> list[tuple[str, LigneDuResume]]:
    """
    Lignes du résumé (mêmes valeurs que le tableau « Résumé » et la note), avec l'identifiant de leur calcul. À
    appeler une fois par passage : elles servent à la ligne repliée, à la barre du résultat et à la liste.

    Args:
        verifications (list[tuple[str, str, VerificationPrevue]]): Vérifications offertes au compte (nom de la
            trace, identifiant du calcul, vérification prévue).
        traces (dict[str, Resultat]): Traces calculées, par nom de vérification.
        facultatives (frozenset[str], optional): Vérifications que l'utilisateur n'a pas demandées (ex. entaille) :
            absentes si elles ne sont pas calculées. Toute autre vérification pas calculée reste affichée « Données
            à entrer », pour qu'un « Conforme » voisin ne la fasse jamais oublier. Default to aucune.

    Returns:
        list[tuple[str, LigneDuResume]]: (identifiant du calcul, ligne), dans l'ordre de la page.
    """
    verifications = [v for v in verifications if v[0] in traces or v[0] not in facultatives]
    lignes = resume_des_verifications_offertes([("", prevue, traces.get(nom)) for nom, _, prevue in verifications])
    return [(calcul, ligne) for (_, calcul, _), ligne in zip(verifications, lignes)]


def _resultat(ligne: LigneDuResume, separateur: str = " · ") -> str:
    """
    Une ligne de résultat : la résistance, dans l'unité choisie (interface_unites.py), puis le ratio et le statut.

    Args:
        ligne (LigneDuResume): Ligne du résumé.
        separateur (str, optional): Entre la résistance, le ratio et le statut. Default to " · ".
    """
    if ligne.duree_de_resistance_au_feu is not None:
        # Une seule valeur à lire : la durée. La charge et la résistance à cette durée sont dans l'étape et la note
        couleur = "" if ligne.duree_de_resistance_au_feu else ":red"  # 0 min : aucune résistance au feu
        duree = f"{couleur}[**{ligne.statut}**]" if couleur else f"**{ligne.statut}**"
        return f":material/local_fire_department: {duree} au feu" + " †" * bool(ligne.valeurs_par_defaut)
    if _au_feu(ligne):
        return ":material/local_fire_department: pas calculé au feu"
    textes = formater_ligne_du_resume(ligne)
    morceaux = []
    # Résistance sans symbole dans la norme (boulons, 12.4.4.2) : la charge maximale permise, nommée avec sa charge
    nom = (f"${ligne.symbole_resistance}$" if ligne.symbole_resistance
           else f"${ligne.symbole_charge}$ maximale" if ligne.symbole_charge else "")
    if ligne.resistance is not None and nom:
        valeur = (
            iu.texte_significatif(ligne.resistance, ligne.grandeur)
            if ligne.grandeur else textes["resistance"]
        )
        morceaux.append(f"{nom} = {valeur}")
    if textes["ratio"] != "—":
        morceaux.append(f"**{textes['ratio']}**")
    morceaux.append(STATUTS[ligne.statut] + (" †" if ligne.valeurs_par_defaut else ""))
    return separateur.join(morceaux)


def _au_feu(ligne: LigneDuResume) -> bool:
    """True pour une vérification au feu (annexe B, B.6.3), calculée ou non."""
    return ligne.article.startswith("B.")


def _precision(ligne: LigneDuResume, lignes: list[LigneDuResume]) -> str:
    """
    Article ou précision devant un résultat, si le calcul a plusieurs vérifications (ex. cisaillement et entaille). Sans
    objet pour la durée au feu, qui se nomme elle-même.
    """
    autres = [l for l in lignes if not _au_feu(l)]
    if _au_feu(ligne) or len(autres) < 2:
        return ""
    return f"({ligne.precision or ligne.article}) "


def charge_entree(lignes: list[tuple[str, LigneDuResume]]) -> str:
    """Charge du calcul choisi, pour la ligne repliée de « Données et charge » (ex. « M_f = 3.50 kN·m »)."""
    charges = []
    for calcul, ligne in lignes:
        if calcul == st.session_state[_cle(CLE_DU_CALCUL)] and ligne.charge is not None and not _au_feu(ligne):
            textes = formater_ligne_du_resume(ligne)
            nom = f"${ligne.symbole_charge}$" if ligne.symbole_charge else ligne.nom_charge
            valeur = iu.texte_significatif(ligne.charge, ligne.grandeur) if ligne.grandeur else textes["charge"]
            charges.append(f"{nom} = {valeur}" if nom else valeur)
    return ", ".join(dict.fromkeys(charges)) or "aucune charge entrée"


def _ecrire_le_resultat(
    lignes: list[tuple[str, LigneDuResume]], prefixe: str = "", separateur: str = " · ", detail: bool = False,
    alertes: tuple[str, ...] = (),
) -> None:
    """
    Écrit le résultat du calcul choisi dans le conteneur courant. Une résistance calculée avec des étapes pas
    encore confirmées est annoncée comme provisoire. Les avertissements de l'étape « Données et charge » (en test, valeurs
    par défaut) sont rappelés ici, puisque l'étape se replie.

    Args:
        lignes (list[tuple[str, LigneDuResume]]): Voir lignes_du_resume().
        prefixe (str, optional): Nom du calcul, devant chaque résultat. Default to "".
        separateur (str, optional): Entre la résistance, le ratio et le statut. Default to " · ".
        detail (bool, optional): True : rappels au complet ; False : sur une ligne courte (barre du bas, où la place
            manque). Default to False.
        alertes (tuple[str, ...], optional): Autres avertissements de l'étape à rappeler (ex. des clous qui n'entrent
            pas dans la face) : un « Conforme » ne doit jamais les faire oublier. Default to ().
    """
    faites = [ligne for cle, ligne in lignes if cle == calcul_choisi()]
    if all(ligne.statut == NON_CALCULE for ligne in faites):
        faites = []
    for ligne in faites:
        # La durée au feu suit la résistance du même calcul : son nom n'est pas répété
        debut = "" if _au_feu(ligne) else " ".join(
            filter(None, [prefixe, _precision(ligne, faites).strip()])
        )
        st.markdown(f"{debut} : " * bool(debut) + _resultat(ligne, separateur=separateur))
    if not faites:
        st.markdown(f"{prefixe} : " * bool(prefixe) + f"{'pas' if prefixe else 'Pas'} encore calculé, voir « {nom_de_l_etape(DONNEES)} ».")
    if not faites:
        return
    a_confirmer = [nom_de_l_etape(e).lower() for e in (PIECE, CONDITIONS, DONNEES) if e not in _faites()]
    par_defaut = list(dict.fromkeys(note for ligne in faites for note in ligne.valeurs_par_defaut))
    en_test = acces.en_test(calcul_choisi()) or (
        acces.en_test("feu") and any(_au_feu(ligne) for ligne in faites)
    )
    if not detail:
        # Barre du cellulaire : une seule ligne courte, pour laisser la place à l'étape
        rappels = ["provisoire"] * bool(a_confirmer) + ["† valeurs par défaut"] * bool(par_defaut) + ["en test"] * en_test
        if rappels:
            st.caption(f"À vérifier : {' · '.join(rappels)}")
        if alertes:
            st.caption(f":orange[:material/warning: {len(alertes)} avertissement{'s' * (len(alertes) > 1)}, voir "
                       f"« {nom_de_l_etape(DONNEES)} ».]")
        return
    if a_confirmer:
        st.caption(f"Provisoire, à confirmer : {', '.join(a_confirmer)}.")
    if par_defaut:
        st.caption("† " + "  \n".join(par_defaut))
    if en_test:
        st.caption("En test : vérifiez les résultats avant de les utiliser.")
    for alerte in alertes:
        st.warning(alerte, icon=":material/warning:")


def barre_du_resultat(
    lignes: list[tuple[str, LigneDuResume]], noms: dict[str, str], alertes: tuple[str, ...] = ()
) -> None:
    """
    Résultat du calcul choisi, toujours visible au bas de l'écran (st.bottom) sur un cellulaire.

    Args:
        lignes (list[tuple[str, LigneDuResume]]): Voir lignes_du_resume().
        noms (dict[str, str]): Identifiant du calcul -> nom.
        alertes (tuple[str, ...], optional): Voir _ecrire_le_resultat(). Default to ().
    """
    calcul = st.session_state[_cle(CLE_DU_CALCUL)]
    if not calcul:
        return
    with st.bottom, st.container(key="parcours_barre", gap="xxsmall"):
        _ecrire_le_resultat(lignes, prefixe=f"**{noms[calcul]}**", alertes=alertes)
        iu.bouton_de_l_unite_des_charges()  # la barre latérale est cachée sur un cellulaire


def panneau_du_resultat(
    dans, lignes: list[tuple[str, LigneDuResume]], noms: dict[str, str], figures: list[tuple[str, int]],
    alertes: tuple[str, ...] = (),
) -> None:
    """
    Résultat du calcul choisi, dans la colonne de droite sur un ordinateur : résistance dans l'unité choisie,
    ratio, statut, étapes à confirmer et figures. Mêmes valeurs que barre_du_resultat().

    Args:
        dans: Conteneur du résultat (colonnes()).
        lignes (list[tuple[str, LigneDuResume]]): Voir lignes_du_resume().
        noms (dict[str, str]): Identifiant du calcul -> nom.
        figures (list[tuple[str, int]]): Figures du calcul : (SVG, largeur en pixels).
        alertes (tuple[str, ...], optional): Voir _ecrire_le_resultat(). Default to ().
    """
    calcul = calcul_choisi()
    with dans:
        if not calcul:
            st.subheader("Résultat", anchor=False)
            st.caption("Choisissez un calcul : le résultat s'affiche ici et se met à jour à chaque étape.")
            return
        st.subheader(noms[calcul], anchor=False)
        _ecrire_le_resultat(lignes, separateur="  \n", detail=True, alertes=alertes)
        for svg, largeur in figures:
            st.image(svg, width=largeur)


def resultat_sans_etapes(
    dans, titre: str, calcul: str, lignes: list[tuple[str, LigneDuResume]], noms: list[str], figures: list[tuple[str, int]],
) -> None:
    """
    Page sans étapes (commencer_sans_etapes()) : toutes ses vérifications, dans la colonne de droite sur un ordinateur et
    au bas de l'écran sur un cellulaire.

    Args:
        dans: Conteneur du résultat (colonnes()).
        titre (str): Titre du panneau (ex. « Flèche »).
        calcul (str): Identifiant du calcul (acces.py), pour l'avertissement « en test ».
        lignes (list[tuple[str, LigneDuResume]]): Voir lignes_du_resume().
        noms (list[str]): Nom affiché de chaque ligne, dans le même ordre.
        figures (list[tuple[str, int]]): Figures : (SVG, largeur en pixels).
    """
    par_defaut = list(dict.fromkeys(note for _, ligne in lignes for note in ligne.valeurs_par_defaut))
    en_test = acces.en_test(calcul)
    with dans:
        st.subheader(titre, anchor=False)
        for nom, (_, ligne) in zip(noms, lignes, strict=True):
            st.markdown(f"**{nom}**  \n{_resultat(ligne, separateur='  \n')}")
        if par_defaut:
            st.caption("† " + "  \n".join(par_defaut))
        if en_test:
            st.caption("En test : vérifiez les résultats avant de les utiliser.")
        for svg, largeur in figures:
            st.image(svg, width=largeur)
    with st.bottom, st.container(key="parcours_barre", gap="xxsmall"):
        for nom, (_, ligne) in zip(noms, lignes, strict=True):
            st.markdown(f"**{nom}** : {_resultat(ligne)}")
        rappels = ["† valeurs par défaut"] * bool(par_defaut) + ["en test"] * en_test
        if rappels:
            st.caption(f"À vérifier : {' · '.join(rappels)}")


def autres_resistances(
    lignes: list[tuple[str, LigneDuResume]], calculs: dict[str, tuple[str, str]], offerts: list[str],
    titre: str = "Autres résistances de cette pièce", reprises: dict[str, tuple] | None = None,
) -> None:
    """
    Fin du parcours : les autres résistances de la même pièce, sans rien ressaisir (choix de Gabriel, « la liste
    de C »). Le bouton d'une ligne ouvre ce calcul pour entrer sa charge.

    Args:
        lignes (list[tuple[str, LigneDuResume]]): Voir lignes_du_resume().
        calculs (dict[str, tuple[str, str]]): Identifiant -> (nom affiché, article de l'icône).
        offerts (list[str]): Identifiants des calculs offerts au compte.
        titre (str, optional): Titre de la liste.
        reprises (dict[str, tuple] | None, optional): Page aux entrées séparées : calcul -> (texte, rappel, arguments)
            d'un bouton qui reprend les entrées du calcul choisi, au lieu d'un résultat calculé avec d'autres entrées. Un
            calcul absent de ce dictionnaire a déjà les siennes : sa ligne le dit. Default to None (mêmes entrées).
    """
    if not st.session_state[_cle(CLE_TERMINE)]:
        return  # fin du parcours pas encore affichée : rien à envoyer (rapidité)
    par_calcul: dict[str, list[LigneDuResume]] = {}
    for calcul, ligne in lignes:
        if calcul in offerts and calcul != st.session_state[_cle(CLE_DU_CALCUL)]:
            par_calcul.setdefault(calcul, []).append(ligne)
    if not par_calcul:
        return
    st.subheader(titre, anchor=False)
    for calcul, celles_du_calcul in par_calcul.items():
        # Rien de calculé : une seule ligne ; sinon toutes, même celle à qui il manque des données
        faites = celles_du_calcul
        if all(ligne.statut == NON_CALCULE for ligne in celles_du_calcul):
            faites = celles_du_calcul[:1]
        en_test = " · :gray[en test]" if acces.en_test(calcul) or (
            acces.en_test("feu") and any(_au_feu(ligne) for ligne in celles_du_calcul)
        ) else ""
        if calcul in (reprises or {}):
            texte, rappel, arguments = reprises[calcul]
            st.button(
                f"**{calculs[calcul][0]}**{en_test} : {texte}", key=f"bouton_ouvrir_{calcul}",
                icon=":material/chevron_right:", icon_position="right", width="stretch", on_click=rappel, args=arguments,
            )
            continue
        if reprises is not None:
            en_test += " · :gray[ses propres entrées]"
        # Toute la ligne est le bouton : plus facile à toucher et trois fois moins d'éléments à envoyer (rapidité)
        st.button(
            f"**{calculs[calcul][0]}**{en_test} : "
            + " ; ".join(
                _precision(ligne, faites) + _resultat(ligne)
                for ligne in faites
            ),
            key=f"bouton_ouvrir_{calcul}", icon=":material/chevron_right:", icon_position="right", width="stretch",
            on_click=choisir_le_calcul, args=(calcul,),
        )
    if any(ligne.valeurs_par_defaut for calcul, celles_du_calcul in par_calcul.items()
           if calcul not in (reprises or {}) for ligne in celles_du_calcul):
        st.caption("† Calculé avec des valeurs par défaut, à vérifier en ouvrant le calcul.")
