select
    product_id,
    product_name,
    category,
    sub_category,
    brand,
    cast(unit_price as decimal(12, 2))       as unit_price,
    cast(cost_price as decimal(12, 2))       as cost_price,
    pack_size,
    is_active,
    cast(launched_date as date)              as launched_date
from {{ source('cartwise', 'products') }}
