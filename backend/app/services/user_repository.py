from __future__ import annotations

from typing import Protocol

from app.config import Settings
from app.models.schemas import UserRecord


class UserRepository(Protocol):
    def save(self, user: UserRecord) -> UserRecord:
        ...

    def get_by_email(self, email: str) -> UserRecord | None:
        ...


class DynamoUserRepository:
    def __init__(self, settings: Settings) -> None:
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("boto3 is required for AWS storage mode.") from exc

        self.table = boto3.resource("dynamodb", region_name=settings.aws_region).Table(
            settings.users_table_name
        )

    def save(self, user: UserRecord) -> UserRecord:
        self.table.put_item(Item=user.model_dump())
        return user

    def get_by_email(self, email: str) -> UserRecord | None:
        normalized_email = email.strip().lower()
        response = self.table.get_item(Key={"email": normalized_email})
        item = response.get("Item")
        return UserRecord.model_validate(item) if item else None


def build_user_repository(settings: Settings) -> UserRepository:
    return DynamoUserRepository(settings)
