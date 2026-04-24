from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config import Settings, get_settings
from app.services.auth_service import AuthenticationError, AuthService, AuthValidationError, UserAlreadyExistsError
from app.services.file_service import FileAccessError, FileMissingError, FileService, FileValidationError
from app.services.metadata import build_metadata_repository
from app.services.storage import build_storage_service
from app.services.user_repository import build_user_repository


def create_app(
    file_service: FileService | None = None,
    settings: Settings | None = None,
    auth_service: AuthService | None = None,
) -> FastAPI:
    active_settings = settings or get_settings()
    app = FastAPI(title=active_settings.app_name)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origin_list or ["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if file_service is None:
        metadata_repository = build_metadata_repository(active_settings)
        storage_service = build_storage_service(active_settings)
        file_service = FileService(metadata_repository, storage_service, active_settings)
    if auth_service is None:
        user_repository = build_user_repository(active_settings)
        auth_service = AuthService(user_repository, active_settings)

    app.state.file_service = file_service
    app.state.auth_service = auth_service
    app.state.settings = active_settings

    app.include_router(router, prefix=active_settings.api_prefix)

    @app.get("/health")
    def health_check() -> dict[str, object]:
        return {
            "status": "ok",
            "storage_backend": "aws",
            "max_file_size_mb": active_settings.max_file_size_mb,
        }

    @app.exception_handler(FileValidationError)
    async def handle_validation_error(request, exc: FileValidationError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"success": False, "message": str(exc)})

    @app.exception_handler(FileMissingError)
    async def handle_missing_error(request, exc: FileMissingError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"success": False, "message": str(exc)})

    @app.exception_handler(FileAccessError)
    async def handle_access_error(request, exc: FileAccessError) -> JSONResponse:
        return JSONResponse(status_code=403, content={"success": False, "message": str(exc)})

    @app.exception_handler(AuthenticationError)
    async def handle_auth_error(request, exc: AuthenticationError) -> JSONResponse:
        return JSONResponse(status_code=401, content={"success": False, "message": str(exc)})

    @app.exception_handler(AuthValidationError)
    async def handle_auth_validation_error(request, exc: AuthValidationError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"success": False, "message": str(exc)})

    @app.exception_handler(UserAlreadyExistsError)
    async def handle_auth_conflict_error(request, exc: UserAlreadyExistsError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"success": False, "message": str(exc)})

    return app


app = create_app()

try:
    from mangum import Mangum

    handler = Mangum(app)
except ImportError:
    handler = None
