# FastAPI Admin/User Panel with PostgreSQL

## Features
- Admin and user signup/signin with JWT authentication
- Separate dashboards for admin and users
- PostgreSQL integration via SQLAlchemy (async)

## Setup
1. Create and activate a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate  # On Windows
   ```
2. Install dependencies:
   ```
   pip install fastapi[all] sqlalchemy asyncpg psycopg2-binary python-jose[cryptography] passlib[bcrypt]
   ```
3. Set up PostgreSQL and update `DATABASE_URL` in `app/core/config.py` if needed.
4. Run the app:
   ```
   uvicorn app.main:app --reload
   ```

## Docker

### Quick start (Compose)
1. Copy env file and adjust values (optional):
   ```
   cp env.example .env
   ```
2. Build and start services:
   ```
   docker compose up --build
   ```
3. App will be available at `http://localhost:8000` and DB at `localhost:5432`.

### Run without Compose
```bash
docker build -t apd-app .
docker run --rm -p 8000:8000 \
  -e DATABASE_URL=postgresql+asyncpg://postgres:password@host.docker.internal:5432/green_db \
  -e SECRET_KEY=changeme \
  apd-app
```

Notes:
- On Linux, replace `host.docker.internal` with the actual host IP or a containerized DB.
- Static files under `static/` are served at `/static`.

## API Endpoints
- `POST /auth/signup` — Register as admin or user
- `POST /auth/signin` — Login and get JWT token
- `GET /dashboard/user` — User dashboard (JWT required)
- `GET /dashboard/admin` — Admin dashboard (JWT + admin required)

## Notes
- Default database URL: `postgresql+asyncpg://postgres:password@localhost:5432/green_db`
- Change `SECRET_KEY` in `app/core/config.py` for production 