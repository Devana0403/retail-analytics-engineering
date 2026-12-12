select
    {{ dbt_utils.generate_surrogate_key(['store_id']) }} as store_sk,
    store_id,
    store_name,
    region,
    opened_date
from {{ ref('stg_retail__stores') }}
