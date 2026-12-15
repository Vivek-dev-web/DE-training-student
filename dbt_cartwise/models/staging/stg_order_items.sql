select
    order_item_id,
    order_id,
    line_number,
    product_id,
    quantity,
    cast(unit_price as decimal(12, 2))       as unit_price,
    discount_pct,
    cast(line_total as decimal(14, 2))       as line_total
from {{ source('cartwise', 'order_items') }}
