WITH staging AS (
    SELECT * FROM {{ ref('stg_carts') }}
)

SELECT
    -- Generate a unique surrogate key for the fact grain (cart + product)
    {{ dbt_utils.generate_surrogate_key(['cart_id', 'product_id']) }} AS cart_item_key,
    
    cart_id,
    product_id,
    user_id,
    
    -- Degenerate cart dimensions
    cart_total_products,
    cart_total_quantity,
    
    -- Line item facts
    unit_price,
    quantity,
    line_total,
    discount_percentage,
    discounted_line_total
    
FROM staging
