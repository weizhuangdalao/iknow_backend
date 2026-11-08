from pwdlib import PasswordHash

# 创建一个推荐配置的哈希器（内部通常使用 Argon2）
password_hash = PasswordHash.recommended()

# 1. 注册或修改密码时：生成哈希值存入数据库
def get_password_hash(password: str) -> str:
    return password_hash.hash(password)

# 2. 登录验证时：比对明文密码与数据库中的哈希值
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)