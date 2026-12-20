from pydantic import BaseModel, EmailStr, ConfigDict, field_validator, Field

from validation.accounts import validate_password_strength


class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str

    @field_validator("password", mode="after")
    @classmethod
    def check_password(cls, password: str) -> str:
        validate_password_strength(password)
        return password


class UserLogin(UserBase):
    password: str = Field(min_length=1)


class UserResponse(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class UserResetPassword(BaseModel):
    token: str = Field(min_length=1)
    new_password: str

    @field_validator("new_password", mode="after")
    @classmethod
    def check_password(cls, password: str) -> str:
        validate_password_strength(password)
        return password
