from __future__ import annotations

from decimal import Decimal
from typing import Protocol

from app.config import Settings
from app.models.schemas import FileRecord


class MetadataRepository(Protocol):
    def save(self, record: FileRecord) -> FileRecord:
        ...

    def get(self, file_id: str) -> FileRecord | None:
        ...

    def list_all(self) -> list[FileRecord]:
        ...

    def list_for_user(self, user_id: str) -> list[FileRecord]:
        ...

    def find_by_md5(self, md5_hash: str) -> list[FileRecord]:
        ...

    def delete(self, file_id: str) -> None:
        ...


class DynamoMetadataRepository:
    def __init__(self, settings: Settings) -> None:
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("boto3 is required for AWS storage mode.") from exc

        self.table = boto3.resource("dynamodb", region_name=settings.aws_region).Table(
            settings.dynamodb_table_name
        )
        self.md5_index_name = settings.dynamodb_md5_index_name
        self.owner_index_name = settings.file_owner_index_name
        from boto3.dynamodb.conditions import Key

        self.key_condition = Key

    def save(self, record: FileRecord) -> FileRecord:
        self.table.put_item(Item=record.model_dump())
        return record

    def get(self, file_id: str) -> FileRecord | None:
        response = self.table.get_item(Key={"file_id": file_id})
        item = response.get("Item")
        return self._deserialize(item) if item else None

    def list_all(self) -> list[FileRecord]:
        items: list[FileRecord] = []
        response = self.table.scan()
        items.extend(self._deserialize_many(response.get("Items", [])))
        while "LastEvaluatedKey" in response:
            response = self.table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
            items.extend(self._deserialize_many(response.get("Items", [])))
        return sorted(items, key=lambda item: item.upload_time, reverse=True)

    def list_for_user(self, user_id: str) -> list[FileRecord]:
        items: list[FileRecord] = []
        response = self.table.query(
            IndexName=self.owner_index_name,
            KeyConditionExpression=self.key_condition("owner_user_id").eq(user_id),
        )
        items.extend(self._deserialize_many(response.get("Items", [])))
        while "LastEvaluatedKey" in response:
            response = self.table.query(
                IndexName=self.owner_index_name,
                KeyConditionExpression=self.key_condition("owner_user_id").eq(user_id),
                ExclusiveStartKey=response["LastEvaluatedKey"],
            )
            items.extend(self._deserialize_many(response.get("Items", [])))
        return sorted(items, key=lambda item: item.upload_time, reverse=True)

    def find_by_md5(self, md5_hash: str) -> list[FileRecord]:
        response = self.table.query(
            IndexName=self.md5_index_name,
            KeyConditionExpression=self.key_condition("md5_hash").eq(md5_hash),
        )
        items = self._deserialize_many(response.get("Items", []))
        return sorted(items, key=lambda item: item.upload_time)

    def delete(self, file_id: str) -> None:
        self.table.delete_item(Key={"file_id": file_id})

    def _deserialize_many(self, items: list[dict]) -> list[FileRecord]:
        return [self._deserialize(item) for item in items]

    def _deserialize(self, item: dict) -> FileRecord:
        normalized: dict[str, object] = {}
        for key, value in item.items():
            if isinstance(value, Decimal):
                normalized[key] = int(value)
            else:
                normalized[key] = value
        return FileRecord.model_validate(normalized)


def build_metadata_repository(settings: Settings) -> MetadataRepository:
    return DynamoMetadataRepository(settings)
