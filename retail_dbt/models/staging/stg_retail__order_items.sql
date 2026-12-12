with source as (
    select * from {{ source('retail_raw', 'order_items') }}
),
deduped as (
    select *,
        row_number() over (partition by order_item_id order by order_id) as rn
    from source
)
select
    order_item_id,
    order_id,
    product_id,
    cast(quantity as int)                as quantity,
    cast(unit_price as number(10, 2))    as unit_price,
    cast(discount_pct as number(4, 2))   as discount_pct
from deduped
where rn = 1