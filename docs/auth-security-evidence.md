# Authentication Security Challenge

Date: 2026-12-18
Project: Personal Task Manager API
Environment: Flask development server and SQLite

## 1. Password storage

Queried User ID 2 using Flask shell:

from app import db
from app.models import User
user = db.session.get(User, 2)
print(user.email)
print(user.password_hash)

Observed email: updated@example.com
Observed hash format: scrypt:32768:8:1

Salt and hash digest omitted for security.

Result: PASS

The inspected password was stored as a salted
one-way hash rather than plaintext.

## 2. Wrong password

curl -i -X POST http://127.0.0.1:5000/login \
  -H "Content-Type: application/json" \
  -d '{"email":"updated@example.com","password":"wrongpassword123"}'

Actual response: 401 UNAUTHORIZED

{"code":"INVALID_CREDENTIALS","message":"invalid email or password"}

Result: PASS. No access token issued.

## 3. Missing password

curl -i -X POST http://127.0.0.1:5000/login \
  -H "Content-Type: application/json" \
  -d '{"email":"updated@example.com"}'

Actual response: 400 BAD REQUEST

{"code":"BAD_REQUEST","message":"email and password are required"}

Result: PASS. Required credentials enforced.

## 4. Malformed JSON

curl -i -X POST http://127.0.0.1:5000/login \
  -H "Content-Type: application/json" \
  -d '{"email":"updated@example.com",'

Actual response: 400 BAD REQUEST

{"code":"BAD_REQUEST","message":"email and password are required"}

Result: PASS. Invalid request rejected safely.

## 5. Fake Bearer token

curl -i http://127.0.0.1:5000/users/me \
  -H "Authorization: Bearer fake-token-123"

Actual response: 401 UNAUTHORIZED

{"code":"UNAUTHORIZED","message":"missing or invalid token"}

Result: PASS. Protected profile data not returned.

## Conclusion

All challenge tests returned the expected results.
No application code was changed during these tests.

These results demonstrate correct behaviour in the
tested scenarios, not complete security against
all possible attacks.

Known limitation: the development JWT signing key
has a predictable fallback that is unsuitable for
production use.
