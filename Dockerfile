# Page web de Datum (api/ et web/), pour Google Cloud Run ou n'importe quelle machine avec Docker. Étapes : MISE_EN_LIGNE.md
# L'application Streamlit n'utilise pas ce fichier.
FROM python:3.14-slim

WORKDIR /datum
ENV PYTHONUNBUFFERED=1
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt
COPY comptes.py ./
COPY moteur moteur
COPY api api
COPY web web
# Base des tableaux de la norme construite et code compilé ici, pas au premier visiteur : démarrage plus rapide.
# Un calcul complet est fait : si le moteur ne fonctionne pas, la construction échoue et l'ancienne version reste en ligne.
RUN python -c "from api.application import page_des_assemblages; page_des_assemblages()" && python -m compileall -q .

# Compte sans privilège, qui ne peut pas modifier le code
RUN useradd --no-create-home datum
USER datum
# Cloud Run choisit le port (PORT) ; 8080 ailleurs. Un seul processus : la limite d'essais de connexion est en mémoire.
CMD ["sh", "-c", "exec uvicorn api.application:application --host 0.0.0.0 --port ${PORT:-8080} --no-server-header"]
