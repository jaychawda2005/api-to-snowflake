"""
PyTest Configuration — API-to-Snowflake Pipeline
=================================================
Shared fixtures for unit, integration, and data quality tests.
"""

import pytest


@pytest.fixture
def sample_api_response():
    """
    Fixture providing a sample API response for unit tests.
    Will be populated with real API response structure in Phase 2.
    """
    return {
        "_placeholder": "Replace with actual API response sample after API selection."
    }


@pytest.fixture
def s3_key_prefix():
    """Fixture providing a standard S3 key prefix for test assertions."""
    return "raw/test_source/2024/01/01/"
