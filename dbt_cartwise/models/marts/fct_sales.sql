{{ config(materialized='incremental', unique_key='order_item_id', on_schema_change='append_new_columns') }}

-- Grain: one row per order line of a Completed order (day 7, day 15).
select
    i.order_item_id,
    o.order_id,
    o.order_date,
    o.customer_id,
    o.store_id,
    i.product_id,
    i.quantity,
    i.unit_price,
    i.discount_pct,
    {{ inr('i.line_total') }}                                    as line_total,
    {{ inr('i.line_total - i.quantity * p.cost_price') }}        as gross_margin,
    o.updated_at
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o on o.order_id = i.order_id
left join {{ ref('stg_products') }} p on p.product_id = i.product_id
where o.order_status = 'Completed'
{% if is_incremental() %}
  -- late-arriving orders keep their order_date but have a new updated_at
  and o.updated_at > (select max(updated_at) from {{ this }})
{% endif %}
