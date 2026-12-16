#!/usr/bin/env bash
set -uo pipefail
ns=skinlens

echo "1. Pods :";        kubectl -n $ns get pods -o wide
echo "2. Services :";    kubectl -n $ns get svc
echo "3. Volumes :";     kubectl -n $ns get pvc
echo "4. Ingress :";     kubectl -n $ns get ingress
echo "5. Autoscaling :"; kubectl -n $ns get hpa
echo "6. Santé de l'API (depuis le cluster) :"
kubectl -n $ns exec deploy/skinlens-backend -- python -c \
  "import urllib.request as u; r = u.Request('http://localhost:8000/api/health/', headers={'Host': 'skinlens.local'}); print(u.urlopen(r).read().decode())"
echo "7. Accès depuis le navigateur :"
echo "   kubectl -n ingress-nginx port-forward svc/ingress-nginx-controller 443:443   (à laisser ouvert)"
echo "   fichier hosts : 127.0.0.1 skinlens.local grafana.skinlens.local"
echo "   https://skinlens.local   https://grafana.skinlens.local"
