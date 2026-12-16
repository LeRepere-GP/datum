"""
Composants dessinés de la calculatrice de bureau : boutons arrondis, case à cocher, champ de saisie et
compteur, avec des animations courtes et discrètes (survol, appui, focus, confirmation).

Tkinter n'offre que des boutons rectangulaires sans animation : ces composants sont dessinés sur un
Canvas (rectangle aux coins arrondis, texte) et leurs couleurs passent en fondu d'un état à l'autre
(bureau/animation.py). Les tailles sont calculées à partir de la hauteur de la police : elles suivent la
mise à l'échelle de Windows (écrans à haute résolution). Aucun calcul de la norme ici.
"""

import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont

from bureau.animation import INTERVALLE_MS, adoucir, melanger, nombre_d_images

# ---- Couleurs : thème sombre aux couleurs de la marque (marque/couleurs.md) ----
# Demande de Gabriel : interface sombre, inspirée des belles interfaces (cartes arrondies, contrastes doux,
# accents de couleur), en gardant les couleurs de Datum. L'orange brûlé de la marque reste la couleur
# d'action (bouton « Calculer ») et le sable, la couleur du texte. Les teintes sombres sont des gris
# neutres proches du charbon de la marque (#333333). Le vert forêt et l'orange de la marque sont trop
# foncés pour être lus sur un fond sombre : leurs versions claires servent au texte et aux accents.
# Contrastes (norme WCAG, texte normal : au moins 4.5) : sable sur carte 14.6 ; texte secondaire sur
# carte 6.1 ; blanc sur orange brûlé 5.4 ; orange clair sur fond 7.6 ; vert clair sur carte 5.9 ;
# rouge clair sur carte 5.6.
SABLE = "#F4F1EA"  # texte principal (couleur de la marque)
ORANGE = "#9E5A00"  # bouton principal (orange brûlé de la marque)
VERT_FORET = "#233614"  # vert forêt de la marque (fond de la confirmation « Copié »)
FOND = "#1B1B1B"  # fond de la fenêtre
CARTE = "#252525"  # fond des cartes (résultat, historique)
SURFACE = "#2F2F2F"  # boutons secondaires, champ de saisie
SURFACE_SURVOL = "#393939"
SURFACE_APPUI = "#444444"
BORDURE = "#3A3A3A"  # bordure des cartes et du champ
TEXTE = SABLE
TEXTE_SECONDAIRE = "#A9A396"  # sable assombri : conversions, aide
TEXTE_DISCRET = "#77736A"  # version (grand contraste non nécessaire)
ORANGE_SURVOL = "#B5690A"
ORANGE_APPUI = "#7F4800"
ORANGE_CLAIR = "#E39A3B"  # liens, focus, titres de section (orange de la marque éclairci)
VERT_CLAIR = "#86AD62"  # confirmation « Copié » (vert de la marque éclairci)
ROUGE_CLAIR = "#F2766B"  # erreur
DESACTIVE_FOND = "#262626"
DESACTIVE_TEXTE = "#5F5B54"
RAIL_ETEINT = "#4A4A4A"  # bordure de la case à cocher vide
SELECTION = "#33402A"  # ligne choisie de l'historique (vert forêt éclairci)
ECLAT = "#4A3418"  # éclat de la nouvelle ligne de l'historique (orange assombri)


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
        images = nombre_d_images(duree_ms) if self.actives else 1

        def image(numero: int) -> None:
            try:
                etape(courbe(numero / images))
            except tk.TclError:  # fenêtre fermée pendant l'animation
                self._en_cours.pop(cle, None)
                return
            if numero < images:
                self._en_cours[cle] = self.widget.after(INTERVALLE_MS, image, numero + 1)
                return
            self._en_cours.pop(cle, None)
            if fin is not None:
                fin()

        image(1)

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


def rectangle_arrondi(canevas: tk.Canvas, x1: float, y1: float, x2: float, y2: float, rayon: float,
                      **options) -> int:
    """
    Dessine un rectangle aux coins arrondis (polygone lissé : chaque coin est répété pour rester net).

    Args:
        canevas (tk.Canvas): Canevas où dessiner.
        x1, y1, x2, y2 (float): Coins en haut à gauche et en bas à droite, en pixels.
        rayon (float): Rayon des coins, en pixels (borné à la moitié de la hauteur et de la largeur).
        **options: Options du polygone (fill, outline, width).

    Returns:
        int: Identifiant de la forme dans le canevas.
    """
    r = min(rayon, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
              x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
              x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
    return canevas.create_polygon(points, smooth=True, splinesteps=16, **options)


class Bouton(tk.Canvas):
    """
    Bouton arrondi dessiné, avec fondu de couleur au survol, enfoncement à l'appui et contour au focus
    du clavier (Tab, puis Entrée ou Espace pour l'activer).

    Args:
        parent (tk.Misc): Élément qui contient le bouton.
        texte (str): Texte du bouton.
        commande (Callable[[], None]): Action au clic.
        animateur (Animateur): Animations de la fenêtre.
        police (tkfont.Font): Police du texte.
        principal (bool, optional): True : bouton plein orange (action principale) ; False : bouton
            blanc bordé. Default to False.
        fond (str, optional): Couleur derrière le bouton (coins). Default to FOND.
        carre (bool, optional): True : aussi large que haut (ex. « − » et « + »). Default to False.
    """

    def __init__(self, parent: tk.Misc, texte: str, commande: Callable[[], None], animateur: Animateur,
                 police: tkfont.Font, principal: bool = False, fond: str = FOND, carre: bool = False):
        ligne = police.metrics("linespace")
        self.hauteur = round(ligne * 1.9)
        self.largeur_min = self.hauteur if carre else round(police.measure(texte) + 2.2 * ligne)
        super().__init__(parent, width=self.largeur_min, height=self.hauteur, background=fond,
                         highlightthickness=0, borderwidth=0, takefocus=1, cursor="hand2")
        self.texte, self.commande, self.animateur, self.police = texte, commande, animateur, police
        self.principal, self.carre, self.actif = principal, carre, True
        self._cle = f"bouton-{id(self)}"
        self._survol = self._enfonce = self._focus = False
        # Texte de confirmation affiché (ex. « Copié ✓ »), ou None. Il reste affiché pendant toute sa
        # durée, même si la souris entre ou sort du bouton (le fondu de survol continue en dessous).
        self._confirmation = None
        # Couleurs selon l'état : (repos, survol, appui, texte)
        if principal:
            self._couleurs = (ORANGE, ORANGE_SURVOL, ORANGE_APPUI, "#FFFFFF")
        else:
            self._couleurs = (SURFACE, SURFACE_SURVOL, SURFACE_APPUI, TEXTE)
        self._couleur_actuelle = self._couleurs[0]
        self._dessiner()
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
        """Redessine le bouton avec la couleur actuelle (ou la confirmation en cours)."""
        texte = self.texte
        self.delete("all")
        largeur, hauteur = self.largeur_min, self.hauteur
        decalage = 1 if self._enfonce else 0  # le bouton « s'enfonce » d'un pixel à l'appui
        if not self.actif:
            fond_du_bouton, couleur_du_texte_par_defaut, bordure = DESACTIVE_FOND, DESACTIVE_TEXTE, DESACTIVE_FOND
        elif self._confirmation is not None:
            fond_du_bouton, couleur_du_texte_par_defaut, bordure = VERT_FORET, VERT_CLAIR, VERT_FORET
            texte = self._confirmation
        else:
            fond_du_bouton = self._couleur_actuelle
            couleur_du_texte_par_defaut = self._couleurs[3]
            bordure = fond_du_bouton  # pas de bordure : les surfaces se distinguent par leur teinte
        if self._focus and self.actif:
            bordure = ORANGE_CLAIR  # contour visible au clavier
        rectangle_arrondi(self, 1, 1 + decalage, largeur - 1, hauteur - 1, hauteur * 0.34,
                          fill=fond_du_bouton, outline=bordure, width=1.5 if self._focus else 1)
        self.create_text(largeur / 2, hauteur / 2 + decalage, text=texte, font=self.police,
                         fill=couleur_du_texte_par_defaut)

    def _fondre_vers(self, couleur: str, duree_ms: int = 90) -> None:
        """Fondu de la couleur actuelle vers une autre couleur."""
        depart = self._couleur_actuelle

        def etape(t: float) -> None:
            self._couleur_actuelle = melanger(depart, couleur, t)
            self._dessiner()

        self.animateur.lancer(self._cle, duree_ms, etape)

    # ---- états ----
    def _changer_survol(self, survol: bool) -> None:
        self._survol = survol
        if not survol:
            self._enfonce = False
        if self.actif:
            self._fondre_vers(self._couleurs[1] if survol else self._couleurs[0])

    def _changer_focus(self, focus: bool) -> None:
        self._focus = focus
        self._dessiner()

    def _appuyer(self, _evenement: tk.Event) -> None:
        if not self.actif:
            return
        self._enfonce = True
        self.animateur.arreter(self._cle)
        self._couleur_actuelle = self._couleurs[2]
        self._dessiner()

    def _relacher(self, evenement: tk.Event) -> None:
        if not self.actif or not self._enfonce:
            return
        self._enfonce = False
        # Clic seulement si la souris est encore sur le bouton (on peut annuler en glissant hors du bouton)
        dedans = 0 <= evenement.x <= self.largeur_min and 0 <= evenement.y <= self.hauteur
        self._fondre_vers(self._couleurs[1] if dedans else self._couleurs[0], 120)
        if dedans:
            self.commande()

    def _activer(self) -> str:
        """Entrée ou Espace sur le bouton qui a le focus : bref enfoncement, puis l'action."""
        if self.actif:
            self._couleur_actuelle = self._couleurs[2]
            self._dessiner()
            self._fondre_vers(self._couleurs[1] if self._survol else self._couleurs[0], 150)
            self.commande()
        return "break"

    def configurer(self, actif: bool) -> None:
        """Active ou désactive le bouton (désactivé : grisé, sans effet au clic)."""
        if actif == self.actif:
            return
        self.actif = actif
        self.configure(cursor="hand2" if actif else "arrow", takefocus=1 if actif else 0)
        self._couleur_actuelle = self._couleurs[1] if (actif and self._survol) else self._couleurs[0]
        self._dessiner()

    def confirmer(self, texte: str, duree_ms: int = 1300) -> None:
        """
        Confirmation brève dans le bouton (ex. « Copié ✓ » après « Copier la valeur ») : fond vert forêt
        et texte vert clair pendant duree_ms, puis retour en fondu à l'apparence normale.

        Args:
            texte (str): Texte de confirmation.
            duree_ms (int, optional): Durée d'affichage, en millisecondes. Default to 1300.
        """
        self.animateur.arreter(self._cle)
        self._confirmation = texte
        self._dessiner()

        def retour() -> None:
            self._confirmation = None
            # Fondu du vert forêt vers la couleur de l'état actuel (survolé ou non)
            self._couleur_actuelle = VERT_FORET
            self._fondre_vers(self._couleurs[1] if self._survol else self._couleurs[0], 200)

        # Clé à part : le fondu de survol (self._cle) n'annule pas le retour prévu
        self.animateur.attendre(f"{self._cle}-confirmation", duree_ms, retour)


class CaseACocher(tk.Canvas):
    """
    Case à cocher dessinée (demande de Gabriel : un crochet orange) : cochée, la case passe en fondu au
    fond orange brûlé et un crochet blanc apparaît ; décochée, elle redevient une case vide bordée.

    Args:
        parent (tk.Misc): Élément qui contient la case.
        variable (tk.BooleanVar): État (True : cochée).
        commande (Callable[[], None]): Action après chaque changement.
        animateur (Animateur): Animations de la fenêtre.
        police (tkfont.Font): Police de référence pour la taille.
        fond (str, optional): Couleur derrière la case. Default to FOND.
    """

    def __init__(self, parent: tk.Misc, variable: tk.BooleanVar, commande: Callable[[], None],
                 animateur: Animateur, police: tkfont.Font, fond: str = FOND):
        self.cote = round(police.metrics("linespace") * 1.05)
        super().__init__(parent, width=self.cote, height=self.cote, background=fond, highlightthickness=0,
                         borderwidth=0, takefocus=1, cursor="hand2")
        self.variable, self.commande, self.animateur = variable, commande, animateur
        self._cle = f"case-{id(self)}"
        self._focus = False
        self._avancement = 1.0 if variable.get() else 0.0  # 0 : vide ; 1 : cochée
        self._dessiner()
        self.bind("<ButtonRelease-1>", lambda _e: self.basculer())
        self.bind("<space>", lambda _e: self.basculer())
        self.bind("<Return>", lambda _e: self.basculer())
        self.bind("<FocusIn>", lambda _e: self._changer_focus(True))
        self.bind("<FocusOut>", lambda _e: self._changer_focus(False))

    def _changer_focus(self, focus: bool) -> None:
        self._focus = focus
        self._dessiner()

    def _dessiner(self) -> None:
        self.delete("all")
        c, a = self.cote, self._avancement
        fond = melanger(SURFACE, ORANGE, a)
        bordure = ORANGE_CLAIR if self._focus else melanger(RAIL_ETEINT, ORANGE, a)
        rectangle_arrondi(self, 1, 1, c - 1, c - 1, c * 0.28, fill=fond, outline=bordure,
                          width=1.5 if self._focus else 1)
        if a > 0:
            # Crochet blanc qui apparaît en fondu : deux segments (bas à gauche, puis haut à droite)
            self.create_line(c * 0.26, c * 0.52, c * 0.43, c * 0.70, c * 0.75, c * 0.32,
                             fill=melanger(fond, "#FFFFFF", a), width=max(2, c * 0.12),
                             capstyle="round", joinstyle="round")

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


class Champ(tk.Canvas):
    """
    Champ de saisie aux coins arrondis : la bordure passe en fondu à l'orange clair quand le champ a le
    focus et au rouge clair après une erreur.

    Args:
        parent (tk.Misc): Élément qui contient le champ.
        variable (tk.StringVar): Texte du champ.
        animateur (Animateur): Animations de la fenêtre.
        police (tkfont.Font): Police du texte entré.
        largeur (int): Largeur, en pixels.
        fond (str, optional): Couleur derrière le champ (coins). Default to FOND.
    """

    def __init__(self, parent: tk.Misc, variable: tk.StringVar, animateur: Animateur, police: tkfont.Font,
                 largeur: int, fond: str = FOND):
        ligne = police.metrics("linespace")
        self.hauteur = round(ligne * 1.85)
        self.largeur = largeur
        super().__init__(parent, width=largeur, height=self.hauteur, background=fond,
                         highlightthickness=0, borderwidth=0)
        self.animateur = animateur
        self._cle = f"champ-{id(self)}"
        self._bordure = BORDURE
        self._forme = None
        self.entree = tk.Entry(self, textvariable=variable, font=police, relief="flat", borderwidth=0,
                               highlightthickness=0, background=SURFACE, foreground=TEXTE,
                               insertbackground=ORANGE_CLAIR, insertwidth=2, selectbackground=ORANGE,
                               selectforeground="#FFFFFF")
        self._dessiner()
        marge = round(ligne * 0.6)
        self.create_window(marge, self.hauteur / 2, window=self.entree, anchor="w",
                           width=largeur - 2 * marge, height=ligne + 4)
        self.bind("<Button-1>", lambda _e: self.entree.focus_set())
        self.entree.bind("<FocusIn>", lambda _e: self.colorer(ORANGE_CLAIR), add="+")
        self.entree.bind("<FocusOut>", lambda _e: self.colorer(BORDURE), add="+")

    def _dessiner(self) -> None:
        if self._forme is not None:
            self.delete(self._forme)
        self._forme = rectangle_arrondi(self, 1, 1, self.largeur - 1, self.hauteur - 1, self.hauteur * 0.3,
                                        fill=SURFACE, outline=self._bordure, width=1.6)
        self.tag_lower(self._forme)

    def colorer(self, couleur: str, duree_ms: int = 120) -> None:
        """Fondu de la bordure vers une couleur (orange au focus, rouge après une erreur)."""
        depart = self._bordure

        def etape(t: float) -> None:
            self._bordure = melanger(depart, couleur, t)
            self._dessiner()

        self.animateur.lancer(self._cle, duree_ms, etape)


class Compteur(tk.Frame):
    """
    Compteur « − valeur + » (ex. chiffres significatifs de 1 à 10) ; les boutons se désactivent aux bornes.

    Args:
        parent (tk.Misc): Élément qui contient le compteur.
        variable (tk.IntVar): Valeur.
        minimum (int): Plus petite valeur permise.
        maximum (int): Plus grande valeur permise.
        commande (Callable[[], None]): Action après chaque changement.
        animateur (Animateur): Animations de la fenêtre.
        police (tkfont.Font): Police des boutons et de la valeur.
        fond (str, optional): Couleur de fond. Default to FOND.
    """

    def __init__(self, parent: tk.Misc, variable: tk.IntVar, minimum: int, maximum: int,
                 commande: Callable[[], None], animateur: Animateur, police: tkfont.Font, fond: str = FOND):
        super().__init__(parent, background=fond)
        self.variable, self.minimum, self.maximum, self.commande = variable, minimum, maximum, commande
        self.moins = Bouton(self, "−", lambda: self.changer(-1), animateur, police, fond=fond, carre=True)
        self.valeur = tk.Label(self, textvariable=variable, font=police, background=fond, foreground=TEXTE,
                               width=2)
        self.plus = Bouton(self, "+", lambda: self.changer(+1), animateur, police, fond=fond, carre=True)
        self.moins.pack(side="left")
        self.valeur.pack(side="left", padx=2)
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
    Carte aux coins arrondis (fond plus clair que la fenêtre, fine bordure), qui contient un cadre
    (self.interieur) où placer des éléments.

    Args:
        parent (tk.Misc): Élément qui contient la carte.
        largeur (int): Largeur, en pixels.
        hauteur (int): Hauteur, en pixels.
        rayon (float): Rayon des coins, en pixels.
        marge (int): Marge intérieure, en pixels.
        fond (str, optional): Couleur derrière la carte (coins). Default to FOND.
    """

    def __init__(self, parent: tk.Misc, largeur: int, hauteur: int, rayon: float, marge: int,
                 fond: str = FOND):
        super().__init__(parent, width=largeur, height=hauteur, background=fond, highlightthickness=0,
                         borderwidth=0)
        self.largeur, self.hauteur, self.rayon, self.marge = largeur, hauteur, rayon, marge
        self.interieur = tk.Frame(self, background=CARTE)
        self._fenetre = self.create_window(marge, marge, window=self.interieur, anchor="nw",
                                           width=largeur - 2 * marge, height=hauteur - 2 * marge)
        self._forme = None
        self._dessiner()

    def _dessiner(self) -> None:
        if self._forme is not None:
            self.delete(self._forme)
        self._forme = rectangle_arrondi(self, 1, 1, self.largeur - 1, self.hauteur - 1, self.rayon,
                                        fill=CARTE, outline=BORDURE, width=1)
        self.tag_lower(self._forme)

    def changer_la_hauteur(self, hauteur: int) -> None:
        """Change la hauteur de la carte (et de son cadre intérieur), en pixels."""
        if hauteur == self.hauteur:
            return
        self.hauteur = hauteur
        self.configure(height=hauteur)
        self.itemconfigure(self._fenetre, height=hauteur - 2 * self.marge)
        self._dessiner()
