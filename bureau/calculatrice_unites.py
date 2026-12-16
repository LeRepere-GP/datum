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
from tkinter import ttk

# Racine du dépôt dans le chemin d'importation, pour lancer aussi le fichier directement
# (python bureau/calculatrice_unites.py) : le moteur est importé depuis la racine.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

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

# Couleurs de la marque (marque/couleurs.md), les mêmes que l'application en ligne
VERT_FORET = "#233614"  # résultat principal
CHARBON = "#333333"  # texte
GRIS = "#8F8F8F"  # texte secondaire (exemples, version)
SABLE = "#F4F1EA"  # fond
ROUGE = "#A4262C"  # message d'erreur (contraste de 6.5 sur le sable, lisible)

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


class Fenetre:
    """
    Fenêtre de la calculatrice : champ de saisie, résultat, conversions, options et historique.

    Raccourcis : Entrée calcule ; Échap vide le champ ; flèches haut et bas dans le champ : reprendre les
    expressions de l'historique ; double-clic (ou Entrée) sur une ligne de l'historique : la reprendre.

    Args:
        racine (tk.Tk): Fenêtre principale de Tkinter.
    """

    def __init__(self, racine: tk.Tk):
        self.racine = racine
        self.historique = Historique()
        # Calcul affiché (le plus récent réussi), réaffiché quand les chiffres significatifs changent.
        # None : rien de calculé ou dernière saisie en erreur.
        self.calcul_affiche = None
        # Position dans l'historique pendant qu'on le parcourt avec les flèches (-1 : saisie libre)
        self.position_dans_l_historique = -1
        # Texte entré avant de parcourir l'historique, remis par la flèche bas
        self.saisie_en_cours = ""

        racine.title(TITRE)
        racine.configure(background=SABLE)
        racine.minsize(340, 380)
        racine.geometry("440x520")
        try:
            self._icone = tk.PhotoImage(file=str(_fichier_inclus("icone.png")))  # gardée : sinon effacée
            racine.iconphoto(True, self._icone)
        except tk.TclError:
            pass  # icône absente : la fenêtre garde l'icône par défaut

        self._styles()
        self._construire()
        self.champ.focus_set()

    # ---- apparence ----
    def _styles(self) -> None:
        """Thème ttk aux couleurs de la marque, avec la police du système (Segoe UI sous Windows)."""
        style = ttk.Style(self.racine)
        if "clam" in style.theme_names():
            style.theme_use("clam")  # thème qui accepte les couleurs de fond sur tous les systèmes
        # Segoe UI : police de Windows. Ailleurs (essais), la famille de la police par défaut de Tk : le
        # nom « TkDefaultFont » ne peut pas servir dans un tuple (police, taille), il serait remplacé
        # par une police à chasse fixe.
        if sys.platform == "win32":
            police = "Segoe UI"
        else:
            police = tkfont.nametofont("TkDefaultFont").actual("family")
        self.police = police
        style.configure(".", background=SABLE, foreground=CHARBON, font=(police, 10))
        style.configure("TFrame", background=SABLE)
        style.configure("TLabel", background=SABLE, foreground=CHARBON)
        style.configure("Titre.TLabel", font=(police, 12, "bold"), foreground=VERT_FORET)
        style.configure("Petit.TLabel", font=(police, 9), foreground=GRIS)
        style.configure("Resultat.TLabel", font=(police, 16, "bold"), foreground=VERT_FORET)
        style.configure("Erreur.TLabel", font=(police, 11), foreground=ROUGE)
        style.configure("TCheckbutton", background=SABLE)
        style.configure("TButton", padding=(10, 4))

    def _construire(self) -> None:
        """Place les éléments de la fenêtre, de haut en bas."""
        cadre = ttk.Frame(self.racine, padding=12)
        cadre.pack(fill="both", expand=True)
        cadre.columnconfigure(0, weight=1)

        ttk.Label(cadre, text="Calculatrice d'unités", style="Titre.TLabel").grid(row=0, column=0, sticky="w")

        # Champ de saisie : Entrée calcule, Échap vide, flèches haut et bas : historique
        self.saisie = tk.StringVar()
        self.champ = ttk.Entry(cadre, textvariable=self.saisie, font=(self.police, 13))
        self.champ.grid(row=1, column=0, sticky="ew", pady=(8, 2))
        self.champ.bind("<Return>", lambda _evenement: self.calculer())
        self.champ.bind("<KP_Enter>", lambda _evenement: self.calculer())
        self.champ.bind("<Escape>", lambda _evenement: self.vider())
        self.champ.bind("<Up>", lambda _evenement: self._parcourir(+1))
        self.champ.bind("<Down>", lambda _evenement: self._parcourir(-1))

        # Exemples, comme la page en ligne ; « en » ou « -> » à la fin donne l'unité voulue
        self.exemples = ttk.Label(
            cadre,
            text="Ex. : " + " ; ".join(EXEMPLES) + ". Unité voulue à la fin : «\u00a0en kPa\u00a0» ou «\u00a0-> kPa\u00a0».",
            style="Petit.TLabel",
            justify="left",
        )
        self.exemples.grid(row=2, column=0, sticky="ew")

        boutons = ttk.Frame(cadre)
        boutons.grid(row=3, column=0, sticky="w", pady=(8, 4))
        ttk.Button(boutons, text="Calculer", command=self.calculer).pack(side="left")
        self.bouton_copier = ttk.Button(boutons, text="Copier la valeur", command=self.copier, state="disabled")
        self.bouton_copier.pack(side="left", padx=(6, 0))

        # Résultat principal (ou message d'erreur) et conversions dans les autres unités
        self.resultat = ttk.Label(cadre, text="", style="Resultat.TLabel", justify="left")
        self.resultat.grid(row=4, column=0, sticky="ew", pady=(6, 0))
        self.conversions = ttk.Label(cadre, text="", justify="left")
        self.conversions.grid(row=5, column=0, sticky="ew")

        # Options : chiffres significatifs (1 à 10, comme la page en ligne) et fenêtre toujours visible
        options = ttk.Frame(cadre)
        options.grid(row=6, column=0, sticky="ew", pady=(10, 4))
        ttk.Label(options, text="Chiffres significatifs").pack(side="left")
        self.chiffres = tk.IntVar(value=CHIFFRES_PAR_DEFAUT)
        ttk.Spinbox(
            options,
            from_=CHIFFRES_MINIMUM,
            to=CHIFFRES_MAXIMUM,
            textvariable=self.chiffres,
            width=4,
            state="readonly",  # flèches seulement : jamais de valeur hors de 1 à 10
            command=self.reafficher,
        ).pack(side="left", padx=(6, 0))
        self.au_premier_plan = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            options,
            text="Toujours visible",
            variable=self.au_premier_plan,
            command=self._appliquer_premier_plan,
        ).pack(side="right")

        # Historique de la séance : double-clic ou Entrée sur une ligne la reprend dans le champ
        ttk.Label(cadre, text="Historique de la séance", style="Titre.TLabel").grid(
            row=7, column=0, sticky="w", pady=(10, 2))
        liste_et_barre = ttk.Frame(cadre)
        liste_et_barre.grid(row=8, column=0, sticky="nsew")
        cadre.rowconfigure(8, weight=1)
        self.liste = tk.Listbox(
            liste_et_barre,
            activestyle="none",
            font=(self.police, 10),
            background="white",
            foreground=CHARBON,
            selectbackground=VERT_FORET,
            selectforeground="white",
            highlightthickness=1,
            highlightcolor=GRIS,
            borderwidth=0,
        )
        barre = ttk.Scrollbar(liste_et_barre, orient="vertical", command=self.liste.yview)
        self.liste.configure(yscrollcommand=barre.set)
        self.liste.pack(side="left", fill="both", expand=True)
        barre.pack(side="right", fill="y")
        self.liste.bind("<Double-Button-1>", lambda _evenement: self._reprendre())
        self.liste.bind("<Return>", lambda _evenement: self._reprendre())

        bas = ttk.Frame(cadre)
        bas.grid(row=9, column=0, sticky="ew", pady=(6, 0))
        ttk.Button(bas, text="Effacer l'historique", command=self.effacer_l_historique).pack(side="left")
        ttk.Label(bas, text=f"Datum {VERSION}", style="Petit.TLabel").pack(side="right")

        # Textes longs : renvoyés à la ligne selon la largeur de la fenêtre
        cadre.bind("<Configure>", self._ajuster_la_largeur_du_texte)

    def _ajuster_la_largeur_du_texte(self, evenement: tk.Event) -> None:
        """Renvoie les textes longs à la ligne selon la largeur de la fenêtre (marges de 12 px déduites)."""
        largeur = max(evenement.width - 24, 100)
        for etiquette in (self.exemples, self.resultat, self.conversions):
            etiquette.configure(wraplength=largeur)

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
            self.resultat.configure(text=f"Calcul impossible : {erreur}", style="Erreur.TLabel")
            self.conversions.configure(text="")
            self.bouton_copier.configure(state="disabled")
            return
        self.reafficher()

    def reafficher(self) -> None:
        """Réaffiche le résultat et l'historique avec le nombre de chiffres significatifs choisi."""
        chiffres = self.chiffres.get()
        if self.calcul_affiche is not None:
            principal, conversions = textes_du_resultat(self.calcul_affiche, chiffres)
            self.resultat.configure(text=f"= {principal}", style="Resultat.TLabel")
            self.conversions.configure(text=" = ".join(conversions))
            self.bouton_copier.configure(state="normal")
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

    def vider(self) -> None:
        """Vide le champ de saisie (touche Échap)."""
        self.saisie.set("")
        self.position_dans_l_historique = -1

    def effacer_l_historique(self) -> None:
        """Vide l'historique de la séance (le résultat affiché reste)."""
        self.historique.effacer()
        self.position_dans_l_historique = -1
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
        self.champ.icursor("end")
        self.champ.focus_set()

    def _appliquer_premier_plan(self) -> None:
        """« Toujours visible » : la fenêtre reste au-dessus des autres (ex. au-dessus d'un tableur)."""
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
    fenetre = Fenetre(racine)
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
