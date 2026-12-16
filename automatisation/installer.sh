#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1

[ -f .env ] || { echo "automatisation/.env manquant : copiez .env.example et mettez le secret de backend/.env."; exit 1; }

docker compose up -d
echo "Attente de n8n..."
until docker compose exec -T n8n wget -qO- http://localhost:5678/healthz >/dev/null 2>&1; do sleep 2; done

docker compose exec -T n8n n8n import:credentials --input=/import/identifiants/mailpit.json
docker compose exec -T n8n n8n import:workflow --separate --input=/import/workflows

for id in skinlensEvenemt1 skinlensSuivi001; do
  docker compose exec -T n8n n8n update:workflow --id="$id" --active=true
done

docker compose restart n8n
until docker compose exec -T n8n wget -qO- http://localhost:5678/healthz >/dev/null 2>&1; do sleep 2; done
echo "Prêt. n8n : http://localhost:5678   Mailpit : http://localhost:8025"
