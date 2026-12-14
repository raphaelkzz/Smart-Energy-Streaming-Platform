-- Week 7 compares the same ordered, valid v2 replay used by the Flink baseline.
-- Kafka starts at latest: create this source before sending a new run_id.
CREATE SOURCE meter_raw_week07 (
    run_id VARCHAR,
    delivery_seq BIGINT,
    dataset_id VARCHAR,
    event_id VARCHAR,
    meter_id VARCHAR,
    source_local_time VARCHAR,
    time_basis VARCHAR,
    event_time_ms BIGINT,
    interval_end_ms BIGINT,
    power_kw VARCHAR,
    split VARCHAR,
    source_day_quality VARCHAR,
    consumption_evaluation_eligible BOOLEAN,
    record_kind VARCHAR,
    schema_version INT,
    produced_at_ms BIGINT,
    event_ts TIMESTAMP AS (to_timestamp(event_time_ms::DOUBLE PRECISION / 1000.0)::TIMESTAMP),
    WATERMARK FOR event_ts AS event_ts - INTERVAL '5 minutes'
) WITH (
    connector = 'kafka',
    topic = 'energy.meter.raw.v2',
    properties.bootstrap.server = 'redpanda:9092',
    scan.startup.mode = 'latest'
) FORMAT PLAIN ENCODE JSON;

CREATE MATERIALIZED VIEW meter_15m_week07 AS
SELECT run_id, meter_id, window_start, window_end,
       AVG(power_kw::DOUBLE PRECISION) AS avg_kw,
       MIN(power_kw::DOUBLE PRECISION) AS min_kw,
       MAX(power_kw::DOUBLE PRECISION) AS max_kw,
       AVG(power_kw::DOUBLE PRECISION) * 0.25 AS energy_kwh,
       COUNT(*) AS reading_count
FROM TUMBLE(meter_raw_week07, event_ts, INTERVAL '15 minutes')
WHERE record_kind = 'measurement'
  AND schema_version = 2
  AND time_basis = 'simulated_regular_15m'
  AND power_kw::DOUBLE PRECISION >= 0
GROUP BY run_id, meter_id, window_start, window_end
EMIT ON WINDOW CLOSE;
