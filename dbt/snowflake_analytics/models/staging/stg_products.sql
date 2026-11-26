WITH source AS (
    SELECT * FROM {{ source('raw_api', 'raw_products') }}
),

flattened AS (
    SELECT
        source_file,
        ingestion_timestamp,
        -- Extract metadata injected by Lambda
        raw_json:_metadata:execution_id::VARCHAR AS execution_id,
        
        -- Flatten the array of products inside the payload
        p.value:id::INT AS product_id,
        p.value:title::VARCHAR AS title,
        p.value:description::VARCHAR AS description,
        p.value:category::VARCHAR AS category,
        p.value:brand::VARCHAR AS brand,
        p.value:sku::VARCHAR AS sku,
        p.value:price::FLOAT AS price,
        p.value:discountPercentage::FLOAT AS discount_percentage,
        p.value:rating::FLOAT AS rating,
        p.value:stock::INT AS stock,
        p.value:weight::INT AS weight,
        p.value:availabilityStatus::VARCHAR AS availability_status,
        p.value:minimumOrderQuantity::INT AS minimum_order_quantity,
        
        -- Extract simple nested objects
        p.value:dimensions:width::FLOAT AS dimension_width,
        p.value:dimensions:height::FLOAT AS dimension_height,
        p.value:dimensions:depth::FLOAT AS dimension_depth,
        p.value:meta:createdAt::TIMESTAMP_NTZ AS api_created_at,
        p.value:meta:updatedAt::TIMESTAMP_NTZ AS api_updated_at
        
    FROM source,
    LATERAL FLATTEN(input => raw_json:data:products) p
)

SELECT * FROM flattened
