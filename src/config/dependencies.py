from typing import Annotated, AsyncGenerator

from fastapi import Depends, Request, WebSocket
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import Settings as CinemaSettings, settings
from database.session import AsyncSession as AsyncSessionFactory
from notifications.emails import email_sender
from notifications.interface import EmailSenderInterface
from security.interface import JWTManagerInterface
from security.jwt_manager import jwt_manager
from storages.interface import S3StorageClientInterface
from storages.s3 import s3_storage
from user_activities.interfaces import (
    WebSocketActivityManagerInterface,
    UserActivityRepositoryInterface,
    UserActivityServiceInterface,
)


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


def get_mongo_client(request: Request) -> AsyncMongoClient:
    return request.app.state.mongo_client


MongoClientDep = Annotated[AsyncMongoClient, Depends(get_mongo_client)]


def get_mongo_db(request: Request) -> AsyncDatabase:
    return request.app.state.mongo_db


MongoDBDep = Annotated[AsyncDatabase, Depends(get_mongo_db)]


def get_ws_manager(websocket: WebSocket) -> WebSocketActivityManagerInterface:
    return websocket.app.state.websocket_manager


WSManagerDep = Annotated[WebSocketActivityManagerInterface, Depends(get_ws_manager)]


def get_ws_repo(websocket: WebSocket) -> UserActivityRepositoryInterface:
    return websocket.app.state.websocket_repo


WSRepositoryDep = Annotated[UserActivityRepositoryInterface, Depends(get_ws_repo)]


def get_ws_activity_service(websocket: WebSocket) -> UserActivityServiceInterface:
    return websocket.app.state.activity_service


WSServiceDep = Annotated[UserActivityServiceInterface, Depends(get_ws_activity_service)]


def get_ws_activity_service_http(request: Request) -> UserActivityServiceInterface:
    return request.app.state.activity_service


WSServiceHTTPDep = Annotated[
    UserActivityServiceInterface, Depends(get_ws_activity_service_http)
]
