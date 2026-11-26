# Phase 4 — Snowflake Raw Ingestion

This layer represents the **Load** phase of our ELT architecture. It reads the raw JSON data landed in Amazon S3 by our Lambda function and efficiently loads it into Snowflake tables for downstream transformation.

## Key Concepts

### 1. Internal vs External Stage
- **Internal Stage**: Snowflake-managed storage (automatically created). Used for staging files uploaded directly from a local machine (e.g., using `PUT`).
- **External Stage**: A Snowflake object that references external cloud storage (like Amazon S3, Azure Blob, or GCP Bucket). We use an external stage (`@stg_s3_api_raw`) because our Lambda function writes directly to our own AWS S3 bucket.

### 2. Storage Integration
A Snowflake `STORAGE INTEGRATION` is an account-level object that delegates authentication responsibility to a cloud provider's identity and access management system (AWS IAM). 
- **Why it's important**: It eliminates the need to pass explicit AWS access keys and secret keys when creating stages or loading data. Snowflake assumes an IAM Role in your AWS account using an External ID, ensuring a highly secure, credential-less connection.

### 3. File Format
The `FILE FORMAT` object tells Snowflake how to interpret the raw bytes in S3. 
- We defined a `JSON` file format.
- We set `STRIP_OUTER_ARRAY = FALSE` because our Lambda writes the payload as a JSON Object (dictionary) at the root, wrapping the data and our custom metadata envelope.

### 4. VARIANT Data Type
The `VARIANT` data type in Snowflake is a universal data type that can store semi-structured data like JSON, Avro, ORC, or Parquet.
- **Why it's powerful**: Snowflake automatically parses the JSON, inferring data types and generating columnar statistics under the hood. This allows us to load the data immediately without declaring a schema upfront (Schema-on-Read).

### 5. COPY INTO
The `COPY INTO <table> FROM @<stage>` command is the workhorse of Snowflake ingestion.
- It leverages Snowflake's virtual warehouses to ingest data in parallel.
- We utilize the `SELECT $1, metadata$filename` transformation during the COPY command to not only grab the JSON payload (`$1`) but also capture the exact S3 file path (`metadata$filename`) for auditing and lineage.
- Snowflake automatically tracks which files have been successfully loaded from the stage, preventing duplicate ingestion of the same file in subsequent `COPY` runs.

### 6. The JSON Loading Process (Schema-on-Read)
Our architecture follows the **ELT (Extract, Load, Transform)** pattern:
1. **Extract**: Lambda fetches data from DummyJSON.
2. **Load**: `COPY INTO` moves the raw JSON object from S3 into a single `VARIANT` column in the `RAW` schema. No transformation happens here, preserving the exact fidelity of the source system.
3. **Transform (Phase 5/dbt)**: We will use Snowflake's `LATERAL FLATTEN` function and dot-notation (e.g., `raw_json:data:products`) in dbt to explode arrays and flatten nested objects into standard relational tables (rows and columns).
