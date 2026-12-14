-- Separate research database; caller selects it before executing this file.
-- A deterministic per-run delivery frontier implements the week-4 contract.
-- This is explicit SQL state logic, not RisingWave's periodic native watermark.
CREATE FUNCTION parse_research(raw VARCHAR, run_key VARCHAR) RETURNS JSONB LANGUAGE javascript AS $$
let m;
try { m = JSON.parse(raw); } catch (_) { return {reason:'parse_error'}; }
const e = m && m.event;
const bad = () => ({reason:'invalid'});
if (!e || typeof e !== 'object' || Array.isArray(e) || m.run_id !== run_key || !Number.isSafeInteger(m.produced_at_ms)) return bad();
if (e.schema_version !== 2 || typeof e.event_id !== 'string' || !e.event_id.trim() || typeof e.meter_id !== 'string' || !e.meter_id.trim()) return bad();
if (typeof e.power_kw !== 'string' || !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(e.power_kw) || !Number.isFinite(Number(e.power_kw)) || Number(e.power_kw)<0) return bad();
if (!Number.isSafeInteger(e.event_time_ms) || e.event_time_ms<0 || e.event_time_ms%900000 !== 0 || e.interval_end_ms !== e.event_time_ms+900000) return bad();
if (!['measurement','tail'].includes(e.record_kind)) return bad();
if (e.record_kind === 'measurement') {
 if (typeof e.dataset_id!=='string'||!e.dataset_id.trim()||typeof e.source_local_time!=='string'||!e.source_local_time.trim()||e.time_basis!=='simulated_regular_15m') return bad();
 if (!['train','validation','test'].includes(e.split)||!['regular','dst_transition_day'].includes(e.source_day_quality)||typeof e.consumption_evaluation_eligible!=='boolean'||e.consumption_evaluation_eligible!==(e.source_day_quality==='regular')) return bad();
}
return {reason:'valid',event:e,produced_at_ms:m.produced_at_ms,delivery_seq:m.delivery_seq};
$$;

CREATE SOURCE research_raw (payload BYTEA)
INCLUDE key AS kafka_key INCLUDE offset AS kafka_offset
WITH (connector='kafka',topic='energy.research.raw',properties.bootstrap.server='redpanda:9092',scan.startup.mode='earliest')
FORMAT PLAIN ENCODE BYTES;

CREATE MATERIALIZED VIEW research_parsed AS
SELECT convert_from(kafka_key,'UTF8') AS run_id, kafka_offset::BIGINT AS source_offset,
       parse_research(convert_from(payload,'UTF8'),convert_from(kafka_key,'UTF8')) AS body
FROM research_raw;

CREATE VIEW research_valid AS
SELECT run_id, source_offset, body->'event' AS event,
       body->'event'->>'event_id' AS event_id, body->'event'->>'meter_id' AS meter_id,
       body->'event'->>'record_kind' AS record_kind,
       (body->'event'->>'event_time_ms')::BIGINT AS event_time_ms,
       (body->'event'->>'interval_end_ms')::BIGINT AS interval_end_ms,
       (body->>'produced_at_ms')::BIGINT AS produced_at_ms
FROM research_parsed WHERE body->>'reason'='valid';

CREATE MATERIALIZED VIEW research_first AS
SELECT DISTINCT ON (run_id,event_id) * FROM research_valid
WHERE record_kind='measurement' ORDER BY run_id,event_id,source_offset;

CREATE MATERIALIZED VIEW research_advancers AS
SELECT * FROM research_first
UNION ALL SELECT * FROM research_valid WHERE record_kind='tail';

CREATE MATERIALIZED VIEW research_ordered AS
SELECT *, COALESCE(MAX(event_time_ms) OVER (
 PARTITION BY run_id ORDER BY source_offset ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
)-300000,-1) AS previous_watermark_ms
FROM research_advancers;

CREATE MATERIALIZED VIEW research_frontier AS
SELECT run_id, MAX(event_time_ms)-300000 AS watermark_ms FROM research_advancers GROUP BY run_id;

CREATE MATERIALIZED VIEW research_audit AS
SELECT p.run_id,p.source_offset,
CASE WHEN p.body->>'reason'<>'valid' THEN p.body->>'reason'
     WHEN p.body->'event'->>'record_kind'='tail' THEN 'tail'
     WHEN first_event.interval_end_ms<=first_event.previous_watermark_ms THEN 'late'
     WHEN p.source_offset=first_event.source_offset THEN 'accepted'
     WHEN p.body->'event'=first_event.event THEN 'duplicate' ELSE 'conflict' END AS reason
FROM research_parsed p LEFT JOIN research_ordered first_event
 ON p.run_id=first_event.run_id AND p.body->'event'->>'event_id'=first_event.event_id
 AND first_event.record_kind='measurement';

CREATE MATERIALIZED VIEW research_windows AS
SELECT a.run_id,a.meter_id,a.event_time_ms AS window_start_ms,a.interval_end_ms AS window_end_ms,
       (a.event->>'power_kw')::DOUBLE PRECISION AS power_kw,
       (a.event->>'power_kw')::DOUBLE PRECISION/4 AS energy_kwh, 1::BIGINT AS reading_count,a.produced_at_ms
FROM research_ordered a JOIN research_frontier f ON a.run_id=f.run_id
WHERE a.record_kind='measurement' AND a.interval_end_ms>a.previous_watermark_ms AND a.interval_end_ms<=f.watermark_ms;
