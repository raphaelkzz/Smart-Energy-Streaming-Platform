select meter_key,date_key,time_key,count(*) as occurrences
from {{ ref('fact_energy') }}
group by 1,2,3 having count(*)<>1
