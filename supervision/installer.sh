#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
racine=..

secret() { python -c "import secrets; print(secrets.token_urlsafe(32))"; }

if [ ! -s jeton-metriques ]; then
  secret | tr -d '\r\n' > jeton-metriques
fi
jeton=$(cat jeton-metriques)
for fichier in "$racine/backend/.env" "$racine/inference/.env"; do
  touch "$fichier"
  if grep -q '^METRIQUES_JETON=' "$fichier"; then
    sed -i "s|^METRIQUES_JETON=.*|METRIQUES_JETON=$jeton|" "$fichier"
  else
    printf '\nMETRIQUES_JETON=%s\n' "$jeton" >> "$fichier"
  fi
done
if [ ! -f .env ]; then
  printf 'GF_SECURITY_ADMIN_USER=admin\nGF_SECURITY_ADMIN_PASSWORD=%s\n' "$(secret)" > .env
  echo "Mot de passe Grafana créé dans supervision/.env (utilisateur admin)."
fi

docker compose up -d
echo "Redémarrez Django et le service d'inférence pour qu'ils lisent le jeton."
echo "Grafana : http://localhost:3000   Prometheus : http://localhost:9090   Alertmanager : http://localhost:9093"
