from __future__ import annotations

from pathlib import Path

from app.config import Settings
from app.models.schemas import FileRecord, UserPublic
from app.services.file_service import FileService


class InMemoryMetadataRepository:
    def __init__(self) -> None:
        self.records: list[FileRecord] = []

    def save(self, record: FileRecord) -> FileRecord:
        self.records = [existing for existing in self.records if existing.file_id != record.file_id]
        self.records.append(record)
        return record

    def get(self, file_id: str) -> FileRecord | None:
        return next((record for record in self.records if record.file_id == file_id), None)

    def list_all(self) -> list[FileRecord]:
        return sorted(self.records, key=lambda item: item.upload_time, reverse=True)

    def list_for_user(self, user_id: str) -> list[FileRecord]:
        return sorted(
            [record for record in self.records if record.owner_user_id == user_id],
            key=lambda item: item.upload_time,
            reverse=True,
        )

    def find_by_md5(self, md5_hash: str) -> list[FileRecord]:
        return sorted(
            [record for record in self.records if record.md5_hash == md5_hash],
            key=lambda item: item.upload_time,
        )

    def delete(self, file_id: str) -> None:
        self.records = [record for record in self.records if record.file_id != file_id]


class InMemoryStorageService:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save_object(self, object_key: str, content: bytes, content_type: str) -> None:
        destination = self.root / object_key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)

    def delete_object(self, object_key: str) -> None:
        destination = self.root / object_key
        if destination.exists():
            destination.unlink()

    def get_download_target(self, object_key: str, filename: str):
        raise NotImplementedError


def build_user(email: str) -> UserPublic:
    return UserPublic(
        user_id=f"user-{email}",
        email=email,
        created_at="2026-01-01T00:00:00+00:00",
    )


def build_service(tmp_path: Path) -> FileService:
    settings = Settings(
        storage_backend="aws",
        max_file_size_mb=2,
    )
    repository = InMemoryMetadataRepository()
    storage = InMemoryStorageService(tmp_path / "files")
    return FileService(repository, storage, settings)


def test_process_upload_marks_duplicates_without_reuploading(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    current_user = build_user("owner@example.com")

    unique_result = service.process_upload(
        "notes.txt",
        b"cloud-mini-project",
        "text/plain",
        current_user,
    )
    duplicate_result = service.process_upload(
        "notes-copy.txt",
        b"cloud-mini-project",
        "text/plain",
        current_user,
    )

    stored_path = tmp_path / "files" / unique_result.file.s3_key

    assert unique_result.file.upload_status == "unique"
    assert duplicate_result.file.upload_status == "duplicate"
    assert duplicate_result.duplicate_detected is True
    assert duplicate_result.existing_file is not None
    assert duplicate_result.existing_file.file_id == unique_result.file.file_id
    assert duplicate_result.file.s3_key == unique_result.file.s3_key
    assert stored_path.exists()
    assert service.get_stats(current_user).duplicates_prevented == 1


def test_delete_only_removes_storage_when_last_reference_is_deleted(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    current_user = build_user("owner@example.com")

    unique_result = service.process_upload("diagram.png", b"same-bytes", "image/png", current_user)
    duplicate_result = service.process_upload(
        "diagram-2.png",
        b"same-bytes",
        "image/png",
        current_user,
    )
    stored_path = tmp_path / "files" / unique_result.file.s3_key

    _, first_delete_removed_storage = service.delete_file(unique_result.file.file_id, current_user)
    assert first_delete_removed_storage is False
    assert stored_path.exists()

    _, second_delete_removed_storage = service.delete_file(
        duplicate_result.file.file_id,
        current_user,
    )
    assert second_delete_removed_storage is True
    assert not stored_path.exists()


def test_duplicate_is_private_but_storage_is_reused_across_users(tmp_path: Path) -> None:
    service = build_service(tmp_path)
    first_user = build_user("first@example.com")
    second_user = build_user("second@example.com")

    unique_result = service.process_upload("report.pdf", b"same-file", "application/pdf", first_user)
    duplicate_result = service.process_upload(
        "report-copy.pdf",
        b"same-file",
        "application/pdf",
        second_user,
    )

    assert duplicate_result.file.upload_status == "duplicate"
    assert duplicate_result.file.s3_key == unique_result.file.s3_key
    assert duplicate_result.existing_file is None
    assert len(service.list_files(first_user)) == 1
    assert len(service.list_files(second_user)) == 1
