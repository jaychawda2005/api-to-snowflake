import json
import logging
from pathlib import Path
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)

class JSONValidationError(Exception):
    """Raised when a file fails JSON validation."""
    pass

def validate_json_file(file_path: str) -> Tuple[bool, Dict[str, Any]]:
    """
    Validates that a local file contains valid JSON and returns the parsed object.
    
    This can be used to validate raw data files stored locally (e.g. mock S3 bucket)
    before processing them further or for integration testing.

    Args:
        file_path: The path to the local JSON file.

    Returns:
        A tuple of (is_valid: bool, parsed_data: dict)

    Raises:
        JSONValidationError: If the file does not exist or contains invalid JSON.
    """
    path = Path(file_path)
    
    if not path.exists():
        raise JSONValidationError(f"File not found: {file_path}")
        
    if not path.is_file():
        raise JSONValidationError(f"Path is not a file: {file_path}")

    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # For this pipeline, we expect the root to be a dictionary or list
            if not isinstance(data, (dict, list)):
                raise JSONValidationError(
                    f"Root element must be a dict or list, got {type(data).__name__}"
                )
                
            return True, data
            
    except json.JSONDecodeError as e:
        raise JSONValidationError(f"Invalid JSON format in {file_path}: {str(e)}")
    except UnicodeDecodeError as e:
        raise JSONValidationError(f"File is not valid UTF-8 encoded: {str(e)}")
    except Exception as e:
        raise JSONValidationError(f"Unexpected error validating {file_path}: {str(e)}")
