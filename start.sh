#!/bin/sh
set -e

echo "Running database migrations..."
flask --app 'app:create_app()' db upgrade

echo "Starting Gunicorn..."
exec gunicorn --bind "0.0.0.0:${PORT:-8000}" 'app:create_app()'
