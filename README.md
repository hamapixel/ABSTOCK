# QuincaPro — ABSTOCK

Logiciel indépendant de gestion commerciale de quincaillerie, édité par BG DIGIT. Une installation par entreprise, une boutique et un stock.

## P01 — Fondation (développement local uniquement)

Prérequis : Docker Desktop avec Docker Compose v2.

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
docker compose exec backend python manage.py check
docker compose exec backend python manage.py test
docker compose exec frontend npm test
docker compose exec frontend npm run build
```

Interface : http://localhost:8050 ; API via http://localhost:8050/api/v1/health/ready/ .
Le port 8050 peut être modifié dans .env. Le backend et PostgreSQL ne publient aucun port hôte. Les données PostgreSQL sont persistées dans un volume.

Les paramètres de développement (dont DEBUG et les secrets d'exemple) ne doivent pas être utilisés en production. Le serveur Django et Vite sont des serveurs de développement. L'authentification, les permissions et les fonctionnalités commerciales arrivent dans les phases suivantes. Aucune donnée commerciale réelle ne doit être saisie à ce stade.

Voir [plan de développement](docs/roadmap.md). Ne fusionner une phase qu'après validation du responsable.
