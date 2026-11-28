#!/bin/bash

cd "$(dirname "$0")/.." || exit 1

while true; do
    cpu=$(docker stats --no-stream \
        --format '{{.Name}} {{.CPUPerc}}' |
        awk '/^web-web-/ {
            gsub(/%/, "", $2)
            total += $2
            count++
        }
        END {
            if (count > 0) print int(total/count)
            else print 0
        }')

    replicas=$(docker compose -f web/docker-compose.yml ps --status running -q web | wc -l | tr -d ' ')

    echo "$(date) CPU: $cpu% | Replicas: $replicas"

    if [ "$replicas" -lt 3 ]; then
        docker compose -f web/docker-compose.yml up -d --scale web=3
    elif [ "$cpu" -ge 15 ] && [ "$replicas" -lt 6 ]; then
        echo "Scaling up to 6 replicas"
        docker compose -f web/docker-compose.yml up -d --scale web=6
    elif [ "$cpu" -lt 5 ] && [ "$replicas" -gt 3 ]; then
        echo "Scaling down to 3 replicas"
        docker compose -f web/docker-compose.yml up -d --scale web=3
    fi

    sleep 10
done
