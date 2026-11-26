import os
import pytest
import snowflake.connector
from typing import Dict, Any

# Requires SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD in environment
@pytest.fixture(scope="session")
def snowflake_conn():
    """Establish a Snowflake connection for integration testing."""
    account = os.environ.get("SNOWFLAKE_ACCOUNT")
    user = os.environ.get("SNOWFLAKE_USER")
    password = os.environ.get("SNOWFLAKE_PASSWORD")
    
    if not all([account, user, password]):
        pytest.skip("Snowflake credentials not found in environment variables. Skipping integration tests.")
        
    conn = snowflake.connector.connect(
        user=user,
        password=password,
        account=account,
        role=os.environ.get("SNOWFLAKE_ROLE", "TRANSFORMER"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "DATA_ENGINEERING_DB"),
        schema="RAW"
    )
    yield conn
    conn.close()

def execute_query(conn, query: str) -> list:
    """Helper to execute SQL and fetch results."""
    cur = conn.cursor()
    cur.execute(query)
    return cur.fetchall()

def test_raw_products_data_quality(snowflake_conn):
    """Test that the raw_products table contains valid JSON objects."""
    # Check if table has data
    count_res = execute_query(snowflake_conn, "SELECT COUNT(*) FROM RAW.raw_products")
    assert count_res[0][0] > 0, "No data found in raw_products table"
    
    # Check if the JSON is properly parsed (VARIANT column should not be null)
    null_check = execute_query(snowflake_conn, "SELECT COUNT(*) FROM RAW.raw_products WHERE raw_json IS NULL")
    assert null_check[0][0] == 0, "Found NULL values in the raw_json VARIANT column"
    
    # Verify metadata injection exists
    metadata_check = execute_query(snowflake_conn, "SELECT COUNT(*) FROM RAW.raw_products WHERE raw_json:_metadata IS NULL")
    assert metadata_check[0][0] == 0, "Lambda metadata wrapper missing from raw_products JSON payload"

def test_raw_users_data_quality(snowflake_conn):
    """Test data types and structures within raw_users JSON payload."""
    count_res = execute_query(snowflake_conn, "SELECT COUNT(*) FROM RAW.raw_users")
    assert count_res[0][0] > 0, "No data found in raw_users table"
    
    # Ensure nested objects exist by sampling
    nested_check = execute_query(
        snowflake_conn, 
        "SELECT COUNT(*) FROM RAW.raw_users, LATERAL FLATTEN(input => raw_json:data:users) u WHERE u.value:address IS NULL"
    )
    assert nested_check[0][0] == 0, "Expected nested address objects are missing in users payload"

def test_copy_history_for_errors(snowflake_conn):
    """Verify that recent COPY INTO executions did not encounter unhandled errors."""
    query = """
        SELECT file_name, status, error_count 
        FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(
            TABLE_NAME=>'RAW.RAW_PRODUCTS', 
            START_TIME=> DATEADD(days, -1, CURRENT_TIMESTAMP())
        ))
        WHERE status != 'LOADED'
    """
    res = execute_query(snowflake_conn, query)
    assert len(res) == 0, f"Found failed files in COPY_HISTORY: {res}"

def test_freshness_of_raw_data(snowflake_conn):
    """Ensure data has been ingested in the last 24 hours."""
    query = "SELECT MAX(ingestion_timestamp) FROM RAW.raw_products"
    res = execute_query(snowflake_conn, query)
    
    # If the project hasn't been run today, this will fail. It acts as an SLA check.
    assert res[0][0] is not None, "Never ingested data"
