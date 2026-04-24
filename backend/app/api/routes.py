from __future__ import annotations

from fastapi import APIRouter, Depends, File, Header, Query, Request, UploadFile
from fastapi.responses import FileResponse as FastAPIFileResponse
from fastapi.responses import RedirectResponse

from app.models.schemas import (
    AuthResponse,
    CurrentUserResponse,
    DeleteResponse,
    DeleteResult,
    FileResponse,
    FilesListData,
    FilesResponse,
    FilterStatus,
    SignInRequest,
    SignUpRequest,
    StatsResponse,
    UploadResponse,
    UserPublic,
)
from app.services.auth_service import AuthService, AuthenticationError
from app.services.file_service import FileService

router = APIRouter()


def get_file_service(request: Request) -> FileService:
    return request.app.state.file_service


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_current_user(
    authorization: str | None = Header(default=None),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserPublic:
    if not authorization or not authorization.startswith("Bearer "):
        raise AuthenticationError("Authentication required.")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise AuthenticationError("Authentication required.")
    return auth_service.get_current_user(token)


@router.post("/auth/signup", response_model=AuthResponse)
def sign_up(
    payload: SignUpRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    auth_data = auth_service.sign_up(payload.email, payload.password)
    return AuthResponse(message="Account created successfully.", data=auth_data)


@router.post("/auth/signin", response_model=AuthResponse)
def sign_in(
    payload: SignInRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthResponse:
    auth_data = auth_service.sign_in(payload.email, payload.password)
    return AuthResponse(message="Signed in successfully.", data=auth_data)


@router.get("/auth/me", response_model=CurrentUserResponse)
def get_me(current_user: UserPublic = Depends(get_current_user)) -> CurrentUserResponse:
    return CurrentUserResponse(data=current_user)


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    file_service: FileService = Depends(get_file_service),
    current_user: UserPublic = Depends(get_current_user),
) -> UploadResponse:
    content = await file.read()
    result = file_service.process_upload(file.filename, content, file.content_type, current_user)
    message = (
        "Duplicate detected. The file was not stored again."
        if result.duplicate_detected
        else "File uploaded successfully."
    )
    return UploadResponse(message=message, data=result)


@router.get("/files", response_model=FilesResponse)
def get_files(
    search: str = Query(default=""),
    status: FilterStatus = Query(default="all"),
    file_service: FileService = Depends(get_file_service),
    current_user: UserPublic = Depends(get_current_user),
) -> FilesResponse:
    items = file_service.list_files(current_user=current_user, query=search, status=status)
    return FilesResponse(data=FilesListData(items=items, total=len(items)))


@router.get("/files/{file_id}", response_model=FileResponse)
def get_file(
    file_id: str,
    file_service: FileService = Depends(get_file_service),
    current_user: UserPublic = Depends(get_current_user),
) -> FileResponse:
    return FileResponse(data=file_service.get_file(file_id, current_user))


@router.delete("/files/{file_id}", response_model=DeleteResponse)
def delete_file(
    file_id: str,
    file_service: FileService = Depends(get_file_service),
    current_user: UserPublic = Depends(get_current_user),
) -> DeleteResponse:
    deleted_record, storage_deleted = file_service.delete_file(file_id, current_user)
    return DeleteResponse(
        message="File record deleted successfully.",
        data=DeleteResult(file_id=deleted_record.file_id, storage_deleted=storage_deleted),
    )


@router.get("/stats", response_model=StatsResponse)
def get_stats(
    file_service: FileService = Depends(get_file_service),
    current_user: UserPublic = Depends(get_current_user),
) -> StatsResponse:
    return StatsResponse(data=file_service.get_stats(current_user))


@router.get("/download/{file_id}")
def download_file(
    file_id: str,
    file_service: FileService = Depends(get_file_service),
    current_user: UserPublic = Depends(get_current_user),
):
    record = file_service.get_file(file_id, current_user)
    target = file_service.storage_service.get_download_target(
        record.s3_key,
        record.original_filename,
    )
    if target.kind == "redirect":
        return RedirectResponse(target.location)
    return FastAPIFileResponse(
        path=target.location,
        filename=record.original_filename,
        media_type=record.mime_type,
    )
