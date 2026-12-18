{{ config(materialized='table') }}

select
    scheme_code,
    nav_date,
    nav,
    lag(nav_date) over w as prev_nav_date,
    nav / lag(nav) over w - 1 as daily_return,
    nav_date - lag(nav_date) over w as gap_days
from {{ ref('stg_nav') }}
window w as (partition by scheme_code order by nav_date)
