# Architecture

## High-Level Data Flow

```
REST API  →  AWS Lambda  →  Amazon S3 (raw JSON)
                                    ↓
                          Snowflake External Stage
                                    ↓
                          COPY INTO → RAW table (VARIANT)
                                    ↓
                              dbt (staging)
                                    ↓
                           dbt (intermediate)
                                    ↓
                         dbt (marts: facts + dims)
                                    ↓
                         Streamlit Dashboard
```

**Orchestrator**: Apache Airflow coordinates every step above on a daily schedule.

## Component Responsibilities

| Component | Role | Technology |
|-----------|------|------------|
| **Extractor** | Calls REST API, writes raw JSON to S3 | AWS Lambda (Python) |
| **Storage** | Stores raw JSON files partitioned by date | Amazon S3 |
| **Loader** | Loads S3 JSON into Snowflake via external stage | Snowflake COPY INTO |
| **Transformer** | Flattens JSON, applies business logic, builds dimensional model | dbt |
| **Orchestrator** | Schedules, sequences, retries all pipeline steps | Apache Airflow |
| **Dashboard** | Visualizes dimensional model for end users | Streamlit |

## ELT vs ETL

This project follows **ELT** (Extract-Load-Transform):
- Raw data is loaded into Snowflake **as-is** (VARIANT column).
- All transformations happen **inside Snowflake** via dbt SQL.
- This leverages Snowflake's compute and avoids complex Python transformations in Lambda.

## Snowflake Layer Architecture

```
┌─────────────────────────────────────────────────┐
│                  ANALYTICS DB                   │
├─────────────┬──────────┬────────────┬───────────┤
│  RAW Schema │ STAGING  │ INTERMED.  │   MARTS   │
│             │  Schema  │   Schema   │  Schema   │
├─────────────┼──────────┼────────────┼───────────┤
│ raw_json    │ stg_*    │ int_*      │ fct_*     │
│ (VARIANT)   │ (views)  │ (views)    │ dim_*     │
│             │          │            │ (tables)  │
└─────────────┴──────────┴────────────┴───────────┘
```

## Security Model

| Role | Access | Used By |
|------|--------|---------|
| `LOADER` | Write to RAW schema | Lambda / Snowflake COPY INTO |
| `TRANSFORMER` | Read RAW, write STAGING/INTERMEDIATE/MARTS | dbt |
| `REPORTER` | Read-only MARTS | Streamlit dashboard |

No credentials are hardcoded anywhere. All secrets are managed via:
- **AWS**: IAM roles (Lambda execution role)
- **Snowflake**: Environment variables or `profiles.yml` (gitignored)
- **Airflow**: Connections UI / Variables / Secrets Backend
- **Streamlit**: `st.secrets` or environment variables
