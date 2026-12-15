{# Day 25: one macro name, one implementation per platform. #}
{% macro is_weekend(d) %}
    {{ return(adapter.dispatch('is_weekend')(d)) }}
{% endmacro %}

{% macro default__is_weekend(d) %} extract(dow from {{ d }}) in (0, 6) {% endmacro %}
{% macro snowflake__is_weekend(d) %} dayofweekiso({{ d }}) in (6, 7) {% endmacro %}
{% macro databricks__is_weekend(d) %} dayofweek({{ d }}) in (1, 7) {% endmacro %}
