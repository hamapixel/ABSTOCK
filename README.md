# QuincaPro — ABSTOCK

Logiciel indépendant de gestion commerciale de quincaillerie, édité par BG DIGIT. Une installation par entreprise, une boutique et un stock.

## Développement local

Prérequis : Docker Desktop avec Docker Compose v2.

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
docker compose exec backend python manage.py setup_owner --username admin # première installation uniquement
docker compose exec backend python manage.py check
docker compose exec backend python manage.py test
docker compose exec frontend npm test
docker compose exec frontend npm run build
```

Ne pas recréer le fichier .env s'il existe déjà. Voir [P02 — configuration de la connexion](docs/p02.md) pour la connexion et la récupération d'accès.

Interface : http://localhost:8050 ; API via http://localhost:8050/api/v1/health/ready/.
Le port 8050 peut être modifié dans .env. Le backend et PostgreSQL ne publient aucun port hôte. Les données PostgreSQL sont persistées dans un volume.

Les paramètres de développement (dont DEBUG et les secrets d'exemple) ne doivent pas être utilisés en production. Le serveur Django et Vite sont des serveurs de développement. Aucune donnée commerciale réelle ne doit être saisie à ce stade.

Voir [plan de développement](docs/roadmap.md). Ne fusionner une phase qu'après validation du responsable.

## Production et installation
Voir [P11 — déploiement et contrôles](docs/p11.md). Le fichier compose.production.yaml utilise Gunicorn et Nginx derrière un proxy HTTPS. La PWA s’installe depuis le navigateur ; elle ne permet pas d'encaisser hors connexion.
