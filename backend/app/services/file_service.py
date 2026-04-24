from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.config import Settings
from app.models.schemas import DashboardStats, FileRecord, FilterStatus, UploadResult, UserPublic
from app.services.hashing import compute_md5, sanitize_filename
from app.services.metadata import MetadataRepository
from app.services.storage import StorageService


class FileValidationError(Exception):
    pass


class FileMissingError(Exception):
    pass


class FileAccessError(Exception):
    pass


class FileService:
    def __init__(
        self,
        metadata_repository: MetadataRepository,
        storage_service: StorageService,
        settings: Settings,
    ) -> None:
        self.metadata_repository = metadata_repository
        self.storage_service = storage_service
        self.settings = settings

    def process_upload(
        self,
        filename: str | None,
        content: bytes,
        mime_type: str | None,
        current_user: UserPublic,
    ) -> UploadResult:
        normalized_filename = (filename or "").strip()
        normalized_mime_type = (mime_type or "application/octet-stream").strip()

        self._validate_upload(normalized_filename, content, normalized_mime_type)

        md5_hash = compute_md5(content)
        existing_records = self.metadata_repository.find_by_md5(md5_hash)
        canonical_record = existing_records[0] if existing_records else None

        if canonical_record:
            duplicate_record = self._build_record(
                current_user=current_user,
                filename=normalized_filename,
                file_size=len(content),
                mime_type=normalized_mime_type,
                md5_hash=md5_hash,
                s3_key=canonical_record.s3_key,
                upload_status="duplicate",
                duplicate_of=canonical_record.file_id,
            )
            self.metadata_repository.save(duplicate_record)
            return UploadResult(
                file=duplicate_record,
                duplicate_detected=True,
                existing_file=canonical_record
                if canonical_record.owner_user_id == current_user.user_id
                else None,
            )

        unique_record = self._build_record(
            current_user=current_user,
            filename=normalized_filename,
            file_size=len(content),
            mime_type=normalized_mime_type,
            md5_hash=md5_hash,
            s3_key=self._build_object_key(normalized_filename),
            upload_status="unique",
        )
        self.storage_service.save_object(unique_record.s3_key, content, normalized_mime_type)
        self.metadata_repository.save(unique_record)
        return UploadResult(file=unique_record, duplicate_detected=False, existing_file=None)

    def list_files(
        self,
        current_user: UserPublic,
        query: str = "",
        status: FilterStatus = "all",
    ) -> list[FileRecord]:
        records = self.metadata_repository.list_for_user(current_user.user_id)
        filtered_records = records

        normalized_query = query.strip().lower()
        if normalized_query:
            filtered_records = [
                record
                for record in filtered_records
                if normalized_query in record.original_filename.lower()
                or normalized_query in record.md5_hash.lower()
            ]

        if status != "all":
            filtered_records = [
                record for record in filtered_records if record.upload_status == status
            ]

        return filtered_records

    def get_file(self, file_id: str, current_user: UserPublic) -> FileRecord:
        record = self.metadata_repository.get(file_id)
        if not record:
            raise FileMissingError("File record not found.")
        if record.owner_user_id != current_user.user_id:
            raise FileAccessError("You are not allowed to access this file.")
        return record

    def delete_file(self, file_id: str, current_user: UserPublic) -> tuple[FileRecord, bool]:
        record = self.get_file(file_id, current_user)
        related_records = self.metadata_repository.find_by_md5(record.md5_hash)

        has_remaining_reference = any(
            related_record.file_id != file_id for related_record in related_records
        )
        storage_deleted = False
        if not has_remaining_reference:
            self.storage_service.delete_object(record.s3_key)
            storage_deleted = True

        self.metadata_repository.delete(file_id)
        return record, storage_deleted

    def get_stats(self, current_user: UserPublic) -> DashboardStats:
        records = self.metadata_repository.list_for_user(current_user.user_id)
        unique_md5_hashes = {record.md5_hash for record in records}
        duplicates_prevented = sum(
            1 for record in records if record.upload_status == "duplicate"
        )
        total_storage_saved = sum(
            record.file_size for record in records if record.upload_status == "duplicate"
        )

        return DashboardStats(
            total_files_uploaded=len(records),
            unique_files_stored=len(unique_md5_hashes),
            duplicates_prevented=duplicates_prevented,
            total_storage_saved_bytes=total_storage_saved,
        )

    def _validate_upload(self, filename: str, content: bytes, mime_type: str) -> None:
        if not filename:
            raise FileValidationError("Please choose a file before uploading.")
        if not content:
            raise FileValidationError("Empty files cannot be uploaded.")
        if len(content) > self.settings.max_file_size_bytes:
            raise FileValidationError(
                f"File exceeds the {self.settings.max_file_size_mb} MB size limit."
            )
        allowed_types = self.settings.allowed_mime_type_list
        if allowed_types and mime_type not in allowed_types:
            raise FileValidationError("This file type is not allowed.")

    def _build_record(
        self,
        current_user: UserPublic,
        filename: str,
        file_size: int,
        mime_type: str,
        md5_hash: str,
        s3_key: str,
        upload_status: str,
        duplicate_of: str | None = None,
    ) -> FileRecord:
        return FileRecord(
            file_id=str(uuid4()),
            owner_user_id=current_user.user_id,
            owner_email=current_user.email,
            original_filename=filename,
            file_size=file_size,
            mime_type=mime_type,
            md5_hash=md5_hash,
            s3_key=s3_key,
            upload_time=datetime.now(timezone.utc).isoformat(),
            upload_status=upload_status,
            duplicate_of=duplicate_of,
        )

    def _build_object_key(self, filename: str) -> str:
        safe_name = sanitize_filename(filename)
        return f"uploads/{uuid4().hex}/{safe_name}"
