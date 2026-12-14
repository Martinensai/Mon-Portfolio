{{
  config(
    materialized='incremental',
    unique_key='order_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

with source_data as (
    select
        order_id,
        customer_id,
        cast(order_date as timestamp) as order_date,
        cast(amount as decimal(10,2)) as amount,
        status,
        op,
        cast(updated_at as timestamp) as updated_at,
        ingested_at,
        input_source,
        -- Garder l'enregistrement le plus récent par order_id
        row_number() over (
            partition by order_id 
            order by cast(updated_at as timestamp) desc, ingested_at desc
        ) as rn
    from {{ source('ecommerce', 'bronze_orders') }}
    
    {% if is_incremental() %}
      where ingested_at > (select coalesce(max(ingested_at), '1970-01-01') from {{ this }})
    {% endif %}
)

select
    order_id,
    customer_id,
    order_date,
    amount,
    status,
    op,
    updated_at,
    ingested_at,
    input_source
from source_data
where rn = 1
