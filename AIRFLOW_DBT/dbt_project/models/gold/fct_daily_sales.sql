{{ config(materialized='table') }}

with completed_orders as (
    select * from {{ ref('stg_orders') }}
    where status = 'COMPLETED'
)

select
    date_trunc('day', order_date) as sales_date,
    count(distinct order_id) as total_orders,
    count(distinct customer_id) as total_customers,
    round(sum(amount), 2) as gross_revenue,
    round(avg(amount), 2) as avg_order_value
from completed_orders
group by 1