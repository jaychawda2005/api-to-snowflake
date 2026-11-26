# AWS Lambda API Ingestion

This component extracts data from a configurable REST API and lands the raw JSON files into Amazon S3.

## Purpose
The Lambda function is the **Extract** step of the ELT pipeline. It is responsible for calling the API, handling pagination, adding basic metadata (like ingestion timestamps), and storing the raw payload in S3. 

## Why AWS Lambda?
Lambda is appropriate for this ingestion task because:
- **Serverless & Cost-Effective**: We only pay for the execution time (a few seconds per day).
- **Lightweight**: The extraction is straightforward HTTP calls and JSON serialization.
- **Easy Integration**: Integrates natively with EventBridge (for scheduling) or Airflow (via providers) and S3.

### Lambda vs AWS Glue
- **AWS Glue** is built for heavy data processing, Spark-based ETL, and large-scale transformations. It has a longer startup time and higher base cost.
- **Lambda** is ideal for lightweight API ingestion where the goal is simply to land raw data as quickly and cheaply as possible. Transformations happen downstream in Snowflake.

## Environment Variables
The Lambda function is fully configured via environment variables.

| Variable | Required | Default | Description |
|---|---|---|---|
| `S3_BUCKET_NAME` | **Yes** | None | The target S3 bucket for the raw data. |
| `API_BASE_URL` | No | `https://dummyjson.com` | Base URL of the API. |
| `API_ENDPOINTS` | No | `products,users,carts` | Comma-separated list of endpoints to fetch. |
| `API_TIMEOUT` | No | `30` | Request timeout in seconds. |
| `S3_RAW_PREFIX` | No | `raw` | Root prefix in the S3 bucket. |

## S3 Path Convention
Data is stored using a Hive-style partition layout, facilitating easy loading and querying downstream:

```
s3://<S3_BUCKET_NAME>/<S3_RAW_PREFIX>/<endpoint>/year=YYYY/month=MM/day=DD/<endpoint>_<execution_id>.json
```

## Local Development & Testing
To test the Lambda function locally:

1. Install dependencies in your virtual environment:
   ```bash
   pip install -r aws/lambda/api_ingestion/requirements.txt
   ```
2. Run the unit tests:
   ```bash
   PYTHONPATH=. pytest tests/unit/test_api_ingestion.py -v
   ```
