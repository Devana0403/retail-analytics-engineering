select
    customer_id,
    count_if(is_current) as current_version_count
from {{ ref('dim_customers') }}
group by customer_id
having count_if(is_current) <> 1