select meter_key,date_key,time_key,power_kw,energy_kwh,eligible
from {{ ref('stg_silver') }}
