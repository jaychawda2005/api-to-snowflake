-- ============================================
-- Snowflake Setup: Schemas
-- ============================================
-- Follows the ELT layering convention:
--   RAW        → raw JSON loaded from S3 (VARIANT columns)
--   STAGING    → dbt staging models (1-to-1 cleaned views)
--   INTERMEDIATE → dbt intermediate models (joins, logic)
--   MARTS      → final dimensional model (facts + dims)
--   SEEDS      → dbt seed data (small reference tables)
--   SNAPSHOTS  → dbt SCD Type-2 snapshots
-- ============================================

USE DATABASE ANALYTICS;

CREATE SCHEMA IF NOT EXISTS RAW
  COMMENT = 'Raw JSON data loaded from S3 via external stage';

CREATE SCHEMA IF NOT EXISTS STAGING
  COMMENT = 'dbt staging layer — cleaned and renamed source data';

CREATE SCHEMA IF NOT EXISTS INTERMEDIATE
  COMMENT = 'dbt intermediate layer — joined and transformed data';

CREATE SCHEMA IF NOT EXISTS MARTS
  COMMENT = 'dbt marts layer — dimensional model (facts + dimensions)';

CREATE SCHEMA IF NOT EXISTS SEEDS
  COMMENT = 'dbt seed data — small static reference tables';

CREATE SCHEMA IF NOT EXISTS SNAPSHOTS
  COMMENT = 'dbt snapshots — SCD Type-2 change tracking';
