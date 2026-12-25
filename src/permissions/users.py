from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from config.dependencies import JWTManagerDep, SessionDep
from crud.accounts.users import (
    get_user_by_email,
    get_user_group_by_id,
)
from database.enums.accounts import UserGroupEnum
from database.models.accounts import UserModel

bearer_schema = HTTPBearer()


async def get_current_user_http(
    jwt_manager: JWTManagerDep,
    db: SessionDep,
    token: HTTPAuthorizationCredentials = Depends(bearer_schema),
) -> UserModel:
    payload = jwt_manager.decode_access_token(token.credentials)
    token_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token is invalid",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if payload is None:
        raise token_exc

    email = payload.get("sub")

    if not isinstance(email, str):
        raise token_exc

    user = await get_user_by_email(
        db=db,
        email=email,
    )

    if user is None:
        raise token_exc

    return user


UserHTTPDep = Annotated[UserModel, Depends(get_current_user_http)]


async def get_active_user_http(user: UserModel = Depends(get_current_user_http)):
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")

    return user


ActiveUserHTTPDep = Annotated[UserModel, Depends(get_active_user_http)]


class UserGroupPermissions:
    def __init__(self, group_set: set[UserGroupEnum]) -> None:
        self.group_set = group_set

    async def __call__(self, db: SessionDep, user: ActiveUserHTTPDep) -> UserModel:
        group = await get_user_group_by_id(db=db, group_id=user.group_id)

        if group is None or group.name not in self.group_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User does not belong to the required group",
            )

        return user


CommonUserHTTPDep = Annotated[
    UserModel,
    Depends(
        UserGroupPermissions(
            {UserGroupEnum.USER, UserGroupEnum.MODERATOR, UserGroupEnum.ADMIN}
        )
    ),
]
ModeratorUserHTTPDep = Annotated[
    UserModel,
    Depends(UserGroupPermissions({UserGroupEnum.MODERATOR, UserGroupEnum.ADMIN})),
]
AdminUserHTTPDep = Annotated[
    UserModel, Depends(UserGroupPermissions({UserGroupEnum.ADMIN}))
]
