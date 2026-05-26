import json
import re
from typing import Any
from urllib import error, request

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..config import settings
from ..db.session_store import StoredConnection, connection_store
from ..schemas.connection import QueryResponse
from .schema_service import schema_service


class QueryService:
    def run_query(self, connection_id: str, natural_language: str) -> QueryResponse:
        connection_record = connection_store.get(connection_id)
        if connection_record is None:
            raise ValueError("Connection not found. Please reconnect your database or CSV.")

        if not settings.gemini_api_key:
            raise ValueError("Missing GEMINI_API_KEY. Add it to backend/.env and restart the backend.")

        schema = schema_service.extract_schema(connection_record.engine)
        sql = self._generate_sql(connection_record, schema, natural_language)

        try:
            columns, rows = self._execute_sql(connection_record, sql)
        except SQLAlchemyError as exc:
            repaired_sql = self._repair_sql(
                connection_record=connection_record,
                natural_language=natural_language,
                sql=sql,
                error_message=str(exc),
                schema=schema,
            )
            try:
                columns, rows = self._execute_sql(connection_record, repaired_sql)
            except SQLAlchemyError as repaired_exc:
                raise ValueError(
                    "Gemini generated SQL, but it still failed after a retry: "
                    f"{repaired_exc}"
                ) from repaired_exc
            sql = repaired_sql

        return QueryResponse(
            sql=sql,
            columns=columns,
            rows=rows,
            rowCount=len(rows),
        )

    def _generate_sql(self, connection_record: StoredConnection, schema: list[Any], natural_language: str) -> str:
        prompt = f"""
You are generating SQL for a data exploration app.

Rules:
- Return JSON only.
- Produce exactly one read-only SQL query.
- Use only SELECT or WITH ... SELECT statements.
- Never use INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, ATTACH, PRAGMA, or transaction statements.
- Prefer safe, simple SQL that matches the database dialect.
- If the user asks for all rows, still keep the output practical and add LIMIT 200 unless the query already has a smaller limit.

Connection type: {connection_record.connection_type}
SQL dialect: {self._dialect_for_connection(connection_record)}
Schema:
{self._format_schema(schema)}

User request:
{natural_language}
""".strip()

        response_text = self._call_gemini(prompt)
        payload = self._parse_json_response(response_text)
        sql = str(payload.get("sql", "")).strip()
        self._validate_read_only_sql(sql)
        return sql

    def _repair_sql(
        self,
        connection_record: StoredConnection,
        natural_language: str,
        sql: str,
        error_message: str,
        schema: list[Any],
    ) -> str:
        prompt = f"""
Fix this SQL query for the given schema and dialect.

Return JSON only with the corrected SQL in a field named "sql".
Keep it read-only and use only SELECT or WITH ... SELECT.

Dialect: {self._dialect_for_connection(connection_record)}
Schema:
{self._format_schema(schema)}

Original user request:
{natural_language}

Broken SQL:
{sql}

Database error:
{error_message}
""".strip()

        response_text = self._call_gemini(prompt)
        payload = self._parse_json_response(response_text)
        repaired_sql = str(payload.get("sql", "")).strip()
        self._validate_read_only_sql(repaired_sql)
        return repaired_sql

    def _dialect_for_connection(self, connection_record: StoredConnection) -> str:
        return "sqlite" if connection_record.connection_type == "csv" else connection_record.db_engine

    def _format_schema(self, schema: list[Any]) -> str:
        lines = []
        for table in schema:
            columns = ", ".join(f"{column.name} ({column.type})" for column in table.columns)
            lines.append(f"- {table.name}: {columns}")
        return "\n".join(lines)

    def _call_gemini(self, prompt: str) -> str:
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.5-flash:generateContent"
        )
        body = json.dumps(
            {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": prompt,
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.1,
                    "responseMimeType": "application/json",
                    "responseJsonSchema": {
                        "type": "object",
                        "properties": {
                            "sql": {
                                "type": "string"
                            }
                        },
                        "required": ["sql"],
                    },
                },
            }
        ).encode("utf-8")
        gemini_request = request.Request(
            endpoint,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": settings.gemini_api_key,
            },
        )

        try:
            with request.urlopen(gemini_request, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise ConnectionError(f"Gemini API request failed: {details}") from exc
        except error.URLError as exc:
            raise ConnectionError("Could not reach the Gemini API from the backend.") from exc

        candidates = payload.get("candidates") or []
        if not candidates:
            raise ValueError("Gemini returned no candidates for this query.")

        parts = candidates[0].get("content", {}).get("parts", [])
        text_parts = [part.get("text", "") for part in parts if isinstance(part, dict)]
        response_text = "".join(text_parts).strip()
        if not response_text:
            raise ValueError("Gemini returned an empty response.")
        return response_text

    def _parse_json_response(self, response_text: str) -> dict[str, Any]:
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError("Gemini returned invalid JSON while generating SQL.") from exc
        if not isinstance(payload, dict):
            raise ValueError("Gemini returned an unexpected response shape.")
        return payload

    def _validate_read_only_sql(self, sql: str) -> None:
        normalized = sql.strip().rstrip(";")
        if not normalized:
            raise ValueError("Gemini did not return a SQL query.")
        if ";" in normalized:
            raise ValueError("Only single-statement SQL queries are allowed.")
        if not re.match(r"^(select|with)\b", normalized, flags=re.IGNORECASE):
            raise ValueError("Only read-only SELECT queries are allowed.")

        forbidden_patterns = [
            r"\binsert\b",
            r"\bupdate\b",
            r"\bdelete\b",
            r"\bdrop\b",
            r"\balter\b",
            r"\bcreate\b",
            r"\battach\b",
            r"\bpragma\b",
            r"\breindex\b",
            r"\btruncate\b",
        ]
        for pattern in forbidden_patterns:
            if re.search(pattern, normalized, flags=re.IGNORECASE):
                raise ValueError("Unsafe SQL was generated and blocked.")

    def _execute_sql(self, connection_record: StoredConnection, sql: str) -> tuple[list[str], list[list[Any]]]:
        statement = text(sql)
        with connection_record.engine.connect() as connection:
            result = connection.execute(statement)
            fetched_rows = result.fetchmany(200)
            columns = list(result.keys())
        rows = [list(row) for row in fetched_rows]
        return columns, rows


query_service = QueryService()
