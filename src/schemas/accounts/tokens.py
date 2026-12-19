from pydantic import BaseModel, Field


class ActivationToken(BaseModel):
    token: str = Field(min_length=1)
