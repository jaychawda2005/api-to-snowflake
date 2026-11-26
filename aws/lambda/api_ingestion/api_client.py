"""
API Client module for the API Ingestion Lambda.

Handles HTTP requests to the source REST API with:
  - Configurable timeout
  - Automatic retries with exponential backoff (for transient errors)
  - Structured error classification (HTTP errors vs. malformed responses)
  - Pagination support (skip/limit pattern)
"""

import json
import logging

import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom exceptions — allow callers to distinguish failure modes
# ---------------------------------------------------------------------------

class APIClientError(Exception):
    """Base exception for all API client errors."""
    pass


class APIHTTPError(APIClientError):
    """The API returned a non-2xx HTTP status code."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"HTTP {status_code}: {body[:500]}")


class APITimeoutError(APIClientError):
    """The API request timed out."""
    pass


class APIConnectionError(APIClientError):
    """Could not connect to the API (DNS, network, etc.)."""
    pass


class APIResponseError(APIClientError):
    """The API returned a response that could not be parsed as valid JSON."""
    pass


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class APIClient:
    """
    HTTP client for fetching data from a REST API.

    Parameters:
        base_url (str): Root URL of the API (e.g. ``https://dummyjson.com``).
        timeout  (int): Per-request timeout in seconds. Default ``30``.
    """

    # Retry configuration
    MAX_RETRIES = 3
    BACKOFF_MIN = 2       # seconds
    BACKOFF_MAX = 10      # seconds
    BACKOFF_MULTIPLIER = 1

    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        # Set a descriptive User-Agent
        self.session.headers.update({
            "User-Agent": "api-to-snowflake-lambda/1.0",
            "Accept": "application/json",
        })

    # ------------------------------------------------------------------
    # Low-level request with retries on transient failures
    # ------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((APITimeoutError, APIConnectionError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    def _make_request(self, url: str, params: dict | None = None) -> dict:
        """
        Execute a single GET request with retry logic.

        Retries on:
          - APITimeoutError  (requests.Timeout)
          - APIConnectionError (requests.ConnectionError)

        Does NOT retry on:
          - APIHTTPError (4xx/5xx) — these are deterministic
          - APIResponseError (malformed JSON) — retrying won't help

        Returns:
            Parsed JSON response as a dict.
        """
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
        except requests.Timeout as exc:
            raise APITimeoutError(
                f"Request timed out after {self.timeout}s: {url}"
            ) from exc
        except requests.ConnectionError as exc:
            raise APIConnectionError(
                f"Connection failed: {url} — {exc}"
            ) from exc

        # Check for HTTP errors
        if response.status_code != 200:
            raise APIHTTPError(response.status_code, response.text)

        # Parse JSON
        try:
            data = response.json()
        except (json.JSONDecodeError, ValueError) as exc:
            raise APIResponseError(
                f"Invalid JSON in response from {url}: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise APIResponseError(
                f"Expected JSON object (dict), got {type(data).__name__}"
            )

        return data

    # ------------------------------------------------------------------
    # High-level fetch: full extract or paginated
    # ------------------------------------------------------------------

    def fetch_all(self, endpoint: str, page_size: int = 50) -> dict:
        """
        Fetch all records from an API endpoint.

        Strategy:
          1. First, try ``?limit=0`` (DummyJSON returns all records).
          2. If that returns an empty data key, fall back to paginated
             fetching with ``skip`` / ``limit``.

        Parameters:
            endpoint  (str): API path relative to base_url (e.g. ``"products"``).
            page_size (int): Records per page for paginated fallback.

        Returns:
            dict: The full API response containing all records.
        """
        url = f"{self.base_url}/{endpoint.strip('/')}"

        logger.info(
            "Fetching endpoint: %s (strategy=full_extract)", url
        )

        # --- Attempt 1: full extract with limit=0 ---
        data = self._make_request(url, params={"limit": 0})

        # Validate we got records
        record_key = self._find_record_key(data, endpoint)
        records = data.get(record_key, [])

        if records:
            logger.info(
                "Full extract succeeded: endpoint=%s, records=%d, total=%s",
                endpoint,
                len(records),
                data.get("total", "N/A"),
            )
            return data

        # --- Attempt 2: paginated fallback ---
        logger.info(
            "Full extract returned 0 records, falling back to pagination "
            "(page_size=%d)",
            page_size,
        )
        return self._fetch_paginated(url, endpoint, record_key, page_size)

    def _fetch_paginated(
        self, url: str, endpoint: str, record_key: str, page_size: int
    ) -> dict:
        """Fetch all records using skip/limit pagination."""
        all_records = []
        skip = 0

        while True:
            data = self._make_request(
                url, params={"limit": page_size, "skip": skip}
            )

            records = data.get(record_key, [])
            all_records.extend(records)

            total = data.get("total", 0)
            skip += page_size

            logger.info(
                "Paginated fetch: endpoint=%s, fetched=%d, total_so_far=%d, "
                "api_total=%s",
                endpoint,
                len(records),
                len(all_records),
                total,
            )

            if not records or skip >= total:
                break

        # Reconstruct the response in the same shape as the full extract
        result = dict(data)  # Copy last page metadata
        result[record_key] = all_records
        result["total"] = len(all_records)
        result["skip"] = 0
        result["limit"] = len(all_records)

        return result

    @staticmethod
    def _find_record_key(data: dict, endpoint: str) -> str:
        """
        Determine the key that holds the array of records.

        DummyJSON uses the endpoint name as the key:
          /products → {"products": [...]}
          /users    → {"users": [...]}
          /carts    → {"carts": [...]}

        Falls back to the endpoint name if not found.
        """
        # Check for the endpoint name directly
        if endpoint in data and isinstance(data[endpoint], list):
            return endpoint

        # Check for common patterns
        for key, value in data.items():
            if isinstance(value, list) and key not in ("errors",):
                return key

        return endpoint
