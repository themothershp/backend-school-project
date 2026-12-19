from functools import wraps

import jwt
from flask import request, jsonify, current_app, g


def require_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "missing or invalid token"
            }), 401

        token = parts[1]

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]}
            )

            g.user_id = int(payload["sub"])

        except jwt.ExpiredSignatureError:
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "token expired"
            }), 401

        except (jwt.InvalidTokenError, ValueError, TypeError):
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "missing or invalid token"
            }), 401

        return func(*args, **kwargs)

    return wrapper
