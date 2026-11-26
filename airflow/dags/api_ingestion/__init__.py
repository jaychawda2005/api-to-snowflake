"""
AWS Lambda — API Ingestion Package
===================================
Extracts data from a configurable REST API and lands raw JSON in Amazon S3.

Modules:
  - lambda_function : Lambda entry point (handler)
  - api_client      : HTTP client with retries and error handling
  - s3_writer       : S3 upload with partitioned key structure
  - config          : Environment variable configuration
"""
