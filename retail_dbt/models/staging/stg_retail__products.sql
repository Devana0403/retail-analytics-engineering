select
    product_id,
    trim(product_name)  as product_name,
    trim(category)      as category,
    cast(list_price as number(10, 2)) as list_price
from {{ source('retail_raw', 'products') }}
