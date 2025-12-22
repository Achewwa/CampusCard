import bcrypt

def hash_password(plain: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain.encode('utf-8'), salt).decode('utf-8')

def verify_password(password_hash: str, plain: str) -> bool:
    return bcrypt.checkpw(
        plain.encode('utf-8'),
        password_hash.encode('utf-8')
    )