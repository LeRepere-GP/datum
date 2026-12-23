"""
Composants dessinés de la calculatrice de bureau, dans le style « doux » : boutons en relief, champ en
creux, cartes, case à cocher, compteur et interrupteur clair ou sombre.

Tkinter n'offre que des éléments rectangulaires et plats. Chaque composant est donc un Canvas qui montre
une image calculée par bureau/relief.py (ombres et contour), avec le texte par-dessus. Les couleurs
viennent du thème (bureau/theme.py) : un fondu ne fait que recolorer l'image. Les tailles suivent la
hauteur de la police, donc la mise à l'échelle de Windows (écrans à haute résolution). Aucun calcul de la
norme ici.
"""

import time
import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont

from bureau.animation import INTERVALLE_MS, adoucir, avancement
from bureau.relief import (
    distance_a_la_lune,
    distance_au_crochet,
    distance_au_soleil,
    image_opaque,
    image_transparente,
    masque_arrondi,
    masque_d_icone,
    table_des_couleurs,
)
from bureau.theme import Theme

# Hauteur d'une ligne de texte (Segoe UI, 10 points) à l'échelle 100 % de Windows, en pixels : les ombres
# sont choisies pour cette échelle et grandissent avec elle.
LIGNE_DE_REFERENCE = 18


def marge_de_l_ombre(ligne: int, grande: bool = False) -> int:
    """
    Espace réservé autour d'une forme en relief pour son ombre, en pixels. L'ombre fait partie de l'image
    du composant : la fenêtre en tient compte pour aligner les formes.

    Args:
        ligne (int): Hauteur d'une ligne de texte, en pixels.
        grande (bool, optional): True : ombre d'une carte ; False : ombre d'un bouton. Default to False.

    Returns:
        int: 14 px pour une carte ou 7 px pour un bouton à l'échelle 100 %.
    """
    return round((14 if grande else 7) * ligne / LIGNE_DE_REFERENCE)


class Animateur:
    """
    Lance les animations d'une fenêtre. Une nouvelle animation de même clé remplace celle en cours (ex.
    on quitte un bouton avant la fin du fondu de survol : le fondu repart de la couleur actuelle).

    Si les animations sont désactivées (réglage d'accessibilité de Windows), chaque animation passe
    directement à son état final.

    Args:
        widget (tk.Misc): N'importe quel élément de la fenêtre (sert à programmer les images).
        actives (bool, optional): False pour aller directement à l'état final. Default to True.
    """

    def __init__(self, widget: tk.Misc, actives: bool = True):
        self.widget = widget
        self.actives = actives
        self._en_cours: dict[str, str] = {}  # clé -> identifiant de la prochaine image (after)

    def lancer(self, cle: str, duree_ms: int, etape: Callable[[float], None],
               fin: Callable[[], None] | None = None, courbe: Callable[[float], float] = adoucir) -> None:
        """
        Lance une animation.

        Args:
            cle (str): Identifiant de l'animation (ex. « survol-calculer »).
            duree_ms (int): Durée, en millisecondes.
            etape (Callable[[float], None]): Dessine une image ; reçoit l'avancement de 0 à 1 (après la
                courbe).
            fin (Callable[[], None] | None, optional): Appelée après la dernière image. Default to None.
            courbe (Callable[[float], float], optional): Courbe d'avancement. Default to adoucir().
        """
        self.arreter(cle)
        duree = duree_ms if self.actives else 0
        # La première image montre déjà un premier mouvement (celui d'une image), sans attendre
        debut = time.perf_counter() - INTERVALLE_MS / 1000

        def image() -> None:
            t = avancement((time.perf_counter() - debut) * 1000, duree)
            try:
                etape(courbe(t))
            except tk.TclError:  # fenêtre fermée pendant l'animation
                self._en_cours.pop(cle, None)
                return
            if t < 1:
                self._en_cours[cle] = self.widget.after(INTERVALLE_MS, image)
                return
            self._en_cours.pop(cle, None)
            if fin is not None:
                fin()

        image()

    def attendre(self, cle: str, delai_ms: int, action: Callable[[], None]) -> None:
        """
        Lance une action après un délai (ex. retour du bouton « Copié » à son texte), sous une clé.

        Args:
            cle (str): Identifiant (une nouvelle attente de même clé remplace la précédente).
            delai_ms (int): Délai, en millisecondes (gardé même si les animations sont désactivées).
            action (Callable[[], None]): Action à faire.
        """
        self.arreter(cle)

        def faire() -> None:
            self._en_cours.pop(cle, None)
            action()

        # Le délai est gardé même sans animations : c'est une durée d'affichage (ex. « Copié ✓ » reste
        # visible 1.3 s), pas un mouvement.
        self._en_cours[cle] = self.widget.after(delai_ms, faire)

    def arreter(self, cle: str) -> None:
        """Arrête l'animation de cette clé, si elle est en cours."""
        identifiant = self._en_cours.pop(cle, None)
        if identifiant is not None:
            self.widget.after_cancel(identifiant)


def etiquette(parent: tk.Misc, theme: Theme, role: str = "texte", **options) -> tk.Label:
    """
    Texte simple qui suit le thème.

    Args:
        parent (tk.Misc): Élément qui contient le texte.
        theme (Theme): Couleurs de la fenêtre.
        role (str, optional): Rôle de la couleur du texte (ex. « secondaire »). Default to "texte".
        **options: Options de tk.Label (text, font, anchor…).

    Returns:
        tk.Label: Étiquette, à placer.
    """
    texte = tk.Label(parent, borderwidth=0, **options)
    theme.suivre(lambda: texte.configure(background=theme["fond"], foreground=theme[role]))
    return texte


class Relief:
    """
    Rectangle arrondi en relief ou en creux, dessiné au fond d'un canevas.

    Args:
        canevas (tk.Canvas): Canevas où dessiner.
        theme (Theme): Couleurs de la fenêtre.
        largeur, hauteur (int): Taille de l'image, ombre comprise, en pixels.
        rayon (float): Rayon des coins, en pixels.
        ligne (int): Hauteur d'une ligne de texte, en pixels (échelle des ombres).
        marge (int, optional): Place de l'ombre autour de la forme, en pixels. Default to 0.
        creux (bool, optional): True : en creux ; False : en relief. Default to False.
        grand (bool, optional): True : ombres larges d'une carte. Default to False.
        epaisseur (float, optional): Épaisseur du contour à l'échelle 100 %, en pixels. Default to 1.0.
    """

    def __init__(self, canevas: tk.Canvas, theme: Theme, largeur: int, hauteur: int, rayon: float,
                 ligne: int, marge: int = 0, creux: bool = False, grand: bool = False,
                 epaisseur: float = 1.0):
        echelle = ligne / LIGNE_DE_REFERENCE
        self.canevas, self.theme = canevas, theme
        self.largeur, self.hauteur, self.rayon, self.marge = largeur, hauteur, rayon, marge
        self.decalage = max(1, round((4 if grand else 2) * echelle))
        self.flou = (9 if grand else 5) * echelle
        self.epaisseur = max(1.0, epaisseur * echelle)
        self.creux = creux
        self._dernieres_donnees = None  # masque et couleurs affichés : rien à refaire s'ils sont pareils
        self.image = tk.PhotoImage(master=canevas, width=largeur, height=hauteur)
        canevas.tag_lower(canevas.create_image(0, 0, image=self.image, anchor="nw"))

    def dessiner(self, contour: str | None = None, force: float = 1.0) -> None:
        """
        Dessine la forme avec les couleurs actuelles du thème.

        Args:
            contour (str | None, optional): Couleur du contour, « #RRGGBB ». Default to None (celle du
                thème).
            force (float, optional): Force du relief, de 0 (plat) à 1. Default to 1.0.
        """
        theme = self.theme
        masque = masque_arrondi(self.largeur, self.hauteur, self.marge, self.rayon, self.decalage, self.flou,
                                self.creux, self.epaisseur)
        couleurs = table_des_couleurs(theme["fond"], theme["lumiere"], theme["ombre"],
                                      contour or theme["contour"], force)
        if self._dernieres_donnees == (masque, couleurs):
            return
        self._dernieres_donnees = (masque, couleurs)
        self.image.configure(data=image_opaque(masque, self.largeur, self.hauteur, couleurs), format="ppm")


class Bouton(tk.Canvas):
    """
    Bouton en relief, en forme de pilule : il s'enfonce (ombre en creux) dès l'appui, puis remonte en
    fondu. Contour plus visible au survol et orange au focus du clavier (Tab, puis Entrée ou Espace pour
    l'activer).

    Args:
        parent (tk.Misc): Élément qui contient le bouton.
        texte (str): Texte du bouton.
        commande (Callable[[], None]): Action au clic.
        animateur (Animateur): Animations de la fenêtre.
        theme (Theme): Couleurs de la fenêtre.
        police (tkfont.Font): Police du texte.
        principal (bool, optional): True : texte orange (action principale). Default to False.
        rond (bool, optional): True : aussi large que haut (ex. « − » et « + »). Default to False.
    """

    def __init__(self, parent: tk.Misc, texte: str, commande: Callable[[], None], animateur: Animateur,
                 theme: Theme, police: tkfont.Font, principal: bool = False, rond: bool = False):
        ligne = police.metrics("linespace")
        self.marge = marge_de_l_ombre(ligne)
        hauteur_de_la_forme = round(ligne * 1.7)
        largeur_de_la_forme = hauteur_de_la_forme if rond else round(police.measure(texte) + 1.7 * ligne)
        self.largeur = largeur_de_la_forme + 2 * self.marge
        self.hauteur = hauteur_de_la_forme + 2 * self.marge
        super().__init__(parent, width=self.largeur, height=self.hauteur, highlightthickness=0,
                         borderwidth=0, takefocus=1, cursor="hand2")
        self.texte, self.commande, self.animateur, self.theme = texte, commande, animateur, theme
        self.principal, self.actif = principal, True
        self._cle = f"bouton-{id(self)}"
        self._survol = 0.0  # avancement du survol, de 0 (souris ailleurs) à 1
        self._force = 1.0  # force du relief, de 0 (plat) à 1
        self._survole = self._enfonce = self._focus = False
        # Texte de confirmation affiché (ex. « Copié ✓ »), ou None. Il reste affiché pendant toute sa
        # durée, même si la souris entre ou sort du bouton (le fondu de survol continue en dessous).
        self._confirmation = None
        self.relief = Relief(self, theme, self.largeur, self.hauteur, hauteur_de_la_forme / 2, ligne,
                             marge=self.marge)
        self._element_texte = self.create_text(self.largeur / 2, self.hauteur / 2, font=police)
        theme.suivre(self._dessiner)
        self.bind("<Enter>", lambda _e: self._changer_survol(True))
        self.bind("<Leave>", lambda _e: self._changer_survol(False))
        self.bind("<ButtonPress-1>", self._appuyer)
        self.bind("<ButtonRelease-1>", self._relacher)
        self.bind("<FocusIn>", lambda _e: self._changer_focus(True))
        self.bind("<FocusOut>", lambda _e: self._changer_focus(False))
        self.bind("<Return>", lambda _e: self._activer())
        self.bind("<space>", lambda _e: self._activer())

    # ---- dessin ----
    def _dessiner(self) -> None:
        """Redessine le bouton selon son état et les couleurs du thème."""
        theme = self.theme
        if not self.actif:
            contour, couleur, force = theme["contour"], theme.entre("fond", "secondaire", 0.45), 0.45
        else:
            contour = theme["accent"] if self._focus else theme.entre("contour", "secondaire",
                                                                      0.6 * self._survol)
            couleur = theme["accent"] if self.principal or self._confirmation else theme["texte"]
            force = self._force
        self.configure(background=theme["fond"])
        self.relief.creux = self._enfonce
        self.relief.dessiner(contour, force)
        self.itemconfigure(self._element_texte, text=self._confirmation or self.texte, fill=couleur)

    def _animer(self, duree_ms: int) -> None:
        """Fondu vers l'état actuel : contour selon le survol et relief complet."""
        survol, force, cible = self._survol, self._force, 1.0 if self._survole else 0.0

        def etape(t: float) -> None:
            self._survol = survol + (cible - survol) * t
            self._force = force + (1 - force) * t
            self._dessiner()

        self.animateur.lancer(self._cle, duree_ms, etape)

    # ---- états ----
    def _changer_survol(self, survole: bool) -> None:
        self._survole = survole
        if not survole:
            self._enfonce = False
        if self.actif:
            self._animer(90)

    def _changer_focus(self, focus: bool) -> None:
        self._focus = focus
        self._dessiner()

    def _enfoncer(self) -> None:
        """Le bouton passe en creux tout de suite : l'appui se voit sans attente."""
        self.animateur.arreter(self._cle)
        self._enfonce, self._force = True, 1.0
        self._dessiner()

    def _remonter(self) -> None:
        """Le relief revient en fondu, à partir d'une surface plate."""
        self._enfonce, self._force = False, 0.0
        self._animer(120)

    def _appuyer(self, _evenement: tk.Event) -> None:
        if self.actif:
            self._enfoncer()

    def _relacher(self, evenement: tk.Event) -> None:
        if not self.actif or not self._enfonce:
            return
        self._remonter()
        # Clic seulement si la souris est encore sur le bouton (on peut annuler en glissant hors du bouton)
        if 0 <= evenement.x <= self.largeur and 0 <= evenement.y <= self.hauteur:
            self.commande()

    def _activer(self) -> str:
        """Entrée ou Espace sur le bouton qui a le focus : bref enfoncement et l'action."""
        if self.actif:
            self._remonter()
            self.commande()
        return "break"

    def configurer(self, actif: bool) -> None:
        """Active ou désactive le bouton (désactivé : pâle, sans effet au clic)."""
        if actif == self.actif:
            return
        self.actif = actif
        self.configure(cursor="hand2" if actif else "arrow", takefocus=1 if actif else 0)
        self.animateur.arreter(self._cle)
        self._survol, self._force, self._enfonce = 1.0 if self._survole else 0.0, 1.0, False
        self._dessiner()

    def confirmer(self, texte: str, duree_ms: int = 1300) -> None:
        """
        Confirmation brève dans le bouton (ex. « Copié ✓ » après « Copier la valeur »), en orange pendant
        duree_ms.

        Args:
            texte (str): Texte de confirmation.
            duree_ms (int, optional): Durée d'affichage, en millisecondes. Default to 1300.
        """
        self._confirmation = texte
        self._dessiner()

        def retour() -> None:
            self._confirmation = None
            self._dessiner()

        # Clé à part : le fondu de survol (self._cle) n'annule pas le retour prévu
        self.animateur.attendre(f"{self._cle}-confirmation", duree_ms, retour)


class CaseACocher(tk.Canvas):
    """
    Case à cocher en creux : le crochet orange (demande de Gabriel) apparaît ou disparaît en fondu.

    Args:
        parent (tk.Misc): Élément qui contient la case.
        variable (tk.BooleanVar): État (True : cochée).
        commande (Callable[[], None]): Action après chaque changement.
        animateur (Animateur): Animations de la fenêtre.
        theme (Theme): Couleurs de la fenêtre.
        police (tkfont.Font): Police de référence pour la taille.
    """

    def __init__(self, parent: tk.Misc, variable: tk.BooleanVar, commande: Callable[[], None],
                 animateur: Animateur, theme: Theme, police: tkfont.Font):
        ligne = police.metrics("linespace")
        self.cote = round(ligne * 1.2)
        super().__init__(parent, width=self.cote, height=self.cote, highlightthickness=0, borderwidth=0,
                         takefocus=1, cursor="hand2")
        self.variable, self.commande, self.animateur, self.theme = variable, commande, animateur, theme
        self._cle = f"case-{id(self)}"
        self._focus = False
        self._avancement = 1.0 if variable.get() else 0.0  # 0 : vide ; 1 : cochée
        self.relief = Relief(self, theme, self.cote, self.cote, self.cote * 0.3, ligne, creux=True)
        self.crochet = tk.PhotoImage(master=self, width=self.cote, height=self.cote)
        self.create_image(0, 0, image=self.crochet, anchor="nw")
        theme.suivre(self._dessiner)
        self.bind("<ButtonRelease-1>", lambda _e: self.basculer())
        self.bind("<space>", lambda _e: self.basculer())
        self.bind("<Return>", lambda _e: self.basculer())
        self.bind("<FocusIn>", lambda _e: self._changer_focus(True))
        self.bind("<FocusOut>", lambda _e: self._changer_focus(False))

    def _changer_focus(self, focus: bool) -> None:
        self._focus = focus
        self._dessiner()

    def _dessiner(self) -> None:
        theme = self.theme
        self.configure(background=theme["fond"])
        self.relief.dessiner(theme["accent"] if self._focus else None)
        # Crochet entre la couleur du fond (invisible) et l'orange, selon l'avancement
        _dessiner_l_icone(self.crochet, theme, self.cote, distance_au_crochet,
                          theme.entre("fond", "accent", self._avancement), epaisseur=3.2)

    def basculer(self) -> str:
        """Change l'état, anime la case et lance la commande."""
        self.variable.set(not self.variable.get())
        depart, arrivee = self._avancement, 1.0 if self.variable.get() else 0.0

        def etape(t: float) -> None:
            self._avancement = depart + (arrivee - depart) * t
            self._dessiner()

        self.animateur.lancer(self._cle, 120, etape)
        self.commande()
        return "break"


def _dessiner_l_icone(image: tk.PhotoImage, theme: Theme, cote: int,
                      distance: Callable[[float, float], float], couleur: str, epaisseur: float) -> None:
    """
    Dessine une icône au trait dans une image transparente.

    Args:
        image (tk.PhotoImage): Image à remplir.
        theme (Theme): Couleurs de la fenêtre.
        cote (int): Côté de l'icône, en pixels.
        distance (Callable[[float, float], float]): Trait de l'icône (ex. distance_au_crochet()).
        couleur (str): Couleur du trait, « #RRGGBB ».
        epaisseur (float): Épaisseur du trait, sur une icône de 24 unités de côté.
    """
    masque = masque_d_icone(cote, distance, epaisseur)
    image.configure(format="png", data=image_transparente(masque, cote, cote, theme["fond"],
                                                          theme["lumiere"], theme["ombre"], couleur))


class InterrupteurDeTheme(tk.Canvas):
    """
    Interrupteur soleil et lune : une pastille en relief glisse sous l'icône du thème choisi, dans une
    pilule en creux.

    Args:
        parent (tk.Misc): Élément qui contient l'interrupteur.
        commande (Callable[[], None]): Change le thème.
        theme (Theme): Couleurs de la fenêtre ; sa position suit theme.nom.
        police (tkfont.Font): Police de référence pour la taille.
    """

    def __init__(self, parent: tk.Misc, commande: Callable[[], None], theme: Theme, police: tkfont.Font):
        ligne = police.metrics("linespace")
        self.hauteur = round(ligne * 1.5)
        self.largeur = round(ligne * 2.8)
        super().__init__(parent, width=self.largeur, height=self.hauteur, highlightthickness=0,
                         borderwidth=0, takefocus=1, cursor="hand2")
        self.theme = theme
        self._focus = False
        self._position = 1.0 if theme.nom == "sombre" else 0.0  # pastille : 0 à gauche, 1 à droite
        self.relief = Relief(self, theme, self.largeur, self.hauteur, self.hauteur / 2, ligne, creux=True)
        # Pastille : image carrée de la hauteur de l'interrupteur, ombre comprise
        self._marge = max(3, round(self.hauteur * 0.14))
        self.pastille = tk.PhotoImage(master=self, width=self.hauteur, height=self.hauteur)
        self._element_pastille = self.create_image(0, 0, image=self.pastille, anchor="nw")
        self._cote = round(self.hauteur * 0.52)
        self.soleil, self.lune = (tk.PhotoImage(master=self, width=self._cote, height=self._cote)
                                  for _ in range(2))
        for image, centre in ((self.soleil, self.hauteur / 2), (self.lune, self.largeur - self.hauteur / 2)):
            self.create_image(round(centre - self._cote / 2), round((self.hauteur - self._cote) / 2),
                              image=image, anchor="nw")
        theme.suivre(self._dessiner)
        for evenement in ("<ButtonRelease-1>", "<space>", "<Return>"):
            self.bind(evenement, lambda _e: commande())
        self.bind("<FocusIn>", lambda _e: self._changer_focus(True))
        self.bind("<FocusOut>", lambda _e: self._changer_focus(False))

    def _changer_focus(self, focus: bool) -> None:
        self._focus = focus
        self._dessiner()

    def glisser(self, depart: float, t: float) -> None:
        """
        Place la pastille pendant le changement de thème (dessinée ensuite avec les nouvelles couleurs).

        Args:
            depart (float): Position au début, de 0 (gauche) à 1 (droite).
            t (float): Avancement, de 0 à 1.
        """
        arrivee = 1.0 if self.theme.nom == "sombre" else 0.0
        self._position = depart + (arrivee - depart) * t

    @property
    def position(self) -> float:
        """Position actuelle de la pastille, de 0 (gauche, clair) à 1 (droite, sombre)."""
        return self._position

    def _dessiner(self) -> None:
        theme, cote = self.theme, self.hauteur
        self.configure(background=theme["fond"])
        self.relief.dessiner(theme["accent"] if self._focus else None)
        masque = masque_arrondi(cote, cote, self._marge, cote, 1, cote * 0.12, False)
        self.pastille.configure(format="png", data=image_transparente(
            masque, cote, cote, theme["fond"], theme["lumiere"], theme["ombre"], theme["contour"]))
        self.coords(self._element_pastille, round(self._position * (self.largeur - cote)), 0)
        for image, distance, choix in ((self.soleil, distance_au_soleil, 1 - self._position),
                                       (self.lune, distance_a_la_lune, self._position)):
            _dessiner_l_icone(image, theme, self._cote, distance, theme.entre("secondaire", "accent", choix),
                              epaisseur=2.2)


class Champ(tk.Canvas):
    """
    Champ de saisie en creux, en forme de pilule : le contour passe en fondu à l'orange quand le champ a
    le focus et au rouge après une erreur.

    Args:
        parent (tk.Misc): Élément qui contient le champ.
        variable (tk.StringVar): Texte du champ.
        animateur (Animateur): Animations de la fenêtre.
        theme (Theme): Couleurs de la fenêtre.
        police (tkfont.Font): Police du texte entré.
        largeur (int): Largeur, en pixels.
    """

    def __init__(self, parent: tk.Misc, variable: tk.StringVar, animateur: Animateur, theme: Theme,
                 police: tkfont.Font, largeur: int):
        ligne = police.metrics("linespace")
        self.hauteur = round(ligne * 1.85)
        self.largeur = largeur
        super().__init__(parent, width=largeur, height=self.hauteur, highlightthickness=0, borderwidth=0)
        self.animateur, self.theme = animateur, theme
        self._cle = f"champ-{id(self)}"
        # Le contour est entre deux rôles du thème (ex. de « contour » à « accent ») : il garde la bonne
        # couleur même si le thème change
        self._depart, self._arrivee, self._avancement = "contour", "contour", 1.0
        self.relief = Relief(self, theme, largeur, self.hauteur, self.hauteur / 2, ligne, creux=True,
                             epaisseur=1.4)
        self.entree = tk.Entry(self, textvariable=variable, font=police, relief="flat", borderwidth=0,
                               highlightthickness=0, insertwidth=2)
        marge = round(ligne * 0.75)
        self.create_window(marge, self.hauteur / 2, window=self.entree, anchor="w",
                           width=largeur - 2 * marge, height=ligne + 2)
        theme.suivre(self._recolorer)
        self.bind("<Button-1>", lambda _e: self.entree.focus_set())
        self.entree.bind("<FocusIn>", lambda _e: self.colorer("accent"), add="+")
        self.entree.bind("<FocusOut>", lambda _e: self.colorer("contour"), add="+")

    def _recolorer(self) -> None:
        theme = self.theme
        self.configure(background=theme["fond"])
        self.entree.configure(background=theme["fond"], foreground=theme["texte"],
                              insertbackground=theme["accent"], selectbackground=theme["accent"],
                              selectforeground=theme["fond"])
        self._dessiner()

    def _dessiner(self) -> None:
        self.relief.dessiner(self.theme.entre(self._depart, self._arrivee, self._avancement))

    def colorer(self, role: str, duree_ms: int = 120) -> None:
        """Fondu du contour vers un rôle du thème (« accent » au focus, « erreur » après une erreur)."""
        if role == self._arrivee:
            return  # déjà de cette couleur ou en route : rien à refaire à chaque touche
        self._depart, self._arrivee = self._arrivee, role

        def etape(t: float) -> None:
            self._avancement = t
            self._dessiner()

        self.animateur.lancer(self._cle, duree_ms, etape)


class Compteur(tk.Frame):
    """
    Compteur « − valeur + » (ex. chiffres significatifs de 1 à 10) : deux boutons ronds en relief ; ils se
    désactivent aux bornes.

    Args:
        parent (tk.Misc): Élément qui contient le compteur.
        variable (tk.IntVar): Valeur.
        minimum (int): Plus petite valeur permise.
        maximum (int): Plus grande valeur permise.
        commande (Callable[[], None]): Action après chaque changement.
        animateur (Animateur): Animations de la fenêtre.
        theme (Theme): Couleurs de la fenêtre.
        police (tkfont.Font): Police des boutons et de la valeur.
    """

    def __init__(self, parent: tk.Misc, variable: tk.IntVar, minimum: int, maximum: int,
                 commande: Callable[[], None], animateur: Animateur, theme: Theme, police: tkfont.Font):
        super().__init__(parent)
        theme.suivre(lambda: self.configure(background=theme["fond"]))
        self.variable, self.minimum, self.maximum, self.commande = variable, minimum, maximum, commande
        self.moins = Bouton(self, "−", lambda: self.changer(-1), animateur, theme, police, rond=True)
        self.valeur = etiquette(self, theme, textvariable=variable, font=police, width=2)
        self.plus = Bouton(self, "+", lambda: self.changer(+1), animateur, theme, police, rond=True)
        self.moins.pack(side="left")
        self.valeur.pack(side="left")
        self.plus.pack(side="left")
        self._actualiser()

    def changer(self, pas: int) -> None:
        """Ajoute pas (+1 ou -1) à la valeur, dans les bornes, puis lance la commande."""
        nouvelle = min(max(self.variable.get() + pas, self.minimum), self.maximum)
        if nouvelle != self.variable.get():
            self.variable.set(nouvelle)
            self.commande()
        self._actualiser()

    def _actualiser(self) -> None:
        self.moins.configurer(self.variable.get() > self.minimum)
        self.plus.configurer(self.variable.get() < self.maximum)


class Carte(tk.Canvas):
    """
    Carte aux coins arrondis, en relief ou en creux, qui contient un cadre (self.interieur) où placer des
    éléments.

    Args:
        parent (tk.Misc): Élément qui contient la carte.
        theme (Theme): Couleurs de la fenêtre.
        largeur (int): Largeur de la forme, sans son ombre, en pixels.
        hauteur (int): Hauteur de la forme, sans son ombre, en pixels.
        rayon (float): Rayon des coins, en pixels.
        interieur (int): Marge entre le bord de la forme et le cadre intérieur, en pixels.
        ligne (int): Hauteur d'une ligne de texte, en pixels (échelle des ombres).
        creux (bool, optional): True : en creux (aucune ombre autour) ; False : en relief. Default to False.
    """

    def __init__(self, parent: tk.Misc, theme: Theme, largeur: int, hauteur: int, rayon: float,
                 interieur: int, ligne: int, creux: bool = False):
        self.marge = 0 if creux else marge_de_l_ombre(ligne, grande=True)
        super().__init__(parent, width=largeur + 2 * self.marge, height=hauteur + 2 * self.marge,
                         highlightthickness=0, borderwidth=0)
        self.theme, self.hauteur, self._marge_interieure = theme, hauteur, interieur
        self.interieur = tk.Frame(self)
        bord = self.marge + interieur
        self._fenetre = self.create_window(bord, bord, window=self.interieur, anchor="nw",
                                           width=largeur - 2 * interieur, height=hauteur - 2 * interieur)
        self.relief = Relief(self, theme, largeur + 2 * self.marge, hauteur + 2 * self.marge, rayon, ligne,
                             marge=self.marge, creux=creux, grand=not creux)
        theme.suivre(self._recolorer)

    def _recolorer(self) -> None:
        self.configure(background=self.theme["fond"])
        self.interieur.configure(background=self.theme["fond"])
        self.relief.dessiner()

    def changer_la_hauteur(self, hauteur: int) -> None:
        """Change la hauteur de la forme (et de son cadre intérieur), en pixels."""
        if hauteur == self.hauteur:
            return
        self.hauteur = hauteur
        self.configure(height=hauteur + 2 * self.marge)
        self.itemconfigure(self._fenetre, height=hauteur - 2 * self._marge_interieure)
        self.relief.hauteur = hauteur + 2 * self.marge
        self.relief.image.configure(height=self.relief.hauteur)
        self.relief.dessiner()
