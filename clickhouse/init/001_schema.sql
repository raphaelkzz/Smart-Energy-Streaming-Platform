CREATE DATABASE IF NOT EXISTS smart_energy;
USE smart_energy;

CREATE TABLE IF NOT EXISTS meter_reading_clean
(
    event_id String,
    meter_id LowCardinality(String),
    event_time_ms Int64,
    produced_at_ms Int64,
    power_kw Float64,
    source LowCardinality(String),
    schema_version UInt16,
    event_ts DateTime64(3, 'UTC'),
    ingested_at DateTime64(3, 'UTC'),
    stored_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(event_ts)
ORDER BY (event_id)
TTL toDateTime(stored_at) + INTERVAL 365 DAY;

CREATE TABLE IF NOT EXISTS meter_energy_15m
(
    meter_id LowCardinality(String),
    window_start DateTime64(3, 'UTC'),
    window_end DateTime64(3, 'UTC'),
    avg_kw Float64,
    min_kw Float64,
    max_kw Float64,
    energy_kwh Float64,
    reading_count UInt64,
    anomaly_score Float64,
    is_anomaly UInt8,
    processed_at DateTime64(3, 'UTC'),
    stored_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(processed_at)
PARTITION BY toYYYYMM(window_start)
ORDER BY (meter_id, window_start);

CREATE TABLE IF NOT EXISTS data_quality_rejects
(
    event_id Nullable(String),
    meter_id Nullable(String),
    event_time_ms Nullable(Int64),
    power_kw Nullable(Float64),
    rejection_reason LowCardinality(String),
    rejected_at DateTime64(3, 'UTC'),
    stored_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(rejected_at)
ORDER BY (rejected_at, rejection_reason);

CREATE TABLE IF NOT EXISTS meter_valid_queue
(
    event_id String,
    meter_id String,
    event_time_ms Int64,
    produced_at_ms Int64,
    power_kw Float64,
    source String,
    schema_version UInt16,
    event_ts DateTime64(3, 'UTC'),
    ingested_at DateTime64(3, 'UTC')
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'redpanda:9092',
    kafka_topic_list = 'energy.meter.valid.v1',
    kafka_group_name = 'clickhouse-meter-valid-v1',
    kafka_format = 'JSONEachRow',
    kafka_num_consumers = 1;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_meter_valid_to_clean
TO meter_reading_clean
AS
SELECT
    event_id,
    meter_id,
    event_time_ms,
    produced_at_ms,
    power_kw,
    source,
    schema_version,
    event_ts,
    ingested_at,
    now64(3) AS stored_at
FROM meter_valid_queue;

CREATE TABLE IF NOT EXISTS meter_15m_queue
(
    meter_id String,
    window_start DateTime64(3, 'UTC'),
    window_end DateTime64(3, 'UTC'),
    avg_kw Float64,
    min_kw Float64,
    max_kw Float64,
    energy_kwh Float64,
    reading_count UInt64,
    anomaly_score Float64,
    is_anomaly UInt8,
    processed_at DateTime64(3, 'UTC')
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'redpanda:9092',
    kafka_topic_list = 'energy.meter.15m.v1',
    kafka_group_name = 'clickhouse-meter-15m-v1',
    kafka_format = 'JSONEachRow',
    kafka_num_consumers = 1;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_meter_15m_to_analytics
TO meter_energy_15m
AS
SELECT
    meter_id,
    window_start,
    window_end,
    avg_kw,
    min_kw,
    max_kw,
    energy_kwh,
    reading_count,
    anomaly_score,
    is_anomaly,
    processed_at,
    now64(3) AS stored_at
FROM meter_15m_queue;

CREATE TABLE IF NOT EXISTS meter_dlq_queue
(
    event_id Nullable(String),
    meter_id Nullable(String),
    event_time_ms Nullable(Int64),
    power_kw Nullable(Float64),
    rejection_reason String,
    rejected_at DateTime64(3, 'UTC')
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'redpanda:9092',
    kafka_topic_list = 'energy.dlq.v1',
    kafka_group_name = 'clickhouse-meter-dlq-v1',
    kafka_format = 'JSONEachRow',
    kafka_num_consumers = 1;

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_meter_dlq_to_quality
TO data_quality_rejects
AS
SELECT
    event_id,
    meter_id,
    event_time_ms,
    power_kw,
    rejection_reason,
    rejected_at,
    now64(3) AS stored_at
FROM meter_dlq_queue;

CREATE VIEW IF NOT EXISTS v_meter_reading_clean AS
SELECT *
FROM meter_reading_clean FINAL;

CREATE VIEW IF NOT EXISTS v_meter_energy_15m AS
SELECT *
FROM meter_energy_15m FINAL;

CREATE VIEW IF NOT EXISTS v_anomaly_events AS
SELECT
    meter_id,
    window_start,
    max_kw,
    avg_kw,
    anomaly_score,
    multiIf(max_kw >= 100, 'critical', max_kw >= 50, 'warning', 'info') AS severity
FROM meter_energy_15m FINAL
WHERE is_anomaly = 1;

CREATE VIEW IF NOT EXISTS v_daily_energy AS
SELECT
    meter_id,
    toDate(window_start) AS energy_date,
    sum(energy_kwh) AS total_energy_kwh,
    max(max_kw) AS peak_kw,
    avg(avg_kw) AS average_kw,
    count() AS interval_count
FROM meter_energy_15m FINAL
GROUP BY meter_id, energy_date;
