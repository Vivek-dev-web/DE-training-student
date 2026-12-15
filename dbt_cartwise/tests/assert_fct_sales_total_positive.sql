-- Singular test: completed sales lines should never total below zero for a day.
select order_date, sum(line_total) as total
from {{ ref('fct_sales') }}
group by order_date
having sum(line_total) < 0
