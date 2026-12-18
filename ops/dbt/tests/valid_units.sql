select * from {{ ref('fact_energy') }}
where power_kw is null or power_kw<0 or energy_kwh is distinct from power_kw*0.25
