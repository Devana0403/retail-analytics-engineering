with dates as (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2024-01-01' as date)",
        end_date="cast('2027-12-31' as date)"
    ) }}
)
select
    to_number(to_char(date_day, 'YYYYMMDD'))  as date_key,
    cast(date_day as date)                    as full_date,
    year(date_day)                            as year,
    quarter(date_day)                         as quarter,
    month(date_day)                           as month_num,
    monthname(date_day)                       as month_name,
    dayofweek(date_day)                       as day_of_week,
    dayofweek(date_day) in (0, 6)             as is_weekend
from dates
