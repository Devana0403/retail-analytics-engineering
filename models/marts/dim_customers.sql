select
    {{ dbt_utils.generate_surrogate_key(['customer_id', 'dbt_valid_from']) }} as customer_sk,
    customer_id,
    first_name,
    last_name,
    email,
    state_code,
    dbt_valid_from                                   as valid_from,
    coalesce(dbt_valid_to, cast('9999-12-31' as timestamp_ntz)) as valid_to,
    dbt_valid_to is null                             as is_current
from {{ ref('snap_customers') }}