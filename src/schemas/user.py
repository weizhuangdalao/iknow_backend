from pydantic import BaseModel


class UserRegister(BaseModel):
    username: str
    password: str
    email: str = None
    phone: str = None