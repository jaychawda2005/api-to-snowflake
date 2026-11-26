WITH source AS (
    SELECT * FROM {{ source('raw_api', 'raw_carts') }}
),

-- Flatten the cart array first
carts_flattened AS (
    SELECT
        source_file,
        ingestion_timestamp,
        raw_json:_metadata:execution_id::VARCHAR AS execution_id,
        c.value AS cart_json
    FROM source,
    LATERAL FLATTEN(input => raw_json:data:carts) c
),

-- Flatten the products array inside each cart to get the line-item grain
cart_items_flattened AS (
    SELECT
        source_file,
        ingestion_timestamp,
        execution_id,
        
        -- Cart level fields
        cart_json:id::INT AS cart_id,
        cart_json:userId::INT AS user_id,
        cart_json:total::FLOAT AS cart_total,
        cart_json:discountedTotal::FLOAT AS cart_discounted_total,
        cart_json:totalProducts::INT AS cart_total_products,
        cart_json:totalQuantity::INT AS cart_total_quantity,
        
        -- Line item fields
        p.value:id::INT AS product_id,
        p.value:price::FLOAT AS unit_price,
        p.value:quantity::INT AS quantity,
        p.value:total::FLOAT AS line_total,
        p.value:discountPercentage::FLOAT AS discount_percentage,
        p.value:discountedTotal::FLOAT AS discounted_line_total
        
    FROM carts_flattened,
    LATERAL FLATTEN(input => cart_json:products) p
)

SELECT * FROM cart_items_flattened
