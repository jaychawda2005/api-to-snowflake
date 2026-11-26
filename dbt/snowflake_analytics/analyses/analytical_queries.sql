-- ==============================================================================
-- Analytical Queries (Star Schema Joins)
-- ==============================================================================
-- These queries demonstrate how to easily query the dimensional model 
-- created by dbt for business intelligence purposes.

-- 1. Total Revenue and Units Sold by Product Category
SELECT 
    p.category,
    SUM(f.quantity) AS total_units_sold,
    ROUND(SUM(f.discounted_line_total), 2) AS total_revenue,
    ROUND(AVG(f.discount_percentage), 2) AS avg_discount_applied
FROM {{ ref('fct_cart_items') }} f
JOIN {{ ref('dim_product') }} p 
    ON f.product_id = p.product_id
GROUP BY 1
ORDER BY total_revenue DESC;


-- 2. Top 10 Most Valuable Customers (Highest Lifetime Cart Value)
SELECT 
    u.user_id,
    u.full_name,
    u.email,
    u.address_state,
    COUNT(DISTINCT f.cart_id) AS total_carts,
    SUM(f.quantity) AS total_items_purchased,
    ROUND(SUM(f.discounted_line_total), 2) AS lifetime_value
FROM {{ ref('fct_cart_items') }} f
JOIN {{ ref('dim_user') }} u 
    ON f.user_id = u.user_id
GROUP BY 1, 2, 3, 4
ORDER BY lifetime_value DESC
LIMIT 10;


-- 3. Sales Demographics: Revenue by User Age Bracket and Gender
SELECT 
    CASE 
        WHEN u.age < 25 THEN '18-24'
        WHEN u.age BETWEEN 25 AND 34 THEN '25-34'
        WHEN u.age BETWEEN 35 AND 44 THEN '35-44'
        WHEN u.age BETWEEN 45 AND 54 THEN '45-54'
        ELSE '55+' 
    END AS age_bracket,
    u.gender,
    ROUND(SUM(f.discounted_line_total), 2) AS total_revenue
FROM {{ ref('fct_cart_items') }} f
JOIN {{ ref('dim_user') }} u 
    ON f.user_id = u.user_id
GROUP BY 1, 2
ORDER BY 1, 2;


-- 4. Cart Abandonment / Low-Value Items (Items heavily discounted)
SELECT 
    p.title,
    p.brand,
    f.quantity,
    f.unit_price,
    f.discount_percentage,
    f.discounted_line_total
FROM {{ ref('fct_cart_items') }} f
JOIN {{ ref('dim_product') }} p 
    ON f.product_id = p.product_id
WHERE f.discount_percentage > 15.0
ORDER BY f.discount_percentage DESC;
