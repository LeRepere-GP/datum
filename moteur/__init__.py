"""
Moteur de calcul de Datum, par Le Repère Ingénierie.

Le moteur est indépendant de l'interface : il ne dépend ni de Streamlit, ni de l'API. Voir
ARCHITECTURE.md pour l'organisation (commun/, normes/<norme_edition>/).
"""

# Version de Datum (décision de l'utilisateur : 0.1.0 pour commencer), affichée dans l'application et
# dans la note de calcul PDF. Format MAJEUR.MINEUR.CORRECTIF : CORRECTIF pour un correctif, MINEUR pour
# une fonction ajoutée, MAJEUR pour une étape majeure. Le numéro change seulement dans une petite PR à part,
# jamais dans une PR ordinaire (CLAUDE.md, Git et GitHub, point 7) ; les versions majeures (1.0.0, 2.0.0…)
# sont décidées par l'utilisateur seulement (PR #109).
VERSION = "0.49.0"
