{{ config(materialized='incremental',unique_key=['meter_id','month_id'],incremental_strategy='delete+insert') }}
with hourly as (
  select m.meter_id, d.month_id, t.hour_id, sum(f.energy_kwh) as kwh,
         max(f.power_kw) as peak_kw, count(*) as slots, count(a.reason) as alerts
  from {{ ref('fact_energy') }} f
  join {{ ref('dim_meter') }} m using(meter_key)
  join {{ ref('dim_date') }} d using(date_key)
  join {{ ref('dim_time') }} t using(time_key)
  left join {{ ref('fact_alert') }} a using(meter_key,date_key,time_key)
  where f.eligible
  {% if is_incremental() and var('month', '') %}
    and d.month_id = '{{ var("month") }}'
  {% endif %}
  group by 1,2,3
)
select meter_id,month_id,round(sum(kwh),6)::double as kwh,
       round(max(peak_kw),6)::double as peak_kw,
       sum(slots)::integer as valid_slots,sum(alerts)::integer as alerts,
       first(hour_id order by kwh desc,hour_id)::integer as peak_hour
from hourly group by 1,2
