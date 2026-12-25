import uuid

from aioboto3 import Session
from botocore.exceptions import ClientError, BotoCoreError
from fastapi import UploadFile

from config.settings import settings
from exceptions.storages import (
    FileTooLargeError,
    InvalidFileTypeError,
    StorageInternalError,
)
from storages.interface import S3StorageClientInterface

ALLOWED_TYPES = {"image/jpeg": ".jpeg", "image/png": ".png", "image/webp": ".webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024


class S3StorageClient(S3StorageClientInterface):
    def __init__(self) -> None:
        self.bucket_name = settings.S3_BUCKET_NAME
        self.endpoint_url = settings.S3_ENDPOINT_URL
        self.access_url = settings.S3_PUBLIC_URL
        self._session = Session(
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
        )

    def _get_client(self):
        return self._session.client(
            "s3",
            endpoint_url=self.endpoint_url,
        )

    async def upload_file(self, file: UploadFile, folder: str = "profiles") -> str:
        content_type = file.content_type

        if content_type is None or content_type not in ALLOWED_TYPES:
            raise InvalidFileTypeError("Media file type not allowed")

        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise FileTooLargeError("File too large")

        extension = ALLOWED_TYPES[content_type]
        key = f"{folder.strip("/")}/{uuid.uuid4().hex}{extension}"

        async with self._get_client() as client:
            try:
                await client.put_object(
                    Bucket=self.bucket_name,
                    Key=key,
                    Body=content,
                    ContentType=content_type,
                )
            except (ClientError, BotoCoreError) as e:
                raise StorageInternalError(str(e)) from e

        return key

    async def delete_file(self, key: str) -> None:
        async with self._get_client() as client:
            try:
                await client.delete_object(Bucket=self.bucket_name, Key=key)
            except (ClientError, BotoCoreError) as e:
                raise StorageInternalError(str(e)) from e

    def get_file_url(self, key: str) -> str:
        return f"{self.access_url.rstrip("/")}/{self.bucket_name}/{key.strip("/")}"


s3_storage = S3StorageClient()
