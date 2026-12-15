with spine as (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2026-01-01' as date)",
        end_date="cast('2027-01-01' as date)"
    ) }}
)
select
    cast(spine.date_day as date)                     as date_day,
    extract(year from spine.date_day)                as year,
    extract(month from spine.date_day)               as month,
    {{ is_weekend('spine.date_day') }}               as is_weekend,
    h.holiday_name
from spine
left join {{ ref('holidays') }} h on cast(h.holiday_date as date) = cast(spine.date_day as date)
