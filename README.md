# Employee Management API

A backend-focused employee and department management service built with FastAPI, SQLAlchemy, SQLite, JWT bearer authentication, and role-based authorization.

## Features

- JWT sign-in and authenticated user profile
- Admin, HR, and employee roles
- Employee account and profile creation, listing, updates, deactivation, and self-service profile reads
- Department listing and management
- Pagination and employee filters by department and active status
- SQLite by default; configure another SQLAlchemy database URL with `DATABASE_URL`
- Interactive Swagger UI at `/docs` and OpenAPI JSON at `/openapi.json`

## Run locally

Use Python 3.10 or later:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

The first startup creates a development admin account using `INITIAL_ADMIN_EMAIL` and `INITIAL_ADMIN_PASSWORD` from `.env`. The example password is for local development only; change it and set a long random `JWT_SECRET` before use beyond a local environment. The initial admin is created only when the database has no admin user.

## Sign in with Swagger

1. Use `POST /api/v1/auth/token` with the admin email as `username` and its password.
2. Click **Authorize** and enter the returned token (or `Bearer <token>` if prompted).
3. Use the authorized endpoints. Admins and HR users can manage employee and department records. Employees can read their own profile and departments; employee accounts cannot manage records.

The initial admin is not an employee record. Create employee accounts through `POST /api/v1/employees`; the supplied password is used for that employee's sign-in.

## Main endpoints

| Method                    | Path                     | Access                          |
| ------------------------- | ------------------------ | ------------------------------- |
| `POST`                    | `/api/v1/auth/token`     | Public                          |
| `GET`                     | `/api/v1/auth/me`        | Authenticated                   |
| `POST`                    | `/api/v1/employees`      | Admin, HR                       |
| `GET`                     | `/api/v1/employees`      | Admin, HR                       |
| `GET`                     | `/api/v1/employees/me`   | Authenticated employee          |
| `GET`                     | `/api/v1/employees/{id}` | Admin, HR, or that employee     |
| `PATCH`                   | `/api/v1/employees/{id}` | Admin, HR                       |
| `DELETE`                  | `/api/v1/employees/{id}` | Admin, HR (deactivates account) |
| `GET`                     | `/api/v1/departments`    | Authenticated                   |
| `POST`, `PATCH`, `DELETE` | `/api/v1/departments...` | Admin, HR                       |

Employee list pagination accepts `offset` and `limit` (maximum 100). Optional `department_id` and `active` query parameters filter results. Department deletion is rejected while employees are assigned to it.
