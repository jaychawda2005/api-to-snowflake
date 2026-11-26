-- ==============================================================================
-- 01. Database & Schemas Setup
-- ==============================================================================
-- This script creates the foundational database and schema structure for the 
-- ELT pipeline.

-- Use the appropriate role (e.g., SYSADMIN) to create objects
-- USE ROLE SYSADMIN;

CREATE DATABASE IF NOT EXISTS DATA_ENGINEERING_DB
    COMMENT = 'Database for API to Snowflake Data Engineering Portfolio Project';

USE DATABASE DATA_ENGINEERING_DB;

-- Schema for landing raw, unprocessed JSON files
CREATE SCHEMA IF NOT EXISTS RAW
    COMMENT = 'Raw landing zone for JSON data ingested from S3';

-- Schema for flattened/cleansed data (used by dbt later)
CREATE SCHEMA IF NOT EXISTS STAGING
    COMMENT = 'Staging area for flattened and cleansed models';

-- Schema for final dimensional models (used by BI/Streamlit later)
CREATE SCHEMA IF NOT EXISTS ANALYTICS
    COMMENT = 'Analytics area for presentation-ready dimensional models';
