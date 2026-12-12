with source as (
    select * from {{ source('retail_raw', 'customers') }}
),
deduped as (
    select *,
        row_number() over (partition by customer_id order by updated_at desc) as rn
    from source
)
select
    customer_id,
    initcap(trim(first_name))            as first_name,
    initcap(trim(last_name))             as last_name,
    lower(trim(email))                   as email,
    upper(trim(state))                   as state_code,
    cast(updated_at as timestamp_ntz)    as updated_at
from deduped
where rn = 1