from typing import Annotated, AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import Settings as CinemaSettings, settings
from database.models.accounts import UserModel
from database.session import AsyncSession as AsyncSessionFactory
from notifications.emails import email_sender
from notifications.interface import EmailSenderInterface
from permissions.users import get_active_user_http, get_current_user_http
from security.interface import JWTManagerInterface
from security.jwt_manager import jwt_manager
from storages.interface import S3StorageClientInterface
from storages.s3 import s3_storage


def get_settings() -> CinemaSettings:
    return settings


Settings = Annotated[CinemaSettings, Depends(get_settings)]


async def get_db() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionFactory() as db:
        yield db


SessionDep = Annotated[AsyncSession, Depends(get_db)]


def get_jwt_manager() -> JWTManagerInterface:
    return jwt_manager


JWTManagerDep = Annotated[JWTManagerInterface, Depends(get_jwt_manager)]


def get_email_sender() -> EmailSenderInterface:
    return email_sender


EmailSenderDep = Annotated[EmailSenderInterface, Depends(get_email_sender)]


def get_s3() -> S3StorageClientInterface:
    return s3_storage


S3Dep = Annotated[S3StorageClientInterface, Depends(get_s3)]

UserHTTPDep = Annotated[UserModel, Depends(get_current_user_http)]
ActiveUserHTTPDep = Annotated[UserModel, Depends(get_active_user_http)]
