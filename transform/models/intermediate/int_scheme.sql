-- dim_scheme with each AMFI category label mapped to one clean SEBI category (seeds/category_map.csv).
-- A view, so the mapping covers every scheme without rebuilding the incremental dim_scheme.
{{ config(materialized='view') }}

select
    d.* exclude (category),
    coalesce(m.category, d.category) as category,
    coalesce(m.asset_class, 'Unmapped') as asset_class,
    d.category as category_raw
from {{ ref('dim_scheme') }} d
left join {{ ref('category_map') }} m on m.raw_category = d.category
