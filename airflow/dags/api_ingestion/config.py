"""
Configuration module for the API Ingestion Lambda.

All configuration is read from environment variables.
No credentials or secrets are stored in code.
"""

import os
import logging

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """Raised when a required configuration value is missing."""
    pass


def get_config() -> dict:
    """
    Read and validate all configuration from environment variables.

    Required:
        S3_BUCKET_NAME  — target S3 bucket for raw JSON files.

    Optional (with defaults):
        API_BASE_URL    — base URL of the source REST API.
        API_ENDPOINTS   — comma-separated list of endpoint paths to ingest.
        API_TIMEOUT     — HTTP request timeout in seconds.
        S3_RAW_PREFIX   — root prefix inside the S3 bucket.

    Returns:
        dict with validated config values.

    Raises:
        ConfigError if a required variable is missing.
    """
    s3_bucket = os.environ.get("S3_BUCKET_NAME")
    if not s3_bucket:
        raise ConfigError(
            "S3_BUCKET_NAME environment variable is required but not set."
        )

    config = {
        "api_base_url": os.environ.get("API_BASE_URL", "https://dummyjson.com"),
        "api_endpoints": [
            ep.strip()
            for ep in os.environ.get("API_ENDPOINTS", "products,users,carts").split(",")
            if ep.strip()
        ],
        "api_timeout": int(os.environ.get("API_TIMEOUT", "30")),
        "s3_bucket": s3_bucket,
        "s3_prefix": os.environ.get("S3_RAW_PREFIX", "raw"),
    }

    logger.info(
        "Configuration loaded: api_base_url=%s, endpoints=%s, s3_bucket=%s, s3_prefix=%s",
        config["api_base_url"],
        config["api_endpoints"],
        config["s3_bucket"],
        config["s3_prefix"],
    )

    return config
