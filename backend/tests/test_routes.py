from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models.schemas import FileRecord
from app.services.auth_service import AuthService
from app.services.file_service import FileService
from app.services.user_repository import UserRepository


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


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self.users = {}

    def save(self, user):
        self.users[user.email] = user
        return user

    def get_by_email(self, email: str):
        return self.users.get(email.strip().lower())


def build_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        storage_backend="aws",
        jwt_secret_key="test-secret",
    )
    service = FileService(
        InMemoryMetadataRepository(),
        InMemoryStorageService(tmp_path / "files"),
        settings,
    )
    auth_service = AuthService(InMemoryUserRepository(), settings)
    app = create_app(file_service=service, settings=settings, auth_service=auth_service)
    return TestClient(app)


def sign_up_and_get_headers(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "password123"},
    )
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_upload_list_stats_and_delete_flow(tmp_path: Path) -> None:
    client = build_client(tmp_path)
    headers = sign_up_and_get_headers(client, "owner@example.com")

    unique_response = client.post(
        "/api/upload",
        files={"file": ("report.txt", b"important-content", "text/plain")},
        headers=headers,
    )
    duplicate_response = client.post(
        "/api/upload",
        files={"file": ("report-copy.txt", b"important-content", "text/plain")},
        headers=headers,
    )

    assert unique_response.status_code == 200
    assert duplicate_response.status_code == 200
    assert duplicate_response.json()["data"]["duplicate_detected"] is True

    files_response = client.get("/api/files", params={"status": "duplicate"}, headers=headers)
    stats_response = client.get("/api/stats", headers=headers)

    assert files_response.status_code == 200
    assert files_response.json()["data"]["total"] == 1
    assert stats_response.status_code == 200
    assert stats_response.json()["data"]["total_files_uploaded"] == 2
    assert stats_response.json()["data"]["duplicates_prevented"] == 1

    file_id = unique_response.json()["data"]["file"]["file_id"]
    delete_response = client.delete(f"/api/files/{file_id}", headers=headers)

    assert delete_response.status_code == 200
    assert delete_response.json()["data"]["storage_deleted"] is False


def test_files_are_private_per_user(tmp_path: Path) -> None:
    client = build_client(tmp_path)
    first_headers = sign_up_and_get_headers(client, "first@example.com")
    second_headers = sign_up_and_get_headers(client, "second@example.com")

    first_upload = client.post(
        "/api/upload",
        files={"file": ("shared.txt", b"same-content", "text/plain")},
        headers=first_headers,
    )
    second_upload = client.post(
        "/api/upload",
        files={"file": ("shared-copy.txt", b"same-content", "text/plain")},
        headers=second_headers,
    )

    assert first_upload.status_code == 200
    assert second_upload.status_code == 200
    assert second_upload.json()["data"]["duplicate_detected"] is True
    assert second_upload.json()["data"]["existing_file"] is None

    first_list = client.get("/api/files", headers=first_headers)
    second_list = client.get("/api/files", headers=second_headers)

    assert first_list.status_code == 200
    assert second_list.status_code == 200
    assert first_list.json()["data"]["total"] == 1
    assert second_list.json()["data"]["total"] == 1
    assert (
        first_list.json()["data"]["items"][0]["owner_email"]
        == "first@example.com"
    )
    assert (
        second_list.json()["data"]["items"][0]["owner_email"]
        == "second@example.com"
    )
