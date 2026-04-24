from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


UploadStatus = Literal["unique", "duplicate"]
FilterStatus = Literal["all", "unique", "duplicate"]


class FileRecord(BaseModel):
    file_id: str
    owner_user_id: str | None = None
    owner_email: str | None = None
    original_filename: str
    file_size: int
    mime_type: str
    md5_hash: str
    s3_key: str
    upload_time: str
    upload_status: UploadStatus
    duplicate_of: str | None = None


class UploadResult(BaseModel):
    file: FileRecord
    duplicate_detected: bool
    existing_file: FileRecord | None = None


class FilesListData(BaseModel):
    items: list[FileRecord] = Field(default_factory=list)
    total: int


class DashboardStats(BaseModel):
    total_files_uploaded: int
    unique_files_stored: int
    duplicates_prevented: int
    total_storage_saved_bytes: int


class DeleteResult(BaseModel):
    file_id: str
    storage_deleted: bool


class UserPublic(BaseModel):
    user_id: str
    email: str
    created_at: str


class UserRecord(UserPublic):
    password_hash: str


class SignUpRequest(BaseModel):
    email: str
    password: str


class SignInRequest(BaseModel):
    email: str
    password: str


class AuthData(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class AuthResponse(BaseModel):
    success: bool = True
    message: str
    data: AuthData


class CurrentUserResponse(BaseModel):
    success: bool = True
    data: UserPublic


class UploadResponse(BaseModel):
    success: bool = True
    message: str
    data: UploadResult


class FilesResponse(BaseModel):
    success: bool = True
    data: FilesListData


class FileResponse(BaseModel):
    success: bool = True
    data: FileRecord


class StatsResponse(BaseModel):
    success: bool = True
    data: DashboardStats


class DeleteResponse(BaseModel):
    success: bool = True
    message: str
    data: DeleteResult


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
