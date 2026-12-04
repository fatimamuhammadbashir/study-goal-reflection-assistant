"""Stable application errors with machine-readable payloads."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base error that can be serialised by the CLI and HTTP API."""

    error_type = "application_error"

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.field = field
        self.details = details

    def to_dict(self) -> dict:
        payload: dict[str, Any] = {
            "error": {
                "type": self.error_type,
                "message": self.message,
            }
        }
        if self.field:
            payload["error"]["field"] = self.field
        if self.details is not None:
            payload["error"]["details"] = self.details
        return payload


class ValidationError(AppError):
    error_type = "validation_error"


class StorageError(AppError):
    error_type = "storage_error"


class NotFoundError(AppError):
    error_type = "not_found"
