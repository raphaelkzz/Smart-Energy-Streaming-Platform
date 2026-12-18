select distinct date_key, ts::date as calendar_day, year(ts) as year_id,
       quarter(ts) as quarter_id, strftime(ts,'%Y-%m') as month_id, isodow(ts)>5 as weekend,
       not eligible as dst_day
from {{ ref('stg_silver') }}
