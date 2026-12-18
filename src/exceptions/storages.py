class StorageError(Exception):
    """Base exception for storage-related errors."""


class InvalidFileTypeError(StorageError):
    """Raised when the uploaded file has an unsupported content type or extension."""


class FileTooLargeError(StorageError):
    """Raised when the uploaded file exceeds the maximum allowed size."""


class StorageInternalError(StorageError):
    """Raised when the there is a problem with the storage system."""
