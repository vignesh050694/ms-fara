class DomainError(Exception):
    """Base class for errors raised by the service layer.

    Carries no HTTP concerns — the API layer decides the status code.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class ValidationError(DomainError):
    pass
