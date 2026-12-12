with snap as (
    select
        *,
        row_number() over (partition by customer_id order by dbt_valid_from) as version_seq
    from {{ ref('snap_customers') }}
)
select
    {{ dbt_utils.generate_surrogate_key(['customer_id', 'dbt_valid_from']) }} as customer_sk,
    customer_id,
    first_name,
    last_name,
    email,
    state_code,
    case
        when version_seq = 1 then cast('1900-01-01' as timestamp_ntz)
        else dbt_valid_from
    end as valid_from,
    coalesce(dbt_valid_to, cast('9999-12-31' as timestamp_ntz)) as valid_to,
    dbt_valid_to is null as is_current
from snap
