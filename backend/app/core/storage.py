"""Typed wrapper around boto3 for S3-compatible object storage (MinIO
locally, any S3-compatible provider in production — boto3 needs only a
different `endpoint_url`/credentials, no code change).
"""

import io
from functools import lru_cache

import boto3
from botocore.client import Config
from PIL import Image

from app.core.config import Settings, get_settings


def strip_exif(image_bytes: bytes) -> bytes:
    """Re-saves the image without its EXIF chunk — strips GPS/location
    and other metadata before any upload. Applied unconditionally to
    both kundali screenshots and palm photos, not just the latter,
    since it costs nothing and there's no upside to keeping it."""
    image = Image.open(io.BytesIO(image_bytes))
    # frombytes() builds a fresh Image with no `info` dict entries (that's
    # where EXIF metadata lives) — unlike getdata()/putdata() (deprecated
    # in Pillow 14), this isn't on a deprecation path.
    clean = Image.frombytes(image.mode, image.size, image.tobytes())
    buffer = io.BytesIO()
    clean.save(buffer, format=image.format or "JPEG")
    return buffer.getvalue()


@lru_cache
def _client():
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.core.s3_endpoint_url,
        aws_access_key_id=settings.core.s3_access_key,
        aws_secret_access_key=settings.core.s3_secret_key,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


class ObjectStorageClient:
    def __init__(self, settings: Settings):
        self._client = _client()
        self._bucket = settings.core.s3_bucket
        self._retention_days = settings.core.image_retention_days

    def upload(self, key: str, data: bytes, content_type: str) -> None:
        self._client.put_object(Bucket=self._bucket, Key=key, Body=data, ContentType=content_type)

    def download(self, key: str) -> bytes:
        response = self._client.get_object(Bucket=self._bucket, Key=key)
        return response["Body"].read()

    def delete(self, key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=key)

    def delete_by_prefix(self, prefix: str) -> None:
        """Immediate hard-delete of every object under `prefix` — used by
        DPDP self-serve deletion, which doesn't wait on the 14-day
        lifecycle rule (`ensure_bucket_and_lifecycle`'s expiry is only the
        default ceiling for uploads nobody explicitly asks to remove)."""
        paginator = self._client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self._bucket, Prefix=prefix):
            keys = [{"Key": obj["Key"]} for obj in page.get("Contents", [])]
            if keys:
                self._client.delete_objects(Bucket=self._bucket, Delete={"Objects": keys})

    def ensure_bucket_and_lifecycle(self) -> None:
        """Idempotent — safe to call on every app startup. Creates the
        bucket if missing, sets the retention-window expiry rule
        (PROJECT.md's "clear deletion flow" for biometric-adjacent
        data), enforced by the object store itself rather than an
        application-level cleanup job that could silently stop running.
        """
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except self._client.exceptions.ClientError:
            self._client.create_bucket(Bucket=self._bucket)

        self._client.put_bucket_lifecycle_configuration(
            Bucket=self._bucket,
            LifecycleConfiguration={
                "Rules": [
                    {
                        "ID": "expire-uploads",
                        "Filter": {"Prefix": ""},
                        "Status": "Enabled",
                        "Expiration": {"Days": self._retention_days},
                    }
                ]
            },
        )


def get_object_storage_client() -> ObjectStorageClient:
    return ObjectStorageClient(get_settings())
