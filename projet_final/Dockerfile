FROM python:3.9-slim

WORKDIR /app

# Installer les dépendances de base
RUN apt-get update && apt-get install -y \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Copier les fichiers de l'application
COPY . .

# Installer Flask
RUN pip install flask==2.0.1 werkzeug==2.0.1

EXPOSE 5000

CMD ["python", "app.py"] 