# Setup Guide

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Docker & Docker Compose | Latest | [docs.docker.com](https://docs.docker.com/get-docker/) |
| AWS CLI | v2 | [aws.amazon.com/cli](https://aws.amazon.com/cli/) |
| dbt | 1.7+ | `pip install dbt-snowflake` |
| Git | Latest | [git-scm.com](https://git-scm.com/) |

## Accounts Required

| Service | Purpose | Signup |
|---------|---------|--------|
| AWS | Lambda, S3, IAM | [aws.amazon.com](https://aws.amazon.com/) |
| Snowflake | Data warehouse | [signup.snowflake.com](https://signup.snowflake.com/) (30-day free trial) |
| Source API | Data source | *(TBD — will be selected in Phase 2)* |

## Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/api-to-snowflake.git
cd api-to-snowflake
```

### 2. Configure Environment
```bash
cp config/.env.example .env
# Edit .env and fill in your credentials
```

### 3. Snowflake Setup
Run the SQL scripts in order against your Snowflake account:
```sql
-- Run in Snowflake worksheet or SnowSQL:
-- 1. snowflake/setup/01_databases.sql
-- 2. snowflake/setup/02_schemas.sql
-- 3. snowflake/setup/03_warehouses.sql
-- 4. snowflake/setup/04_roles.sql
```

### 4. dbt Setup
```bash
# Copy profiles template
cp dbt/snowflake_analytics/profiles.yml.template ~/.dbt/profiles.yml
# Edit ~/.dbt/profiles.yml with your Snowflake credentials

# Verify connection
cd dbt/snowflake_analytics
dbt debug
```

### 5. Start Airflow (Docker)
```bash
docker-compose up -d
# Airflow UI: http://localhost:8080 (admin/admin)
```

### 6. Start Streamlit (Docker)
```bash
# Already included in docker-compose, or run standalone:
cd streamlit
pip install -r requirements.txt
streamlit run app.py
# Dashboard: http://localhost:8501
```

## Running Tests
```bash
# Unit tests
pytest tests/unit/ -v

# Integration tests (requires live credentials)
pytest tests/integration/ -v

# dbt tests
cd dbt/snowflake_analytics
dbt test
```
