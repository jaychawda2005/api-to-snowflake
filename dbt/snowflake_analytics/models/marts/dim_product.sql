WITH staging AS (
    SELECT * FROM {{ ref('stg_products') }}
)

SELECT
    product_id,
    title,
    description,
    category,
    brand,
    sku,
    price,
    discount_percentage,
    rating,
    stock,
    weight,
    availability_status,
    minimum_order_quantity,
    dimension_width,
    dimension_height,
    dimension_depth,
    api_created_at,
    api_updated_at
FROM staging
