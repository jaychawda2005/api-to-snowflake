-- ==============================================================================
-- 06. Loading and Querying (COPY INTO)
-- ==============================================================================
-- These commands outline the workflow for listing, validating, loading, and 
-- querying the raw JSON data.

USE DATABASE DATA_ENGINEERING_DB;
USE SCHEMA RAW;

-- ------------------------------------------------------------------------------
-- A. Inspect and Validate the Stage
-- ------------------------------------------------------------------------------

-- List files currently sitting in the S3 bucket via the external stage
LIST @stg_s3_api_raw;
-- Or for a specific endpoint:
-- LIST @stg_s3_api_raw/products/;

-- Perform a "dry run" validation without actually loading data
COPY INTO raw_products
FROM @stg_s3_api_raw/products/
FILE_FORMAT = (FORMAT_NAME = json_raw_format)
VALIDATION_MODE = 'RETURN_ERRORS';

-- ------------------------------------------------------------------------------
-- B. Load Data (COPY INTO)
-- ------------------------------------------------------------------------------

-- Load Products
-- The $1 notation maps the entire JSON document from the file format to the VARIANT column.
-- metadata$filename captures the S3 key of the source file.
COPY INTO raw_products (raw_json, source_file)
FROM (
    SELECT 
        $1, 
        metadata$filename 
    FROM @stg_s3_api_raw/products/
)
FILE_FORMAT = (FORMAT_NAME = json_raw_format)
ON_ERROR = 'SKIP_FILE';

-- Load Users
COPY INTO raw_users (raw_json, source_file)
FROM (
    SELECT $1, metadata$filename FROM @stg_s3_api_raw/users/
)
FILE_FORMAT = (FORMAT_NAME = json_raw_format)
ON_ERROR = 'SKIP_FILE';

-- Load Carts
COPY INTO raw_carts (raw_json, source_file)
FROM (
    SELECT $1, metadata$filename FROM @stg_s3_api_raw/carts/
)
FILE_FORMAT = (FORMAT_NAME = json_raw_format)
ON_ERROR = 'SKIP_FILE';

-- ------------------------------------------------------------------------------
-- C. Verification and Monitoring
-- ------------------------------------------------------------------------------

-- Check the COPY history (what files were loaded, when, and if there were errors)
SELECT * FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(TABLE_NAME=>'raw_products', START_TIME=> DATEADD(hours, -1, CURRENT_TIMESTAMP())));

-- Verify basic row counts (each row corresponds to one JSON file uploaded by Lambda)
SELECT COUNT(*) FROM raw_products;
SELECT COUNT(*) FROM raw_users;
SELECT COUNT(*) FROM raw_carts;

-- ------------------------------------------------------------------------------
-- D. Example Queries & JSON Path Extraction
-- ------------------------------------------------------------------------------

-- 1. View the raw JSON wrapped object
SELECT * FROM raw_products LIMIT 5;

-- 2. Extract top-level metadata injected by our Lambda
SELECT 
    source_file,
    raw_json:_metadata:execution_id::VARCHAR as execution_id,
    raw_json:_metadata:record_count::INT as total_records
FROM raw_products;

-- 3. Extract the array of products from inside the raw JSON payload
SELECT 
    raw_json:data:products as products_array
FROM raw_products;

-- 4. Flattening Example: Explode the JSON array into individual relational rows
SELECT 
    p.value:id::INT as product_id,
    p.value:title::VARCHAR as product_title,
    p.value:price::FLOAT as product_price,
    p.value:brand::VARCHAR as product_brand,
    p.value:category::VARCHAR as product_category
FROM raw_products rp,
LATERAL FLATTEN(input => rp.raw_json:data:products) p;

-- 5. Querying deeply nested fields (e.g., coordinates from Users)
SELECT 
    u.value:id::INT as user_id,
    u.value:address:coordinates:lat::FLOAT as latitude,
    u.value:address:coordinates:lng::FLOAT as longitude
FROM raw_users ru,
LATERAL FLATTEN(input => ru.raw_json:data:users) u
WHERE u.value:address IS NOT NULL;
