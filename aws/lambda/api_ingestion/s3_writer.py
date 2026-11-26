"""
S3 Writer module for the API Ingestion Lambda.

Handles uploading raw JSON data to Amazon S3 with:
  - Hive-style partitioned paths (year=YYYY/month=MM/day=DD)
  - Execution-ID-based filenames for idempotency
  - Content-type metadata
"""

import json
import logging
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class S3WriteError(Exception):
    """Raised when writing to S3 fails."""
    pass


class S3Writer:
    """
    Writes JSON data to S3 with a structured, partitioned key layout.

    Key pattern::

        {prefix}/{entity}/year=YYYY/month=MM/day=DD/{entity}_{execution_id}.json

    Parameters:
        bucket (str): S3 bucket name.
        prefix (str): Root prefix inside the bucket (e.g. ``"raw"``).
        s3_client:     Optional pre-configured boto3 S3 client (for testing).
    """

    def __init__(self, bucket: str, prefix: str = "raw", s3_client=None):
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.s3_client = s3_client or boto3.client("s3")

    def build_s3_key(
        self,
        entity_name: str,
        execution_id: str,
        ingestion_ts: str,
    ) -> str:
        """
        Generate a deterministic, partitioned S3 key.

        Using the execution_id in the filename ensures idempotency:
        re-running the same Lambda invocation produces the same key,
        overwriting the previous file rather than creating duplicates.

        Parameters:
            entity_name  (str): API entity (e.g. ``"products"``).
            execution_id (str): Unique execution identifier (UUID).
            ingestion_ts (str): ISO-8601 ingestion timestamp.

        Returns:
            str: Full S3 object key.
        """
        try:
            dt = datetime.fromisoformat(ingestion_ts.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            dt = datetime.now(timezone.utc)

        key = (
            f"{self.prefix}/"
            f"{entity_name}/"
            f"year={dt.year}/"
            f"month={dt.month:02d}/"
            f"day={dt.day:02d}/"
            f"{entity_name}_{execution_id}.json"
        )
        return key

    def upload(
        self,
        entity_name: str,
        data: dict,
        execution_id: str,
        ingestion_ts: str,
    ) -> str:
        """
        Serialize data as JSON and upload to S3.

        Parameters:
            entity_name  (str): API entity name.
            data         (dict): The enriched API response to store.
            execution_id (str): Unique execution identifier.
            ingestion_ts (str): ISO-8601 ingestion timestamp.

        Returns:
            str: The S3 key where the object was written.

        Raises:
            S3WriteError: If the upload fails.
        """
        s3_key = self.build_s3_key(entity_name, execution_id, ingestion_ts)

        json_bytes = json.dumps(data, ensure_ascii=False, default=str).encode(
            "utf-8"
        )

        logger.info(
            "Uploading to S3: bucket=%s, key=%s, size_bytes=%d",
            self.bucket,
            s3_key,
            len(json_bytes),
        )

        try:
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=s3_key,
                Body=json_bytes,
                ContentType="application/json",
                Metadata={
                    "execution-id": execution_id,
                    "entity": entity_name,
                    "ingestion-timestamp": ingestion_ts,
                },
            )
        except ClientError as exc:
            raise S3WriteError(
                f"Failed to upload to s3://{self.bucket}/{s3_key}: {exc}"
            ) from exc

        logger.info("Upload successful: s3://%s/%s", self.bucket, s3_key)
        return s3_key
