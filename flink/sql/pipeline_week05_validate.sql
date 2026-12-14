SET 'execution.runtime-mode' = 'streaming';
SET 'execution.attached' = 'false';
SET 'execution.checkpointing.interval' = '10 s';
SET 'execution.checkpointing.mode' = 'EXACTLY_ONCE';
SET 'table.local-time-zone' = 'UTC';
SET 'table.exec.state.ttl' = '24 h';
SET 'parallelism.default' = '1';

CREATE TABLE meter_raw_week05 (
    run_id STRING,
    delivery_seq BIGINT,
    dataset_id STRING,
    event_id STRING,
    meter_id STRING,
    source_local_time STRING,
    time_basis STRING,
    event_time_ms BIGINT,
    interval_end_ms BIGINT,
    power_kw STRING,
    split STRING,
    source_day_quality STRING,
    consumption_evaluation_eligible BOOLEAN,
    record_kind STRING,
    schema_version INT,
    produced_at_ms BIGINT,
    event_ts AS TO_TIMESTAMP_LTZ(event_time_ms, 3),
    WATERMARK FOR event_ts AS event_ts - INTERVAL '5' MINUTE
) WITH (
    'connector' = 'kafka',
    'topic' = 'energy.meter.raw.v2',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'properties.group.id' = 'flink-meter-raw-week05',
    'scan.startup.mode' = 'latest-offset',
    'format' = 'json',
    'json.fail-on-missing-field' = 'false',
    'json.ignore-parse-errors' = 'true'
);

CREATE VIEW checked_raw_week05 AS
SELECT *, TRY_CAST(power_kw AS DOUBLE) AS numeric_power_kw
FROM meter_raw_week05;

CREATE VIEW valid_raw_week05 AS
SELECT * FROM checked_raw_week05
WHERE run_id IS NOT NULL AND CHAR_LENGTH(TRIM(run_id)) > 0
  AND delivery_seq IS NOT NULL AND delivery_seq >= 0
  AND event_id IS NOT NULL AND CHAR_LENGTH(TRIM(event_id)) > 0
  AND meter_id IS NOT NULL AND CHAR_LENGTH(TRIM(meter_id)) > 0
  AND event_time_ms IS NOT NULL AND MOD(event_time_ms, 900000) = 0
  AND interval_end_ms = event_time_ms + 900000
  AND produced_at_ms IS NOT NULL
  AND numeric_power_kw IS NOT NULL AND numeric_power_kw >= 0 AND numeric_power_kw < 1000000000000
  AND schema_version = 2
  AND record_kind IN ('measurement', 'tail')
  AND (
       record_kind = 'tail'
       OR (dataset_id IS NOT NULL AND source_local_time IS NOT NULL
           AND time_basis = 'simulated_regular_15m'
           AND split IN ('train', 'validation', 'test')
           AND source_day_quality IN ('regular', 'dst_transition_day')
           AND consumption_evaluation_eligible IS NOT NULL)
  );

CREATE TABLE meter_valid_week05_sink (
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
    event_ts TIMESTAMP_LTZ(3)
) WITH (
    'connector' = 'kafka',
    'topic' = 'energy.meter.valid.v2',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'format' = 'json'
);

CREATE TABLE meter_reject_week05_sink (
    run_id STRING,
    delivery_seq BIGINT,
    event_id STRING,
    meter_id STRING,
    raw_power_kw STRING,
    rejection_reason STRING
) WITH (
    'connector' = 'kafka',
    'topic' = 'energy.dlq.v2',
    'properties.bootstrap.servers' = 'redpanda:9092',
    'format' = 'json'
);

EXECUTE STATEMENT SET
BEGIN
    INSERT INTO meter_valid_week05_sink
    SELECT run_id, event_id, meter_id, event_time_ms, interval_end_ms,
           numeric_power_kw, record_kind, source_local_time, split, source_day_quality,
           consumption_evaluation_eligible, delivery_seq, produced_at_ms, event_ts
    FROM valid_raw_week05;

    INSERT INTO meter_reject_week05_sink
    SELECT run_id, delivery_seq, event_id, meter_id, power_kw,
           CASE
               WHEN schema_version IS NULL OR schema_version <> 2 THEN 'unsupported_schema_version'
               WHEN event_id IS NULL OR CHAR_LENGTH(TRIM(event_id)) = 0 THEN 'missing_event_id'
               WHEN numeric_power_kw IS NULL OR numeric_power_kw < 0
                    OR numeric_power_kw >= 1000000000000 THEN 'invalid_power_kw'
               ELSE 'invalid_week05_record'
           END
    FROM checked_raw_week05
    WHERE (
        run_id IS NOT NULL AND CHAR_LENGTH(TRIM(run_id)) > 0
        AND delivery_seq IS NOT NULL AND delivery_seq >= 0
        AND event_id IS NOT NULL AND CHAR_LENGTH(TRIM(event_id)) > 0
        AND meter_id IS NOT NULL AND CHAR_LENGTH(TRIM(meter_id)) > 0
        AND event_time_ms IS NOT NULL AND MOD(event_time_ms, 900000) = 0
        AND interval_end_ms = event_time_ms + 900000
        AND produced_at_ms IS NOT NULL
        AND numeric_power_kw IS NOT NULL AND numeric_power_kw >= 0 AND numeric_power_kw < 1000000000000
        AND schema_version = 2
        AND record_kind IN ('measurement', 'tail')
        AND (record_kind = 'tail' OR
             (dataset_id IS NOT NULL AND source_local_time IS NOT NULL
              AND time_basis = 'simulated_regular_15m'
              AND split IN ('train', 'validation', 'test')
              AND source_day_quality IN ('regular', 'dst_transition_day')
              AND consumption_evaluation_eligible IS NOT NULL))
    ) IS NOT TRUE;
END;
