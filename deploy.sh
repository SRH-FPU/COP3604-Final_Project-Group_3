#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "Checking persistent storage..."
mountpoint -q /mnt/project30/ai20
mountpoint -q /mnt/project30/data10

echo "Creating Docker network..."
docker network inspect group3-network >/dev/null 2>&1 ||
    docker network create group3-network

echo "Starting database..."
docker compose -f database/docker-compose.yml \
    -f database/gcp.yml up -d --wait

echo "Starting first AI replica..."
docker compose -f ai/docker-compose.yml \
    -f ai/gcp.yml up -d ollama

echo "Downloading required models..."
docker exec ollama-ai ollama pull llama3.2:1b
docker exec ollama-ai ollama pull nomic-embed-text

echo "Starting both AI replicas..."
docker compose -f ai/docker-compose.yml \
    -f ai/gcp.yml up -d --wait

echo "Building web application..."
docker compose -f web/docker-compose.yml build

echo "Ingesting documents..."
docker compose -f web/docker-compose.yml run --rm -T --interactive=false \
    -e OLLAMA_URL=http://ollama-ai:11434 \
    web python /app/ai/ingest.py

echo "Starting web replicas..."
docker compose -f web/docker-compose.yml up -d --scale web=3 --wait

echo "Core services started."

mkdir -p nginx/runtime
cp nginx/nginx.conf nginx/runtime/nginx.conf
echo "Starting Nginx..."
docker compose -f nginx/docker-compose.yml up -d

echo "Preparing monitoring credentials..."
install -d -m 700 /etc/group3

if [ ! -s /etc/group3/grafana_password ]; then
    umask 077
    openssl rand -hex 24 > /etc/group3/grafana_password
    chmod 444 /etc/group3/grafana_password
fi

echo "Starting monitoring..."
docker compose -f monitoring/docker-compose.yml \
    -f monitoring/gcp.yml up -d --wait

echo "Installing automatic management services..."

ROOT="$(pwd)"

for service in autoscale health-monitor; do
    if [ "$service" = "autoscale" ]; then
        SCRIPT="$ROOT/web/autoscale.sh"
    else
        SCRIPT="$ROOT/nginx/health-monitor.sh"
    fi

    cat > "/etc/systemd/system/group3-$service.service" <<UNIT
[Unit]
Description=Group 3 $service
After=docker.service
Requires=docker.service

[Service]
ExecStart=/bin/bash $SCRIPT
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
UNIT

done

systemctl daemon-reload
systemctl enable --now group3-autoscale
systemctl enable --now group3-health-monitor

echo "Deployment complete."
