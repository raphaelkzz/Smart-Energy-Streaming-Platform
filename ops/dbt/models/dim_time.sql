select distinct time_key, hour(ts) as hour_id, minute(ts) as minute_id
from {{ ref('stg_silver') }}
