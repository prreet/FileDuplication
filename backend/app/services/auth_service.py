from __future__ import annotations

import hashlib
import hmac
import os
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from jwt import InvalidTokenError

from app.config import Settings
from app.models.schemas import AuthData, UserPublic, UserRecord
from app.services.user_repository import UserRepository


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthenticationError(Exception):
    pass


class InvalidCredentialsError(AuthenticationError):
    pass


class AuthValidationError(Exception):
    pass


class UserAlreadyExistsError(Exception):
    pass


class AuthService:
    def __init__(self, user_repository: UserRepository, settings: Settings) -> None:
        self.user_repository = user_repository
        self.settings = settings

    def sign_up(self, email: str, password: str) -> AuthData:
        normalized_email = self._normalize_email(email)
        self._validate_password(password)

        if self.user_repository.get_by_email(normalized_email):
            raise UserAlreadyExistsError("An account with this email already exists.")

        user = UserRecord(
            user_id=str(uuid4()),
            email=normalized_email,
            password_hash=self._hash_password(password),
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.user_repository.save(user)
        return self._build_auth_data(user)

    def sign_in(self, email: str, password: str) -> AuthData:
        normalized_email = self._normalize_email(email)
        user = self.user_repository.get_by_email(normalized_email)
        if not user or not self._verify_password(password, user.password_hash):
            raise InvalidCredentialsError("Invalid email or password.")
        return self._build_auth_data(user)

    def get_current_user(self, token: str) -> UserPublic:
        try:
            payload = jwt.decode(
                token,
                self.settings.jwt_secret_key,
                algorithms=["HS256"],
            )
        except InvalidTokenError as exc:
            raise AuthenticationError("Invalid or expired session. Please sign in again.") from exc

        email = str(payload.get("sub", "")).strip().lower()
        if not email:
            raise AuthenticationError("Invalid or expired session. Please sign in again.")

        user = self.user_repository.get_by_email(email)
        if not user:
            raise AuthenticationError("Account not found. Please sign in again.")

        return UserPublic(
            user_id=user.user_id,
            email=user.email,
            created_at=user.created_at,
        )

    def _build_auth_data(self, user: UserRecord) -> AuthData:
        payload = {
            "sub": user.email,
            "user_id": user.user_id,
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=self.settings.access_token_expire_minutes),
        }
        token = jwt.encode(payload, self.settings.jwt_secret_key, algorithm="HS256")
        return AuthData(
            access_token=token,
            user=UserPublic(
                user_id=user.user_id,
                email=user.email,
                created_at=user.created_at,
            ),
        )

    def _normalize_email(self, email: str) -> str:
        normalized_email = email.strip().lower()
        if not normalized_email or not EMAIL_PATTERN.match(normalized_email):
            raise AuthValidationError("Please enter a valid email address.")
        return normalized_email

    def _validate_password(self, password: str) -> None:
        if len(password) < 8:
            raise AuthValidationError("Password must be at least 8 characters long.")

    def _hash_password(self, password: str) -> str:
        salt = os.urandom(16)
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1,
        )
        return f"scrypt${salt.hex()}${digest.hex()}"

    def _verify_password(self, password: str, password_hash: str) -> bool:
        try:
            algorithm, salt_hex, digest_hex = password_hash.split("$", 2)
        except ValueError:
            return False
        if algorithm != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=2**14,
            r=8,
            p=1,
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
