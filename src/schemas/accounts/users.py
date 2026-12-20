import datetime
from typing import Annotated, Any, Sequence

from pydantic import (
    BaseModel,
    EmailStr,
    ConfigDict,
    Field,
    AfterValidator,
    field_validator,
)

from database.enums.accounts import UserGroupEnum
from database.models.accounts import GroupModel
from validation.accounts import validate_password_strength


def check_password(password: str) -> str:
    validate_password_strength(password)
    return password


StrongPassword = Annotated[str, AfterValidator(check_password)]


class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: StrongPassword


class UserLogin(UserBase):
    password: str = Field(min_length=1)


class UserResponse(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class UserResetPassword(BaseModel):
    token: str = Field(min_length=1)
    new_password: StrongPassword


class UserChangePassword(BaseModel):
    old_password: str = Field(min_length=1)
    new_password: StrongPassword


class UserInfo(UserResponse):
    created_at: datetime.datetime


class UserDetailed(UserResponse):
    is_active: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    group: UserGroupEnum

    @field_validator("group", mode="before")
    @classmethod
    def extract_group_name(cls, group: Any) -> Any:
        if isinstance(group, UserGroupEnum):
            return group
        if isinstance(group, GroupModel):
            return group.name
        return group


class PaginatedUserDetailed(BaseModel):
    users: Sequence[UserDetailed]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int


class UserGroupChange(BaseModel):
    group: UserGroupEnum
