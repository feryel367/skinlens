#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ns=skinlens

kubectl -n $ns port-forward svc/skinlens-backend 18000:8000 >/dev/null &
kubectl -n $ns port-forward svc/skinlens-inference 18001:8001 >/dev/null &
trap 'kill $(jobs -p) 2>/dev/null' EXIT
sleep 3

echo "1. n8n redémarre en visant le cluster"
(cd ../automatisation && SKINLENS_API=http://host.docker.internal:18000 \
  SKINLENS_INFERENCE=http://host.docker.internal:18001 docker compose up -d n8n)

echo "2. Vérification depuis le conteneur n8n"
for i in $(seq 1 30); do
  if docker exec skinlens-automatisation-n8n-1 wget -qO- http://host.docker.internal:18000/api/health/ 2>/dev/null; then
    echo; break
  fi
  sleep 2
done
docker exec skinlens-automatisation-n8n-1 wget -qO- http://host.docker.internal:18001/sante && echo

echo "3. Vérification depuis le cluster"
kubectl -n $ns exec deploy/skinlens-backend -c backend -- python -c "
import time, requests
for _ in range(30):
    try:
        print('n8n :', requests.get('http://host.minikube.internal:5678/healthz', timeout=5).status_code)
        break
    except requests.RequestException:
        time.sleep(2)
else:
    raise SystemExit('n8n injoignable depuis le cluster')
"

echo "Liaison active. Ctrl+C pour fermer les tunnels."
wait
