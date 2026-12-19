from datetime import timezone, datetime
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Request, status, HTTPException

from config.dependencies import SessionDep, EmailSenderDep
from crud.accounts.tokens import (
    create_activate_token,
    get_activation_token_by_value,
    delete_activation_token,
    get_activation_token_by_user,
)
from crud.accounts.users import (
    create_user,
    find_user_by_email,
    get_user_group_by_name,
    find_user_by_id,
    set_user_active,
)
from database.enums.accounts import UserGroupEnum
from schemas.accounts.tokens import ActivationToken
from schemas.accounts.users import UserCreate, UserResponse, UserBase
from schemas.base import MessageResponse

router = APIRouter()


@router.post(
    "/register/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses=dict[int | str, dict[str, Any]](
        {
            409: {"description": "Account with that email already exists."},
            500: {"description": "Default user group is not configured."},
        }
    ),
)
async def register(
    db: SessionDep,
    user_data: UserCreate,
    request: Request,
    background_task: BackgroundTasks,
    email_sender: EmailSenderDep,
):
    if await find_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    group = await get_user_group_by_name(db=db, name=UserGroupEnum.USER)

    if group is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Default user group is not configured",
        )

    user = await create_user(db=db, user_data=user_data, group_id=group.id)

    activation_token = await create_activate_token(db=db, user_id=user.id)

    await db.commit()

    background_task.add_task(
        email_sender.send_activation_email_request,
        user.email,
        str(
            request.url_for("activate_account").include_query_params(
                token=activation_token.token
            )
        ),
    )

    return user


@router.post(
    "/activate/",
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {
            400: {"description": "Token not found"},
            409: {"description": "User is already active"},
            410: {"description": "Token is expired"},
        }
    ),
)
async def activate_account(
    db: SessionDep,
    token_data: ActivationToken,
    request: Request,
    background_task: BackgroundTasks,
    email_sender: EmailSenderDep,
):
    token = await get_activation_token_by_value(db=db, token_value=token_data.token)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Token is not valid"
        )

    if token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="Token is expired")

    user = await find_user_by_id(db=db, user_id=token.user_id)

    if user is None or user.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="User is already active"
        )

    user = await set_user_active(db=db, user=user)
    await delete_activation_token(db=db, token=token)

    await db.commit()

    background_task.add_task(
        email_sender.send_activation_email_completed,
        user.email,
        str(request.url_for("login")),
    )

    return {"message": "User has been successfully activated."}


@router.post(
    "/resend-activation/",
    response_model=MessageResponse,
)
async def resend_activation(
    db: SessionDep,
    user_data: UserBase,
    request: Request,
    background_task: BackgroundTasks,
    email_sender: EmailSenderDep,
):
    user = await find_user_by_email(db, user_data.email)

    if user is not None and not user.is_active:
        activation_token = await get_activation_token_by_user(db=db, user_id=user.id)

        if activation_token:
            await delete_activation_token(db=db, token=activation_token)

        activation_token = await create_activate_token(db=db, user_id=user.id)

        await db.commit()

        background_task.add_task(
            email_sender.send_activation_email_request,
            user.email,
            str(
                request.url_for("activate_account").include_query_params(
                    token=activation_token.token
                )
            ),
        )

    return {
        "message": "If the account exists and is not active, a new activation email has been sent."
    }


@router.post("/login/")
def login(db: SessionDep):
    pass
