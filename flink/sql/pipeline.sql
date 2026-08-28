SET 'execution.runtime-mode' = 'streaming';
SET 'execution.attached' = 'false';
SET 'execution.checkpointing.interval' = '10 s';
SET 'execution.checkpointing.mode' = 'EXACTLY_ONCE';
SET 'table.local-time-zone' = 'UTC';
SET 'table.exec.state.ttl' = '24 h';
SET 'parallelism.default' = '1';

CREATE TABLE meter_raw (
    event_id STRING,
    meter_id STRING,
    event_time_ms BIGINT,
    produced_at_ms BIGINT,
    power_kw DOUBLE,
    source STRING,
    schema_version INT,
    injection_flags ARRAY<STRING>,
    event_ts AS TO_TIMESTAMP_LTZ(event_time_ms, 3),
    WATERMARK FOR event_ts AS event_ts - INTERVAL '5' MINUTE
) WITH (
    'connector' = 'kafka',
    'topic' = 'energy.meter.raw.v1',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'properties.group.id' = 'flink-meter-raw-v1',
    'scan.startup.mode' = 'earliest-offset',
    'format' = 'json',
    'json.fail-on-missing-field' = 'false',
    'json.ignore-parse-errors' = 'true'
);

CREATE TABLE meter_valid_sink (
    event_id STRING,
    meter_id STRING,
    event_time_ms BIGINT,
    produced_at_ms BIGINT,
    power_kw DOUBLE,
    source STRING,
    schema_version INT,
    event_ts TIMESTAMP_LTZ(3),
    ingested_at TIMESTAMP_LTZ(3),
    PRIMARY KEY (event_id) NOT ENFORCED
) WITH (
    'connector' = 'upsert-kafka',
    'topic' = 'energy.meter.valid.v1',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'key.format' = 'json',
    'value.format' = 'json',
    'value.fields-include' = 'ALL'
);

CREATE TABLE meter_dlq_sink (
    event_id STRING,
    meter_id STRING,
    event_time_ms BIGINT,
    power_kw DOUBLE,
    rejection_reason STRING,
    rejected_at TIMESTAMP_LTZ(3)
) WITH (
    'connector' = 'kafka',
    'topic' = 'energy.dlq.v1',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'format' = 'json'
);

CREATE VIEW valid_ranked AS
SELECT
    event_id,
    meter_id,
    event_time_ms,
    produced_at_ms,
    power_kw,
    source,
    schema_version,
    event_ts
FROM (
    SELECT
        event_id,
        meter_id,
        event_time_ms,
        produced_at_ms,
        power_kw,
        source,
        schema_version,
        event_ts,
        ROW_NUMBER() OVER (
            PARTITION BY event_id
            ORDER BY produced_at_ms ASC
        ) AS row_number_for_event
    FROM meter_raw
    WHERE event_id IS NOT NULL
      AND meter_id IS NOT NULL
      AND CHAR_LENGTH(TRIM(meter_id)) > 0
      AND event_time_ms IS NOT NULL
      AND produced_at_ms IS NOT NULL
      AND power_kw IS NOT NULL
      AND power_kw >= 0.0
      AND power_kw <= 1000.0
      AND schema_version = 1
)
WHERE row_number_for_event = 1;

EXECUTE STATEMENT SET
BEGIN
    INSERT INTO meter_valid_sink
    SELECT
        event_id,
        meter_id,
        event_time_ms,
        produced_at_ms,
        power_kw,
        source,
        schema_version,
        event_ts,
        CURRENT_TIMESTAMP
    FROM valid_ranked;

    INSERT INTO meter_dlq_sink
    SELECT
        event_id,
        meter_id,
        event_time_ms,
        power_kw,
        CASE
            WHEN event_id IS NULL THEN 'missing_event_id'
            WHEN meter_id IS NULL OR CHAR_LENGTH(TRIM(meter_id)) = 0 THEN 'missing_meter_id'
            WHEN event_time_ms IS NULL THEN 'missing_event_time'
            WHEN produced_at_ms IS NULL THEN 'missing_produced_at'
            WHEN power_kw IS NULL THEN 'missing_power_kw'
            WHEN power_kw < 0.0 THEN 'negative_power_kw'
            WHEN power_kw > 1000.0 THEN 'power_kw_out_of_range'
            WHEN schema_version <> 1 OR schema_version IS NULL THEN 'unsupported_schema_version'
            ELSE 'unknown_validation_error'
        END,
        CURRENT_TIMESTAMP
    FROM meter_raw
    WHERE event_id IS NULL
       OR meter_id IS NULL
       OR CHAR_LENGTH(TRIM(meter_id)) = 0
       OR event_time_ms IS NULL
       OR produced_at_ms IS NULL
       OR power_kw IS NULL
       OR power_kw < 0.0
       OR power_kw > 1000.0
       OR schema_version <> 1
       OR schema_version IS NULL;
END;

CREATE TABLE meter_valid_source (
    event_id STRING,
    meter_id STRING,
    event_time_ms BIGINT,
    produced_at_ms BIGINT,
    power_kw DOUBLE,
    source STRING,
    schema_version INT,
    event_ts TIMESTAMP_LTZ(3),
    ingested_at TIMESTAMP_LTZ(3),
    WATERMARK FOR event_ts AS event_ts - INTERVAL '5' MINUTE,
    PRIMARY KEY (event_id) NOT ENFORCED
) WITH (
    'connector' = 'upsert-kafka',
    'topic' = 'energy.meter.valid.v1',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'properties.group.id' = 'flink-meter-valid-v1',
    'key.format' = 'json',
    'value.format' = 'json',
    'value.fields-include' = 'ALL'
);

CREATE TABLE meter_15m_sink (
    meter_id STRING,
    window_start TIMESTAMP_LTZ(3),
    window_end TIMESTAMP_LTZ(3),
    avg_kw DOUBLE,
    min_kw DOUBLE,
    max_kw DOUBLE,
    energy_kwh DOUBLE,
    reading_count BIGINT,
    anomaly_score DOUBLE,
    is_anomaly BOOLEAN,
    processed_at TIMESTAMP_LTZ(3),
    PRIMARY KEY (meter_id, window_start) NOT ENFORCED
) WITH (
    'connector' = 'upsert-kafka',
    'topic' = 'energy.meter.15m.v1',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'key.format' = 'json',
    'value.format' = 'json',
    'value.fields-include' = 'ALL'
);

INSERT INTO meter_15m_sink
SELECT
    meter_id,
    window_start,
    window_end,
    AVG(power_kw) AS avg_kw,
    MIN(power_kw) AS min_kw,
    MAX(power_kw) AS max_kw,
    AVG(power_kw) * 0.25 AS energy_kwh,
    COUNT(*) AS reading_count,
    CASE
        WHEN AVG(power_kw) = 0.0 THEN 0.0
        ELSE MAX(power_kw) / AVG(power_kw)
    END AS anomaly_score,
    MAX(power_kw) >= 50.0 OR MIN(power_kw) = 0.0 AS is_anomaly,
    CURRENT_TIMESTAMP AS processed_at
FROM TABLE(
    TUMBLE(
        TABLE meter_valid_source,
        DESCRIPTOR(event_ts),
        INTERVAL '15' MINUTE
    )
)
GROUP BY meter_id, window_start, window_end;
