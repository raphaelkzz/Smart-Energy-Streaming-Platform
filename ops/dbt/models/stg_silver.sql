{{ config(materialized='view') }}
select meter_id, ts, power_kw, energy_kwh, eligible, is_alert,
       cast(substr(meter_id,4) as integer) as meter_key,
       cast(strftime(ts,'%Y%m%d') as integer) as date_key,
       cast(hour(ts)*4+minute(ts)//15 as integer) as time_key
from read_parquet('{{ env_var("ENERGY_SILVER","/opt/smart/artifacts/lakehouse/silver.parquet") }}')
