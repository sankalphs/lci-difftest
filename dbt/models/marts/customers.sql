select user_id, sum(amount) as total, count(*) as n from {{ ref('stg_orders') }} group by 1
