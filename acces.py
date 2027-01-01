"""
Accès à l'application : comptes, connexion par mot de passe et fonctions offertes à chaque compte
(issue #56).

- Deux comptes : « admin » (tout) et « lantier » (Groupe Lantier : seulement les fonctions complètes
  et testées, choisies par l'utilisateur).
- Les mots de passe sont dans les secrets de Streamlit Cloud (section [mots_de_passe]), jamais dans
  le code. En local : .streamlit/secrets.toml (ignoré par git).
- Les fonctions offertes au compte Groupe Lantier et les fonctions testées sont lues dans
  ACCES_GROUPE_LANTIER.md : l'utilisateur coche les cases (demande dans l'issue #56).
- Une fonction non cochée comme « testée » affiche un avertissement « en test ».

Aucune logique de calcul ici.
"""

import functools
import hashlib
import hmac
import re
import time
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

ADMIN = "admin"
LANTIER = "lantier"
NOMS_DES_COMPTES = {ADMIN: "Administrateur", LANTIER: "Groupe Lantier"}


FICHIER_ACCES = Path(__file__).resolve().parent / "ACCES_GROUPE_LANTIER.md"
SECTION_OFFERTES = "## Fonctions offertes au compte Groupe Lantier"
SECTION_TESTEES = "## Fonctions testées convenablement"
_CASE = re.compile(r"^- \[([ xX])\] `([a-z_]+)`")


@dataclass(frozen=True)
class Fonction:
    """
    Une fonction de l'application.

    Args:
        nom (str): Nom affiché (ex. « Flexion (6.5.3) »).
    """

    nom: str


# Fonctions de l'application, dans l'ordre de la page (identifiants de ACCES_GROUPE_LANTIER.md)
FONCTIONS: dict[str, Fonction] = {
    "flexion": Fonction("Flexion (6.5.3)"),
    "cisaillement": Fonction("Cisaillement (6.5.4)"),
    "compression_parallele": Fonction("Compression parallèle au fil (6.5.5)"),
    "compression_perpendiculaire": Fonction("Compression perpendiculaire au fil (6.5.6)"),
    "compression_oblique": Fonction("Compression oblique par rapport au fil (6.5.7)"),
    "traction": Fonction("Traction parallèle au fil (6.5.8)"),
    "flexion_et_charge_axiale": Fonction("Flexion et charge axiale combinées (6.5.9)"),
    "feu": Fonction("Résistance au feu (annexe B)"),
    "clous": Fonction("Clous et pointes : résistance latérale (12.9.3)"),
    "vis": Fonction("Vis à bois : résistance latérale (12.11.3) et arrachement (12.11.4)"),
    "boulons": Fonction("Boulons : résistance latérale (12.4.4)"),
    "fleche": Fonction("Flèche : tenue en service (5.4)"),
    "note_pdf": Fonction("Note de calcul PDF"),
    # Outil indépendant des calculs de la norme (issue #100) : page « Calculatrice d'unités »
    "calculatrice_unites": Fonction("Calculatrice d'unités"),
}


def lire_cases(texte: str) -> dict[str, frozenset[str]]:
    """
    Cases cochées de ACCES_GROUPE_LANTIER.md, par section.

    Args:
        texte (str): Contenu du fichier.

    Returns:
        dict[str, frozenset[str]]: {"offertes": ..., "testees": ...} (identifiants cochés).

    Raises:
        ValueError: Si une section manque ou si un identifiant est inconnu.
    """
    sections = {SECTION_OFFERTES: "offertes", SECTION_TESTEES: "testees"}
    cochees: dict[str, set[str]] = {"offertes": set(), "testees": set()}
    trouvees, courante = set(), None
    for ligne in texte.splitlines():
        if ligne.startswith("## "):
            courante = sections.get(ligne.strip())
            if courante:
                trouvees.add(courante)
            continue
        case = _CASE.match(ligne.strip())
        if case and courante:
            identifiant = case.group(2)
            if identifiant not in FONCTIONS:
                raise ValueError(f"Fonction inconnue dans ACCES_GROUPE_LANTIER.md : {identifiant!r}.")
            if case.group(1) in "xX":
                cochees[courante].add(identifiant)
    if trouvees != {"offertes", "testees"}:
        raise ValueError("ACCES_GROUPE_LANTIER.md : section manquante.")
    return {cle: frozenset(valeurs) for cle, valeurs in cochees.items()}


_CASES = lire_cases(FICHIER_ACCES.read_text(encoding="utf-8"))

# Fonctions offertes à chaque compte : admin voit tout ; Groupe Lantier, les cases cochées.
ACCES: dict[str, frozenset[str]] = {
    ADMIN: frozenset(FONCTIONS),
    LANTIER: _CASES["offertes"],
}
TESTEES: frozenset[str] = _CASES["testees"]


# Calculs d'une page qui partagent une seule case de ACCES_GROUPE_LANTIER.md : calcul -> fonction. Page Résistance au
# feu : la poutre, le poteau et la traction sont offerts et testés ensemble (« feu »).
FONCTION_DU_CALCUL = {"feu_poutre": "feu", "feu_poteau": "feu", "feu_tirant": "feu"}


def en_test(fonction: str) -> bool:
    """
    True si la fonction n'est pas encore cochée comme testée (ACCES_GROUPE_LANTIER.md).

    Args:
        fonction (str): Identifiant de la fonction (FONCTIONS) ou d'un de ses calculs (FONCTION_DU_CALCUL).
    """
    return FONCTION_DU_CALCUL.get(fonction, fonction) not in TESTEES


MESSAGE_EN_TEST = (
    "En test : vérifiez les résultats avant de les utiliser dans un dossier. Vos commentaires sont "
    "les bienvenus (bouton « Commentaire » dans la barre latérale)."
)


def compte_pour(mot_de_passe: str, mots_de_passe: dict[str, str]) -> str | None:
    """
    Compte correspondant à un mot de passe, ou None.

    Compare tous les mots de passe en temps constant (hmac.compare_digest), sans s'arrêter au premier,
    pour ne rien révéler par le temps de réponse.

    Args:
        mot_de_passe (str): Mot de passe entré.
        mots_de_passe (dict[str, str]): Compte -> mot de passe (secrets).

    Returns:
        str | None: ADMIN, LANTIER ou None.
    """
    trouve = None
    for compte, attendu in mots_de_passe.items():
        if compte in NOMS_DES_COMPTES and attendu and hmac.compare_digest(
            mot_de_passe.encode(), str(attendu).encode()
        ):
            trouve = compte
    return trouve


def permis(fonction: str, compte: str | None = None) -> bool:
    """True si la fonction est offerte au compte (par défaut : le compte connecté)."""
    compte = compte if compte is not None else st.session_state.get("compte")
    return fonction in ACCES.get(compte, frozenset())


def avertir_si_en_test(fonction: str) -> None:
    """Affiche l'avertissement « en test » si la fonction n'est pas encore testée convenablement."""
    if en_test(fonction):
        st.warning(MESSAGE_EN_TEST, icon=":material/science:", width=650)


# --- Connexion gardée au rafraîchissement de la page ---
#
# Sans ceci, la connexion est gardée seulement dans st.session_state, qui vit dans la mémoire du serveur
# tant que la page reste ouverte. Un rafraîchissement (manuel, téléphone qui recharge un onglet en
# arrière-plan, reboot ou mise en veille de l'app) ouvre une nouvelle séance vide : retour à la
# connexion. La solution : après la connexion, le navigateur garde un « jeton » signé dans un cookie.
# Au rafraîchissement, le jeton est relu (st.context.cookies) et vérifié, sans redemander le mot de passe.
#
# Le serveur ne garde rien : le jeton se vérifie avec les mots de passe des secrets. Il survit donc aux
# mises à jour de l'app (merge, rechargement automatique, reboot). Il cesse d'être valide :
# - après DUREE_DE_LA_CONNEXION (décision de l'utilisateur : 7 jours) ;
# - dès que le mot de passe du compte change dans les secrets (la clé de signature en dépend), ce qui
#   déconnecte tous les appareils de ce compte (ex. appareil perdu) ;
# - à la déconnexion (bouton « Se déconnecter » : le cookie est effacé).

# Durée de la connexion, en secondes : 7 jours (choix de l'utilisateur), comptés à partir de la
# connexion par mot de passe. Après, le mot de passe est redemandé. 7 jours x 24 h x 3600 s = 604 800 s.
DUREE_DE_LA_CONNEXION = 7 * 24 * 3600

NOM_DU_COOKIE = "datum_connexion"

# Nombre d'itérations de PBKDF2 pour la clé de signature. Une clé lente à calculer protège le mot de
# passe : quelqu'un qui volerait le cookie ne peut pas essayer rapidement des millions de mots de passe
# pour retrouver celui qui produit la même signature. Le calcul (environ 0.1 s) est fait une seule fois
# par mot de passe et gardé en mémoire (functools.cache).
ITERATIONS_DE_LA_CLE = 200_000


@functools.cache
def _cle_de_signature(mot_de_passe: str) -> bytes:
    """
    Clé secrète qui signe les jetons d'un compte, tirée de son mot de passe (PBKDF2-SHA256).

    Args:
        mot_de_passe (str): Mot de passe du compte (secrets).

    Returns:
        bytes: Clé de 32 octets. Elle change quand le mot de passe change, ce qui invalide les jetons.
    """
    return hashlib.pbkdf2_hmac(
        "sha256", mot_de_passe.encode(), b"datum-jeton-de-connexion", ITERATIONS_DE_LA_CLE
    )


def _signature(compte: str, expiration: int, mot_de_passe: str) -> str:
    """Signature HMAC-SHA256 (texte hexadécimal) de « compte.expiration »."""
    message = f"{compte}.{expiration}".encode()
    return hmac.new(_cle_de_signature(mot_de_passe), message, hashlib.sha256).hexdigest()


def creer_jeton(compte: str, mots_de_passe: dict[str, str], maintenant: float) -> str:
    """
    Jeton de connexion d'un compte, gardé dans un cookie du navigateur.

    Format : « compte.expiration.signature » (ex. « admin.1765000000.3fa4… »), où expiration est
    l'heure de fin en secondes depuis le 1er janvier 1970 (UTC) et signature, le HMAC de
    « compte.expiration » avec la clé du mot de passe du compte. Le jeton ne contient pas le mot de passe.

    Args:
        compte (str): Compte connecté (ADMIN ou LANTIER).
        mots_de_passe (dict[str, str]): Compte -> mot de passe (secrets).
        maintenant (float): Heure actuelle, en s (time.time()).

    Returns:
        str: Jeton valide pendant DUREE_DE_LA_CONNEXION (s).
    """
    expiration = int(maintenant) + DUREE_DE_LA_CONNEXION
    return f"{compte}.{expiration}.{_signature(compte, expiration, mots_de_passe[compte])}"


def compte_du_jeton(jeton: str | None, mots_de_passe: dict[str, str], maintenant: float) -> str | None:
    """
    Compte d'un jeton de connexion valide, ou None.

    Un jeton est refusé (None) s'il est vide ou mal formé, si son compte est inconnu ou sans mot de
    passe dans les secrets, s'il est expiré, si son expiration dépasse la durée permise à partir de
    maintenant (ex. jeton créé avant que la durée soit raccourcie) ou si sa signature ne correspond
    pas (jeton modifié à la main, ou mot de passe changé depuis).

    Args:
        jeton (str | None): Contenu du cookie.
        mots_de_passe (dict[str, str]): Compte -> mot de passe (secrets).
        maintenant (float): Heure actuelle, en s (time.time()).

    Returns:
        str | None: ADMIN, LANTIER ou None.
    """
    if not jeton:
        return None
    parties = jeton.split(".")
    if len(parties) != 3:
        return None
    compte, expiration_texte, signature = parties
    if compte not in NOMS_DES_COMPTES or not mots_de_passe.get(compte):
        return None
    if not expiration_texte.isdigit():
        return None
    expiration = int(expiration_texte)
    # Expiré, ou plus long que la durée permise (borne si DUREE_DE_LA_CONNEXION est raccourcie)
    if not maintenant < expiration <= maintenant + DUREE_DE_LA_CONNEXION:
        return None
    # Comparaison en temps constant (comme compte_pour()) : ne rien révéler par le temps de réponse
    attendue = _signature(compte, expiration, str(mots_de_passe[compte]))
    if not hmac.compare_digest(signature.encode(), attendue.encode()):
        return None
    return compte


# Composant (st.components.v2) sans affichage, qui écrit ou efface le cookie dans le navigateur.
# Streamlit lit les cookies (st.context.cookies) mais ne peut pas en écrire : il faut un peu de
# JavaScript. SameSite=Strict : le cookie n'est jamais envoyé depuis un autre site. Secure : seulement
# en HTTPS (l'app en ligne), pour que l'app locale (http://localhost) fonctionne aussi.
# À l'effacement (déconnexion), les entrées gardées dans le navigateur (memoire_des_entrees.py) sont
# effacées aussi : un ordinateur partagé ne garde rien après la déconnexion.
_JS_DU_COOKIE = """
export default function(component) {
    const { data } = component;
    const securise = window.location.protocol === "https:" ? "; Secure" : "";
    if (data.jeton) {
        document.cookie = `${data.nom}=${data.jeton}; Max-Age=${data.duree}; Path=/; SameSite=Strict${securise}`;
        // Copie dans le stockage du navigateur : relue par _JS_DE_LECTURE si le cookie n'arrive pas au
        // serveur (cas de Streamlit Community Cloud)
        try { window.localStorage.setItem(data.nom, data.jeton); } catch (erreur) {}
    } else {
        document.cookie = `${data.nom}=; Max-Age=0; Path=/; SameSite=Strict${securise}`;
        try { window.localStorage.removeItem(data.nom); } catch (erreur) {}
        try {
            Object.keys(window.localStorage)
                .filter((cle) => cle.startsWith(data.prefixe_des_entrees))
                .forEach((cle) => window.localStorage.removeItem(cle));
        } catch (erreur) {
            // Stockage du navigateur bloqué (ex. navigation privée) : rien à effacer
        }
    }
}
"""
_composant_du_cookie = st.components.v2.component("datum_cookie_de_connexion", js=_JS_DU_COOKIE)

# Préfixe des entrées gardées dans le navigateur (localStorage), une clé par compte (voir
# memoire_des_entrees.py, qui l'importe d'ici pour que les deux restent identiques).
PREFIXE_DES_ENTREES = "datum_entrees_"


def _ecrire_le_cookie(jeton: str | None) -> None:
    """Écrit le jeton dans le cookie du navigateur, ou efface le cookie (et les entrées) si None."""
    _composant_du_cookie(
        key="cookie_de_connexion",
        data={
            "nom": NOM_DU_COOKIE,
            "jeton": jeton,
            "duree": DUREE_DE_LA_CONNEXION,  # s ; le jeton lui-même porte son expiration
            "prefixe_des_entrees": PREFIXE_DES_ENTREES,
        },
    )


# Composant (st.components.v2) sans affichage, monté sur l'écran de connexion : il lit le jeton gardé
# dans le navigateur (stockage localStorage, sinon cookie) et le renvoie à Python (état « lu »), ce qui
# relance un passage ; connecter_par_le_cookie() le vérifie alors.
#
# Pourquoi : sur Streamlit Community Cloud, le cookie écrit par l'app n'arrive pas au serveur
# (st.context.cookies ne le voit pas ; constaté par l'utilisateur le 30 nov. 2026 : retour à la
# connexion au rafraîchissement, alors que tout fonctionnait en local). Le jeton est donc relu dans le
# navigateur par JavaScript, comme les entrées (memoire_des_entrees.py), sans dépendre des cookies.
# L'heure de lecture rend chaque réponse différente, pour que Streamlit relance toujours un passage.
_JS_DE_LECTURE = """
export default function(component) {
    const { data, setStateValue, parentElement } = component;
    // Une seule lecture par affichage du composant
    if (parentElement.datumJetonLu) return;
    parentElement.datumJetonLu = true;
    let jeton = null;
    try {
        jeton = window.localStorage.getItem(data.nom);
    } catch (erreur) {
        jeton = null;  // stockage bloqué : essayer le cookie
    }
    if (!jeton) {
        const morceau = document.cookie.split("; ").find((c) => c.startsWith(data.nom + "="));
        jeton = morceau ? morceau.slice(data.nom.length + 1) : null;
    }
    setStateValue("lu", { jeton: jeton, heure: Date.now() });
}
"""
_composant_de_lecture = st.components.v2.component("datum_lecture_du_jeton", js=_JS_DE_LECTURE)
CLE_DE_LA_LECTURE = "lecture_du_jeton"


def _lire_le_jeton_dans_le_navigateur() -> None:
    """Monte le composant qui lit le jeton gardé dans le navigateur (écran de connexion seulement)."""
    _composant_de_lecture(key=CLE_DE_LA_LECTURE, data={"nom": NOM_DU_COOKIE}, on_lu_change=lambda: None)


def _jeton_du_navigateur() -> str | None:
    """Jeton renvoyé par le composant de lecture (None s'il n'a pas encore répondu ou s'il n'y en a pas)."""
    lu = (st.session_state.get(CLE_DE_LA_LECTURE) or {}).get("lu")
    return lu.get("jeton") if isinstance(lu, dict) else None


def _jeton_du_cookie() -> str | None:
    """Jeton du cookie, tel que lu par Streamlit à l'ouverture de la séance (None s'il n'y en a pas)."""
    return st.context.cookies.get(NOM_DU_COOKIE)


def _mots_de_passe() -> dict[str, str]:
    try:
        return dict(st.secrets["mots_de_passe"])
    except (KeyError, FileNotFoundError):
        return {}


def connecter_par_le_cookie() -> None:
    """
    Nouvelle séance (ex. page rafraîchie) : connexion par le jeton gardé dans le navigateur, s'il est
    valide (cookie lu par Streamlit, sinon jeton lu par le composant de l'écran de connexion).

    Appelée au début d'Accueil.py, avant de construire le menu : les pages offertes (ex. la
    calculatrice d'unités) dépendent du compte connecté. Appelée aussi par exiger_connexion() (sans
    effet si le compte est déjà connu). Pas après le bouton « Se déconnecter » : st.context.cookies garde
    le cookie lu à l'ouverture de la séance, même une fois effacé dans le navigateur.
    """
    if st.session_state.get("compte") in NOMS_DES_COMPTES or st.session_state.get("deconnecte"):
        return
    mots_de_passe = _mots_de_passe()
    # Deux sources, dans l'ordre : le cookie lu par Streamlit (immédiat, en local), puis le jeton lu
    # dans le navigateur par le composant de l'écran de connexion (Streamlit Community Cloud)
    for jeton in (_jeton_du_cookie(), _jeton_du_navigateur()):
        compte = compte_du_jeton(jeton, mots_de_passe, time.time())
        if compte is not None:
            st.session_state["compte"], st.session_state["jeton"] = compte, jeton
            return


def exiger_connexion() -> str:
    """
    Affiche l'écran de connexion et arrête la page tant que l'utilisateur n'est pas connecté.

    Returns:
        str: Compte connecté (ADMIN ou LANTIER).
    """
    mots_de_passe = _mots_de_passe()
    connecter_par_le_cookie()

    if st.session_state.get("compte") in NOMS_DES_COMPTES:
        compte = st.session_state["compte"]
        with st.sidebar:
            # Garder le jeton dans le navigateur (réécrit à chaque passage, sans effet s'il y est déjà)
            if st.session_state.get("jeton"):
                _ecrire_le_cookie(st.session_state["jeton"])
            st.caption(f"Connecté : {NOMS_DES_COMPTES[compte]}")
            if st.button("Se déconnecter", icon=":material/logout:"):
                # Tout oublier dans cette séance (compte, jeton et entrées), puis effacer le cookie et
                # les entrées gardées dans le navigateur (écran de connexion, plus bas)
                st.session_state.clear()
                st.session_state["deconnecte"] = True
                st.rerun()
        return compte

    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.image(str(Path(__file__).resolve().parent / "marque" / "logos" / "LeRepere_symbole_gris.svg"),
                 width=56)
        with st.container(gap=None):
            st.title("Datum", anchor=False)
            st.caption("Calculatrice Structurale")
    if st.session_state.get("deconnecte"):
        _ecrire_le_cookie(None)  # efface le cookie, le jeton et les entrées gardés dans le navigateur
    else:
        # Page rafraîchie : lire le jeton gardé dans le navigateur. S'il est valide, le passage relancé
        # par la réponse connecte le compte (connecter_par_le_cookie(), au début d'Accueil.py).
        _lire_le_jeton_dans_le_navigateur()
    if not mots_de_passe:
        st.error(
            "Connexion non configurée : ajoutez la section [mots_de_passe] aux secrets de "
            "l'application (voir l'issue #56).",
            icon=":material/lock:",
        )
        st.stop()
    with st.form("connexion", width=400):
        mot_de_passe = st.text_input("Mot de passe", type="password")
        if st.form_submit_button("Se connecter", icon=":material/login:"):
            compte = compte_pour(mot_de_passe, mots_de_passe)
            if compte is None:
                st.error("Mot de passe invalide.", icon=":material/error:")
            else:
                st.session_state["compte"] = compte
                # Jeton gardé dans un cookie : la connexion survit à un rafraîchissement de la page
                st.session_state["jeton"] = creer_jeton(compte, mots_de_passe, time.time())
                st.session_state.pop("deconnecte", None)
                st.rerun()
    st.stop()
