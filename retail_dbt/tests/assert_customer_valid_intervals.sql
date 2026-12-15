select
    customer_id,
    customer_sk,
    valid_from,
    valid_to
from {{ ref('dim_customers') }}
where valid_from >= valid_to