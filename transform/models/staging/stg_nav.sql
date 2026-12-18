with source as (
    select * from {{ source('bronze', 'nav_history') }}
),

typed as (
    select
        scheme_code,
        trim(scheme_name) as scheme_name,
        case
            when upper(coalesce(plan, scheme_name)) like '%DIRECT%' then 'direct'
            when upper(coalesce(plan, scheme_name)) like '%REGULAR%' then 'regular'
            when plan is null then 'legacy'
            else 'other'
        end as plan_type,
        case
            when upper(coalesce(option, scheme_name)) like '%GROWTH%' then 'growth'
            when upper(coalesce(option, scheme_name))
                similar to '.*(IDCW|DIVIDEND|INCOME DISTRIBUTION|PAYOUT OF INCOME).*' then 'idcw'
            when upper(coalesce(option, scheme_name)) like '%BONUS%' then 'bonus'
            else 'unknown'
        end as option_type,
        try_cast(nav as double) as nav,
        try_strptime(nav_date, '%d-%b-%Y')::date as nav_date,
        scheme_type,
        category,
        amc,
        _dlt_load_id as load_id
    from source
)

select *
from typed
where nav > 0 and nav_date is not null
qualify row_number() over (
    partition by scheme_code, nav_date
    order by load_id desc
) = 1
