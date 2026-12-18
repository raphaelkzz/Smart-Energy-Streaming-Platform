select meter_key,date_key from {{ ref('fact_energy') }}
group by 1,2 having count(*)<>96
