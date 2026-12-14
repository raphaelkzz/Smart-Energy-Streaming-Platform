CREATE DATABASE IF NOT EXISTS smart_energy;
USE smart_energy;

CREATE TABLE IF NOT EXISTS meter_energy_15m_week05
(
    run_id String,
    meter_id LowCardinality(String),
    window_start DateTime64(3, 'UTC'),
    window_end DateTime64(3, 'UTC'),
    avg_kw Float64,
    min_kw Float64,
    max_kw Float64,
    energy_kwh Float64,
    reading_count UInt64,
    processed_at DateTime64(3, 'UTC'),
    stored_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(processed_at)
PARTITION BY toYYYYMM(window_start)
ORDER BY (run_id, meter_id, window_start);

CREATE TABLE IF NOT EXISTS meter_15m_week05_queue
(
    run_id String,
    meter_id String,
    window_start DateTime64(3, 'UTC'),
    window_end DateTime64(3, 'UTC'),
    avg_kw Float64,
    min_kw Float64,
    max_kw Float64,
    energy_kwh Float64,
    reading_count UInt64,
    processed_at DateTime64(3, 'UTC')
)
ENGINE = Kafka
SETTINGS kafka_broker_list = 'redpanda:9092',
         kafka_topic_list = 'energy.meter.15m.v2',
         kafka_group_name = 'clickhouse-meter-15m-week05',
         kafka_format = 'JSONEachRow',
         kafka_num_consumers = 1;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_meter_15m_week05
TO meter_energy_15m_week05
AS SELECT run_id, meter_id, window_start, window_end, avg_kw, min_kw, max_kw,
          energy_kwh, reading_count, processed_at, now64(3) AS stored_at
FROM meter_15m_week05_queue;

CREATE VIEW IF NOT EXISTS v_meter_energy_15m_week05 AS
SELECT * FROM meter_energy_15m_week05 FINAL;
