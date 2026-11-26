import os
import tempfile
import pytest
from pathlib import Path
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from aws.s3.validator import validate_json_file, JSONValidationError

def test_validate_json_file_success():
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".json") as f:
        f.write('{"data": {"products": [{"id": 1}]}, "_metadata": {"timestamp": "2024"}}')
        temp_path = f.name
        
    try:
        is_valid, data = validate_json_file(temp_path)
        assert is_valid is True
        assert "data" in data
        assert data["data"]["products"][0]["id"] == 1
    finally:
        os.remove(temp_path)

def test_validate_json_file_list_success():
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".json") as f:
        f.write('[{"id": 1}, {"id": 2}]')
        temp_path = f.name
        
    try:
        is_valid, data = validate_json_file(temp_path)
        assert is_valid is True
        assert isinstance(data, list)
        assert len(data) == 2
    finally:
        os.remove(temp_path)

def test_validate_json_file_invalid_json():
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".json") as f:
        f.write('{"data": {"products": [{"id": 1}]}') # Missing closing brace
        temp_path = f.name
        
    try:
        with pytest.raises(JSONValidationError, match="Invalid JSON format"):
            validate_json_file(temp_path)
    finally:
        os.remove(temp_path)

def test_validate_json_file_invalid_root_element():
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".json") as f:
        f.write('"just a string"') 
        temp_path = f.name
        
    try:
        with pytest.raises(JSONValidationError, match="Root element must be a dict or list"):
            validate_json_file(temp_path)
    finally:
        os.remove(temp_path)

def test_validate_json_file_not_found():
    with pytest.raises(JSONValidationError, match="File not found"):
        validate_json_file("non_existent_file.json")
