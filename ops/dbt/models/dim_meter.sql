select distinct meter_key, meter_id from {{ ref('stg_silver') }}
