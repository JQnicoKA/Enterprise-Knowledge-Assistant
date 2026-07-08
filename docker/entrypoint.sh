#!/usr/bin/env sh
set -e

# Apply database migrations at startup unless disabled (e.g. when a dedicated
# migration Job runs them in Kubernetes).
if [ "${EKA_RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "Applying database migrations..."
  attempt=0
  until alembic upgrade head; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 10 ]; then
      echo "Migrations failed after $attempt attempts." >&2
      exit 1
    fi
    echo "Database not ready, retrying ($attempt/10)..."
    sleep 3
  done
fi

exec uvicorn eka.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers "${EKA_WEB_CONCURRENCY:-4}" \
  --no-access-log
