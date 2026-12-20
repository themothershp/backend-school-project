
# Backend School Project

A REST API for managing personal tasks, built with Flask, SQLAlchemy, and JWT authentication.

The API supports user registration, login, authenticated task management, and user-specific access to tasks.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/themothershp/backend-school-project.git
cd backend-school-project
```

### 2. Create a virtual environment

Python 3.12 is recommended.

```bash
python3 -m venv venv
```

### 3. Activate the virtual environment

On macOS or Linux:

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

## Environment Variables

The repository includes `.env.example`, which lists the environment variables used by the application and Docker Compose.

Copy the example file:

```bash
cp .env.example .env
```

Edit `.env` and replace the example values with your own settings.

The application uses these environment variables:

| Variable | Purpose |
|---|---|
| `JWT_SECRET_KEY` | Secret used to sign authentication tokens |
| `DATABASE_URL` | Database connection URL |
| `FLASK_ENV` | Development environment setting |
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | PostgreSQL database name |

Generate a secure JWT secret:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Use the generated value for `JWT_SECRET_KEY`.

Use your own PostgreSQL username, password, and database name. For this local setup, choose a strong password containing URL-safe characters because Compose includes it in a database URL.

The private `.env` file must not be committed to Git.

## Local Development

The application can also run locally with SQLite.

For local SQLite development, use the following setting in `.env` or your shell environment:

```dotenv
DATABASE_URL=sqlite:///dev.db
```

Activate the virtual environment:

```bash
source venv/bin/activate
```

Start Flask:

```bash
export FLASK_APP="app:create_app('dev')"
flask run
```

The local development API runs at:

```text
http://127.0.0.1:5000
```

Open a second terminal to test the API.

For database migrations in local development:

```bash
flask db upgrade
```

## Docker Compose (PostgreSQL)

Docker Compose runs the Task Manager API and PostgreSQL in separate containers.

The `web` service runs Flask through Gunicorn. The `db` service runs PostgreSQL 16.

PostgreSQL stores its data in a named Docker volume so that records survive normal container removal and recreation.

### 1. Configure environment variables

Make sure Docker Desktop is installed and running.

From the project root, create a private environment file if you have not already done so:

```bash
cp .env.example .env
```

Open `.env` and replace the placeholder values.

The `.env.example` template includes:

```dotenv
JWT_SECRET_KEY=changeme
DATABASE_URL=postgresql+psycopg://user:password@db:5432/dbname
FLASK_ENV=development
POSTGRES_USER=your_user
POSTGRES_PASSWORD=your_password
POSTGRES_DB=your_db
```

These are example values only. Do not use them as real credentials.

Docker Compose builds the application's PostgreSQL connection URL using the `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` variables.

Inside Docker Compose, the database hostname is `db`, not `localhost`.

The Compose setup uses its constructed PostgreSQL connection URL rather than the `DATABASE_URL` value in `.env`.

### 2. Build and start Docker Compose

Run this command from the project root:

```bash
docker compose up --build
```

This command:

- Builds the API Docker image.
- Starts the PostgreSQL container.
- Waits for the database healthcheck.
- Starts Gunicorn on port 8000.

Keep this terminal running.

Open another terminal and check the containers:

```bash
docker compose ps
```

Both the `web` and `db` services should be running.

The database service should show a healthy status.

### 3. Apply PostgreSQL migrations

PostgreSQL starts with an empty application database when its volume is first created.

Run migrations inside the web container:

```bash
docker ps
```

Find the web container name, then run:

```bash
docker exec -it backend-project-web-1 flask --app "app:create_app('dev')" db upgrade
```

Replace `backend-project-web-1` with the actual container name if it is different.

You can also use this command without needing the container name:

```bash
docker compose exec web flask --app "app:create_app('dev')" db upgrade
```

Check the migration revision:

```bash
docker compose exec web flask --app "app:create_app('dev')" db current
```

The output should show the latest migration as `head`.

### 4. Verify the health endpoint

Run:

```bash
curl -i http://127.0.0.1:8000/health
```

Expected status:

```text
HTTP/1.1 200 OK
```

Expected JSON response:

```json
{"status":"ok"}
```

### 5. Register a user

Register a test user:

```bash
curl -i -X POST http://127.0.0.1:8000/register \
  -H "Content-Type: application/json" \
  -d '{"email":"docker-test@example.com","password":"DockerTest123!"}'
```

Expected status:

```text
HTTP/1.1 201 CREATED
```

Use another email address if this account already exists.

### 6. Log in and obtain a JWT

Log in using the test account.

These commands use Python 3 to extract the JWT without printing it.

```bash
LOGIN_RESPONSE=$(curl -s -X POST http://127.0.0.1:8000/login \
  -H "Content-Type: application/json" \
  -d '{"email":"docker-test@example.com","password":"DockerTest123!"}' \
  -w '\n%{http_code}')

LOGIN_STATUS=$(echo "$LOGIN_RESPONSE" | tail -n 1)

TOKEN=$(echo "$LOGIN_RESPONSE" | sed '$d' | python3 -c 'import sys,json; print(json.load(sys.stdin).get("access_token", ""))')

echo "Login HTTP status: $LOGIN_STATUS"

if [ -n "$TOKEN" ]; then
  echo "JWT obtained successfully"
else
  echo "Login failed"
fi
```

Expected output:

```text
Login HTTP status: 200
JWT obtained successfully
```

Do not print, share, or commit JWT access tokens.

### 7. Create a task

Use the access token to create a task:

```bash
curl -i -X POST http://127.0.0.1:8000/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Docker persistence test","description":"Verify PostgreSQL data persistence","status":"pending"}'
```

Expected status:

```text
HTTP/1.1 201 CREATED
```

The JSON response includes the new task ID, owner ID, status, and timestamps.

### 8. Retrieve tasks

List the authenticated user's tasks:

```bash
curl -i http://127.0.0.1:8000/tasks \
  -H "Authorization: Bearer $TOKEN"
```

Expected status:

```text
HTTP/1.1 200 OK
```

The response contains an `items` array with the tasks belonging to the authenticated user.

Record the new task's ID and creation timestamp before the persistence test.

### 9. Verify PostgreSQL persistence

Stop and remove the Compose containers:

```bash
docker compose down
```

This preserves the named PostgreSQL data volume.

Start the application again:

```bash
docker compose up
```

Keep this terminal running and open another terminal.

After the services start, repeat the login commands from Step 6 to obtain a fresh JWT.

Do not register the user again.

Fetch the tasks:

```bash
curl -i http://127.0.0.1:8000/tasks \
  -H "Authorization: Bearer $TOKEN"
```

Expected result:

- Login succeeds with the existing account.
- The original task is returned.
- The task ID is unchanged.
- The original creation timestamp is unchanged.

This demonstrates that PostgreSQL data survives container removal and recreation.

The named database volume is `postgres_data` in the Compose configuration.

### 10. Stop Docker Compose

To stop and remove the containers:

```bash
docker compose down
```

The PostgreSQL volume remains available for the next startup.

Do not run the following command unless you intentionally want to remove the database volume and its stored data:

```bash
docker compose down -v
```

This Docker Compose configuration is intended for local development and testing.
