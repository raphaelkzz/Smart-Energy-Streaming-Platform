SET 'execution.runtime-mode' = 'streaming';
SET 'execution.attached' = 'false';
SET 'execution.checkpointing.interval' = '10 s';
SET 'execution.checkpointing.mode' = 'EXACTLY_ONCE';
SET 'table.local-time-zone' = 'UTC';
SET 'parallelism.default' = '1';

CREATE TABLE meter_valid_week05_source (
    run_id STRING,
    event_id STRING,
    meter_id STRING,
    event_time_ms BIGINT,
    interval_end_ms BIGINT,
    power_kw DOUBLE,
    record_kind STRING,
    source_local_time STRING,
    split STRING,
    source_day_quality STRING,
    consumption_evaluation_eligible BOOLEAN,
    delivery_seq BIGINT,
    produced_at_ms BIGINT,
    event_ts TIMESTAMP_LTZ(3),
    WATERMARK FOR event_ts AS event_ts - INTERVAL '5' MINUTE
) WITH (
    'connector' = 'kafka',
    'topic' = 'energy.meter.valid.v2',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'properties.group.id' = 'flink-meter-valid-week05',
    'scan.startup.mode' = 'latest-offset',
    'format' = 'json'
);

CREATE TABLE meter_15m_week05_sink (
    run_id STRING,
    meter_id STRING,
    window_start TIMESTAMP_LTZ(3),
    window_end TIMESTAMP_LTZ(3),
    avg_kw DOUBLE,
    min_kw DOUBLE,
    max_kw DOUBLE,
    energy_kwh DOUBLE,
    reading_count BIGINT,
    processed_at TIMESTAMP_LTZ(3),
    PRIMARY KEY (run_id, meter_id, window_start) NOT ENFORCED
) WITH (
    'connector' = 'upsert-kafka',
    'topic' = 'energy.meter.15m.v2',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'key.format' = 'json',
    'value.format' = 'json',
    'value.fields-include' = 'ALL'
);

CREATE VIEW meter_measurements_week05 AS
SELECT * FROM meter_valid_week05_source WHERE record_kind = 'measurement';

INSERT INTO meter_15m_week05_sink
SELECT run_id, meter_id, window_start, window_end,
       AVG(power_kw) AS avg_kw, MIN(power_kw) AS min_kw, MAX(power_kw) AS max_kw,
       AVG(power_kw) * 0.25 AS energy_kwh, COUNT(*) AS reading_count,
       CURRENT_TIMESTAMP AS processed_at
FROM TABLE(
    TUMBLE(
        TABLE meter_measurements_week05,
        DESCRIPTOR(event_ts), INTERVAL '15' MINUTE
    )
)
GROUP BY run_id, meter_id, window_start, window_end;
