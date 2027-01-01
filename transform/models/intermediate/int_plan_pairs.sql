with schemes as (
    select
        scheme_code,
        amc,
        category,
        plan_type,
        trim(regexp_replace(
            regexp_replace(upper(scheme_name),
                '\b(DIRECT|REGULAR|PLANS?|GROWTH|OPTION)\b', ' ', 'g'),
            '[^A-Z0-9]+', ' ', 'g')) as base_name
    from {{ ref('int_scheme') }}
    where plan_type in ('direct', 'regular') and option_type = 'growth'
),

counted as (
    select
        amc,
        base_name,
        any_value(category) as category,
        count(*) filter (where plan_type = 'direct') as n_direct,
        count(*) filter (where plan_type = 'regular') as n_regular,
        max(scheme_code) filter (where plan_type = 'direct') as direct_code,
        max(scheme_code) filter (where plan_type = 'regular') as regular_code
    from schemes
    group by amc, base_name
)

select amc, base_name, category, direct_code, regular_code
from counted
where n_direct = 1 and n_regular = 1
