with fact as (
    select sum(net_revenue) as total from {{ ref('fact_sales') }}
),
src as (
    select sum(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) as total
    from {{ ref('stg_retail__order_items') }} oi
    join {{ ref('stg_retail__orders') }} o using (order_id)
    where o.order_status = 'completed'
)
select * from fact, src
where abs(fact.total - src.total) > 0.01