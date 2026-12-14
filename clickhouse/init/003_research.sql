CREATE DATABASE IF NOT EXISTS smart_energy;
CREATE TABLE IF NOT EXISTS smart_energy.research_records (
    run_id String, kind String, item_id String, source_offset UInt64,
    delivery_seq Int64 DEFAULT -1, reason String DEFAULT '', watermark_ms Int64 DEFAULT -1,
    meter_id String DEFAULT '', window_start_ms Int64 DEFAULT 0, window_end_ms Int64 DEFAULT 0,
    power_kw String DEFAULT '0', energy_kwh String DEFAULT '0', reading_count UInt64 DEFAULT 0,
    produced_at_ms Int64 DEFAULT 0
) ENGINE = ReplacingMergeTree(source_offset) ORDER BY (run_id, kind, item_id);
CREATE TABLE IF NOT EXISTS smart_energy.research_queue (
    run_id String, kind String, item_id String, source_offset UInt64,
    delivery_seq Int64, reason String, watermark_ms Int64,
    meter_id String, window_start_ms Int64, window_end_ms Int64,
    power_kw String, energy_kwh String, reading_count UInt64, produced_at_ms Int64
) ENGINE = Kafka SETTINGS kafka_broker_list='redpanda:9092', kafka_topic_list='energy.research.flink',
    kafka_group_name='clickhouse-research', kafka_format='JSONEachRow', kafka_num_consumers=1;
CREATE MATERIALIZED VIEW IF NOT EXISTS smart_energy.research_ingest TO smart_energy.research_records AS
SELECT * FROM smart_energy.research_queue;
