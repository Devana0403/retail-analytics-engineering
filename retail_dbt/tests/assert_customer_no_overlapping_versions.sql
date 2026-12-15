with versions as (
    select
        customer_id,
        customer_sk,
        valid_from,
        valid_to,
        max(valid_to) over (
            partition by customer_id
            order by valid_from, valid_to, customer_sk
            rows between unbounded preceding
                and 1 preceding
        ) as previous_max_valid_to
    from {{ ref('dim_customers') }}
)

select *
from versions
where previous_max_valid_to > valid_from