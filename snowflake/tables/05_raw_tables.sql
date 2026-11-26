-- ==============================================================================
-- 05. Raw Tables
-- ==============================================================================
-- The raw tables store the raw, unflattened JSON data alongside ingestion metadata.
-- Using the VARIANT data type allows Snowflake to natively parse and query the JSON.

USE DATABASE DATA_ENGINEERING_DB;
USE SCHEMA RAW;

-- 1. Raw Products Table
CREATE OR REPLACE TABLE raw_products (
    raw_json VARIANT NOT NULL,
    source_file VARCHAR NOT NULL,
    ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    COMMENT = 'Raw, nested JSON landing table for Products API data'
);

-- 2. Raw Users Table
CREATE OR REPLACE TABLE raw_users (
    raw_json VARIANT NOT NULL,
    source_file VARCHAR NOT NULL,
    ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    COMMENT = 'Raw, nested JSON landing table for Users API data'
);

-- 3. Raw Carts Table
CREATE OR REPLACE TABLE raw_carts (
    raw_json VARIANT NOT NULL,
    source_file VARCHAR NOT NULL,
    ingestion_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    COMMENT = 'Raw, nested JSON landing table for Carts API data'
);
