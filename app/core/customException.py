
"""
  项目中自定义异常
"""

class AppError(Exception):
    status_code: int = 500
    title: str = "Internal server error"
    type_uri: str = "about:blank"

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class NotFoundError(AppError):
    """资源不存在异常"""
    status_code = 404
    title = "Resource not found"
    type_uri = "https://api.iknow.example/errors/not-found"


class ConflictError(AppError):
    """资源冲突异常"""
    status_code = 409
    title = "Resource conflict"
    type_uri = "https://api.iknow.example/errors/conflict"
    
    
class ForbiddenError(AppError):
    """禁止访问"""
    status_code = 403
    title = "Forbidden"
    type_uri = "https://api.iknow.example/errors/forbidden"
    
    
class UnauthorizedError(AppError):
    """未授权异常"""
    status_code = 401
    title = "Unauthorized"
    
    def __init__(self, detail: str, type_uri: str = "access_token_invalid") -> None:
        self.type_uri = type_uri
        super().__init__(detail)
    
    
class BusinessRuleError(AppError):
    """业务规则异常"""
    status_code = 422
    title = "Business rule violation"
    type_uri = "https://api.iknow.example/errors/business-rule-violation"
    
#过期异常
class ExpiredError(AppError):
    """过期异常"""
    status_code = 401
    title = "Expired"
    
    def __init__(self, detail: str, type_uri: str = "access_token_expired") -> None:
        self.type_uri = type_uri
        super().__init__(detail)
