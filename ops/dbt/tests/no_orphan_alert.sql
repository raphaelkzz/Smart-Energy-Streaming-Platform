select a.* from {{ ref('fact_alert') }} a
left join {{ ref('fact_energy') }} f using(meter_key,date_key,time_key)
where f.eligible is distinct from true
