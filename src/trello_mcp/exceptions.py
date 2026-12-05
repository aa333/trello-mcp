from typing import Literal

ErrorCategory = Literal[
    "AUTH",
    "PERMISSION_DENIED",
    "NOT_FOUND",
    "VALIDATION_ERROR",
    "RATE_LIMIT",
    "SERVER_ERROR",
    "TIMEOUT",
    "NETWORK",
    "UNKNOWN",
]


class TrelloError(Exception):
    """A failed Trello request, carrying the fields of the tool error result."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        *,
        category: ErrorCategory = "UNKNOWN",
        retryable: bool = False,
        suggestion: str | None = None,
        change_applied: Literal["no", "unknown"] = "no",
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.category = category
        self.retryable = retryable
        self.suggestion = suggestion
        self.change_applied = change_applied
        self.retry_after = retry_after


class TrelloAuthError(TrelloError):
    pass


class TrelloNotFoundError(TrelloError):
    pass


class TrelloRateLimitError(TrelloError):
    pass
