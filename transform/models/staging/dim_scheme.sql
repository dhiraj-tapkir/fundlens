{{ config(materialized='incremental', unique_key='scheme_code', incremental_strategy='delete+insert') }}

with src as (
    select * from {{ source('bronze', 'nav_history') }}
    {% if is_incremental() %}
    where _dlt_load_id > (select max(load_id) from {{ this }})
    {% endif %}
),

latest as (
    select scheme_code,
           arg_max(src, try_strptime(nav_date, '%d-%b-%Y')) as r,
           max(_dlt_load_id) as load_id
    from src
    group by scheme_code
)

select
    scheme_code,
    trim(r.scheme_name) as scheme_name,
    case
        when upper(coalesce(r.plan, r.scheme_name)) like '%DIRECT%' then 'direct'
        when upper(coalesce(r.plan, r.scheme_name)) like '%REGULAR%' then 'regular'
        when r.plan is null then 'legacy'
        else 'other'
    end as plan_type,
    case
        when upper(coalesce(r.option, r.scheme_name)) like '%GROWTH%' then 'growth'
        when upper(coalesce(r.option, r.scheme_name))
            similar to '.*(IDCW|DIVIDEND|INCOME DISTRIBUTION|PAYOUT OF INCOME).*' then 'idcw'
        when upper(coalesce(r.option, r.scheme_name)) like '%BONUS%' then 'bonus'
        else 'unknown'
    end as option_type,
    r.scheme_type,
    r.category,
    r.amc,
    load_id
from latest
