import math
from datetime import timezone, datetime
from typing import Any, Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Request,
    status,
    HTTPException,
    UploadFile,
    Form,
)

from config.dependencies import (
    SessionDep,
    EmailSenderDep,
    JWTManagerDep,
    S3Dep,
)
from crud.accounts.profiles import (
    get_or_create_profile_by_user_id,
    update_profile,
    update_profile_avatar,
)
from crud.accounts.tokens import (
    create_activate_token,
    get_activation_token_by_value,
    delete_activation_token,
    get_activation_token_by_user,
    create_refresh_token,
    get_refresh_token_by_jti,
    delete_refresh_token,
    delete_all_user_refresh_tokens,
    create_reset_token,
    get_reset_token_by_user_id,
    delete_reset_token,
    get_reset_token_by_token_name,
)
from crud.accounts.users import (
    create_user,
    get_user_by_email,
    get_user_group_by_name,
    get_user_by_id,
    set_user_active,
    change_user_password,
    get_amount_of_user,
    get_users_with_pagination,
    set_user_group,
)
from database.enums.accounts import UserGroupEnum
from exceptions.storages import StorageError, FileTooLargeError, InvalidFileTypeError
from pagination import PaginationDep
from permissions.users import ActiveUserHTTPDep, AdminUserHTTPDep
from schemas.accounts.profiles import (
    ProfileInfo,
    ProfileUpdateWithoutAvatar,
)
from schemas.accounts.tokens import ActivationToken, JWTokens, RefreshToken
from schemas.accounts.users import (
    UserCreate,
    UserResponse,
    UserBase,
    UserLogin,
    UserResetPassword,
    UserChangePassword,
    UserInfo,
    PaginatedUserDetailed,
    UserDetailed,
    UserGroupChange,
)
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
    if await get_user_by_email(db, user_data.email):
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

    user = await get_user_by_id(db=db, user_id=token.user_id)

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
    user = await get_user_by_email(db, user_data.email)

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
        "message": "If the account exists and is not active, "
        "a new activation email has been sent."
    }


@router.post(
    "/login/",
    response_model=JWTokens,
    responses=dict[int | str, dict[str, Any]](
        {
            401: {"description": "Incorrect email or password"},
            403: {"description": "User is not active"},
        }
    ),
)
async def login(db: SessionDep, user_data: UserLogin, jwt_manager: JWTManagerDep):
    user = await get_user_by_email(db=db, email=user_data.email)

    if not user or not user.verify_password(user_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User is not active"
        )

    access_token = jwt_manager.create_access_token(data={"sub": user.email})
    refresh_token_data = jwt_manager.create_refresh_token(data={"sub": user.email})

    await create_refresh_token(
        db=db,
        jti=refresh_token_data["jti"],
        user_id=user.id,
        expires_at=refresh_token_data["exp"],
    )

    await db.commit()

    return JWTokens(
        access_token=access_token, refresh_token=refresh_token_data["encoded_jwt"]
    )


@router.post(
    "/logout/",
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {401: {"description": "Incorrect refresh token"}}
    ),
)
async def logout(
    db: SessionDep,
    current_user: ActiveUserHTTPDep,
    refresh_token_data: RefreshToken,
    jwt_manager: JWTManagerDep,
):
    token_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect refresh token"
    )
    refresh_token_payload = jwt_manager.decode_refresh_token(
        refresh_token_data.refresh_token
    )

    if not refresh_token_payload:
        raise token_exc

    jti = refresh_token_payload.get("jti")
    if not isinstance(jti, str):
        raise token_exc

    refresh_token = await get_refresh_token_by_jti(db=db, jti=jti)

    if not refresh_token:
        raise token_exc

    if refresh_token.user_id != current_user.id:
        raise token_exc

    await delete_refresh_token(db=db, refresh_token=refresh_token)

    await db.commit()

    return {"message": "You have successfully logged out"}


@router.post("/logout-all/", response_model=MessageResponse)
async def logout_all(db: SessionDep, current_user: ActiveUserHTTPDep):
    await delete_all_user_refresh_tokens(db=db, user_id=current_user.id)
    await db.commit()

    return {"message": "You have successfully logged out from all your devices"}


@router.post(
    "/token/refresh/",
    response_model=JWTokens,
    responses=dict[int | str, dict[str, Any]](
        {401: {"description": "Incorrect refresh token"}}
    ),
)
async def refresh_token(
    db: SessionDep, refresh_token_data: RefreshToken, jwt_manager: JWTManagerDep
):
    token_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect refresh token"
    )
    refresh_token_payload = jwt_manager.decode_refresh_token(
        refresh_token_data.refresh_token
    )

    if not refresh_token_payload:
        raise token_exc

    jti = refresh_token_payload.get("jti")
    if not isinstance(jti, str):
        raise token_exc

    email = refresh_token_payload.get("sub")

    if not isinstance(email, str):
        raise token_exc

    user = await get_user_by_email(db=db, email=email)

    if not user or not user.is_active:
        raise token_exc

    refresh_token_model = await get_refresh_token_by_jti(db=db, jti=jti)

    if not refresh_token_model or refresh_token_model.user_id != user.id:
        raise token_exc

    await delete_refresh_token(db=db, refresh_token=refresh_token_model)

    new_access_token = jwt_manager.create_access_token({"sub": user.email})
    new_refresh_token_data = jwt_manager.create_refresh_token({"sub": user.email})

    await create_refresh_token(
        db=db,
        jti=new_refresh_token_data["jti"],
        user_id=user.id,
        expires_at=new_refresh_token_data["exp"],
    )

    await db.commit()

    return JWTokens(
        access_token=new_access_token,
        refresh_token=new_refresh_token_data["encoded_jwt"],
    )


@router.post("/password-reset/request/", response_model=MessageResponse)
async def password_reset_request(
    db: SessionDep,
    user_data: UserBase,
    request: Request,
    background_task: BackgroundTasks,
    email_sender: EmailSenderDep,
):
    user = await get_user_by_email(db=db, email=user_data.email)

    if user is not None and user.is_active:
        previous_reset_token = await get_reset_token_by_user_id(db=db, user_id=user.id)

        if previous_reset_token:
            await delete_reset_token(db=db, reset_token=previous_reset_token)

        reset_token = await create_reset_token(db=db, user_id=user.id)
        await db.commit()
        background_task.add_task(
            email_sender.send_password_reset_request,
            user.email,
            str(
                request.url_for("password_reset_completed").include_query_params(
                    token=reset_token.token
                )
            ),
        )

    return {
        "message": "If an account with this email exists, "
        "a password reset link has been sent"
    }


@router.post(
    "/password-reset/complete/",
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {
            400: {"description": "Incorrect reset token"},
            403: {"description": "User not found or not active"},
        }
    ),
)
async def password_reset_completed(
    db: SessionDep,
    reset_data: UserResetPassword,
    request: Request,
    background_task: BackgroundTasks,
    email_sender: EmailSenderDep,
):
    reset_token = await get_reset_token_by_token_name(db=db, token=reset_data.token)

    if reset_token is None or reset_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect reset token"
        )

    user = await get_user_by_id(db=db, user_id=reset_token.user_id)

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User not found or not active"
        )

    await change_user_password(db=db, user=user, new_password=reset_data.new_password)
    await delete_reset_token(db=db, reset_token=reset_token)
    await delete_all_user_refresh_tokens(db=db, user_id=user.id)

    await db.commit()

    background_task.add_task(
        email_sender.send_password_reset_completed,
        user.email,
        str(request.url_for("login")),
    )

    return {"message": "Password has been successfully reset"}


@router.post(
    "/change-password/",
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {
            400: {"description": "Incorrect new or old password"},
        }
    ),
)
async def change_password(
    db: SessionDep,
    user: ActiveUserHTTPDep,
    change_password_data: UserChangePassword,
):
    if not user.verify_password(change_password_data.old_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect password"
        )

    if change_password_data.old_password == change_password_data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the old password",
        )

    await change_user_password(
        db=db, user=user, new_password=change_password_data.new_password
    )
    await delete_all_user_refresh_tokens(db=db, user_id=user.id)

    await db.commit()

    return {"message": "Password has been successfully changed"}


@router.get("/me/", response_model=UserInfo)
async def me(
    user: ActiveUserHTTPDep,
):
    return user


@router.get("/me/profile/", response_model=ProfileInfo)
async def get_profile(db: SessionDep, user: ActiveUserHTTPDep):
    user_profile = await get_or_create_profile_by_user_id(db=db, user_id=user.id)

    await db.commit()

    return user_profile


@router.patch(
    "/me/profile/",
    response_model=ProfileInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            400: {"description": "Incorrect file type or size"},
            500: {
                "description": "Internal error happened "
                "while proceeding avatar management"
            },
        }
    ),
)
async def partially_update_profile(
    db: SessionDep,
    user: ActiveUserHTTPDep,
    profile_data: Annotated[ProfileUpdateWithoutAvatar, Form()],
    s3: S3Dep,
    avatar: UploadFile | None = None,
):
    user_profile = await get_or_create_profile_by_user_id(db=db, user_id=user.id)

    profile = await update_profile(
        db=db, profile=user_profile, profile_data=profile_data
    )

    if avatar is not None:
        try:
            key = await s3.upload_file(avatar)
            if user_profile.avatar is not None:
                await s3.delete_file(user_profile.avatar)

            profile = await update_profile_avatar(
                db=db, profile=user_profile, avatar_key=key
            )
        except (InvalidFileTypeError, FileTooLargeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect file type or size",
            )
        except StorageError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal error happened while proceeding avatar management",
            )

    await db.commit()

    return profile


@router.get(
    "/admin/users/",
    response_model=PaginatedUserDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "No users found"},
        }
    ),
    dependencies=[AdminUserHTTPDep],
)
async def all_users(db: SessionDep, pagination: PaginationDep, request: Request):
    users_paginated = await get_users_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
    )

    if len(users_paginated) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No users found"
        )

    total_users = await get_amount_of_user(db=db)
    total_pages = math.ceil(total_users / pagination.per_page)

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for("all_users").include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for("all_users").include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedUserDetailed(
        users=users_paginated,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_users,
    )


@router.patch(
    "/admin/users/{user_id}/group/",
    response_model=UserDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            400: {"description": "Group do not exist"},
            403: {"description": "Not allowed to change your own group"},
            404: {"description": "User not found"},
        }
    ),
)
async def change_user_group(
    db: SessionDep,
    admin: AdminUserHTTPDep,
    user_id: int,
    group_data: UserGroupChange,
):
    if admin.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed to change your own group",
        )

    user = await get_user_by_id(db=db, user_id=user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    group = await get_user_group_by_name(db=db, name=group_data.group)

    if group is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Group do not exist"
        )

    user = await set_user_group(db=db, user=user, group_id=group.id)

    await db.commit()

    return user


@router.patch(
    "/admin/users/{user_id}/activate/",
    response_model=UserDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "User not found"},
            409: {"description": "User already activated"},
        }
    ),
    dependencies=[AdminUserHTTPDep],
)
async def activate_user(
    db: SessionDep,
    user_id: int,
    request: Request,
    background_task: BackgroundTasks,
    email_sender: EmailSenderDep,
):
    user = await get_user_by_id(db=db, user_id=user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    if user.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="User already activated"
        )

    user = await set_user_active(db=db, user=user)

    activate_token = await get_activation_token_by_user(db=db, user_id=user.id)

    if activate_token is not None:
        await delete_activation_token(db=db, token=activate_token)

    await db.commit()

    background_task.add_task(
        email_sender.send_activation_email_completed,
        user.email,
        str(request.url_for("login")),
    )

    return user
