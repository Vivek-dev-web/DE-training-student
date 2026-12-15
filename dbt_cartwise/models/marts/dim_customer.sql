-- SCD2 customer dimension from the day 15 snapshot.
select
    {{ dbt_utils.generate_surrogate_key(['customer_id', 'dbt_valid_from']) }} as customer_key,
    customer_id,
    first_name,
    last_name,
    email,
    city,
    state,
    loyalty_tier,
    dbt_valid_from                                   as valid_from,
    dbt_valid_to                                     as valid_to,
    dbt_valid_to is null                             as is_current
from {{ ref('snap_customers') }}
