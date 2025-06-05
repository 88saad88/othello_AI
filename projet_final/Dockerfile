# Utiliser Python 3.11 pour de meilleures performances
FROM python:3.11-slim

# Définir le répertoire de travail
WORKDIR /app

# Installer les dépendances système nécessaires
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copier le fichier requirements.txt en premier pour une meilleure utilisation du cache Docker
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier la structure du projet
COPY app.py .
COPY src/ src/
COPY templates/ templates/
COPY static/ static/

# Créer un utilisateur non-root pour la sécurité
RUN useradd --create-home --shell /bin/bash othello
USER othello

# Exposer le port
EXPOSE 4322

# Variables d'environnement
ENV FLASK_APP=app.py
ENV FLASK_ENV=production

# Commande de démarrage avec Gunicorn en production
CMD ["gunicorn", "--worker-class", "eventlet", "-w", "1", "--bind", "0.0.0.0:4322", "app:app"] 