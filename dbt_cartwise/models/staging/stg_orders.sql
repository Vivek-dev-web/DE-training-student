select
    order_id,
    order_ts,
    cast(order_ts as date)                   as order_date,
    customer_id,
    store_id,
    channel,
    order_status,
    payment_method,
    item_count,
    cast(order_total as decimal(12, 2))      as order_total,
    currency,
    created_at,
    updated_at
from {{ source('cartwise', 'orders') }}
