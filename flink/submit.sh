#!/usr/bin/env bash
set -euo pipefail

echo "Submitting the Smart Energy Flink SQL jobs..."
/opt/flink/bin/sql-client.sh \
  -Dexecution.target=remote \
  -Djobmanager.rpc.address=jobmanager \
  -Drest.address=jobmanager \
  -Drest.port=8081 \
  -f /opt/flink/sql/pipeline.sql

for attempt in $(seq 1 30); do
  overview="$(curl --fail --silent http://jobmanager:8081/jobs/overview)"
  running_count="$( (printf '%s' "${overview}" | grep -o '"state":"RUNNING"' || true) | wc -l )"
  if [ "${running_count}" -ge 2 ]; then
    echo "Flink SQL jobs submitted and running: ${running_count}"
    exit 0
  fi
  sleep 2
done

echo "Expected at least 2 RUNNING Flink jobs." >&2
printf '%s\n' "${overview}" >&2
exit 1
