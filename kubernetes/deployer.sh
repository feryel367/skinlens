#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
racine=..
ns=skinlens

lire() { sed -n "s/^$1=//p" "$2" | tail -1 | tr -d '\r'; }

echo "1. Images : construites par le Docker du poste, puis chargées dans minikube"
docker build -t skinlens/backend:1.0 "$racine/backend"
docker build -t skinlens/inference:1.0 "$racine/inference"
docker build -t skinlens/frontend:1.0 \
  --build-arg VITE_CLERK_PUBLISHABLE_KEY="$(lire VITE_CLERK_PUBLISHABLE_KEY "$racine/frontend/.env.local")" \
  "$racine/frontend"
for image in skinlens/backend:1.0 skinlens/inference:1.0 skinlens/frontend:1.0 \
             postgres:17 redis:7.4-alpine prom/prometheus:v3.15.1 \
             prom/alertmanager:v0.34.2 grafana/grafana:13.2.6; do
  if docker image inspect "$image" >/dev/null 2>&1; then
    minikube image load "$image"
  fi
done

echo "2. Certificat TLS auto-signé (skinlens.local, grafana.skinlens.local)"
mkdir -p certificats
if [ ! -f certificats/skinlens.crt ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=skinlens.local" \
    -addext "subjectAltName=DNS:skinlens.local,DNS:grafana.skinlens.local" \
    -keyout certificats/skinlens.key -out certificats/skinlens.crt 2>/dev/null
fi
kubectl create namespace "$ns" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n "$ns" create secret tls skinlens-tls \
  --cert=certificats/skinlens.crt --key=certificats/skinlens.key \
  --dry-run=client -o yaml | kubectl apply -f -

echo "3. Secrets (valeurs-secretes.yaml, ignoré par git)"
if [ ! -f valeurs-secretes.yaml ]; then
  postgres=$(python -c "import secrets; print(secrets.token_urlsafe(24))")
else
  postgres=$(python -c "import json; print(json.load(open('valeurs-secretes.yaml'))['secrets']['postgresMotDePasse'])")
fi
DJANGO="$(lire DJANGO_SECRET_KEY "$racine/backend/.env")" \
CLERK="$(lire CLERK_SECRET_KEY "$racine/backend/.env")" \
ISSUER="$(lire CLERK_ISSUER "$racine/backend/.env")" \
AUTOMATE="$(lire AUTOMATISATION_SECRET "$racine/backend/.env")" \
JETON="$(tr -d '\r\n' < "$racine/supervision/jeton-metriques")" \
GRAFANA="$(lire GF_SECURITY_ADMIN_PASSWORD "$racine/supervision/.env")" \
POSTGRES="$postgres" python - <<'EOF'
import json, os
e = os.environ
valeurs = {
    'config': {'clerkIssuer': e['ISSUER']},
    'secrets': {
        'djangoSecretKey': e['DJANGO'],
        'clerkSecretKey': e['CLERK'],
        'automatisationSecret': e['AUTOMATE'],
        'metriquesJeton': e['JETON'],
        'postgresMotDePasse': e['POSTGRES'],
        'grafanaMotDePasse': e['GRAFANA'],
    },
}
with open('valeurs-secretes.yaml', 'w', encoding='utf-8') as f:
    json.dump(valeurs, f)
EOF

echo "   Attente du contrôleur Ingress (son webhook valide les Ingress)"
kubectl -n ingress-nginx wait --for=condition=ready pod \
  -l app.kubernetes.io/component=controller --timeout=300s

echo "4. Installation ou mise à jour avec Helm"
options=()
[ "${1:-}" = prod ] && options+=(-f skinlens/values-prod.yaml)
helm upgrade --install skinlens ./skinlens -n "$ns" \
  -f valeurs-secretes.yaml "${options[@]}" \
  --set-file supervision.regles="$racine/supervision/prometheus/regles.yml" \
  --set-file supervision.tableau="$racine/supervision/grafana/tableaux/skinlens.json"

echo "5. Attente des pods"
for d in postgres redis inference backend frontend prometheus alertmanager grafana; do
  kubectl -n "$ns" rollout status deployment/skinlens-$d --timeout=300s
done
bash verifier.sh
