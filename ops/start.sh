#!/bin/bash
set -euo pipefail
cd /opt/smart
airflow db migrate
exec python ops/dags/energy.py
