import bcrypt
import jwt
from datetime import datetime, timedelta
from flask import current_app

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False

def create_jwt(payload: dict) -> str:
    exp = datetime.utcnow() + timedelta(minutes=current_app.config["JWT_EXP_MINUTES"])
    data = {**payload, "exp": exp}
    token = jwt.encode(data, current_app.config["JWT_SECRET"], algorithm="HS256")
    return token

def decode_jwt(token: str) -> dict:
    return jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])
