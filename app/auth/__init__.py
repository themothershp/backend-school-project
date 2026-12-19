import jwt
from datetime import datetime, timezone, timedelta
from flask import Blueprint, jsonify, request, current_app, g
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import User
from app.auth.guards import require_auth

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        data = {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "email and password are required"
        }), 400

    existing_user = db.session.execute(
        db.select(User).filter_by(email=email)
    ).scalar_one_or_none()

    if existing_user:
        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "email already registered"
        }), 409

    new_user = User(
        email=email,
        password_hash=generate_password_hash(password)
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "id": new_user.id,
        "email": new_user.email,
        "created_at": new_user.created_at.isoformat() + "Z"
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        data = {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "email and password are required"
        }), 400

    user = db.session.execute(
        db.select(User).filter_by(email=email)
    ).scalar_one_or_none()

    if not user or not check_password_hash(
        user.password_hash, password
    ):
        return jsonify({
            "code": "INVALID_CREDENTIALS",
            "message": "invalid email or password"
        }), 401

    secret = current_app.config["JWT_SECRET_KEY"]
    lifetime = current_app.config["JWT_ACCESS_TOKEN_LIFETIME"]

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=lifetime)

    payload = {
        "sub": str(user.id),
        "role": "user",
        "exp": int(expires_at.timestamp())
    }

    token = jwt.encode(payload, secret, algorithm="HS256")

    return jsonify({"access_token": token}), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    return jsonify({
        "user_id": g.user_id
    }), 200


@auth_bp.route("/users/me", methods=["GET"])
@require_auth
def get_profile():
    user = db.session.get(User, g.user_id)

    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "user not found"
        }), 404

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat() + "Z"
    }), 200


@auth_bp.route("/users/me", methods=["PATCH"])
@require_auth
def update_profile():
    user = db.session.get(User, g.user_id)

    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "user not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "a JSON object is required"
        }), 400

    allowed_fields = {"email"}

    if set(data.keys()) - allowed_fields:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "only email can be updated"
        }), 400

    email = data.get("email")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "email must be a non-empty string"
        }), 400

    email = email.strip()

    if len(email) > 120:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "email must not exceed 120 characters"
        }), 400

    existing_user = db.session.execute(
        db.select(User).where(
            User.email == email,
            User.id != user.id
        )
    ).scalar_one_or_none()

    if existing_user:
        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "email already registered"
        }), 409

    user.email = email

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "email already registered"
        }), 409

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat() + "Z"
    }), 200


@auth_bp.route("/admin/ping", methods=["GET"])
@require_auth
def admin_ping():
    user = db.session.get(User, g.user_id)

    if user is None or user.role != "admin":
        return jsonify({
            "code": "FORBIDDEN",
            "message": "admin access required"
        }), 403

    return jsonify({
        "message": "admin access granted"
    }), 200
