{% snapshot snap_customers %}

{{
    config(
      target_schema=env_var('DATABRICKS_SCHEMA', 'ecommerce_project'),
      unique_key='customer_id',
      strategy='timestamp',
      updated_at='updated_at',
      invalidate_hard_deletes=True
    )
}}

select
    customer_id,
    name,
    email,
    tier,
    city,
    cast(updated_at as timestamp) as updated_at
from {{ source('ecommerce', 'raw_customers') }}

{% endsnapshot %}
