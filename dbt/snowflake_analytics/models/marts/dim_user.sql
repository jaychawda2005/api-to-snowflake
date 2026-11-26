WITH staging AS (
    SELECT * FROM {{ ref('stg_users') }}
)

SELECT
    user_id,
    first_name,
    last_name,
    first_name || ' ' || last_name AS full_name,
    maiden_name,
    age,
    gender,
    email,
    phone,
    username,
    birth_date,
    blood_group,
    height,
    weight,
    eye_color,
    university,
    role,
    address_street,
    address_city,
    address_state,
    address_state_code,
    address_postal_code,
    address_country,
    address_lat,
    address_lng,
    company_department,
    company_name,
    company_title
FROM staging
