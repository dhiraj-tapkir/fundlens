{{ config(materialized='table') }}

with joined as (
    select p.amc, p.base_name, p.category, p.direct_code, p.regular_code,
           d.nav_date, d.adj_nav as direct_nav, r.adj_nav as regular_nav
    from {{ ref('int_plan_pairs') }} p
    join {{ ref('fct_nav_daily') }} d on d.scheme_code = p.direct_code
    join {{ ref('fct_nav_daily') }} r
        on r.scheme_code = p.regular_code and r.nav_date = d.nav_date
),

ends as (
    select amc, base_name, category, direct_code, regular_code,
        min(nav_date) as first_date,
        max(nav_date) as last_date,
        arg_min(direct_nav, nav_date) as direct_start,
        arg_max(direct_nav, nav_date) as direct_end,
        arg_min(regular_nav, nav_date) as regular_start,
        arg_max(regular_nav, nav_date) as regular_end
    from joined
    group by all
)

select *,
    last_date - first_date as days,
    pow((direct_end / direct_start) / (regular_end / regular_start),
        365.0 / (last_date - first_date)) - 1 as annual_cost_gap
from ends
where last_date - first_date >= 365
