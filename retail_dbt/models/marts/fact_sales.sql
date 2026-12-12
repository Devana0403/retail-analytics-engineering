with order_lines as (
    select
        oi.order_item_id,
        oi.order_id,
        o.order_ts,
        o.customer_id,
        o.store_id,
        oi.product_id,
        oi.quantity,
        oi.unit_price,
        oi.discount_pct
    from {{ ref('stg_retail__order_items') }} oi
    join {{ ref('stg_retail__orders') }} o using (order_id)
    where o.order_status = 'completed'
)
select
    ol.order_item_id,
    ol.order_id,
    dc.customer_sk,
    dp.product_sk,
    ds.store_sk,
    to_number(to_char(ol.order_ts::date, 'YYYYMMDD')) as date_key,
    ol.quantity,
    ol.unit_price,
    ol.discount_pct,
    ol.quantity * ol.unit_price * (1 - ol.discount_pct) as net_revenue  -- not rounded: keeps reconciliation exact
from order_lines ol
left join {{ ref('dim_customers') }} dc
    on ol.customer_id = dc.customer_id
   and ol.order_ts >= dc.valid_from
   and ol.order_ts <  dc.valid_to
left join {{ ref('dim_products') }} dp on ol.product_id = dp.product_id
left join {{ ref('dim_stores') }} ds on ol.store_id = ds.store_id

-- retail_dbt/models/marts/fact_sales.sql