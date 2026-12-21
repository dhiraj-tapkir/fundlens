{{ config(materialized='table') }}

with ranked as (
    select scheme_code, yr, quartile,
        lead(quartile) over w as next_quartile,
        lead(yr) over w as next_yr
    from {{ ref('mart_category_ranks') }}
    where funds_in_category >= 8
    window w as (partition by scheme_code order by yr)
)

select quartile, next_quartile, count(*) as n,
    round(100.0 * count(*) / sum(count(*)) over (partition by quartile), 1) as pct_of_row
from ranked
where next_yr = yr + 1
group by quartile, next_quartile
