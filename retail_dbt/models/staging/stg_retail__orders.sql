with source as (
    select * from {{ source('retail_raw', 'orders') }}
),
deduped as (
    select *,
        row_number() over (partition by order_id order by order_ts desc) as rn
    from source
)
select
    order_id,
    customer_id,
    store_id,
    cast(order_ts as timestamp_ntz)  as order_ts,
    lower(trim(order_status))        as order_status
from deduped
where rn = 1
