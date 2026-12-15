select
    product_id,
    product_name,
    coalesce(category, 'Unknown')                    as category,
    sub_category,
    brand,
    unit_price,
    cost_price,
    unit_price < 0                                   as has_invalid_price,
    is_active
from {{ ref('stg_products') }}
