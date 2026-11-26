-- ============================================
-- Snowflake Setup: Databases
-- ============================================
-- Run this as SYSADMIN or equivalent.
-- These scripts are idempotent (CREATE ... IF NOT EXISTS).
-- ============================================

-- Main analytics database
CREATE DATABASE IF NOT EXISTS ANALYTICS
  COMMENT = 'API-to-Snowflake analytics pipeline';

-- Optional: separate database for raw data isolation
-- CREATE DATABASE IF NOT EXISTS RAW_DATA
--   COMMENT = 'Raw ingested data from external APIs';
