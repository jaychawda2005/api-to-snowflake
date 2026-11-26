# Phase 9 — Testing and Data Quality

Ensuring data trust is a critical component of any production pipeline. This project implements a comprehensive, multi-layered testing strategy to catch failures at every stage of the ELT process.

## 1. Unit Tests (Code Logic & Infrastructure)
Located in `tests/unit/`, these tests are executed using **PyTest** via the CI/CD pipeline before any code is deployed. They mock external dependencies to execute incredibly fast.

- **API Extraction (`test_api_ingestion.py`)**:
  - Tests that the `requests` library gracefully handles HTTP 500s and Timeouts.
  - Verifies behavior when the API returns malformed JSON payloads.
- **S3 Validation (`test_s3_validator.py`)**:
  - Verifies that files being prepped for S3 upload are syntactically valid JSON.
- **S3 Writer**:
  - Tests AWS `boto3` client exceptions simulating upload failures (e.g., missing permissions or network drops).

## 2. Integration Tests (Database & Stage State)
Located in `tests/integration/`, these tests execute actual SQL against Snowflake via `snowflake-connector-python`. These run immediately after the Airflow `COPY INTO` tasks.

- **Snowflake Load Validation**:
  - Verifies row counts in the `RAW` schemas to ensure data actually landed.
  - Queries `INFORMATION_SCHEMA.COPY_HISTORY` to detect if Snowflake rejected files due to malformed structures or parsing errors.
- **Schema & JSON Validation**:
  - Checks if the Lambda's custom metadata envelope (`_metadata`) was correctly wrapped around the payload.
  - Verifies nested JSON paths (like `users:address`) exist, catching upstream schema drifts.

## 3. Data Quality Tests (Transformation & Modeling)
Executed via **dbt** (`dbt test`) during the transformation phase in Airflow. These validate business logic and analytical readiness.

- **Null Checks (`not_null`)**: Ensures primary keys (`product_id`, `user_id`) and critical fields (`price`, `email`) are populated.
- **Duplicate Checks (`unique`)**: Verifies that flattening logic didn't accidentally fan out records (e.g., creating two users with the same ID).
- **Categorical Validation (`accepted_values`)**: Ensures data stays within expected domains (e.g., `gender` must be male, female, or other; `category` must be an expected product department).
- **Referential Integrity (`relationships`)**: 
  - Prevents "orphaned facts". Ensures that every `product_id` inside a cart actually maps to a valid `product_id` in the `dim_product` table.
- **Data Freshness (`dbt source freshness`)**:
  - Validates `ingestion_timestamp` to ensure the source data isn't stale (e.g., warns if no data landed in 24 hours, fails the pipeline if >48 hours).

## Running the Tests

1. **Unit Tests (Fast, no dependencies)**:
   ```bash
   PYTHONPATH=. pytest tests/unit/
   ```

2. **Integration Tests (Requires Snowflake `.env` vars)**:
   ```bash
   PYTHONPATH=. pytest tests/integration/
   ```

3. **dbt Tests (Requires Snowflake connection & compiled models)**:
   ```bash
   cd dbt/snowflake_analytics
   dbt source freshness
   dbt test
   ```
