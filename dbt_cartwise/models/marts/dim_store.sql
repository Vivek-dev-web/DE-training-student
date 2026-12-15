select store_id, store_name, city, state, region, store_format, size_sqft, open_date
from {{ ref('stg_stores') }}
