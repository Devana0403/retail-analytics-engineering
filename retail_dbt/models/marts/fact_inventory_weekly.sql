select
    cast(snapshot_date as date)                              as snapshot_date,
    to_number(to_char(snapshot_date::date, 'YYYYMMDD'))      as date_key,
    s.store_sk,
    p.product_sk,
    inv.store_id,
    inv.product_id,
    cast(inv.on_hand_qty as int)                             as on_hand_qty
from {{ source('retail_raw', 'inventory') }} inv
left join {{ ref('dim_stores') }} s    on inv.store_id = s.store_id
left join {{ ref('dim_products') }} p on inv.product_id = p.product_id
