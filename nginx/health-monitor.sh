#!/bin/bash

cd "$(dirname "$0")" || exit 1

if [ -d runtime ]; then
    cd runtime || exit 1
fi

CONFIG=/etc/nginx/nginx.conf
if [ "$(basename "$PWD")" = "runtime" ]; then
    CONFIG=/etc/nginx/runtime/nginx.conf
fi

previous=""

while true; do
    servers=""

    for container in ollama-ai ollama-ai-2; do
        status=$(docker inspect \
            --format '{{if .State.Running}}{{.State.Health.Status}}{{else}}stopped{{end}}' \
            "$container" 2>/dev/null)

        if [ "$status" = "unhealthy" ] || [ "$status" = "stopped" ]; then
            echo "$(date) Recovering $container"
            docker restart "$container" >/dev/null 2>&1
        fi
        if [ "$status" = "healthy" ]; then
            servers="${servers}        server $container:11434 resolve max_fails=1 fail_timeout=10s;"$'\n'
        fi
    done

    if [ -z "$servers" ]; then
        servers="        server 127.0.0.1:1 down;"
    fi

    if [ "$servers" != "$previous" ]; then
        cp nginx.conf nginx.conf.backup || exit 1

        if python3 - "$servers" <<'PY'
from pathlib import Path
import sys
import re

p = Path("nginx.conf")
text = p.read_text()

updated, count = re.subn(
    r"(upstream ai_backend \{.*?least_conn;\n).*?(\s*\})",
    lambda m: m.group(1) + sys.argv[1].rstrip() + "\n    }",
    text,
    count=1,
    flags=re.S
)

if count != 1:
    raise RuntimeError("AI upstream not found")

if Path.cwd().name == "runtime":
    temporary = p.with_suffix(".tmp")
    temporary.write_text(updated)
    temporary.replace(p)
else:
    p.write_text(updated)
PY
        then
            sleep 3
            if docker exec group3-nginx nginx -t -c "$CONFIG" &&
               docker exec group3-nginx nginx -s reload -c "$CONFIG"; then
                previous="$servers"
                echo "$(date) AI routing updated:"
                echo "$servers"
            else
                cat nginx.conf.backup > nginx.conf
                echo "Configuration restored."
                exit 1
            fi
        else
            cat nginx.conf.backup > nginx.conf
            exit 1
        fi

        rm -f nginx.conf.backup
    fi

    sleep 5
done
