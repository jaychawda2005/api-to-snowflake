"""
AWS Lambda Handler — API-to-S3 Ingestion
==========================================

Entry point for the AWS Lambda function that:
  1. Reads configuration from environment variables.
  2. Fetches data from one or more REST API endpoints.
  3. Enriches each response with ingestion metadata.
  4. Writes raw JSON files to Amazon S3.

Invocation:
  - Scheduled via EventBridge (daily) or triggered by Airflow.
  - The ``event`` dict can optionally override which endpoints to fetch.

Environment variables:
  - API_BASE_URL   — root URL of the source API (default: https://dummyjson.com)
  - API_ENDPOINTS  — comma-separated endpoint paths (default: products,users,carts)
  - API_TIMEOUT    — HTTP timeout in seconds (default: 30)
  - S3_BUCKET_NAME — target S3 bucket (required)
  - S3_RAW_PREFIX  — S3 key prefix (default: raw)
"""

import json
import logging
import uuid
from datetime import datetime, timezone

try:
    from config import get_config, ConfigError
    from api_client import APIClient, APIClientError
    from s3_writer import S3Writer, S3WriteError
except ImportError:
    from api_ingestion.config import get_config, ConfigError
    from api_ingestion.api_client import APIClient, APIClientError
    from api_ingestion.s3_writer import S3Writer, S3WriteError

# ---------------------------------------------------------------------------
# Logging — Lambda sends stdout/stderr to CloudWatch automatically.
# We configure structured JSON logging for easy parsing.
# ---------------------------------------------------------------------------

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Suppress noisy third-party loggers
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("botocore").setLevel(logging.WARNING)


def lambda_handler(event: dict, context) -> dict:
    """
    Main Lambda entry point.

    Parameters:
        event (dict): Lambda event payload. Optional keys:
            - ``endpoints`` (list[str]): Override which endpoints to fetch.
            - ``execution_id`` (str): Override the execution ID (for idempotent reruns).
        context: AWS Lambda context object (provides request_id, etc.).

    Returns:
        dict: Ingestion summary with per-endpoint results and errors.

    Raises:
        RuntimeError: If ALL endpoints fail (partial success is allowed).
    """
    # ------------------------------------------------------------------
    # 1. Generate execution metadata
    # ------------------------------------------------------------------
    execution_id = event.get("execution_id", str(uuid.uuid4()))
    ingestion_ts = datetime.now(timezone.utc).isoformat()
    request_id = getattr(context, "aws_request_id", "local")

    logger.info(json.dumps({
        "event": "ingestion_started",
        "execution_id": execution_id,
        "request_id": request_id,
        "ingestion_timestamp": ingestion_ts,
    }))

    # ------------------------------------------------------------------
    # 2. Load configuration
    # ------------------------------------------------------------------
    try:
        config = get_config()
    except ConfigError as exc:
        logger.error(json.dumps({
            "event": "config_error",
            "error": str(exc),
        }))
        raise

    # Allow the event to override which endpoints to fetch
    endpoints = event.get("endpoints", config["api_endpoints"])

    logger.info(json.dumps({
        "event": "config_loaded",
        "api_base_url": config["api_base_url"],
        "endpoints": endpoints,
        "s3_bucket": config["s3_bucket"],
        "s3_prefix": config["s3_prefix"],
    }))

    # ------------------------------------------------------------------
    # 3. Initialize clients
    # ------------------------------------------------------------------
    api_client = APIClient(
        base_url=config["api_base_url"],
        timeout=config["api_timeout"],
    )
    s3_writer = S3Writer(
        bucket=config["s3_bucket"],
        prefix=config["s3_prefix"],
    )

    # ------------------------------------------------------------------
    # 4. Fetch each endpoint and upload to S3
    # ------------------------------------------------------------------
    results = []
    errors = []

    for endpoint in endpoints:
        try:
            result = _process_endpoint(
                api_client=api_client,
                s3_writer=s3_writer,
                endpoint=endpoint,
                execution_id=execution_id,
                ingestion_ts=ingestion_ts,
                api_base_url=config["api_base_url"],
            )
            results.append(result)

        except (APIClientError, S3WriteError) as exc:
            error_detail = {
                "endpoint": endpoint,
                "status": "error",
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }
            errors.append(error_detail)
            logger.error(json.dumps({
                "event": "endpoint_failed",
                "execution_id": execution_id,
                **error_detail,
            }))

    # ------------------------------------------------------------------
    # 5. Build summary
    # ------------------------------------------------------------------
    summary = {
        "execution_id": execution_id,
        "ingestion_timestamp": ingestion_ts,
        "total_endpoints": len(endpoints),
        "successful": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors,
    }

    logger.info(json.dumps({
        "event": "ingestion_completed",
        "execution_id": execution_id,
        "successful": len(results),
        "failed": len(errors),
    }))

    # Fail the Lambda only if ALL endpoints failed
    if errors and not results:
        raise RuntimeError(
            f"All {len(errors)} endpoints failed. "
            f"First error: {errors[0]['error_message']}"
        )

    return summary


def _process_endpoint(
    api_client: APIClient,
    s3_writer: S3Writer,
    endpoint: str,
    execution_id: str,
    ingestion_ts: str,
    api_base_url: str,
) -> dict:
    """
    Fetch one API endpoint and upload the enriched response to S3.

    Returns:
        dict: Result summary for this endpoint.
    """
    logger.info(json.dumps({
        "event": "endpoint_started",
        "endpoint": endpoint,
        "execution_id": execution_id,
    }))

    # Fetch data
    response_data = api_client.fetch_all(endpoint)

    # Determine record count from the response
    record_count = response_data.get("total", 0)

    # Enrich with ingestion metadata (kept at the top level,
    # separate from the raw data so the original response is untouched)
    enriched_payload = {
        "_metadata": {
            "ingestion_timestamp": ingestion_ts,
            "execution_id": execution_id,
            "source_api": api_base_url,
            "endpoint": endpoint,
            "record_count": record_count,
        },
        "data": response_data,
    }

    # Upload to S3
    s3_key = s3_writer.upload(
        entity_name=endpoint,
        data=enriched_payload,
        execution_id=execution_id,
        ingestion_ts=ingestion_ts,
    )

    result = {
        "endpoint": endpoint,
        "status": "success",
        "s3_key": s3_key,
        "record_count": record_count,
    }

    logger.info(json.dumps({
        "event": "endpoint_completed",
        "execution_id": execution_id,
        **result,
    }))

    return result
