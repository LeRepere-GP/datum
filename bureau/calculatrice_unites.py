"""
Datum - Calculatrice d'unités, application de bureau (Windows) : une petite fenêtre à garder ouverte
pendant le travail.

Même calculatrice que la page Streamlit (pages/2_Calculatrice d unites.py, issue #100) : le calcul et les
textes du résultat viennent du moteur (moteur.commun.calculatrice), donc les deux donnent exactement le
même résultat. Cette fenêtre ne fait que lire le texte, afficher le résultat et garder l'historique de la
séance (bureau/historique.py). Aucune formule de la norme ici, seulement des conversions d'unités.

Interface : Tkinter (livré avec Python, aucune dépendance à installer). L'exécutable Windows (.exe) est
construit par PyInstaller (bureau/construire_exe.py), automatiquement sur GitHub
(.github/workflows/calculatrice-bureau.yml).

Lancer depuis le code (à la racine du dépôt) :  python -m bureau.calculatrice_unites
Vérification automatique (sans intervention) :  python -m bureau.calculatrice_unites --verification
"""

import sys
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import font as tkfont

# Racine du dépôt dans le chemin d'importation, pour lancer aussi le fichier directement
# (python bureau/calculatrice_unites.py) : le moteur est importé depuis la racine.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bureau.animation import composantes, secousse  # noqa: E402
from bureau.composants import (  # noqa: E402
    Animateur,
    Bouton,
    Carte,
    CaseACocher,
    Champ,
    Compteur,
    InterrupteurDeTheme,
    etiquette,
    marge_de_l_ombre,
)
from bureau.historique import Historique, valeur_a_copier  # noqa: E402
from bureau.preferences import (  # noqa: E402
    THEMES,
    ecrire_le_theme,
    fichier_des_preferences,
    lire_le_theme,
)
from bureau.theme import COULEURS, Theme  # noqa: E402
from moteur import VERSION  # noqa: E402
from moteur.commun.calculatrice import (  # noqa: E402
    CHIFFRES_MAXIMUM,
    CHIFFRES_MINIMUM,
    CHIFFRES_PAR_DEFAUT,
    EXEMPLES,
    calculer,
    textes_du_resultat,
)

TITRE = "Datum - Calculatrice d'unités"

# Aperçu pendant la frappe : le résultat est affiché à 65 % de sa couleur (mélangé au fond de la carte),
# pour le distinguer d'un résultat confirmé par Entrée
PROPORTION_DE_L_APERCU = 0.65

# Durée du fondu entre le clair et le sombre, comme dans la maquette, en millisecondes
DUREE_DU_CHANGEMENT_DE_THEME = 400

# Raccourcis clavier affichés en petit au bas de la fenêtre (touche, puis action)
RACCOURCIS = "Entrée garder · Ctrl+C copier · ↑↓ historique · Échap vider"

# Expression de la vérification automatique (--verification) et résultat attendu, calculé à la main
# (issue #100) : 8 po x 600 mm = 203.2 mm x 600 mm = 121 920 mm² = 0.121 92 m², donc « 0.122 m² »
# avec 3 chiffres significatifs.
EXPRESSION_DE_VERIFICATION = '8" x 600 mm en m²'
RESULTAT_DE_VERIFICATION = "0.122 m²"


def _fichier_inclus(nom: str) -> Path:
    """
    Chemin d'un fichier livré avec l'application (ex. l'icône).

    Dans l'exécutable, PyInstaller décompresse les fichiers ajoutés (--add-data) dans un dossier
    temporaire donné par sys._MEIPASS ; depuis le code, ils sont à côté de ce fichier.

    Args:
        nom (str): Nom du fichier (ex. « icone.png »).

    Returns:
        Path: Chemin du fichier.
    """
    dossier = getattr(sys, "_MEIPASS", None)
    return Path(dossier) / nom if dossier else Path(__file__).resolve().parent / nom


def _ecran_net_sous_windows() -> None:
    """
    Sous Windows, déclare l'application « sensible à la résolution » (DPI) : sans cela, Windows agrandit
    la fenêtre comme une image et le texte est flou sur un écran à haute résolution. Sans effet ailleurs.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # 1 : selon la résolution de l'écran principal
    except (AttributeError, OSError):
        pass  # ancienne version de Windows : la fenêtre reste utilisable, seulement moins nette


def _animations_du_systeme() -> bool:
    """
    Sous Windows, respecte le réglage d'accessibilité « Afficher les animations dans Windows » : s'il est
    désactivé, la fenêtre passe directement à l'état final de chaque animation. Ailleurs : True.

    Returns:
        bool: True si les animations sont permises.
    """
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        permises = ctypes.c_bool(True)
        # SPI_GETCLIENTAREAANIMATION (0x1042) : réglage des animations de Windows
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(permises), 0)
        return bool(permises.value)
    except (AttributeError, OSError):
        return True


def _barre_de_titre(racine: tk.Tk, theme: str) -> None:
    """
    Sous Windows, barre de titre assortie à la fenêtre : claire ou sombre (Windows 10 2004 et plus,
    DWMWA_USE_IMMERSIVE_DARK_MODE = 20) et de la couleur exacte du fond (Windows 11, DWMWA_CAPTION_COLOR
    = 35). Sans effet ailleurs ou sur une version plus ancienne.

    Args:
        racine (tk.Tk): Fenêtre principale, déjà affichée ou non.
        theme (str): « clair » ou « sombre ».
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        racine.update_idletasks()  # la fenêtre de Windows doit exister
        fenetre_windows = ctypes.windll.user32.GetParent(racine.winfo_id())
        rouge, vert, bleu = composantes(COULEURS[theme]["fond"])
        # Windows écrit les couleurs dans l'ordre bleu, vert, rouge (COLORREF, 0x00BBGGRR)
        for attribut, valeur in ((20, int(theme == "sombre")), (35, bleu << 16 | vert << 8 | rouge)):
            donnee = ctypes.c_int(valeur)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(fenetre_windows, attribut, ctypes.byref(donnee),
                                                       ctypes.sizeof(donnee))
    except (AttributeError, OSError):
        pass  # barre de titre de Windows : seulement moins assortie


class Fenetre:
    """
    Fenêtre de la calculatrice : petite, de taille fixe, sombre et au premier plan par défaut, pour rester
    à portée de main au-dessus des autres logiciels (demandes de Gabriel). Style « doux » : reliefs et
    creux de la même couleur que la fenêtre, un seul accent orange (bureau/theme.py).

    De haut en bas : en-tête (titre, case « Premier plan », clair ou sombre), champ de saisie, boutons et
    chiffres significatifs, carte du résultat, historique de la séance.

    Rapidité : le résultat s'affiche **pendant la frappe** (aperçu, atténué) ; Entrée le confirme
    (couleur pleine) et l'ajoute à l'historique. Une saisie incomplète (ex. « 8" x ») ne montre pas
    d'erreur pendant la frappe : l'erreur n'est affichée qu'à Entrée.

    Animations courtes et discrètes (bureau/composants.py) : boutons qui s'enfoncent, contour du
    champ orange au focus, résultat confirmé qui s'illumine, confirmation « Copié », petite secousse du
    champ et contour rouge après une erreur, éclat de la nouvelle ligne de l'historique, fondu entre le
    clair et le sombre. Aucune ne retarde un résultat : le texte change toujours avant l'animation.

    Raccourcis : Entrée calcule ; Échap vide le champ ; flèches haut et bas dans le champ : reprendre les
    expressions de l'historique ; double-clic sur une ligne de l'historique : la reprendre ; Ctrl+C :
    copier la valeur (sauf si du texte est sélectionné dans le champ).

    Args:
        racine (tk.Tk): Fenêtre principale de Tkinter.
        animations (bool, optional): False : aucune animation (état final tout de suite). Default to True.
        theme (str, optional): Thème de départ, « sombre » ou « clair ». Default to "sombre".
        garder_le_theme (Callable[[str], None] | None, optional): Reçoit le thème choisi avec
            l'interrupteur, pour la prochaine séance. Default to None (choix non gardé).
    """

    def __init__(self, racine: tk.Tk, animations: bool = True, theme: str = THEMES[0],
                 garder_le_theme: Callable[[str], None] | None = None):
        self.racine = racine
        self.theme = Theme(theme)
        self._garder_le_theme = garder_le_theme
        self.animateur = Animateur(racine, actives=animations)
        self.historique = Historique()
        # Calcul affiché (aperçu pendant la frappe ou calcul confirmé), réaffiché quand les chiffres
        # significatifs changent. None : rien d'affiché ou erreur.
        self.calcul_affiche = None
        # True si le calcul affiché est un aperçu (pas encore confirmé par Entrée)
        self.apercu = False
        # Position dans l'historique pendant qu'on le parcourt avec les flèches (-1 : saisie libre)
        self.position_dans_l_historique = -1
        # Texte entré avant de parcourir l'historique, remis par la flèche bas
        self.saisie_en_cours = ""
        # Couleur du résultat : rôle du thème et proportion (1 : pleine ; moins : mélangée au fond)
        self._couleur_du_resultat = ("contour", 1.0)
        # Ligne de l'historique sous la souris (fond plus clair), ou None
        self._ligne_survolee = None

        racine.title(TITRE)
        racine.resizable(False, False)  # taille fixe : petite fenêtre qui reste au même endroit
        try:
            self._icone = tk.PhotoImage(file=str(_fichier_inclus("icone.png")))  # gardée : sinon effacée
            racine.iconphoto(True, self._icone)
        except tk.TclError:
            pass  # icône absente : la fenêtre garde l'icône par défaut

        self._polices()
        self._construire()
        self.theme.suivre(self._recolorer)
        # Premier plan par défaut : la fenêtre reste visible au-dessus des autres logiciels
        self._appliquer_premier_plan()
        _barre_de_titre(racine, theme)
        # Ctrl+C copie la valeur du résultat (demande de Gabriel), sauf si du texte est sélectionné dans
        # le champ : Ctrl+C copie alors ce texte, comme partout ailleurs. Majuscule : verrouillage des
        # majuscules ou Maj enfoncée.
        for touche in ("<Control-c>", "<Control-C>"):
            racine.bind_all(touche, self._ctrl_c)
        self.champ.entree.focus_set()

    # ---- apparence ----
    def _polices(self) -> None:
        """
        Polices de la fenêtre. Segoe UI : police de Windows (Segoe UI Semibold pour les titres et le
        résultat). Ailleurs (essais), la famille de la police par défaut de Tk.
        """
        if sys.platform == "win32":
            famille, famille_grasse, poids = "Segoe UI", "Segoe UI Semibold", "normal"
        else:
            famille = tkfont.nametofont("TkDefaultFont").actual("family")
            famille_grasse, poids = famille, "bold"
        self.police = tkfont.Font(family=famille, size=10)
        self.police_petite = tkfont.Font(family=famille, size=9)
        self.police_titre = tkfont.Font(family=famille_grasse, size=11, weight=poids)
        self.police_section = tkfont.Font(family=famille_grasse, size=9, weight=poids)
        self.police_action = tkfont.Font(family=famille_grasse, size=10, weight=poids)
        self.police_champ = tkfont.Font(family=famille, size=13)
        self.police_resultat = tkfont.Font(family=famille_grasse, size=20, weight=poids)
        self.police_historique = tkfont.Font(family=famille, size=10)
        # Unité de mesure de la fenêtre : la hauteur d'une ligne de texte, qui suit la mise à l'échelle de
        # Windows. Toutes les marges et les largeurs en sont des multiples.
        self.ligne = self.police.metrics("linespace")

    def _cadre(self, parent: tk.Misc, **options) -> tk.Frame:
        """Cadre sans bordure, de la couleur de la fenêtre."""
        cadre = tk.Frame(parent, **options)
        self.theme.suivre(lambda: cadre.configure(background=self.theme["fond"]))
        return cadre

    def _construire(self) -> None:
        """Place les éléments de la fenêtre, de haut en bas."""
        ligne, theme = self.ligne, self.theme
        # Bord gauche et droit communs à toutes les formes. Un bouton ou une carte en relief a une ombre
        # tout autour, comprise dans son image : il est placé plus près du bord d'autant (marge - ombre).
        marge = round(ligne * 0.95)
        ombre = marge_de_l_ombre(ligne)  # d'un bouton
        grande_ombre = marge_de_l_ombre(ligne, grande=True)  # de la carte du résultat
        largeur = round(ligne * 25)  # largeur du contenu : environ 450 px à l'échelle 100 %
        self.largeur = largeur
        self._marge = marge
        rayon = ligne * 1.1  # coins des cartes
        cadre = self._cadre(self.racine, pady=round(marge * 0.7))
        cadre.pack()

        # En-tête : titre à gauche ; case « Premier plan » et interrupteur clair ou sombre à droite. Pas de
        # symbole ici (demande de Gabriel : il ressort mal en petit) ; il reste l'icône de la barre de titre.
        entete = self._cadre(cadre)
        entete.pack(fill="x", padx=marge)
        etiquette(entete, theme, text="Calculatrice d'unités", font=self.police_titre).pack(side="left")
        self.interrupteur = InterrupteurDeTheme(entete, self.changer_de_theme, theme, self.police)
        self.interrupteur.pack(side="right", padx=(round(ligne * 0.7), 0))
        self.au_premier_plan = tk.BooleanVar(value=True)
        self.case_premier_plan = CaseACocher(entete, self.au_premier_plan, self._appliquer_premier_plan,
                                             self.animateur, theme, self.police)
        self.case_premier_plan.pack(side="right")
        premier_plan = etiquette(entete, theme, "secondaire", text="Premier plan", font=self.police_petite,
                                 cursor="hand2")
        premier_plan.pack(side="right", padx=(0, 6))
        premier_plan.bind("<Button-1>", lambda _e: self.case_premier_plan.basculer())

        # Champ de saisie, dans une zone de taille fixe aussi large que la fenêtre : la secousse après une
        # erreur déplace le champ dans cette zone (place), sans le couper ni changer la taille de la fenêtre
        self.saisie = tk.StringVar()
        self.zone_du_champ = self._cadre(cadre)
        self.zone_du_champ.pack(fill="x", pady=(round(ligne * 0.7), 0))
        self.champ = Champ(self.zone_du_champ, self.saisie, self.animateur, theme, self.police_champ, largeur)
        self.zone_du_champ.configure(width=largeur + 2 * marge, height=self.champ.hauteur)
        self.zone_du_champ.pack_propagate(False)
        self.champ.place(x=marge, y=0)
        entree = self.champ.entree
        entree.bind("<Return>", lambda _e: self.calculer())
        entree.bind("<KP_Enter>", lambda _e: self.calculer())
        entree.bind("<Escape>", lambda _e: self.vider())
        entree.bind("<Up>", lambda _e: self._parcourir(+1))
        entree.bind("<Down>", lambda _e: self._parcourir(-1))
        # Aperçu pendant la frappe : chaque changement du texte relance le calcul
        self.saisie.trace_add("write", lambda *_arguments: self._programmer_l_apercu())
        etiquette(cadre, theme, "secondaire", font=self.police_petite, anchor="w",
                  text=f"Ex. : {EXEMPLES[0]}  ·  « en » ou « -> » : unité voulue",
                  ).pack(fill="x", padx=marge + round(ligne * 0.5), pady=(5, 0))

        # Boutons à gauche, chiffres significatifs à droite
        actions = self._cadre(cadre)
        actions.pack(fill="x", padx=marge - ombre, pady=(round(ligne * 0.25), 0))
        self.bouton_calculer = Bouton(actions, "Calculer", self.calculer, self.animateur, theme,
                                      self.police_action, principal=True)
        self.bouton_calculer.pack(side="left")
        self.bouton_copier = Bouton(actions, "Copier la valeur", self.copier, self.animateur, theme,
                                    self.police)
        self.bouton_copier.pack(side="left")
        self.bouton_copier.configurer(False)
        self.chiffres = tk.IntVar(value=CHIFFRES_PAR_DEFAUT)
        self.compteur = Compteur(actions, self.chiffres, CHIFFRES_MINIMUM, CHIFFRES_MAXIMUM, self.reafficher,
                                 self.animateur, theme, self.police)
        self.compteur.pack(side="right")
        etiquette(actions, theme, "secondaire", text="Ch. significatifs",
                  font=self.police_petite).pack(side="right")

        # Carte du résultat, en relief. Hauteur prévue pour le pire cas : une ligne de résultat et 4 lignes
        # de conversions (ex. un moment avec 10 chiffres significatifs). Un texte plus long agrandit la
        # carte (_ajuster_la_carte) : rien n'est jamais coupé.
        interieur = round(ligne * 0.85)
        self._marge_du_resultat = interieur
        self._hauteur_de_la_carte = (2 * interieur + self.police_resultat.metrics("linespace") + 2
                                     + 4 * self.police_petite.metrics("linespace"))
        self.carte = Carte(cadre, theme, largeur, self._hauteur_de_la_carte, rayon, interieur, ligne)
        self.carte.pack(padx=marge - grande_ombre)
        largeur_du_texte = largeur - 2 * interieur
        # Couleur du résultat : gérée à part (_colorer_le_resultat), car elle dépend aussi de son état
        self.resultat = tk.Label(self.carte.interieur, text="", font=self.police_resultat, borderwidth=0,
                                 anchor="w", justify="left", wraplength=largeur_du_texte)
        self.resultat.pack(fill="x")
        self.conversions = etiquette(self.carte.interieur, theme, "secondaire", text="",
                                     font=self.police_petite, anchor="w", justify="left",
                                     wraplength=largeur_du_texte)
        self.conversions.pack(fill="x", pady=(2, 0))
        self._afficher_l_accueil()

        # Historique de la séance, en creux : double-clic sur une ligne la reprend dans le champ
        titre_historique = self._cadre(cadre)
        titre_historique.pack(fill="x", padx=marge, pady=(0, 5))
        etiquette(titre_historique, theme, "secondaire", text="Historique",
                  font=self.police_section).pack(side="left", padx=(round(ligne * 0.5), 0))
        self.lien_effacer = etiquette(titre_historique, theme, "accent", text="Effacer",
                                      font=self.police_petite, cursor="hand2")
        self.lien_effacer.pack(side="right", padx=(0, round(ligne * 0.5)))
        self.lien_effacer.bind("<Button-1>", lambda _e: self.effacer_l_historique())
        self.lien_effacer.bind("<Enter>", lambda _e: self.lien_effacer.configure(font=self._souligne()))
        self.lien_effacer.bind("<Leave>", lambda _e: self.lien_effacer.configure(font=self.police_petite))

        hauteur_d_une_ligne = self.police_historique.metrics("linespace") + 2
        marge_de_la_liste = round(ligne * 0.6)
        boite = Carte(cadre, theme, largeur, 5 * hauteur_d_une_ligne + 2 * marge_de_la_liste + 4, rayon,
                      marge_de_la_liste, ligne, creux=True)
        boite.pack(padx=marge)
        self.liste = tk.Listbox(
            boite.interieur, height=5, activestyle="none", font=self.police_historique, highlightthickness=0,
            borderwidth=0, relief="flat", cursor="hand2", width=1,
        )
        self.liste.pack(fill="both", expand=True)
        self.liste.bind("<Double-Button-1>", lambda _e: self._reprendre())
        self.liste.bind("<Return>", lambda _e: self._reprendre())
        self.liste.bind("<Motion>", self._survoler_la_liste)
        self.liste.bind("<Leave>", lambda _e: self._survoler_la_liste(None))

        # Pied : raccourcis clavier en petit et discrets à gauche (demande de Gabriel), version à droite.
        # Chaque touche est suivie de son action, en mots simples.
        pied = self._cadre(cadre)
        pied.pack(fill="x", padx=marge, pady=(round(ligne * 0.5), 0))
        etiquette(pied, theme, "secondaire", text=f"Datum {VERSION}",
                  font=self.police_petite).pack(side="right")
        etiquette(pied, theme, "secondaire", text=RACCOURCIS, font=self.police_petite,
                  anchor="w").pack(side="left")

    # ---- thème ----
    def _recolorer(self) -> None:
        """Couleurs du thème pour ce qui n'est pas un composant : fenêtre, résultat et historique."""
        theme = self.theme
        self.racine.configure(background=theme["fond"])
        self.resultat.configure(background=theme["fond"])
        self._colorer_le_resultat(*self._couleur_du_resultat)
        self.liste.configure(background=theme["fond"], foreground=theme["texte"],
                             selectbackground=theme["contour"], selectforeground=theme["texte"])
        if self._ligne_survolee is not None and self._ligne_survolee < self.liste.size():
            self.liste.itemconfigure(self._ligne_survolee, background=theme.entre("fond", "contour", 0.45))

    def changer_de_theme(self) -> None:
        """Passe du sombre au clair, ou l'inverse : la pastille glisse et toutes les couleurs changent."""
        nouveau = "clair" if self.theme.nom == "sombre" else "sombre"
        recolorer_tout = self.theme.changer(nouveau)
        depart = self.interrupteur.position

        def etape(t: float) -> None:
            self.interrupteur.glisser(depart, t)
            recolorer_tout(t)

        self.animateur.lancer("theme", DUREE_DU_CHANGEMENT_DE_THEME, etape)
        _barre_de_titre(self.racine, nouveau)
        if self._garder_le_theme is not None:
            self._garder_le_theme(nouveau)

    def _colorer_le_resultat(self, role: str, proportion: float = 1.0) -> None:
        """
        Couleur du résultat principal, gardée pour la remettre si le thème change.

        Args:
            role (str): Rôle du thème (« texte », « erreur », « contour »).
            proportion (float, optional): 1 : couleur pleine ; moins : mélangée au fond (aperçu). Default
                to 1.0.
        """
        self._couleur_du_resultat = (role, proportion)
        self.resultat.configure(foreground=self.theme.entre("fond", role, proportion))

    def _souligne(self) -> tkfont.Font:
        """Police du lien « Effacer » survolé (soulignée)."""
        police = self.police_petite.copy()
        police.configure(underline=True)
        self._police_soulignee = police  # gardée : sinon effacée
        return police

    def _afficher_l_accueil(self) -> None:
        """Carte du résultat sans calcul : une invitation discrète."""
        self.resultat.configure(text="—", font=self.police_resultat)
        self._colorer_le_resultat("contour")
        self.conversions.configure(text="Le résultat s'affiche pendant la frappe ; Entrée le garde.")

    def _ajuster_la_carte(self) -> None:
        """
        Agrandit la carte du résultat si le texte affiché dépasse sa hauteur prévue (cas rare, ex. un très
        long message d'erreur), pour que rien ne soit coupé ; sinon, elle garde sa hauteur prévue.
        """
        self.carte.update_idletasks()
        requise = (2 * self._marge_du_resultat + self.resultat.winfo_reqheight() + 2
                   + self.conversions.winfo_reqheight())
        self.carte.changer_la_hauteur(max(self._hauteur_de_la_carte, requise))

    # ---- animations ----
    def _illuminer(self) -> None:
        """
        Le résultat passe en fondu de la teinte de l'aperçu (atténuée) à sa couleur pleine : Entrée
        « confirme » le résultat déjà affiché, sans attente.
        """
        def etape(t: float) -> None:
            self._colorer_le_resultat("texte", PROPORTION_DE_L_APERCU + (1 - PROPORTION_DE_L_APERCU) * t)

        self.animateur.lancer("resultat", 160, etape)

    def _secouer(self) -> None:
        """
        Petite secousse horizontale du champ après une erreur (quelques pixels, amortie). Le champ bouge
        dans sa zone de taille fixe : la fenêtre ne change pas de taille.
        """
        amplitude = self.ligne * 0.35

        def etape(t: float) -> None:
            self.champ.place_configure(x=self._marge + round(secousse(t, amplitude)))

        self.animateur.lancer("secousse", 260, etape, courbe=lambda t: t)

    def _eclat_de_la_nouvelle_ligne(self) -> None:
        """La nouvelle ligne de l'historique s'éclaire brièvement (un peu d'orange, puis le fond de la liste)."""
        def etape(t: float) -> None:
            if self.liste.size():
                # À la fin, "" remet le fond de la liste, qui suit le thème
                self.liste.itemconfigure(
                    0, background=self.theme.entre("fond", "accent", 0.25 * (1 - t)) if t < 1 else "")

        self.animateur.lancer("eclat", 600, etape)

    def _survoler_la_liste(self, evenement: tk.Event | None) -> None:
        """Fond plus clair sous la ligne de l'historique survolée par la souris."""
        index = None
        if evenement is not None and self.liste.size():
            index = self.liste.nearest(evenement.y)
            boite = self.liste.bbox(index)
            if boite is None or not (boite[1] <= evenement.y <= boite[1] + boite[3]):
                index = None
        if index == self._ligne_survolee:
            return
        if self._ligne_survolee is not None and self._ligne_survolee < self.liste.size():
            self.liste.itemconfigure(self._ligne_survolee, background="")  # "" : fond de la liste
        if index is not None:
            self.animateur.arreter("eclat")  # le survol remplace l'éclat de la nouvelle ligne
            self.liste.itemconfigure(0, background="")
            self.liste.itemconfigure(index, background=self.theme.entre("fond", "contour", 0.45))
        self._ligne_survolee = index

    # ---- aperçu pendant la frappe ----
    def _programmer_l_apercu(self) -> None:
        """
        Relance l'aperçu peu après la dernière touche (40 ms) : assez court pour paraître instantané,
        assez long pour ne pas recalculer à chaque touche d'une saisie rapide.
        """
        self.animateur.attendre("apercu", 40, self._apercu)

    def _apercu(self) -> None:
        """
        Calcule le texte du champ sans l'ajouter à l'historique et affiche le résultat atténué. Une saisie
        vide remet l'accueil ; une saisie incomplète ou erronée garde le dernier aperçu (aucune erreur
        affichée pendant la frappe).
        """
        texte = self.saisie.get().strip()
        self.champ.colorer("accent" if self.champ.entree == self.racine.focus_get() else "contour")
        if not texte:
            self.calcul_affiche, self.apercu = None, False
            self.bouton_copier.configurer(False)
            self._afficher_l_accueil()
            return
        try:
            calcul = calculer(texte)
        except ValueError:
            # Saisie incomplète (ex. « 8" x ») : l'ancien aperçu reste, encore plus atténué
            if self.apercu and self.calcul_affiche is not None:
                self._colorer_le_resultat("texte", PROPORTION_DE_L_APERCU / 2)
            return
        self.calcul_affiche, self.apercu = calcul, True
        self.animateur.arreter("resultat")
        self._afficher_le_calcul()

    def _afficher_le_calcul(self) -> None:
        """Affiche le calcul (aperçu atténué ou résultat confirmé) avec les chiffres significatifs choisis."""
        principal, conversions = textes_du_resultat(self.calcul_affiche, self.chiffres.get())
        self.resultat.configure(text=f"= {principal}", font=self.police_resultat)
        self._colorer_le_resultat("texte", PROPORTION_DE_L_APERCU if self.apercu else 1.0)
        self.conversions.configure(text=" = ".join(conversions))
        self.bouton_copier.configurer(True)
        self._ajuster_la_carte()

    # ---- actions ----
    def calculer(self) -> None:
        """
        Confirme le calcul du champ (Entrée) : l'affiche en couleur pleine et l'ajoute à l'historique, ou
        affiche la raison de l'erreur.
        """
        expression = self.saisie.get()
        if not expression.strip():
            return
        self.animateur.arreter("apercu")  # Entrée remplace l'aperçu en attente
        self.position_dans_l_historique = -1
        try:
            self.calcul_affiche = self.historique.calculer(expression)
        except ValueError as erreur:
            # Le moteur donne la raison en quelques mots (ex. « addition d'unités incompatibles »)
            self.calcul_affiche, self.apercu = None, False
            self.animateur.arreter("resultat")
            self.resultat.configure(text="Calcul impossible", font=self.police_titre)
            self._colorer_le_resultat("erreur")
            # Majuscule à la première lettre seulement : capitalize() mettrait aussi les unités en
            # minuscules (« kPa » deviendrait « kpa »)
            message = str(erreur)
            self.conversions.configure(text=message[:1].upper() + message[1:])
            self.bouton_copier.configurer(False)
            self._ajuster_la_carte()
            self.champ.colorer("erreur")
            self._secouer()
            return
        self.apercu = False
        self.champ.colorer("accent")
        self.reafficher()
        self._illuminer()
        self._eclat_de_la_nouvelle_ligne()

    def reafficher(self) -> None:
        """Réaffiche le résultat et l'historique avec le nombre de chiffres significatifs choisi."""
        if self.calcul_affiche is not None:
            self._afficher_le_calcul()
        self._ligne_survolee = None
        self.liste.delete(0, "end")
        for ligne in self.historique.lignes(self.chiffres.get()):
            self.liste.insert("end", ligne)

    def texte_du_resultat(self) -> str:
        """Résultat principal affiché, sans le « = » du début (vide si rien n'est affiché)."""
        if self.calcul_affiche is None:
            return ""
        return textes_du_resultat(self.calcul_affiche, self.chiffres.get())[0]

    def copier(self) -> None:
        """Copie le nombre seul du résultat principal dans le presse-papiers (ex. « 0.122 » pour 0.122 m²)."""
        if self.calcul_affiche is None:
            return
        self.racine.clipboard_clear()
        self.racine.clipboard_append(valeur_a_copier(self.texte_du_resultat()))
        self.bouton_copier.confirmer("Copié ✓")

    def _ctrl_c(self, _evenement: tk.Event) -> str | None:
        """
        Ctrl+C : copie la valeur du résultat, sauf si du texte est sélectionné dans le champ (le copier
        normal du champ s'en est alors déjà occupé : on ne remplace pas le presse-papiers).
        """
        if self.champ.entree.selection_present():
            return None
        self.copier()
        return "break"

    def vider(self) -> None:
        """Vide le champ de saisie (touche Échap)."""
        self.saisie.set("")
        self.position_dans_l_historique = -1

    def effacer_l_historique(self) -> None:
        """Vide l'historique de la séance (le résultat affiché reste)."""
        self.historique.effacer()
        self.position_dans_l_historique = -1
        self._ligne_survolee = None
        self.liste.delete(0, "end")

    def _reprendre(self) -> None:
        """Met l'expression de la ligne choisie de l'historique dans le champ, prête à être modifiée."""
        choix = self.liste.curselection()
        if not choix:
            return
        self._mettre_dans_le_champ(self.historique.expression(choix[0]))

    def _parcourir(self, pas: int) -> str:
        """
        Flèche haut (pas = +1) : expression précédente de l'historique ; flèche bas (pas = -1) : suivante.

        Le texte en cours de saisie est gardé à la première flèche haut et remis quand la flèche bas
        dépasse le calcul le plus récent. Hors du parcours, la flèche bas ne fait rien : le texte entré
        n'est jamais effacé par erreur.

        Returns:
            str: « break » : Tkinter ne déplace pas aussi le curseur.
        """
        nouvelle = self.position_dans_l_historique + pas
        if nouvelle >= len(self.historique.calculs) or nouvelle < -1:
            return "break"  # déjà au plus ancien calcul, ou flèche bas hors du parcours
        if self.position_dans_l_historique == -1:
            self.saisie_en_cours = self.saisie.get()  # début du parcours : texte entré gardé
        self.position_dans_l_historique = nouvelle
        if nouvelle == -1:
            self._mettre_dans_le_champ(self.saisie_en_cours)  # retour au texte entré
        else:
            self._mettre_dans_le_champ(self.historique.expression(nouvelle))
        return "break"

    def _mettre_dans_le_champ(self, expression: str) -> None:
        self.saisie.set(expression)
        self.champ.entree.icursor("end")
        self.champ.entree.focus_set()

    def _appliquer_premier_plan(self) -> None:
        """« Premier plan » : la fenêtre reste au-dessus des autres (ex. au-dessus d'un tableur)."""
        self.racine.attributes("-topmost", self.au_premier_plan.get())


def verifier(fenetre: Fenetre) -> bool:
    """
    Vérification automatique de l'application (--verification), sans intervention : entre une expression
    connue dans le champ, lance le calcul comme la touche Entrée et compare le résultat affiché à la
    valeur calculée à la main. Change ensuite de thème, aller et retour. Sert à vérifier l'exécutable
    construit sur GitHub (Windows).

    Args:
        fenetre (Fenetre): Fenêtre de la calculatrice, déjà construite.

    Returns:
        bool: True si le résultat affiché est « 0.122 m² », si l'historique contient le calcul et si la
            fenêtre prend bien les couleurs de chaque thème.
    """
    fenetre.saisie.set(EXPRESSION_DE_VERIFICATION)
    fenetre.calculer()
    fenetre.animateur.actives = False  # état final tout de suite
    for _ in range(2):
        fenetre.changer_de_theme()
        if fenetre.racine.cget("background").upper() != COULEURS[fenetre.theme.nom]["fond"]:
            return False
    return (fenetre.texte_du_resultat() == RESULTAT_DE_VERIFICATION
            and fenetre.liste.get(0) == f"{EXPRESSION_DE_VERIFICATION} = {RESULTAT_DE_VERIFICATION}")


def principal(arguments: list[str]) -> int:
    """
    Ouvre la fenêtre de la calculatrice.

    Args:
        arguments (list[str]): Arguments de la ligne de commande. « --verification » : fait la
            vérification automatique, ferme la fenêtre et retourne le code de sortie.

    Returns:
        int: Code de sortie : 0 si tout va bien, 1 si la vérification échoue.
    """
    _ecran_net_sous_windows()
    racine = tk.Tk()
    if "--verification" in arguments:
        fenetre = Fenetre(racine, animations=_animations_du_systeme())
        reussi = {"valeur": False}

        def faire_la_verification():
            reussi["valeur"] = verifier(fenetre)
            racine.destroy()

        racine.after(200, faire_la_verification)  # après l'affichage de la fenêtre
        racine.mainloop()
        return 0 if reussi["valeur"] else 1
    fichier = fichier_des_preferences()
    Fenetre(racine, animations=_animations_du_systeme(), theme=lire_le_theme(fichier),
            garder_le_theme=lambda theme: ecrire_le_theme(fichier, theme))
    racine.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
