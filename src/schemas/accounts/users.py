import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    EmailStr,
    ConfigDict,
    Field,
    AfterValidator,
)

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
