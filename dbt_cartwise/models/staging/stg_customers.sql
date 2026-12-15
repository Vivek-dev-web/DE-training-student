select
    customer_id,
    initcap(trim(first_name))                as first_name,
    initcap(trim(last_name))                 as last_name,
    lower(trim(email))                       as email,
    phone,
    city,
    state,
    nullif(loyalty_tier, 'None')             as loyalty_tier,
    preferred_store_id,
    marketing_opt_in,
    cast(signup_date as date)                as signup_date,
    updated_at
from {{ source('cartwise', var('customers_current_table')) }}
