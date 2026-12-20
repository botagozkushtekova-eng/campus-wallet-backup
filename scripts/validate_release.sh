#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p evidence

echo "========================================"
echo " CAMPUS WALLET - RELEASE VALIDATION"
echo "========================================"

date -Iseconds

echo
echo "[1/7] Validating Docker Compose"

docker compose --profile cluster config --quiet

echo
echo "[2/7] Checking running services"

docker compose --profile cluster ps

echo
echo "[3/7] Checking API health"

curl --fail -sS http://localhost:8000/health
echo

echo
echo "[4/7] Running complete automated test suite"

docker compose exec -T api \
python -m pytest tests/ -v

echo
echo "[5/7] Checking dashboard authorization"

TOKEN=$(docker compose exec -T api printenv ADMIN_TOKEN)

STATUS=$(curl -sS -o /dev/null -w '%{http_code}' \
http://localhost:8000/dashboard/metrics)

if [ "$STATUS" != "401" ]; then
    echo "FAIL: Unauthorized dashboard access"
    exit 1
fi

echo "PASS: Unauthorized dashboard access rejected"

curl --fail -sS \
-H "X-Admin-Token: $TOKEN" \
http://localhost:8000/dashboard/metrics \
> evidence/EXTRA-dashboard-metrics.json

echo "PASS: Authorized dashboard access"

echo
echo "[6/7] Waiting for asynchronous backup jobs"

sleep 30

echo
echo "[7/7] Running system integrity auditor"

docker compose exec -T api \
python scripts/verify_system.py

echo
echo "========================================"
echo " RELEASE VALIDATION PASSED"
echo "========================================"
