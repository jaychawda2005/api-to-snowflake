# Apache Airflow Orchestration

This layer handles the orchestration and scheduling of our end-to-end ELT pipeline, bringing together AWS Lambda, Amazon S3, Snowflake, and dbt.

## Key Airflow Concepts

### DAG (Directed Acyclic Graph)
A DAG represents a data pipeline in Airflow. It defines the workflow's structure—what tasks need to run and in what order. Our DAG is named `api_to_snowflake_elt_pipeline`.

### Tasks and Operators
Tasks are the individual steps of the pipeline, created by instantiating **Operators**:
- **`LambdaInvokeFunctionOperator`**: Remotely triggers our AWS Lambda function to extract data and place it in S3.
- **`SnowflakeOperator`**: Executes SQL directly against our Snowflake warehouse. Used here to run the `COPY INTO` commands for loading data from the S3 external stage.
- **`BashOperator`**: Runs bash commands. Used here to execute the `dbt run` and `dbt test` commands within the Airflow worker environment.

### Dependencies
Dependencies define the execution order (the edges of the graph). In our DAG:
```python
extract_api_to_s3 >> [load_products, load_users, load_carts] >> dbt_run_staging >> dbt_run_marts >> dbt_test
```
The bitshift operators (`>>`) clearly dictate that extraction must finish before the parallel Snowflake loads begin, and transformation waits for all loads to finish.

### Retries and Retry Delays
Configured in `default_args`:
- **`retries: 3`**: If an API call fails or a network timeout occurs, Airflow will retry the task up to 3 times.
- **`retry_delay: 5 minutes`**: Airflow will wait 5 minutes before re-attempting a failed task. This provides breathing room for transient issues (e.g., source API downtime) to resolve.

### Failure Handling
If a task exhausts all retries, its state becomes `failed`, and downstream tasks are marked `upstream_failed`. This "fail-safe" architecture ensures we don't build `marts` models if the `COPY INTO` task failed, protecting data integrity.

### Idempotency
A core principle of data engineering. A task is idempotent if running it multiple times yields the exact same result as running it once.
- **Extraction**: The Lambda passes the Airflow `{{ run_id }}` as the `execution_id`. Re-running the task overwrites the same file in S3 rather than creating a duplicate.
- **Loading**: Snowflake's `COPY INTO` keeps track of loaded files. Re-running it won't duplicate data.
- **Transformation**: dbt rebuilds tables completely (`CREATE OR REPLACE`), meaning `dbt run` is inherently idempotent.

### Connections, Variables, and Secrets
**No credentials are hardcoded.**
- **Connections**: `aws_default` and `snowflake_default` are used by the operators. The actual passwords/keys are securely stored in the Airflow metadata database and injected at runtime.
- **Variables**: `lambda_function_name` is pulled dynamically from Airflow Variables `{{ var.value.get(...) }}`, allowing easy promotion from DEV to PROD environments.

### Scheduling and Backfilling
- **Scheduling**: The DAG runs on a `@daily` schedule.
- **Backfilling**: If the pipeline is paused for a week, Airflow can automatically "catch up" and run the pipeline for all missed days sequentially (if `catchup=True` is enabled).
