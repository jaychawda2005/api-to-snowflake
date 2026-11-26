# Data Dictionary

> **Status**: This document will be populated in Phase 2 after inspecting the actual API response structure.

## Raw Layer

| Table | Column | Type | Description |
|-------|--------|------|-------------|
| *TBD* | `raw_json` | VARIANT | Raw API response JSON |
| | `loaded_at` | TIMESTAMP_NTZ | Timestamp when row was loaded |
| | `filename` | VARCHAR | Source S3 file path |

## Staging Layer

> Models will be added after the API is selected and raw data is inspected.

## Marts Layer (Dimensional Model)

> Fact and dimension tables will be designed after inspecting the actual data.

### Design Principles
- **Fact tables** (`fct_*`): Contain measurable events/transactions with foreign keys to dimensions.
- **Dimension tables** (`dim_*`): Contain descriptive attributes for filtering/grouping.
- **Surrogate keys**: Generated using `dbt_utils.generate_surrogate_key()`.
- **Grain**: Each fact table will have a clearly documented grain (one row = one ___).
