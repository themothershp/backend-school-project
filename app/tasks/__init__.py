from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, g, current_app
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models import User, Task
from app.auth.guards import require_auth


tasks_bp = Blueprint("tasks", __name__)


def bad_request(message):
    return jsonify({
        "code": "BAD_REQUEST",
        "message": message
    }), 400


def not_found(message):
    return jsonify({
        "code": "NOT_FOUND",
        "message": message
    }), 404


def serialize_datetime(value):
    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def serialize_task(task):
    return {
        "id": task.id,
        "user_id": task.user_id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "due_date": serialize_datetime(task.due_date),
        "created_at": serialize_datetime(task.created_at),
        "updated_at": serialize_datetime(task.updated_at)
    }


@tasks_bp.route("/tasks", methods=["POST"])
@require_auth
def create_task():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return bad_request("a JSON object is required")

    allowed_fields = {
        "title",
        "description",
        "status",
        "due_date"
    }

    if set(data.keys()) - allowed_fields:
        return bad_request(
            "only title, description, status and due_date are allowed"
        )

    title = data.get("title")

    if not isinstance(title, str) or not title.strip():
        return bad_request("title must be a non-empty string")

    title = title.strip()

    if len(title) > 120:
        return bad_request("title must not exceed 120 characters")

    description = data.get("description")

    if description is not None and not isinstance(description, str):
        return bad_request("description must be a string or null")

    status = data.get("status", "pending")

    if not isinstance(status, str) or status not in (
        "pending", "in_progress", "completed"
    ):
        return bad_request(
            "status must be pending, in_progress or completed"
        )

    due_date = data.get("due_date")

    if due_date is not None:
        if not isinstance(due_date, str):
            return bad_request(
                "due_date must be an ISO 8601 datetime or null"
            )

        try:
            if "T" not in due_date:
                raise ValueError("datetime required")

            due_date = datetime.fromisoformat(due_date)

            if due_date.tzinfo is None:
                due_date = due_date.replace(tzinfo=timezone.utc)

            due_date = due_date.astimezone(timezone.utc)

        except (ValueError, OverflowError):
            return bad_request(
                "due_date must be a valid ISO 8601 datetime"
            )

    owner = db.session.get(User, g.user_id)

    if owner is None:
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "authenticated user not found"
        }), 401

    task = Task(
        user_id=g.user_id,
        title=title,
        description=description,
        status=status,
        due_date=due_date
    )

    try:
        db.session.add(task)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Failed to create task")

        return jsonify({
            "code": "INTERNAL_ERROR",
            "message": "unable to create task"
        }), 500

    return jsonify(serialize_task(task)), 201


@tasks_bp.route("/tasks", methods=["GET"])
@require_auth
def list_tasks():
    page_raw = request.args.get("page", "1")
    per_page_raw = request.args.get("per_page", "10")

    try:
        page = int(page_raw)
    except (ValueError, TypeError):
        return bad_request("page must be a positive integer")

    if page <= 0:
        return bad_request("page must be a positive integer")

    try:
        per_page = int(per_page_raw)
    except (ValueError, TypeError):
        return bad_request("per_page must be a positive integer")

    if per_page <= 0:
        return bad_request("per_page must be a positive integer")

    if per_page > 50:
        return bad_request("per_page must not exceed 50")

    query = Task.query.filter(
        Task.user_id == g.user_id
    )

    total = query.count()
    pages = (total + per_page - 1) // per_page
    offset = (page - 1) * per_page

    if page > pages:
        tasks = []
    else:
        tasks = (
            query.order_by(Task.id.asc())
            .offset(offset)
            .limit(per_page)
            .all()
        )

    return jsonify({
        "items": [serialize_task(task) for task in tasks],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages
    }), 200


@tasks_bp.route("/tasks/<int:task_id>", methods=["GET"])
@require_auth
def get_task(task_id):
    task = db.session.get(Task, task_id)

    if task is None:
        return not_found("task not found")

    if task.user_id != g.user_id:
        return not_found("task not found")

    return jsonify(serialize_task(task)), 200


@tasks_bp.route("/tasks/<int:task_id>", methods=["PATCH"])
@require_auth
def update_task(task_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return bad_request("a JSON object is required")

    allowed_fields = {
        "title",
        "description",
        "status",
        "due_date"
    }

    if set(data.keys()) - allowed_fields:
        return bad_request(
            "only title, description, status and due_date are allowed"
        )

    updates = {}

    if "title" in data:
        title = data["title"]

        if not isinstance(title, str) or not title.strip():
            return bad_request("title must be a non-empty string")

        title = title.strip()

        if len(title) > 120:
            return bad_request("title must not exceed 120 characters")

        updates["title"] = title

    if "description" in data:
        description = data["description"]

        if description is not None and not isinstance(description, str):
            return bad_request("description must be a string or null")

        updates["description"] = description

    if "status" in data:
        status = data["status"]

        if not isinstance(status, str) or status not in (
            "pending", "in_progress", "completed"
        ):
            return bad_request(
                "status must be pending, in_progress or completed"
            )

        updates["status"] = status

    if "due_date" in data:
        due_date = data["due_date"]

        if due_date is not None:
            if not isinstance(due_date, str):
                return bad_request(
                    "due_date must be an ISO 8601 datetime or null"
                )

            try:
                if "T" not in due_date:
                    raise ValueError("datetime required")

                due_date = datetime.fromisoformat(due_date)

                if due_date.tzinfo is None:
                    due_date = due_date.replace(tzinfo=timezone.utc)

                due_date = due_date.astimezone(timezone.utc)

            except (ValueError, OverflowError):
                return bad_request(
                    "due_date must be a valid ISO 8601 datetime"
                )

        updates["due_date"] = due_date

    task = db.session.get(Task, task_id)

    if task is None:
        return not_found("task not found")

    if task.user_id != g.user_id:
        return not_found("task not found")

    try:
        for field, value in updates.items():
            setattr(task, field, value)

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Failed to update task")

        return jsonify({
            "code": "INTERNAL_ERROR",
            "message": "unable to update task"
        }), 500

    return jsonify(serialize_task(task)), 200


@tasks_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
@require_auth
def delete_task(task_id):
    task = db.session.get(Task, task_id)

    if task is None:
        return not_found("task not found")

    if task.user_id != g.user_id:
        return not_found("task not found")

    try:
        db.session.delete(task)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Failed to delete task")

        return jsonify({
            "code": "INTERNAL_ERROR",
            "message": "unable to delete task"
        }), 500

    return "", 204
