select
    store_id,
    trim(store_name)    as store_name,
    trim(region)        as region,
    cast(opened_date as date) as opened_date
from {{ source('retail_raw', 'stores') }}
