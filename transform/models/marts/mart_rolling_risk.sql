{{ config(materialized='table') }}

with navs as (
    select
        f.scheme_code,
        f.nav_date,
        f.adj_nav as nav,
        case when f.gap_days <= 10 then f.daily_return end as daily_return
    from {{ ref('fct_nav_daily') }} f
    where f.scheme_code in (
        select scheme_code from {{ ref('dim_scheme') }}
        where plan_type = 'direct' and option_type = 'growth'
    )
)

select
    scheme_code,
    nav_date,
    nav,
    case when nav_date - first_value(nav_date) over one_year >= 360
         then nav / first_value(nav) over one_year - 1 end as return_1y,
    case when count(daily_return) over last_252 >= 200
         then stddev_samp(daily_return) over last_252 * sqrt(252) end as vol_1y,
    nav / max(nav) over since_start - 1 as drawdown
from navs
window
    one_year as (partition by scheme_code order by nav_date
                 range between interval 365 days preceding and current row),
    last_252 as (partition by scheme_code order by nav_date
                 rows between 251 preceding and current row),
    since_start as (partition by scheme_code order by nav_date
                    rows between unbounded preceding and current row)
