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
from pathlib import Path
from tkinter import font as tkfont

# Racine du dépôt dans le chemin d'importation, pour lancer aussi le fichier directement
# (python bureau/calculatrice_unites.py) : le moteur est importé depuis la racine.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bureau.animation import melanger, secousse  # noqa: E402
from bureau.composants import (  # noqa: E402
    BLANC,
    BORDURE,
    CHARBON,
    CREME_SURVOL,
    GRIS,
    ORANGE,
    ORANGE_PALE,
    ROUGE,
    SABLE,
    TEXTE_SECONDAIRE,
    VERT_FORET,
    VERT_PALE,
    Animateur,
    Bouton,
    Champ,
    Compteur,
    Interrupteur,
)
from bureau.historique import Historique, valeur_a_copier  # noqa: E402
from moteur import VERSION  # noqa: E402
from moteur.commun.calculatrice import (  # noqa: E402
    CHIFFRES_MAXIMUM,
    CHIFFRES_MINIMUM,
    CHIFFRES_PAR_DEFAUT,
    EXEMPLES,
    textes_du_resultat,
)

TITRE = "Datum - Calculatrice d'unités"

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


class Fenetre:
    """
    Fenêtre de la calculatrice : petite, de taille fixe et au premier plan par défaut, pour rester à
    portée de main au-dessus des autres logiciels (demande de Gabriel).

    De haut en bas : en-tête (titre et interrupteur « Premier plan »), champ de saisie, boutons et
    chiffres significatifs, carte du résultat, historique de la séance.

    Animations courtes et discrètes (bureau/composants.py) : fondu des boutons au survol, bordure du
    champ orange au focus, résultat qui apparaît en fondu en montant légèrement, confirmation « Copié »,
    petite secousse du champ et bordure rouge après une erreur, éclat de la nouvelle ligne de l'historique.

    Raccourcis : Entrée calcule ; Échap vide le champ ; flèches haut et bas dans le champ : reprendre les
    expressions de l'historique ; double-clic sur une ligne de l'historique : la reprendre ; Ctrl+Maj+C :
    copier la valeur.

    Args:
        racine (tk.Tk): Fenêtre principale de Tkinter.
        animations (bool, optional): False : aucune animation (état final tout de suite). Default to True.
    """

    def __init__(self, racine: tk.Tk, animations: bool = True):
        self.racine = racine
        self.animateur = Animateur(racine, actives=animations)
        self.historique = Historique()
        # Calcul affiché (le plus récent réussi), réaffiché quand les chiffres significatifs changent.
        # None : rien de calculé ou dernière saisie en erreur.
        self.calcul_affiche = None
        # Position dans l'historique pendant qu'on le parcourt avec les flèches (-1 : saisie libre)
        self.position_dans_l_historique = -1
        # Texte entré avant de parcourir l'historique, remis par la flèche bas
        self.saisie_en_cours = ""
        # Ligne de l'historique sous la souris (fond pâle), ou None
        self._ligne_survolee = None

        racine.title(TITRE)
        racine.configure(background=SABLE)
        racine.resizable(False, False)  # taille fixe : petite fenêtre qui reste au même endroit
        try:
            self._icone = tk.PhotoImage(file=str(_fichier_inclus("icone.png")))  # gardée : sinon effacée
            racine.iconphoto(True, self._icone)
        except tk.TclError:
            self._icone = None  # icône absente : la fenêtre garde l'icône par défaut

        self._polices()
        self._construire()
        # Premier plan par défaut : la fenêtre reste visible au-dessus des autres logiciels
        self._appliquer_premier_plan()
        racine.bind_all("<Control-Shift-C>", lambda _e: self.copier())
        racine.bind_all("<Control-Shift-c>", lambda _e: self.copier())
        self.champ.entree.focus_set()

    # ---- apparence ----
    def _polices(self) -> None:
        """
        Polices de la fenêtre. Segoe UI : police de Windows (Segoe UI Semibold pour les titres). Ailleurs
        (essais), la famille de la police par défaut de Tk.
        """
        if sys.platform == "win32":
            famille, famille_grasse, poids = "Segoe UI", "Segoe UI Semibold", "normal"
        else:
            famille = tkfont.nametofont("TkDefaultFont").actual("family")
            famille_grasse, poids = famille, "bold"
        self.police = tkfont.Font(family=famille, size=10)
        self.police_petite = tkfont.Font(family=famille, size=9)
        self.police_titre = tkfont.Font(family=famille_grasse, size=11, weight=poids)
        self.police_champ = tkfont.Font(family=famille, size=13)
        self.police_resultat = tkfont.Font(family=famille_grasse, size=19, weight=poids)
        self.police_historique = tkfont.Font(family=famille, size=10)
        # Unité de mesure de la fenêtre : la hauteur d'une ligne de texte, qui suit la mise à l'échelle de
        # Windows. Toutes les marges et les largeurs en sont des multiples.
        self.ligne = self.police.metrics("linespace")

    def _construire(self) -> None:
        """Place les éléments de la fenêtre, de haut en bas."""
        ligne = self.ligne
        marge = round(ligne * 0.9)
        largeur = round(ligne * 22)  # largeur du contenu : environ 360 px à l'échelle 100 %
        self.largeur = largeur
        cadre = tk.Frame(self.racine, background=SABLE, padx=marge, pady=round(marge * 0.8))
        cadre.pack()

        # En-tête : symbole et titre à gauche, interrupteur « Premier plan » à droite
        entete = tk.Frame(cadre, background=SABLE, width=largeur)
        entete.pack(fill="x")
        if self._icone is not None:
            # Symbole de Datum réduit à la hauteur du titre (icône de 64 px)
            facteur = max(1, round(64 / (ligne * 1.3)))
            self._petite_icone = self._icone.subsample(facteur)
            tk.Label(entete, image=self._petite_icone, background=SABLE).pack(side="left", padx=(0, 6))
        tk.Label(entete, text="Calculatrice d'unités", font=self.police_titre, background=SABLE,
                 foreground=VERT_FORET).pack(side="left")
        self.au_premier_plan = tk.BooleanVar(value=True)
        self.interrupteur = Interrupteur(entete, self.au_premier_plan, self._appliquer_premier_plan,
                                         self.animateur, self.police)
        self.interrupteur.pack(side="right")
        etiquette = tk.Label(entete, text="Premier plan", font=self.police_petite, background=SABLE,
                             foreground=TEXTE_SECONDAIRE, cursor="hand2")
        etiquette.pack(side="right", padx=(0, 6))
        etiquette.bind("<Button-1>", lambda _e: self.interrupteur.basculer())

        # Champ de saisie : Entrée calcule, Échap vide, flèches haut et bas : historique
        self.saisie = tk.StringVar()
        # Zone de taille fixe : la secousse après une erreur déplace le champ dans cette zone (place),
        # sans changer la taille de la fenêtre
        self.zone_du_champ = tk.Frame(cadre, background=SABLE)
        self.zone_du_champ.pack(fill="x", pady=(round(ligne * 0.7), 0))
        self.champ = Champ(self.zone_du_champ, self.saisie, self.animateur, self.police_champ, largeur)
        self.zone_du_champ.configure(width=largeur, height=self.champ.hauteur)
        self.zone_du_champ.pack_propagate(False)
        self.champ.place(x=0, y=0)
        entree = self.champ.entree
        entree.bind("<Return>", lambda _e: self.calculer())
        entree.bind("<KP_Enter>", lambda _e: self.calculer())
        entree.bind("<Escape>", lambda _e: self.vider())
        entree.bind("<Up>", lambda _e: self._parcourir(+1))
        entree.bind("<Down>", lambda _e: self._parcourir(-1))
        # Aide sous le champ, comme les exemples de la page en ligne
        tk.Label(cadre, text=f"Ex. : {EXEMPLES[0]}  ·  « en » ou « -> » : unité voulue",
                 font=self.police_petite, background=SABLE, foreground=TEXTE_SECONDAIRE,
                 anchor="w").pack(fill="x", pady=(3, 0))

        # Boutons à gauche, chiffres significatifs à droite
        actions = tk.Frame(cadre, background=SABLE)
        actions.pack(fill="x", pady=(round(ligne * 0.6), 0))
        self.bouton_calculer = Bouton(actions, "Calculer", self.calculer, self.animateur, self.police,
                                      principal=True)
        self.bouton_calculer.pack(side="left")
        self.bouton_copier = Bouton(actions, "Copier la valeur", self.copier, self.animateur, self.police)
        self.bouton_copier.pack(side="left", padx=(6, 0))
        self.bouton_copier.configurer(False)
        self.chiffres = tk.IntVar(value=CHIFFRES_PAR_DEFAUT)
        self.compteur = Compteur(actions, self.chiffres, CHIFFRES_MINIMUM, CHIFFRES_MAXIMUM, self.reafficher,
                                 self.animateur, self.police)
        self.compteur.pack(side="right")
        tk.Label(actions, text="Chiffres", font=self.police_petite, background=SABLE,
                 foreground=TEXTE_SECONDAIRE).pack(side="right", padx=(0, 4))

        # Carte du résultat : hauteur fixe (la fenêtre ne change pas de taille d'un résultat à l'autre)
        # Hauteur prévue pour le pire cas : une ligne de résultat et 4 lignes de conversions (ex. un
        # moment avec 10 chiffres significatifs). Un texte plus long agrandit la carte
        # (_ajuster_la_carte) : rien n'est jamais coupé.
        interieur = round(ligne * 0.75)
        self._hauteur_de_la_carte = (2 * interieur + self.police_resultat.metrics("linespace") + 2
                                     + 4 * self.police_petite.metrics("linespace"))
        self.carte = tk.Frame(cadre, background=BLANC, highlightthickness=1, highlightbackground=BORDURE,
                              width=largeur, height=self._hauteur_de_la_carte)
        self.carte.pack(pady=(round(ligne * 0.7), 0))
        self.carte.pack_propagate(False)
        self.resultat = tk.Label(self.carte, text="", font=self.police_resultat, background=BLANC,
                                 foreground=VERT_FORET, anchor="w", justify="left",
                                 wraplength=largeur - 2 * interieur)
        self.resultat.pack(fill="x", padx=interieur, pady=(interieur, 0))
        self.conversions = tk.Label(self.carte, text="", font=self.police_petite, background=BLANC,
                                    foreground=TEXTE_SECONDAIRE, anchor="w", justify="left",
                                    wraplength=largeur - 2 * interieur)
        self.conversions.pack(fill="x", padx=interieur, pady=(2, 0))
        self._marge_du_resultat = interieur
        self._afficher_l_accueil()

        # Historique de la séance : double-clic sur une ligne la reprend dans le champ
        titre_historique = tk.Frame(cadre, background=SABLE)
        titre_historique.pack(fill="x", pady=(round(ligne * 0.8), 3))
        tk.Label(titre_historique, text="Historique", font=self.police_titre, background=SABLE,
                 foreground=VERT_FORET).pack(side="left")
        self.lien_effacer = tk.Label(titre_historique, text="Effacer", font=self.police_petite, background=SABLE,
                                     foreground=ORANGE, cursor="hand2")
        self.lien_effacer.pack(side="right")
        self.lien_effacer.bind("<Button-1>", lambda _e: self.effacer_l_historique())
        self.lien_effacer.bind("<Enter>", lambda _e: self.lien_effacer.configure(font=self._souligne()))
        self.lien_effacer.bind("<Leave>", lambda _e: self.lien_effacer.configure(font=self.police_petite))

        boite = tk.Frame(cadre, background=BLANC, highlightthickness=1, highlightbackground=BORDURE)
        boite.pack(fill="x")
        self.liste = tk.Listbox(
            boite, height=5, activestyle="none", font=self.police_historique, background=BLANC,
            foreground=CHARBON, selectbackground=VERT_PALE, selectforeground=CHARBON, highlightthickness=0,
            borderwidth=0, relief="flat", cursor="hand2", width=1,
        )
        self.liste.pack(fill="x", padx=round(ligne * 0.4), pady=round(ligne * 0.3))
        self.liste.bind("<Double-Button-1>", lambda _e: self._reprendre())
        self.liste.bind("<Return>", lambda _e: self._reprendre())
        self.liste.bind("<Motion>", self._survoler_la_liste)
        self.liste.bind("<Leave>", lambda _e: self._survoler_la_liste(None))

        tk.Label(cadre, text=f"Datum {VERSION}", font=self.police_petite, background=SABLE,
                 foreground=GRIS, anchor="e").pack(fill="x", pady=(round(ligne * 0.4), 0))

    def _souligne(self) -> tkfont.Font:
        """Police du lien « Effacer » survolé (soulignée)."""
        police = self.police_petite.copy()
        police.configure(underline=True)
        self._police_soulignee = police  # gardée : sinon effacée
        return police

    def _afficher_l_accueil(self) -> None:
        """Carte du résultat avant le premier calcul : une invitation discrète."""
        self.resultat.configure(text="—", foreground=BORDURE)
        self.conversions.configure(text="Écrire une expression, puis Entrée.", foreground=TEXTE_SECONDAIRE)

    def _ajuster_la_carte(self) -> None:
        """
        Agrandit la carte du résultat si le texte affiché dépasse sa hauteur prévue (cas rare, ex. un très
        long message d'erreur), pour que rien ne soit coupé ; sinon, elle garde sa hauteur prévue.
        """
        self.carte.update_idletasks()
        requise = (2 * self._marge_du_resultat + self.resultat.winfo_reqheight() + 2
                   + self.conversions.winfo_reqheight())
        self.carte.configure(height=max(self._hauteur_de_la_carte, requise))

    # ---- animations ----
    def _apparaitre(self, couleur: str) -> None:
        """
        Le résultat apparaît en fondu (du blanc de la carte à sa couleur) en montant de quelques pixels ;
        les conversions suivent un peu plus lentement.
        """
        haut = self._marge_du_resultat
        descente = round(self.ligne * 0.35)

        def etape(t: float) -> None:
            self.resultat.configure(foreground=melanger(BLANC, couleur, t))
            self.resultat.pack_configure(pady=(haut + round(descente * (1 - t)), 0))

        def etape_des_conversions(t: float) -> None:
            self.conversions.configure(foreground=melanger(BLANC, TEXTE_SECONDAIRE, t))

        self.animateur.lancer("resultat", 220, etape)
        self.animateur.lancer("conversions", 360, etape_des_conversions)

    def _secouer(self) -> None:
        """
        Petite secousse horizontale du champ après une erreur (quelques pixels, amortie). Le champ bouge
        dans sa zone de taille fixe : la fenêtre ne change pas de taille.
        """
        amplitude = self.ligne * 0.35

        def etape(t: float) -> None:
            self.champ.place_configure(x=round(secousse(t, amplitude)))

        self.animateur.lancer("secousse", 320, etape, courbe=lambda t: t)

    def _eclat_de_la_nouvelle_ligne(self) -> None:
        """La nouvelle ligne de l'historique s'éclaire brièvement (orange pâle vers blanc)."""
        def etape(t: float) -> None:
            if self.liste.size():
                self.liste.itemconfigure(0, background=melanger(ORANGE_PALE, BLANC, t))

        self.animateur.lancer("eclat", 700, etape)

    def _survoler_la_liste(self, evenement: tk.Event | None) -> None:
        """Fond pâle sous la ligne de l'historique survolée par la souris."""
        index = None
        if evenement is not None and self.liste.size():
            index = self.liste.nearest(evenement.y)
            boite = self.liste.bbox(index)
            if boite is None or not (boite[1] <= evenement.y <= boite[1] + boite[3]):
                index = None
        if index == self._ligne_survolee:
            return
        if self._ligne_survolee is not None and self._ligne_survolee < self.liste.size():
            self.liste.itemconfigure(self._ligne_survolee, background=BLANC)
        if index is not None:
            self.animateur.arreter("eclat")  # le survol remplace l'éclat de la nouvelle ligne
            self.liste.itemconfigure(index, background=CREME_SURVOL)
        self._ligne_survolee = index

    # ---- actions ----
    def calculer(self) -> None:
        """Calcule le texte du champ, affiche le résultat (ou la raison de l'erreur) et met à jour l'historique."""
        expression = self.saisie.get()
        if not expression.strip():
            return
        self.position_dans_l_historique = -1
        try:
            self.calcul_affiche = self.historique.calculer(expression)
        except ValueError as erreur:
            # Le moteur donne la raison en quelques mots (ex. « addition d'unités incompatibles »)
            self.calcul_affiche = None
            self.resultat.configure(text="Calcul impossible", font=self.police_titre)
            # Majuscule à la première lettre seulement : capitalize() mettrait aussi les unités en
            # minuscules (« kPa » deviendrait « kpa »)
            message = str(erreur)
            self.conversions.configure(text=message[:1].upper() + message[1:])
            self.bouton_copier.configurer(False)
            self._ajuster_la_carte()
            self._apparaitre(ROUGE)
            self.champ.colorer(ROUGE)
            self._secouer()
            return
        self.resultat.configure(font=self.police_resultat)
        self.champ.colorer(ORANGE)
        self.reafficher()
        self._apparaitre(VERT_FORET)
        self._eclat_de_la_nouvelle_ligne()

    def reafficher(self) -> None:
        """Réaffiche le résultat et l'historique avec le nombre de chiffres significatifs choisi."""
        chiffres = self.chiffres.get()
        if self.calcul_affiche is not None:
            principal, conversions = textes_du_resultat(self.calcul_affiche, chiffres)
            self.resultat.configure(text=f"= {principal}", foreground=VERT_FORET)
            self.conversions.configure(text=" = ".join(conversions), foreground=TEXTE_SECONDAIRE)
            self.bouton_copier.configurer(True)
            self._ajuster_la_carte()
        self._ligne_survolee = None
        self.liste.delete(0, "end")
        for ligne in self.historique.lignes(chiffres):
            self.liste.insert("end", ligne)

    def texte_du_resultat(self) -> str:
        """Résultat principal affiché, sans le « = » du début (vide si rien n'est calculé)."""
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
    valeur calculée à la main. Sert à vérifier l'exécutable construit sur GitHub (Windows).

    Args:
        fenetre (Fenetre): Fenêtre de la calculatrice, déjà construite.

    Returns:
        bool: True si le résultat affiché est « 0.122 m² » et si l'historique contient le calcul.
    """
    fenetre.saisie.set(EXPRESSION_DE_VERIFICATION)
    fenetre.calculer()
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
    fenetre = Fenetre(racine, animations=_animations_du_systeme())
    if "--verification" in arguments:
        reussi = {"valeur": False}

        def faire_la_verification():
            reussi["valeur"] = verifier(fenetre)
            racine.destroy()

        racine.after(200, faire_la_verification)  # après l'affichage de la fenêtre
        racine.mainloop()
        return 0 if reussi["valeur"] else 1
    racine.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
