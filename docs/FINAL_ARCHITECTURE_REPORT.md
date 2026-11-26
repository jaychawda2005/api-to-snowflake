# Phase 12 — Final Integration and Validation Report

## 1. Complete Architecture Diagram

```mermaid
graph TD
    A[DummyJSON API] -->|HTTP GET Request| B(AWS Lambda)
    B -->|Boto3 PutObject| C[Amazon S3]
    C -->|Storage Integration| D[Snowflake External Stage]
    D -->|Airflow COPY INTO| E[Snowflake RAW VARIANT Table]
    E -->|dbt source| F[dbt Staging Models]
    F -->|LATERAL FLATTEN| G[dbt Transformation]
    G -->|ref| H[Snowflake Fact & Dimension Tables]
    H -->|Snowflake Python Connector| I[Streamlit Dashboard]
    
    J[Apache Airflow] -.->|Orchestrates| B
    J -.->|Orchestrates| D
    J -.->|Orchestrates| G
    J -.->|Orchestrates| I
```

## 2. Complete Folder Structure

```
project-root/
├── .github/
│   └── workflows/
│       └── ci.yml               # CI Pipeline (flake8, pytest, dbt parse, docker build)
├── airflow/
│   ├── dags/
│   │   └── api_to_snowflake_pipeline.py  # Orchestration DAG
│   ├── requirements.txt
│   └── README.md
├── aws/
│   └── lambda/
│       └── api_ingestion/
│           ├── handler.py       # Main Lambda handler
│           ├── api_client.py    # Requests wrapper with retry logic
│           ├── s3_writer.py     # Boto3 logic for uploading to S3
│           ├── config.py
│           └── requirements.txt
├── config/
│   └── .env.example             # Local dev environment secrets template
├── dbt/
│   └── snowflake_analytics/
│       ├── analyses/
│       ├── macros/
│       ├── models/
│       │   ├── staging/         # FLATTEN models
│       │   │   ├── src_api.yml
│       │   │   ├── staging.yml
│       │   │   ├── stg_carts.sql
│       │   │   ├── stg_products.sql
│       │   │   └── stg_users.sql
│       │   └── marts/           # Dimensional models
│       │       ├── marts.yml
│       │       ├── dim_product.sql
│       │       ├── dim_user.sql
│       │       └── fct_cart_items.sql
│       ├── dbt_project.yml
│       └── README.md
├── docker/
│   ├── airflow/
│   │   └── Dockerfile
│   └── streamlit/
│       └── Dockerfile
├── docs/
│   ├── dimensional_model.md
│   ├── s3_landing_architecture.md
│   └── FINAL_ARCHITECTURE_REPORT.md  # This document
├── snowflake/
│   ├── setup/
│   │   ├── 01_database_and_schemas.sql
│   │   ├── 02_storage_integration.sql
│   │   └── 03_file_formats.sql
│   ├── stages/
│   │   └── 04_external_stages.sql
│   ├── tables/
│   │   └── 05_raw_tables.sql
│   └── README.md
├── streamlit/
│   ├── utils/
│   │   └── snowflake_connector.py
│   ├── app.py
│   ├── requirements.txt
│   └── README.md
├── tests/
│   ├── integration/
│   │   └── test_snowflake_load.py
│   ├── unit/
│   │   ├── test_api_ingestion.py
│   │   └── test_s3_validator.py
│   └── README.md
├── docker-compose.yml           # Runs Airflow + Streamlit locally
├── .gitignore
└── README.md                    # Main Project Documentation
```

## 3. Setup Instructions
1. Install Docker and Docker Compose.
2. Clone the repository.
3. Copy `config/.env.example` to `config/.env` and fill in your AWS/Snowflake details.
4. Run Snowflake setup scripts (`snowflake/`) in a Snowflake worksheet to provision the database, schemas, tables, and storage integrations.
5. Zip and deploy the `aws/lambda/api_ingestion/` code to an AWS Lambda function running Python 3.10. Ensure the Lambda has an IAM role with S3 write access.

## 4. Run Instructions
1. Run `docker-compose up -d --build`.
2. Wait 60 seconds for Airflow to initialize its metadata database.
3. Navigate to **http://localhost:8080** (admin/admin).
4. Configure the Airflow Connections (`aws_default` and `snowflake_default`).
5. Toggle the `api_to_snowflake_elt_pipeline` DAG to active. This will:
   - Trigger the Lambda to fetch API data and write to S3.
   - Run parallel Snowflake `COPY INTO` commands to load the JSON.
   - Run `dbt run` for staging models (flattening JSON).
   - Run `dbt run` for marts models (dimensional star schema).
   - Run `dbt test` to ensure data quality.
6. Open **http://localhost:8501** to view the Streamlit Dashboard reflecting the newly loaded data.

## 5. Testing Instructions
- **Unit Tests (Fast)**: `PYTHONPATH=. pytest tests/unit/`
- **Integration Tests (Requires Snowflake `.env`)**: `PYTHONPATH=. pytest tests/integration/`
- **dbt Tests (Requires Snowflake connection)**: `cd dbt/snowflake_analytics && dbt test`
- **CI/CD**: Pushing to the `main` branch automatically triggers the GitHub Actions CI pipeline, executing Python linting, unit tests, and `dbt parse` validations.

## 6. Environment Variables
No credentials are hardcoded. The project relies strictly on:
- **AWS**: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `S3_BUCKET_NAME`.
- **Snowflake**: `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, `SNOWFLAKE_ROLE`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`.
- **Airflow**: Managed securely via the internal `Connections` and `Variables` UI.

## 7. Snowflake Objects
- **Database**: `DATA_ENGINEERING_DB`
- **Schemas**: `RAW`, `STAGING`, `ANALYTICS`
- **Storage Integration**: `s3_api_integration`
- **File Format**: `json_api_format`
- **External Stages**: `api_landing_stage`
- **Raw Tables**: `raw_products`, `raw_users`, `raw_carts` (Type: `VARIANT`)

## 8. dbt Models
- **Staging** (Views): `stg_products`, `stg_users`, `stg_carts`. These utilize `LATERAL FLATTEN` to extract arrays from the RAW `VARIANT` column and cast strings into specific data types.
- **Marts** (Tables): `dim_product`, `dim_user`, `fct_cart_items`. These form a star schema representing cart line items and their descriptive properties.

## 9. Airflow DAG
- **Name**: `api_to_snowflake_elt_pipeline`
- **Schedule**: `@daily`
- **Dependencies**: 
  `trigger_lambda_extraction >> [load_products_to_snowflake, load_users_to_snowflake, load_carts_to_snowflake] >> dbt_run_staging >> dbt_run_marts >> dbt_test`

## 10. Streamlit Dashboard
- **File**: `streamlit/app.py`
- **Metrics**: Exclusively calculates total revenue, items sold, and unique carts directly from `fct_cart_items`.
- **Filters**: Utilizes `dim_product` categories and `dim_user` genders for dynamic, real-time analytics.

## 11. Known Limitations & Verification Status
- **Verification**: Because active AWS and Snowflake credentials are not supplied to this AI agent, cloud deployment and the final database load could not be explicitly tested end-to-end via a live pipeline run.
- **Python Syntax/Architectural Error**: The folder structure `aws/lambda/api_ingestion/` was dictated by the architecture, but `lambda` is a reserved keyword in Python. This causes `SyntaxError` and `ModuleNotFoundError` during unit testing (`test_api_ingestion.py`) when attempting to import using standard dot notation (e.g., `from aws.lambda.api_ingestion...`). This must be fixed by either renaming the directory (e.g., `aws/lambda_functions/`) or utilizing `sys.path` manipulation.
- **SLA Alerting**: The Airflow DAG lacks robust SLA alerting (e.g., Slack or PagerDuty integrations), relying strictly on Airflow's internal retries.
- **Lambda Idempotency vs Delta**: The Lambda function overwrites the prefix based on execution date. For high-frequency intraday updates, a finer-grained partition strategy (hour/minute) would be required.
- **dbt Incremental Loads**: The dbt models are currently built as full-refresh `table` and `view` materializations. With high data volume, this must be refactored to `incremental` models.

## 12. Future Improvements
- Implement **Incremental Loading** in the dbt marts to handle millions of records efficiently.
- Migrate from simple AWS Lambda extractions to scalable **ECS/Fargate Tasks** for APIs with paginated responses that might exceed Lambda's 15-minute timeout window.
- Implement **Great Expectations** as an Airflow task before the `COPY INTO` command to block malformed schemas *before* they land in Snowflake.
- Implement **Snowpipe** for continuous ingestion instead of batch `COPY INTO` if near-real-time analytics is desired.
