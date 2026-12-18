from abc import ABC, abstractmethod

from fastapi import UploadFile


class S3StorageClientInterface(ABC):
    """Abstract interface for interacting with S3-compatible object storage."""

    @abstractmethod
    async def upload_file(self, file: UploadFile, folder: str = "profiles") -> str:
        """Validate and upload a file to the storage bucket.

        Args:
            file: The uploaded file object received from FastAPI.
            folder: Target folder prefix within the bucket.

        Returns:
            The generated storage key (path) of the uploaded object.

        Raises:
            InvalidFileTypeError: If the file's content type is not allowed.
            FileTooLargeError: If the file exceeds the maximum allowed size.
            StorageInternalError: If the upload operation fails in the storage backend.
        """
        pass

    @abstractmethod
    async def delete_file(self, key: str) -> None:
        """Delete a file from the storage bucket by its key.

        Args:
            key: The storage key (path) of the object to remove.

        Raises:
            StorageInternalError: If the delete operation fails in the storage backend.
        """
        pass

    @abstractmethod
    def get_file_url(self, key: str) -> str:
        """Build the public URL for accessing a stored file.

        Args:
            key: The storage key (path) of the object.

        Returns:
            The full public URL pointing to the file.
        """
        pass
