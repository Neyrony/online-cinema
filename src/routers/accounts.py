from typing import Any

from fastapi import APIRouter, BackgroundTasks, Request, status, HTTPException

from config.dependencies import SessionDep, EmailSenderDep
from crud.accounts.tokens import create_activate_token
from crud.accounts.users import create_user, find_user_by_email, get_user_group_by_name
from database.enums.accounts import UserGroupEnum
from schemas.accounts.users import UserCreate, UserResponse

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


@router.post("/activate/")
async def activate_account(db: SessionDep):
    pass
