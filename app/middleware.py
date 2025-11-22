from functools import wraps
from flask import request, jsonify
from .utils.security import decode_jwt

def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Unauthorized"}), 401
        token = auth.split(" ", 1)[1]
        try:
            claims = decode_jwt(token)
        except Exception:
            return jsonify({"error": "Invalid token"}), 401
        request.user = claims
        return fn(*args, **kwargs)
    return wrapper
