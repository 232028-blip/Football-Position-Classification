#!/bin/bash
set -euo pipefail
cd /opt/fifa
docker compose up -d --build --wait
docker compose ps
curl --retry 12 --retry-all-errors -fsS localhost/api/health
bash ops/monitor.sh
