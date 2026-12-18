FROM node:22-bookworm-slim AS ui
WORKDIR /ui
RUN npm install --global pnpm@10.30.3
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN VITE_HOSTED=true pnpm build

FROM python:3.12-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY api/requirements.txt api/
RUN pip install --no-cache-dir -r api/requirements.txt
COPY api/ api/
COPY research/week04/replay_plan.json research/week04/
COPY research/lakehouse/gold.json research/lakehouse/
COPY research/week10/run-20261107/*.json research/week10/run-20261107/
COPY scripts/median_mad_week10.py scripts/plan_replay_week04.py scripts/

FROM base AS snapshot
COPY artifacts/week03/uci_2014_h1_20meters.csv artifacts/week03/
RUN python -m api.snapshot

FROM base
COPY --from=snapshot /app/uci.sqlite3 ./
COPY --from=ui /ui/dist frontend/dist/
USER 10001:10001
EXPOSE 10000
CMD ["sh", "-c", "exec python -m uvicorn api.hosted:create_hosted --factory --host 0.0.0.0 --port \"${PORT:-10000}\" --no-access-log"]
