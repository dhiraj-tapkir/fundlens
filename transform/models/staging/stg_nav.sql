{{ config(materialized='incremental', unique_key=['scheme_code', 'nav_date'], incremental_strategy='delete+insert') }}

-- Daily facts only. Scheme attributes (name, plan, category...) live in dim_scheme.
select
    scheme_code,
    try_strptime(nav_date, '%d-%b-%Y')::date as nav_date,
    arg_max(try_cast(nav as double), _dlt_load_id) as nav,
    max(_dlt_load_id) as load_id
from {{ source('bronze', 'nav_history') }}
where try_cast(nav as double) > 0
  and try_strptime(nav_date, '%d-%b-%Y') is not null
{% if is_incremental() %}
  and _dlt_load_id > (select max(load_id) from {{ this }})
{% endif %}
group by 1, 2
