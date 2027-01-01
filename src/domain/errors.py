class DomainError(Exception):
    """Base class for domain exceptions."""


class ValidationError(DomainError):
    """Raised when domain validation fails."""


class NotFoundError(DomainError):
    """Raised when a resource is not found."""


class ConflictError(DomainError):
    """Raised when there is a conflict (e.g., duplicate ID)."""


class AuditReadUnavailable(DomainError):
    """Raised when audit read is unavailable."""
