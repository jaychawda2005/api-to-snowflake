-- ============================================
-- Snowflake Setup: Warehouses
-- ============================================
-- Size guidance:
--   X-SMALL = development / light dbt runs
--   SMALL   = production dbt runs / dashboard queries
-- Auto-suspend after 60s of inactivity to minimize credits.
-- ============================================

CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH
  WITH
    WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = 'General-purpose warehouse for development and dbt';
