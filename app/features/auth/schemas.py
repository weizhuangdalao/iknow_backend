

from pydantic import BaseModel, EmailStr

    
class AuthToken(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    
