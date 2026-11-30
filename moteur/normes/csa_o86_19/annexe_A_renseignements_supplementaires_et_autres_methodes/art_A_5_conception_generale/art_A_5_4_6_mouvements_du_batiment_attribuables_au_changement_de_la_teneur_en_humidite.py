"""
CSA O86:19 - A.5.4.6 Mouvements du bâtiment attribuables au changement de la teneur en humidité
(annexe A, informative, p. 301-302).

5.4.6 (p. 45) : « Les mouvements anticipés du bâtiment attribuables au retrait et au gonflement
doivent être précisés sur les plans par le concepteur. » La note de 5.4.6 renvoie à A.5.4.6, qui
donne l'estimation (p. 301) :

« Le retrait ou le gonflement d'un élément en bois entre la teneur en humidité initiale et finale peut
être estimé comme suit :
S = D × (Mi – Mf) × c
où
S  = retrait ou gonflement de la dimension considérée (épaisseur, largeur ou longueur), mm
D  = dimension réelle (épaisseur, largeur ou longueur), mm
Mi = la moindre des valeurs suivantes : teneur en humidité initiale ou point de saturation des fibres
     (28 %)
Mf = teneur en humidité finale
c  = coefficient de retrait*
     Pour le bois d'œuvre
     = 0,002 pour le retrait ou le gonflement perpendiculaire au fil
     = 0,00005 pour le retrait ou le gonflement parallèle au fil
* Pour plus de renseignements sur les coefficients de retrait selon les essences de bois, voir le
Manuel de calcul des charpentes en bois du CCB. Pour les autres produits en bois, consulter la
documentation publiée. » (p. 302)

S, D, M_i, M_f et c sont des symboles définis dans l'article (pas à 3.2). 5.4.6 n'a pas de formule :
la formule est codée ici, dans l'annexe, où la norme la donne.

Signe de S : la formule de la norme donne S > 0 quand M_i > M_f (le bois sèche : retrait) et S < 0
quand M_f > M_i (le bois prend de l'humidité : gonflement). Le signe est gardé tel que la formule le
donne.
"""

# A.5.4.6 : point de saturation des fibres, % (borne supérieure de M_i)
POINT_DE_SATURATION_DES_FIBRES = 28.0

# A.5.4.6 : coefficients de retrait c du bois d'œuvre (sans unité, par % de teneur en humidité)
C_PERPENDICULAIRE_AU_FIL = 0.002
C_PARALLELE_AU_FIL = 0.00005


def M_i(teneur_en_humidite_initiale: float) -> float:
    """
    A.5.4.6 M_i = la moindre des valeurs suivantes : teneur en humidité initiale ou point de
    saturation des fibres (28 %).

    Au-dessus de 28 %, l'eau libre quitte le bois sans retrait : seule la partie sous le point de
    saturation des fibres compte.

    Args:
        teneur_en_humidite_initiale (float): Teneur en humidité initiale du bois, %.

    Returns:
        float: M_i, %.

    Raises:
        ValueError: Si la teneur en humidité est négative.
    """
    # Calculs de base en valeurs positives seulement (CLAUDE.md)
    if teneur_en_humidite_initiale < 0:
        raise ValueError("La teneur en humidité initiale doit être positive ou nulle (A.5.4.6).")
    return min(teneur_en_humidite_initiale, POINT_DE_SATURATION_DES_FIBRES)


def c(parallele_au_fil: bool) -> float:
    """
    A.5.4.6 Coefficient de retrait c du bois d'œuvre.

    Args:
        parallele_au_fil (bool): True pour le retrait ou le gonflement parallèle au fil (longueur),
            False pour celui perpendiculaire au fil (épaisseur ou largeur).

    Returns:
        float: c = 0,00005 parallèle au fil ou 0,002 perpendiculaire au fil (par %).
    """
    return C_PARALLELE_AU_FIL if parallele_au_fil else C_PERPENDICULAIRE_AU_FIL


def S(D: float, M_i: float, M_f: float, c: float) -> float:
    """
    A.5.4.6 Retrait ou gonflement S = D × (M_i - M_f) × c.

    Args:
        D (float): Dimension réelle (épaisseur, largeur ou longueur), mm.
        M_i (float): Moindre de la teneur en humidité initiale et du point de saturation des fibres
            (28 %), %. Voir M_i().
        M_f (float): Teneur en humidité finale, %.
        c (float): Coefficient de retrait, par %. Voir c() pour le bois d'œuvre ; une autre valeur
            peut venir du Manuel de calcul des charpentes en bois du CCB (renvoi * de A.5.4.6).

    Returns:
        float: S, mm. S > 0 : retrait (M_i > M_f) ; S < 0 : gonflement (M_f > M_i).

    Raises:
        ValueError: Si D, M_i, M_f ou c est négatif, ou si M_i dépasse 28 %.
    """
    # Calculs de base en valeurs positives seulement (CLAUDE.md) : les entrées sont positives,
    # seul le signe de S indique le sens (retrait ou gonflement), comme la formule de la norme.
    if D < 0 or M_i < 0 or M_f < 0 or c < 0:
        raise ValueError("D, M_i, M_f et c doivent être positifs ou nuls (A.5.4.6).")
    # M_i est déjà la moindre valeur avec 28 % (voir M_i()) : une valeur plus grande est une erreur
    if M_i > POINT_DE_SATURATION_DES_FIBRES:
        raise ValueError("M_i ne peut pas dépasser le point de saturation des fibres, 28 % (A.5.4.6).")
    return D * (M_i - M_f) * c
