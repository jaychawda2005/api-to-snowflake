-- ==============================================================================
-- 04. External Stages
-- ==============================================================================
-- Creates the external stages pointing to specific prefixes in the S3 bucket.

USE DATABASE DATA_ENGINEERING_DB;
USE SCHEMA RAW;

-- Replace <S3_BUCKET_NAME> with your actual bucket name
CREATE OR REPLACE STAGE stg_s3_api_raw
    URL = 's3://<S3_BUCKET_NAME>/raw/'
    STORAGE_INTEGRATION = s3_api_raw_integration
    FILE_FORMAT = json_raw_format
    COMMENT = 'External stage for raw API data landing zone in S3';

-- We could also create endpoint-specific stages if needed:
-- CREATE OR REPLACE STAGE stg_s3_api_products URL = 's3://<S3_BUCKET_NAME>/raw/products/' ...
