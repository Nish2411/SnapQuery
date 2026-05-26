# SnapQuery Backend

This backend is the first scaffold for SnapQuery's API.

## What is included

- FastAPI application entrypoint
- `GET /health`
- `POST /api/connect/db`
- `POST /api/connect/csv`
- `POST /api/query`
- SQLAlchemy-based database connection test
- Schema introspection for MySQL, PostgreSQL, and SQLite
- In-memory connection store for local development
- Gemini-powered natural-language to SQL generation

## Run locally

1. Create a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Create a `backend/.env` file and add:

```env
GEMINI_API_KEY=your_api_key_here
```

4. Start the server:

```bash
uvicorn app.main:app --reload
```

Run the command from the `backend/` directory.

## First implemented endpoint

### `POST /api/connect/db`

Example body:

```json
{
  "engine": "mysql",
  "host": "localhost",
  "port": 3306,
  "user": "root",
  "password": "secret",
  "database": "my_database"
}
```

### `POST /api/connect/csv`

Send a `multipart/form-data` request with one `file` field containing a CSV file.

### `POST /api/query`

Example body:

```json
{
  "connection_id": "your-connection-id",
  "naturalLanguage": "Show the top 10 rows with the highest revenue"
}
```
