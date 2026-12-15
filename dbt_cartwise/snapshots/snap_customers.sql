{% snapshot snap_customers %}
{#- timestamp strategy: valid_from comes from the source's updated_at, so versions line up with order dates
    (the check strategy would stamp every version with the snapshot run time). -#}
{{ config(
    target_schema='snapshots',
    unique_key='customer_id',
    strategy='timestamp',
    updated_at='updated_at',
    invalidate_hard_deletes=True
) }}
select * from {{ ref('stg_customers') }}
{% endsnapshot %}
