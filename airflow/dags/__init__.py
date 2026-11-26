"""
Airflow DAGs — API-to-Snowflake ELT Pipeline
=============================================
DAG files will be added in Phase 5 (Orchestration).

The main DAG will orchestrate:
  1. Trigger Lambda to extract API data → S3
  2. Run Snowflake COPY INTO to load raw JSON from S3 stage
  3. Run dbt models (staging → intermediate → marts)
  4. Run dbt tests for data quality
  5. (Optional) Notify on success/failure

Design:
  - Schedule: Daily (configurable)
  - Idempotent: uses execution_date for partitioned loads
  - Connections: Snowflake, AWS, and HTTP managed via Airflow Connections UI
  - No hardcoded credentials in DAG code
"""
