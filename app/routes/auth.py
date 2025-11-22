from flask import Blueprint, request, jsonify
from sqlalchemy import select
from ..db import get_db
from ..models import User
from ..utils.security import verify_password, create_jwt
from ..utils.validators import LoginSchema

bp = Blueprint("auth", __name__)

@bp.post("/login")
def login():
    data = LoginSchema(**request.get_json())
    db = get_db()
    user = db.execute(select(User).where(User.email == data.email)).scalar_one_or_none()
    if not user or not verify_password(data.password, user.password_hash) or not user.is_active:
        return jsonify({"error": "Invalid credentials"}), 401
    token = create_jwt({"sub": user.id, "email": user.email, "role": user.role})
    return jsonify({"token": token, "user": {"id": user.id, "email": user.email, "role": user.role}})
