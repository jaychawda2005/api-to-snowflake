"""
Compatibility shim — points to lambda_function.lambda_handler.

AWS Lambda uses ``lambda_function.lambda_handler`` as the default entry point.
This file exists so that any references to ``handler.handler`` still work.
"""

from lambda_function import lambda_handler  # noqa: F401

handler = lambda_handler
