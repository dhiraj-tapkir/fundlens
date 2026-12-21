{{ config(materialized='table') }}

with direct_growth as (
    select scheme_code, arg_max(category, nav_date) as category
    from {{ ref('stg_nav') }}
    where plan_type = 'direct' and option_type = 'growth'
    group by scheme_code
),

year_end as (
    select f.scheme_code, year(f.nav_date) as yr, arg_max(f.nav, f.nav_date) as nav_end
    from {{ ref('fct_nav_daily') }} f
    join direct_growth using (scheme_code)
    group by all
),

yearly as (
    select y.scheme_code, d.category, y.yr,
        y.nav_end / lag(y.nav_end) over w - 1 as year_return,
        y.yr - lag(y.yr) over w as year_gap
    from year_end y
    join direct_growth d using (scheme_code)
    window w as (partition by y.scheme_code order by y.yr)
)

select scheme_code, category, yr, year_return,
    rank() over c as rank_in_category,
    round(percent_rank() over c, 3) as pct_rank,
    ntile(4) over c as quartile,
    count(*) over (partition by category, yr) as funds_in_category
from yearly
where year_gap = 1 and yr < 2026
window c as (partition by category, yr order by year_return desc)
