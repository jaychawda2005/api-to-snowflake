WITH source AS (
    SELECT * FROM {{ source('raw_api', 'raw_users') }}
),

flattened AS (
    SELECT
        source_file,
        ingestion_timestamp,
        raw_json:_metadata:execution_id::VARCHAR AS execution_id,
        
        u.value:id::INT AS user_id,
        u.value:firstName::VARCHAR AS first_name,
        u.value:lastName::VARCHAR AS last_name,
        u.value:maidenName::VARCHAR AS maiden_name,
        u.value:age::INT AS age,
        u.value:gender::VARCHAR AS gender,
        u.value:email::VARCHAR AS email,
        u.value:phone::VARCHAR AS phone,
        u.value:username::VARCHAR AS username,
        u.value:birthDate::DATE AS birth_date,
        u.value:bloodGroup::VARCHAR AS blood_group,
        u.value:height::FLOAT AS height,
        u.value:weight::FLOAT AS weight,
        u.value:eyeColor::VARCHAR AS eye_color,
        u.value:ip::VARCHAR AS ip_address,
        u.value:macAddress::VARCHAR AS mac_address,
        u.value:university::VARCHAR AS university,
        u.value:role::VARCHAR AS role,
        
        -- Flatten nested address
        u.value:address:address::VARCHAR AS address_street,
        u.value:address:city::VARCHAR AS address_city,
        u.value:address:state::VARCHAR AS address_state,
        u.value:address:stateCode::VARCHAR AS address_state_code,
        u.value:address:postalCode::VARCHAR AS address_postal_code,
        u.value:address:country::VARCHAR AS address_country,
        u.value:address:coordinates:lat::FLOAT AS address_lat,
        u.value:address:coordinates:lng::FLOAT AS address_lng,
        
        -- Flatten nested company
        u.value:company:department::VARCHAR AS company_department,
        u.value:company:name::VARCHAR AS company_name,
        u.value:company:title::VARCHAR AS company_title
        
        -- Note: Bank and Crypto details omitted for PII/Security best practices
        
    FROM source,
    LATERAL FLATTEN(input => raw_json:data:users) u
)

SELECT * FROM flattened
