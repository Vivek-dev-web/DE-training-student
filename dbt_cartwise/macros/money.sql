{% macro inr(col) %}
    cast(round({{ col }}, 2) as decimal(14, 2))
{% endmacro %}
