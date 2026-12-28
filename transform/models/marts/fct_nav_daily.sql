{{ config(materialized='table') }}

-- AMFI NAVs include unit splits and face-value changes (e.g. ETFs splitting 1:10 or 1:100).
-- A one-day ratio below 0.5 or above 2 is treated as a rebase, not a market move.
with raw as (
    select
        scheme_code,
        nav_date,
        nav,
        lag(nav_date) over w as prev_nav_date,
        nav / lag(nav) over w as ratio,
        nav_date - lag(nav_date) over w as gap_days
    from {{ ref('stg_nav') }}
    window w as (partition by scheme_code order by nav_date)
),

flagged as (
    select *, coalesce(ratio < 0.5 or ratio > 2, false) as is_rebase
    from raw
)

select
    scheme_code,
    nav_date,
    nav,
    nav * exp(sum(case when is_rebase then -ln(ratio) else 0 end) over (
        partition by scheme_code order by nav_date
        rows between unbounded preceding and current row
    )) as adj_nav,
    prev_nav_date,
    gap_days,
    is_rebase,
    case when not is_rebase then ratio - 1 end as daily_return
from flagged
