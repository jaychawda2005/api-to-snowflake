-- ==============================================================================
-- 03. File Formats
-- ==============================================================================
-- Defines the format of the files landing in the S3 bucket.

USE DATABASE DATA_ENGINEERING_DB;
USE SCHEMA RAW;

-- We configure STRIP_OUTER_ARRAY = FALSE because the root of our files
-- is an object wrapping the array (e.g. {"data": {"products": [...]}, "_metadata": {...}})
CREATE OR REPLACE FILE FORMAT json_raw_format
    TYPE = 'JSON'
    COMPRESSION = 'AUTO'
    ENABLE_OCTAL = FALSE
    ALLOW_DUPLICATE = FALSE
    STRIP_OUTER_ARRAY = FALSE
    STRIP_NULL_VALUES = FALSE
    IGNORE_UTF8_ERRORS = TRUE
    COMMENT = 'File format for loading nested JSON payloads from the API ingestion lambda';
