from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    INPUT = "E_INPUT"
    TIMEOUT = "E_TIMEOUT"
    MODEL = "E_MODEL"
    API_KEY = "E_API_KEY"
    SCHEMA = "E_SCHEMA"
    GROUNDING = "E_GROUNDING"
    CONTEXT_LIMIT = "E_CONTEXT_LIMIT"
    CONFLICT = "E_CONFLICT"
    SESSION = "E_SESSION"
    NOT_FOUND = "E_NOT_FOUND"


class AlgorithmError(Exception):
    def __init__(self, code: ErrorCode, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable

    def as_dict(self) -> dict[str, object]:
        return {
            "error": {
                "code": self.code.value,
                "message": self.message,
                "retryable": self.retryable,
            }
        }
