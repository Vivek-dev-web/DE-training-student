select
    store_id,
    store_name,
    city,
    state,
    region,
    store_format,
    size_sqft,
    cast(open_date as date)                  as open_date
from {{ source('cartwise', 'stores') }}
