import json
import os
from unittest.mock import MagicMock, patch

import pytest
import requests

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../aws/lambda')))

from api_ingestion.api_client import (
    APIClient,
    APIHTTPError,
    APIResponseError,
    APITimeoutError,
    APIClientError,
)
from api_ingestion.config import ConfigError, get_config
from api_ingestion.s3_writer import S3WriteError, S3Writer
from api_ingestion.lambda_function import lambda_handler, _process_endpoint

# --- Config Tests ---

def test_get_config_success(monkeypatch):
    monkeypatch.setenv("S3_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("API_BASE_URL", "https://test.api")
    monkeypatch.setenv("API_ENDPOINTS", "ep1, ep2 ")
    
    config = get_config()
    
    assert config["s3_bucket"] == "test-bucket"
    assert config["api_base_url"] == "https://test.api"
    assert config["api_endpoints"] == ["ep1", "ep2"]

def test_get_config_missing_bucket(monkeypatch):
    monkeypatch.delenv("S3_BUCKET_NAME", raising=False)
    with pytest.raises(ConfigError):
        get_config()

# --- API Client Tests ---

@patch("requests.Session.get")
def test_api_client_success(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"products": [{"id": 1}], "total": 1}
    mock_get.return_value = mock_response

    client = APIClient("https://dummyjson.com")
    data = client.fetch_all("products")

    assert data["products"] == [{"id": 1}]
    assert data["total"] == 1

@patch("requests.Session.get")
def test_api_client_http_error(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"
    mock_get.return_value = mock_response

    client = APIClient("https://dummyjson.com")
    with pytest.raises(APIHTTPError) as exc_info:
        client.fetch_all("products")
    
    assert exc_info.value.status_code == 500

@patch("requests.Session.get")
def test_api_client_timeout(mock_get):
    mock_get.side_effect = requests.Timeout("Timeout")

    client = APIClient("https://dummyjson.com")
    with pytest.raises(APITimeoutError):
        client.fetch_all("products")

@patch("requests.Session.get")
def test_api_client_malformed_response(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.side_effect = json.JSONDecodeError("Expecting value", "", 0)
    mock_get.return_value = mock_response

    client = APIClient("https://dummyjson.com")
    with pytest.raises(APIResponseError):
        client.fetch_all("products")

# --- S3 Writer Tests ---

def test_s3_writer_build_key():
    writer = S3Writer("test-bucket", "raw")
    key = writer.build_s3_key("products", "exec-123", "2024-01-01T12:00:00Z")
    assert key == "raw/products/year=2024/month=01/day=01/products_exec-123.json"

def test_s3_writer_upload_success():
    mock_s3 = MagicMock()
    writer = S3Writer("test-bucket", "raw", s3_client=mock_s3)
    
    key = writer.upload("products", {"data": "test"}, "exec-123", "2024-01-01T12:00:00Z")
    
    assert key == "raw/products/year=2024/month=01/day=01/products_exec-123.json"
    mock_s3.put_object.assert_called_once()

def test_s3_writer_upload_failure():
    mock_s3 = MagicMock()
    from botocore.exceptions import ClientError
    mock_s3.put_object.side_effect = ClientError({"Error": {"Code": "500", "Message": "Error"}}, "put_object")
    writer = S3Writer("test-bucket", "raw", s3_client=mock_s3)
    
    with pytest.raises(S3WriteError):
        writer.upload("products", {"data": "test"}, "exec-123", "2024-01-01T12:00:00Z")

# --- Lambda Handler Tests ---

@patch("api_ingestion.lambda_function.get_config")
@patch("api_ingestion.lambda_function.APIClient")
@patch("api_ingestion.lambda_function.S3Writer")
def test_lambda_handler_success(mock_s3_writer, mock_api_client, mock_get_config):
    mock_get_config.return_value = {
        "api_base_url": "https://dummy",
        "api_endpoints": ["ep1"],
        "api_timeout": 30,
        "s3_bucket": "bkt",
        "s3_prefix": "raw"
    }
    
    mock_api = MagicMock()
    mock_api.fetch_all.return_value = {"ep1": [], "total": 0}
    mock_api_client.return_value = mock_api
    
    mock_s3 = MagicMock()
    mock_s3.upload.return_value = "raw/ep1.json"
    mock_s3_writer.return_value = mock_s3
    
    mock_context = MagicMock()
    mock_context.aws_request_id = "test-req-id"
    result = lambda_handler({}, mock_context)
    
    assert result["successful"] == 1
    assert result["failed"] == 0

@patch("api_ingestion.lambda_function.get_config")
@patch("api_ingestion.lambda_function.APIClient")
@patch("api_ingestion.lambda_function.S3Writer")
def test_lambda_handler_all_fail(mock_s3_writer, mock_api_client, mock_get_config):
    mock_get_config.return_value = {
        "api_base_url": "https://dummy",
        "api_endpoints": ["ep1"],
        "api_timeout": 30,
        "s3_bucket": "bkt",
        "s3_prefix": "raw"
    }
    
    mock_api = MagicMock()
    mock_api.fetch_all.side_effect = APIClientError("API failed")
    mock_api_client.return_value = mock_api
    
    mock_context = MagicMock()
    mock_context.aws_request_id = "test-req-id"
    with pytest.raises(RuntimeError):
        lambda_handler({}, mock_context)
