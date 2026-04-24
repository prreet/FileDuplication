from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.config import Settings


@dataclass
class DownloadTarget:
    kind: str
    location: str


class StorageService(Protocol):
    def save_object(self, object_key: str, content: bytes, content_type: str) -> None:
        ...

    def delete_object(self, object_key: str) -> None:
        ...

    def get_download_target(self, object_key: str, filename: str) -> DownloadTarget:
        ...


class S3StorageService:
    def __init__(self, settings: Settings) -> None:
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("boto3 is required for AWS storage mode.") from exc

        self.bucket_name = settings.s3_bucket_name
        self.s3_client = boto3.client("s3", region_name=settings.aws_region)
        self.presigned_url_expiry_seconds = settings.presigned_url_expiry_seconds

    def save_object(self, object_key: str, content: bytes, content_type: str) -> None:
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=object_key,
            Body=content,
            ContentType=content_type,
        )

    def delete_object(self, object_key: str) -> None:
        self.s3_client.delete_object(Bucket=self.bucket_name, Key=object_key)

    def get_download_target(self, object_key: str, filename: str) -> DownloadTarget:
        url = self.s3_client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": object_key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=self.presigned_url_expiry_seconds,
        )
        return DownloadTarget(kind="redirect", location=url)


def build_storage_service(settings: Settings) -> StorageService:
    return S3StorageService(settings)
