select meter_key,date_key,time_key,
       case when power_kw=0 then 'zero' else 'high' end as reason
from {{ ref('stg_silver') }}
where is_alert and eligible
