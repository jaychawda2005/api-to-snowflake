# Phase 5 — dbt Transformation Layer

This folder contains the dbt (data build tool) project that handles the **Transform** part of our ELT pipeline within Snowflake.

## What is dbt and Why use it?
- **What is dbt?** dbt is a development framework that allows data analysts and engineers to write transformations simply as `SELECT` statements using SQL and Jinja templating. dbt handles turning these statements into tables and views in a data warehouse.
- **Why dbt?** It introduces software engineering best practices to data: modularity, version control, automated testing, documentation, and dependency management (using a Directed Acyclic Graph - DAG).

## Core Concepts

### 1. The dbt Model
A model in dbt is a single `.sql` file containing a `SELECT` statement. dbt automatically wraps this statement in a `CREATE VIEW AS` or `CREATE TABLE AS` statement during execution, meaning we focus purely on the business logic.

### 2. Dependency Graph (`ref()` and `source()`)
- **`source('schema', 'table')`**: Used in staging models (like `stg_products.sql`) to explicitly define external dependencies. This allows dbt to understand where data originates and alerts us if the underlying raw data structure changes.
- **`ref('model_name')`**: Used in downstream models (like `dim_product.sql`) to reference other dbt models. This dynamically resolves to the correct database/schema based on the environment (dev vs. prod) and automatically builds the dependency graph (DAG), ensuring models are built in the correct order.

### 3. Materializations
Configured in `dbt_project.yml`, materializations dictate how dbt builds the models in Snowflake:
- **Views**: Used for the `staging` layer. They don't store data, which saves storage costs and ensures we only store the cleansed logic, acting as an abstraction layer over raw data.
- **Tables**: Used for the `marts` layer. Fact and dimension tables are queried heavily by end-users or dashboards (Streamlit), so they are materialized as physical tables for fast query performance.
- **Incremental**: (Not used currently) We did not use incremental materializations because our dataset is small enough for full refreshes. For massive datasets, incremental models only process new or updated records since the last run.

### 4. Tests
Tests are defined in `schema.yml` files (like `staging.yml`). They run post-build to ensure data integrity:
- **`unique`**: Ensures primary keys are not duplicated.
- **`not_null`**: Ensures fields required for joins or metrics contain data.
- **`relationships`**: Enforces referential integrity (e.g., ensuring a `user_id` in a cart exists in the `stg_users` model).

### 5. JSON Flattening
Our raw tables use Snowflake's `VARIANT` type. In the staging layer (`stg_*.sql`), we use Snowflake SQL functions to transform the nested JSON into tabular formats:
- **Dot-notation** (`raw_json:data:users`): Extracts nested values.
- **Casting** (`::INT`, `::VARCHAR`): Ensures Snowflake knows the correct data types.
- **`LATERAL FLATTEN()`**: Used in `stg_carts.sql` to explode arrays (like a list of products inside a cart) into individual rows. Because carts contain products, we use a *double lateral flatten* to reach the line-item grain for our fact table.
