-- Day 43: run on old and new outputs and compare.
select order_date, count(*) as lines, count(distinct order_id) as orders, sum(line_total) as revenue
from {{ ref('fct_sales') }}
group by order_date
order by order_date
