FROM apache/airflow:2.10.5-python3.12
USER airflow
WORKDIR /opt/smart
COPY api/requirements.txt api/
COPY lakehouse/requirements.txt lakehouse/
COPY ops/requirements.txt ops/
RUN python -m venv /home/airflow/analytics && /home/airflow/analytics/bin/pip install --no-cache-dir -r ops/requirements.txt
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 DBT_SEND_ANONYMOUS_USAGE_STATS=false DO_NOT_TRACK=1 AIRFLOW__CORE__LOAD_EXAMPLES=False AIRFLOW__CORE__EXECUTOR=SequentialExecutor AIRFLOW__CORE__PARALLELISM=1 AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["bash","ops/start.sh"]
