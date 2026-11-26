import os
import logging
import snowflake.connector
import streamlit as st

logger = logging.getLogger(__name__)

def _get_credential(key: str, default: str | None = None) -> str | None:
    """Read a credential from environment variables or Streamlit secrets."""
    val = os.environ.get(key)
    if val:
        return val
    try:
        if key in st.secrets:
            return st.secrets[key]
        if "snowflake" in st.secrets and key.lower() in st.secrets["snowflake"]:
            return st.secrets["snowflake"][key.lower()]
    except Exception:
        pass
    return default


@st.cache_resource
def get_snowflake_connection():
    """
    Establish a secure connection to Snowflake using environment variables
    or Streamlit secrets. Returns None if credentials are not configured or
    connection fails so the app can fall back to Demo Mode.
    """
    try:
        account = _get_credential("SNOWFLAKE_ACCOUNT")
        user = _get_credential("SNOWFLAKE_USER")
        password = _get_credential("SNOWFLAKE_PASSWORD")
        role = _get_credential("SNOWFLAKE_ROLE", "TRANSFORMER")
        warehouse = _get_credential("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH")
        database = _get_credential("SNOWFLAKE_DATABASE", "DATA_ENGINEERING_DB")
        schema = _get_credential("SNOWFLAKE_SCHEMA", "ANALYTICS")

        if not all([account, user, password]):
            logger.info("Snowflake credentials not configured; Demo Mode available.")
            return None

        conn = snowflake.connector.connect(
            user=user,
            password=password,
            account=account,
            role=role,
            warehouse=warehouse,
            database=database,
            schema=schema
        )
        return conn

    except Exception as e:
        logger.warning(f"Failed to connect to Snowflake: {e}")
        return None


@st.cache_data(ttl=600)
def fetch_data(query: str):
    """
    Executes a SQL query and returns the results as a pandas DataFrame.
    Returns None if Snowflake is unavailable.
    """
    try:
        conn = get_snowflake_connection()
        if conn is None:
            return None
        cur = conn.cursor()
        cur.execute(query)
        df = cur.fetch_pandas_all()
        
        # Convert all column names to lowercase for easier pandas handling
        df.columns = [col.lower() for col in df.columns]
        return df

    except snowflake.connector.errors.ProgrammingError as e:
        logger.error(f"SQL Error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected Error: {e}")
        return None
