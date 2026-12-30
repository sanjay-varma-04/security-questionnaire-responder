#!/usr/bin/env bash
# Zero-downtime blue/green deploy. Also does the first deploy.
# Usage: ./infra/devops/deploy.sh 2.0
set -euo pipefail
cd "$(dirname "$0")/../.."
export COMPOSE_FILE=infra/containers/docker-compose.yml

export APP_VERSION="${1:-$(date +%Y%m%d%H%M)}"
mkdir -p .runtime/logs .runtime/agent_data

if [ ! -f infra/containers/nginx/active.conf ] || [ -z "$(docker compose ps -q --status running nginx)" ]; then
  echo "First deploy: starting app-blue v$APP_VERSION and nginx"
  echo 'set $active app-blue;' > infra/containers/nginx/active.conf
  docker compose up -d --build --wait app-blue nginx
  echo "Done! v$APP_VERSION is live on app-blue."
  exit 0
fi

ACTIVE=$(grep -o 'app-[a-z]*' infra/containers/nginx/active.conf)
if [ "$ACTIVE" = "app-blue" ]; then NEW=app-green; else NEW=app-blue; fi

echo "Live: $ACTIVE  ->  deploying v$APP_VERSION to: $NEW"

echo "Step 1: Build and start $NEW ($ACTIVE keeps serving users)"
docker compose build "$NEW"
docker compose up -d --no-deps --force-recreate "$NEW"

echo "Step 2: Wait until $NEW is healthy"
for i in $(seq 1 30); do
  status=$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q "$NEW")")
  echo "  $NEW is: $status"
  [ "$status" = "healthy" ] && break
  if [ "$i" -eq 30 ]; then
    echo "$NEW never became healthy. Aborting. $ACTIVE is still serving users."
    docker compose stop "$NEW"
    exit 1
  fi
  sleep 2
done

echo "Step 3: Switch nginx to $NEW (reload keeps open connections alive)"
echo "set \$active $NEW;" > infra/containers/nginx/active.conf
docker compose exec -T nginx nginx -s reload

echo "Step 4: Stop $ACTIVE after in-flight requests finish"
sleep 5
docker compose stop "$ACTIVE"

echo "Done! v$APP_VERSION is live on $NEW. Run again to deploy to $ACTIVE next time."
