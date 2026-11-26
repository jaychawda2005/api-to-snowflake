from datetime import datetime, timedelta
import os
import sys

from airflow import DAG
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from airflow.providers.amazon.aws.operators.lambda_function import LambdaInvokeFunctionOperator
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

# Default arguments applied to all tasks
default_args = {
    'owner': 'data_engineering_team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

# The main DAG definition
with DAG(
    dag_id='api_to_snowflake_elt_pipeline',
    default_args=default_args,
    description='End-to-end ELT pipeline fetching API data, loading to Snowflake, and transforming via dbt',
    schedule_interval='@daily',
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['elt', 'snowflake', 'dbt', 'api'],
    max_active_runs=1,
) as dag:

    # --------------------------------------------------------------------------
    # 1. EXTRACT: Trigger the AWS Lambda function to ingest data into S3
    # --------------------------------------------------------------------------
    # Uses the AWS connection configured in Airflow (Conn ID: aws_default)
    # The Lambda function's logic is idempotent (uses execution_id in filename).
    
    def run_local_extraction(**kwargs):
        # Import the lambda code locally
        import sys
        import os
        
        # Add the 'api_ingestion' folder we copied into dags to the python path
        ingestion_path = os.path.join(os.path.dirname(__file__), 'api_ingestion')
        if ingestion_path not in sys.path:
            sys.path.append(ingestion_path)
            
        from lambda_function import lambda_handler
        
        # Execute the handler just like AWS Lambda would
        event = {"execution_id": kwargs['run_id']}
        lambda_handler(event, None)

    extract_api_to_s3 = PythonOperator(
        task_id='extract_api_to_s3',
        python_callable=run_local_extraction,
    )

    # --------------------------------------------------------------------------
    # 2. LOAD: Snowflake COPY INTO (Parallel Execution)
    # --------------------------------------------------------------------------
    # These tasks use the Snowflake connection (Conn ID: snowflake_default).
    # COPY INTO is inherently idempotent; it won't reload the same file twice.
    
    load_products = SnowflakeOperator(
        task_id='load_products_to_snowflake',
        snowflake_conn_id='snowflake_default',
        sql="""
            COPY INTO DATA_ENGINEERING_DB.RAW.RAW_PRODUCTS (raw_json, source_file)
            FROM (SELECT $1, metadata$filename FROM @DATA_ENGINEERING_DB.RAW.stg_s3_api_raw/products/)
            FILE_FORMAT = (FORMAT_NAME = DATA_ENGINEERING_DB.RAW.json_raw_format)
            ON_ERROR = 'SKIP_FILE';
        """
    )

    load_users = SnowflakeOperator(
        task_id='load_users_to_snowflake',
        snowflake_conn_id='snowflake_default',
        sql="""
            COPY INTO DATA_ENGINEERING_DB.RAW.RAW_USERS (raw_json, source_file)
            FROM (SELECT $1, metadata$filename FROM @DATA_ENGINEERING_DB.RAW.stg_s3_api_raw/users/)
            FILE_FORMAT = (FORMAT_NAME = DATA_ENGINEERING_DB.RAW.json_raw_format)
            ON_ERROR = 'SKIP_FILE';
        """
    )

    load_carts = SnowflakeOperator(
        task_id='load_carts_to_snowflake',
        snowflake_conn_id='snowflake_default',
        sql="""
            COPY INTO DATA_ENGINEERING_DB.RAW.RAW_CARTS (raw_json, source_file)
            FROM (SELECT $1, metadata$filename FROM @DATA_ENGINEERING_DB.RAW.stg_s3_api_raw/carts/)
            FILE_FORMAT = (FORMAT_NAME = DATA_ENGINEERING_DB.RAW.json_raw_format)
            ON_ERROR = 'SKIP_FILE';
        """
    )

    # --------------------------------------------------------------------------
    # 3. TRANSFORM: dbt models
    # --------------------------------------------------------------------------
    # Executes dbt commands using the BashOperator inside the dbt project dir.
    
    # Path to the dbt project inside the Airflow worker container
    DBT_PROJECT_DIR = '/opt/airflow/dbt/snowflake_analytics'
    DBT_GLOBAL_CLI = f'dbt --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROJECT_DIR}'

    dbt_run_staging = BashOperator(
        task_id='dbt_run_staging',
        bash_command=f'{DBT_GLOBAL_CLI} run --select staging'
    )

    dbt_run_marts = BashOperator(
        task_id='dbt_run_marts',
        bash_command=f'{DBT_GLOBAL_CLI} run --select marts'
    )

    dbt_test = BashOperator(
        task_id='dbt_test',
        bash_command=f'{DBT_GLOBAL_CLI} test'
    )

    # --------------------------------------------------------------------------
    # Define Dependencies (DAG Execution Order)
    # --------------------------------------------------------------------------
    
    # The API must be extracted to S3 first.
    # Then, all three COPY INTO statements can run in parallel.
    extract_api_to_s3 >> [load_products, load_users, load_carts]

    # Staging transformation waits until ALL raw tables are fully loaded.
    [load_products, load_users, load_carts] >> dbt_run_staging

    # Marts build off staging. Tests run after everything is built.
    dbt_run_staging >> dbt_run_marts >> dbt_test
