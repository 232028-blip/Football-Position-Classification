#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-buildx docker-compose-v2 git curl ansible python3-docker
systemctl enable --now docker
ansible-galaxy collection install community.docker
docker compose version
