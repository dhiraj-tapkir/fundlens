-- A drawdown compares a NAV with its own running peak,
-- so it can never be above 0 and can never reach -100%.
select scheme_code, nav_date, drawdown
from {{ ref('mart_rolling_risk') }}
where drawdown > 0 or drawdown <= -1
