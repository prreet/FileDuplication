from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


if load_dotenv is not None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _csv_to_list(raw_value: str) -> list[str]:
    return [item.strip() for item in raw_value.split(",") if item.strip()]


class Settings:
    def __init__(self, **overrides: object) -> None:
        self.backend_root = Path(__file__).resolve().parents[1]
        self.app_name = str(
            overrides.get(
                "app_name",
                os.getenv(
                    "APP_NAME",
                    "Cloud Based Improved File Handling and Duplication Removal Using MD5",
                ),
            )
        )
        self.api_prefix = str(overrides.get("api_prefix", os.getenv("API_PREFIX", "/api")))
        self.storage_backend = str(
            overrides.get("storage_backend", os.getenv("STORAGE_BACKEND", "aws"))
        ).lower()
        if self.storage_backend != "aws":
            raise ValueError("This project supports AWS services only. Set STORAGE_BACKEND=aws.")
        self.aws_region = str(overrides.get("aws_region", os.getenv("AWS_REGION", "ap-south-1")))
        self.s3_bucket_name = str(
            overrides.get("s3_bucket_name", os.getenv("S3_BUCKET_NAME", "ccsmini-file-bucket"))
        )
        self.dynamodb_table_name = str(
            overrides.get(
                "dynamodb_table_name",
                os.getenv("DYNAMODB_TABLE_NAME", "ccsmini-file-metadata"),
            )
        )
        self.dynamodb_md5_index_name = str(
            overrides.get(
                "dynamodb_md5_index_name",
                os.getenv("DYNAMODB_MD5_INDEX_NAME", "md5_hash-index"),
            )
        )
        self.file_owner_index_name = str(
            overrides.get(
                "file_owner_index_name",
                os.getenv("FILE_OWNER_INDEX_NAME", "owner_user_id-upload_time-index"),
            )
        )
        self.users_table_name = str(
            overrides.get("users_table_name", os.getenv("USERS_TABLE_NAME", "ccsmini-users"))
        )
        self.max_file_size_mb = int(
            overrides.get("max_file_size_mb", os.getenv("MAX_FILE_SIZE_MB", "10"))
        )
        self.allowed_mime_types = str(
            overrides.get("allowed_mime_types", os.getenv("ALLOWED_MIME_TYPES", ""))
        )
        self.cors_origins = str(
            overrides.get(
                "cors_origins",
                os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"),
            )
        )
        self.presigned_url_expiry_seconds = int(
            overrides.get(
                "presigned_url_expiry_seconds",
                os.getenv("PRESIGNED_URL_EXPIRY_SECONDS", "3600"),
            )
        )
        self.jwt_secret_key = str(
            overrides.get("jwt_secret_key", os.getenv("JWT_SECRET_KEY", "change-this-before-deployment"))
        )
        self.access_token_expire_minutes = int(
            overrides.get(
                "access_token_expire_minutes",
                os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"),
            )
        )

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def allowed_mime_type_list(self) -> list[str]:
        return _csv_to_list(self.allowed_mime_types)

    @property
    def cors_origin_list(self) -> list[str]:
        return _csv_to_list(self.cors_origins)

@lru_cache
def get_settings() -> Settings:
    return Settings()
