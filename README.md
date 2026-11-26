# API-to-Snowflake Data Engineering Portfolio Project

This repository contains an end-to-end ELT pipeline moving data from a REST API into an Amazon S3 Data Lake, loading it into Snowflake, transforming it with dbt, and visualizing the results with Streamlit, all orchestrated by Apache Airflow.

## 1. Prerequisites
To run this project locally, you will need:
- **Docker** & **Docker Compose**: For running Airflow and Streamlit.
- **Python 3.10+**: For local testing and script execution.
- **AWS Account**: To deploy the Lambda function and provision an S3 bucket.
- **Snowflake Account**: Free trial account is sufficient.

## 2. Environment Variables
All sensitive credentials and configurations are loaded via environment variables to prevent hardcoding.
1. Copy the example environment file:
   ```bash
   cp config/.env.example config/.env
   ```
2. Open `config/.env` and fill in your AWS credentials, Snowflake account details, and S3 bucket names. **Do not commit this file to version control.**

## 3. Docker Commands
This project relies on Docker Compose to simulate a production environment locally without installing heavy databases on your host machine.

- **Start all services**: `docker-compose up -d`
- **View logs**: `docker-compose logs -f`
- **Stop all services**: `docker-compose down`
- **Rebuild images** (required if you change `requirements.txt`): `docker-compose up --build -d`

## 4. Airflow Startup
1. Initialize the Airflow database (runs automatically on `docker-compose up`, but wait ~1 minute for it to complete).
2. Access the Airflow UI at **http://localhost:8080**.
3. **Login**: `admin` / `admin`.
4. Configure Connections in the Airflow UI:
   - **aws_default**: Enter your AWS Access Key ID and Secret Access Key.
   - **snowflake_default**: Enter your Snowflake Account name, User, Password, Database, Region, Role, and Warehouse.
5. Toggle the `api_to_snowflake_elt_pipeline` DAG to **ON** to start the pipeline.

## 5. dbt Commands
dbt is executed automatically by Airflow inside the container, but you can run it locally during development.
```bash
# Ensure dbt is installed locally (using your virtualenv)
pip install dbt-snowflake

# Navigate to the dbt project
cd dbt/snowflake_analytics

# Test the connection to Snowflake
dbt debug

# Run staging and marts
dbt run

# Run data quality tests
dbt test
```

## 6. Streamlit Startup
Streamlit is bundled inside the `docker-compose.yml` and starts automatically.
- Access the dashboard at **http://localhost:8501**.
- Because the `streamlit/` folder is mapped as a volume, you can edit `streamlit/app.py` on your host machine, and the dashboard will live-reload instantly without needing a container rebuild.

## 7. Snowflake Setup
Before running the Airflow pipeline, you must provision the database objects.
Execute the SQL scripts located in `snowflake/` in this specific order within a Snowflake Worksheet:
1. `setup/01_database_and_schemas.sql`
2. `setup/02_storage_integration.sql`
3. `setup/03_file_formats.sql`
4. `stages/04_external_stages.sql`
5. `tables/05_raw_tables.sql`

## 8. AWS Setup
1. **S3 Bucket**: Create an S3 bucket in your chosen region. Update `S3_BUCKET_NAME` in `.env`.
2. **IAM Role**: Create an IAM Role for the Snowflake Storage Integration that grants `s3:GetObject` and `s3:ListBucket`. Attach the resulting IAM Role ARN to `02_storage_integration.sql`.
3. **AWS Lambda**: Deploy the contents of `aws/lambda/api_ingestion/` to a Python 3.10 Lambda function. Assign it an IAM Role with `s3:PutObject` permissions to your bucket. Ensure the Lambda environment variables match `config/.env`. Update the Airflow Variable `lambda_function_name` if you named the Lambda something other than the default.

## 9. CI/CD Pipeline
This project utilizes GitHub Actions for continuous integration, defined in `.github/workflows/ci.yml`.

The CI pipeline automatically triggers on `push` and `pull_request` to the `main` branch. It ensures code quality and structural integrity without requiring live database credentials.

**Pipeline Stages:**
1. **Python Lint & Unit Tests**: 
   - Installs Python dependencies.
   - Runs `flake8` to enforce PEP-8 formatting and catch syntax errors.
   - Executes PyTest for unit tests (e.g., Lambda functions, mock AWS services).
2. **dbt Project Validation**: 
   - Installs `dbt-snowflake`.
   - Creates a dummy `profiles.yml` to securely run `dbt parse`.
   - Validates the dbt project structure, YAML configurations, and SQL macro compilation without needing actual Snowflake credentials.
3. **Docker Build Checks**: 
   - Uses `docker-compose build` to verify that the Airflow and Streamlit images compile successfully and that `requirements.txt` changes haven't broken the builds.

*Note: Integration tests and dbt runs require live Snowflake credentials. In a true enterprise CI/CD setting, those would be configured via GitHub Secrets (e.g., `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_PASSWORD`) on a designated testing or staging environment. For this portfolio project, credentials are kept strictly out of GitHub Actions.*
