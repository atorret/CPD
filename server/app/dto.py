from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=256)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str


class CommunityCardOut(BaseModel):
    name: str
    schema_name: str


class CommunityCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    seed_sample: bool = False


class CommunityJoinIn(BaseModel):
    schema_name: str = Field(min_length=1, max_length=63)
