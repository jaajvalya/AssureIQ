"""Structured domain exception hierarchy with HTTP status codes and machine error codes."""

from __future__ import annotations


class ComplianceError(Exception):
    """Base error for all compliance domain violations."""

    def __init__(self, message: str, status_code: int = 400, code: str = "VALIDATION_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code

    def to_dict(self) -> dict[str, str]:
        return {"error": self.message, "code": self.code}


class ValidationError(ComplianceError):
    def __init__(self, message: str, code: str = "VALIDATION_ERROR") -> None:
        super().__init__(message, status_code=400, code=code)


class NotFoundError(ComplianceError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=404, code="NOT_FOUND")


class ConflictError(ComplianceError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409, code="CONFLICT")


class ThreeLinesReadOnlyError(ComplianceError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=403, code="THREE_LINES_READONLY")


class SegregationOfDutiesError(ComplianceError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=403, code="SOD_VIOLATION")


class AuthorityMatrixError(ComplianceError):
    def __init__(self, message: str, code: str = "AUTHORITY_MATRIX") -> None:
        super().__init__(message, status_code=403, code=code)
