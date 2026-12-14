#!/usr/bin/env bash
set -euo pipefail

for script in pipeline_week05_validate.sql pipeline_week05_aggregate.sql; do
  echo "Submitting ${script}..."
  /opt/flink/bin/sql-client.sh \
    -Dexecution.target=remote \
    -Djobmanager.rpc.address=jobmanager \
    -Drest.address=jobmanager \
    -Drest.port=8081 \
    -f "/opt/flink/sql/${script}"
done

for attempt in $(seq 1 30); do
  overview="$(curl --fail --silent http://jobmanager:8081/jobs/overview)"
  running_count="$( (printf '%s' "${overview}" | grep -o '"state":"RUNNING"' || true) | wc -l )"
  if [ "${running_count}" -ge 2 ]; then
    echo "Week-5 Flink jobs running: ${running_count}"
    exit 0
  fi
  sleep 2
done
echo "Expected two running week-5 jobs." >&2
printf '%s\n' "${overview}" >&2
exit 1
