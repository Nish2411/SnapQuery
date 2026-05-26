import csv
import io
import re
from dataclasses import dataclass

from fastapi import UploadFile
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool

from ..db.session_store import connection_store


@dataclass
class CsvConnectionRecord:
    connection_id: str
    label: str
    db_engine: str
    engine: Engine


class CsvService:
    def connect_csv(self, upload: UploadFile) -> CsvConnectionRecord:
        if not upload.filename:
            raise ValueError("CSV file must have a filename.")
        if not upload.filename.lower().endswith(".csv"):
            raise ValueError("Only CSV files are supported.")

        raw_bytes = upload.file.read()
        if not raw_bytes:
            raise ValueError("Uploaded CSV file is empty.")

        decoded_text = self._decode_csv(raw_bytes)
        reader = csv.DictReader(io.StringIO(decoded_text))
        if not reader.fieldnames:
            raise ValueError("CSV file must include a header row.")

        original_columns = reader.fieldnames
        sanitized_columns = self._sanitize_columns(original_columns)
        rows = []
        for raw_row in reader:
            if raw_row is None:
                continue
            normalized_row = {
                sanitized_name: (raw_row.get(original_name) or "").strip()
                for original_name, sanitized_name in zip(original_columns, sanitized_columns, strict=False)
            }
            if any(value != "" for value in normalized_row.values()):
                rows.append(normalized_row)

        if not rows:
            raise ValueError("CSV file must contain at least one data row.")

        table_name = self._sanitize_identifier(upload.filename.rsplit(".", 1)[0], fallback="uploaded_data")
        column_types = self._infer_column_types(rows, sanitized_columns)
        engine = self._build_sqlite_engine()
        self._create_table(engine, table_name, column_types)
        self._insert_rows(engine, table_name, rows)

        stored = connection_store.add(
            connection_type="csv",
            db_engine="sqlite",
            engine=engine,
            label=upload.filename,
        )
        return CsvConnectionRecord(
            connection_id=stored.connection_id,
            label=stored.label,
            db_engine=stored.db_engine,
            engine=stored.engine,
        )

    def _decode_csv(self, raw_bytes: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                return raw_bytes.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode the CSV file. Please upload a UTF-8 CSV.")

    def _sanitize_columns(self, columns: list[str]) -> list[str]:
        seen: set[str] = set()
        sanitized = []
        for index, column in enumerate(columns, start=1):
            name = self._sanitize_identifier(column, fallback=f"column_{index}")
            candidate = name
            suffix = 2
            while candidate in seen:
                candidate = f"{name}_{suffix}"
                suffix += 1
            seen.add(candidate)
            sanitized.append(candidate)
        return sanitized

    def _sanitize_identifier(self, value: str, fallback: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", value.strip().lower()).strip("_")
        if not cleaned:
            return fallback
        if cleaned[0].isdigit():
            cleaned = f"col_{cleaned}"
        return cleaned

    def _infer_column_types(self, rows: list[dict[str, str]], columns: list[str]) -> dict[str, str]:
        inferred: dict[str, str] = {}
        for column in columns:
            values = [row[column] for row in rows if row[column] != ""]
            inferred[column] = self._infer_type_for_values(values)
        return inferred

    def _infer_type_for_values(self, values: list[str]) -> str:
        if not values:
            return "TEXT"
        if all(self._is_int(value) for value in values):
            return "INTEGER"
        if all(self._is_float(value) for value in values):
            return "REAL"
        return "TEXT"

    def _is_int(self, value: str) -> bool:
        try:
            int(value)
        except ValueError:
            return False
        return True

    def _is_float(self, value: str) -> bool:
        try:
            float(value)
        except ValueError:
            return False
        return True

    def _build_sqlite_engine(self) -> Engine:
        return create_engine(
            "sqlite://",
            future=True,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

    def _create_table(self, engine: Engine, table_name: str, column_types: dict[str, str]) -> None:
        column_definitions = ", ".join(
            f'"{column_name}" {column_type}' for column_name, column_type in column_types.items()
        )
        statement = text(f'CREATE TABLE "{table_name}" ({column_definitions})')
        with engine.begin() as connection:
            connection.execute(statement)

    def _insert_rows(self, engine: Engine, table_name: str, rows: list[dict[str, str]]) -> None:
        columns = list(rows[0].keys())
        quoted_columns = ", ".join(f'"{column}"' for column in columns)
        placeholders = ", ".join(f":{column}" for column in columns)
        statement = text(
            f'INSERT INTO "{table_name}" ({quoted_columns}) VALUES ({placeholders})'
        )
        with engine.begin() as connection:
            connection.execute(statement, rows)


csv_service = CsvService()
