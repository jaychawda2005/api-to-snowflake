# Amazon S3 Raw Data Landing Layer

This directory contains utilities and documentation for the Amazon S3 raw data layer, which serves as the destination for the API ingestion (Phase 2) and the source for Snowflake external stages (Phase 4).

## 1. S3 Bucket Structure & Naming Convention

The data is stored in a Hive-style partitioned directory structure. This ensures efficient data scanning downstream when using Snowflake external tables or `COPY INTO` commands.

**Prefix Pattern:**
```
s3://<S3_BUCKET_NAME>/<S3_RAW_PREFIX>/<api_name>/year=YYYY/month=MM/day=DD/<api_name>_<execution_id>.json
```

**Example:**
```
s3://my-data-lake/raw/products/year=2024/month=10/day=03/products_5f3b7d1c-b715-4a6c-9a4f-123456789abc.json
```

- **`S3_RAW_PREFIX`**: Configurable via `.env`, defaulting to `raw/`.
- **`api_name`**: Logical name of the endpoint (e.g., `products`, `users`, `carts`).
- **`year=YYYY/month=MM/day=DD`**: Hive partitions based on the UTC *ingestion date*.
- **`<api_name>_<execution_id>.json`**: The filename includes a unique Execution ID (UUID) ensuring that duplicate lambda executions overwrite the same file (Idempotency), preventing data duplication.

## 2. File Format and Content

Files are stored as raw JSON objects. 
- The Lambda function encapsulates the original API response under a `data` key.
- A `_metadata` key is injected at the root level containing the ingestion timestamp, source API URL, execution ID, and record count.
- The **actual API response is left entirely unmodified** within the `data` key, preserving nested structures exactly as received.

## 3. How Lambda Writes Files

The Lambda function handles the write process as follows:
1. **Fetch**: Connects to the REST API and retrieves the JSON payload.
2. **Enrich**: Wraps the payload with `_metadata` (without mutating the raw API data).
3. **Partition**: Determines the current UTC date and dynamically resolves the Hive-partition key.
4. **Serialize & Upload**: Converts the dict to UTF-8 encoded bytes and uses `boto3.client('s3').put_object()` to upload the file to S3.
5. **Metadata**: Applies S3 object tags/metadata (`ContentType: application/json` and custom headers like `execution-id`).

## 4. IAM Permissions Required by Lambda

To execute properly, the AWS Lambda execution role requires `s3:PutObject` permissions restricted to the target bucket and prefix.

**Example IAM Policy:**
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject"
            ],
            "Resource": "arn:aws:s3:::<S3_BUCKET_NAME>/<S3_RAW_PREFIX>/*"
        }
    ]
}
```

## 5. Local Mock / Testing Approach

If AWS credentials are unavailable, you can mock the S3 bucket using the local filesystem.

1. **Moto (Mock Boto3):** The unit tests use `unittest.mock.MagicMock` to patch the S3 client for isolated function tests. For integration tests, we recommend using the `moto` library to simulate an S3 environment locally.
2. **Local Validation:** A `validator.py` script is provided in this directory. You can use this to validate any locally dumped JSON files before attempting to upload them, ensuring they meet the parsing standards.

```bash
# Example local validation script execution (if integrated):
python -c "from aws.s3.validator import validate_json_file; print(validate_json_file('local_mock/products.json'))"
```
