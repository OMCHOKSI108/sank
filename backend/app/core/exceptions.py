class AppError(Exception):
    """Base exception for expected application errors."""


class AuthServiceError(Exception):
    """Expected authentication/verification error with an HTTP status code."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
