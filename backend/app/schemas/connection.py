from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


SupportedDatabaseEngine = Literal["mysql", "postgresql", "sqlite"]


class DatabaseConnectionRequest(BaseModel):
    engine: SupportedDatabaseEngine
    host: str | None = None
    port: int | None = None
    user: str | None = None
    password: str | None = None
    database: str = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_fields_for_engine(self) -> "DatabaseConnectionRequest":
        if self.engine == "sqlite":
            return self

        missing_fields = []
        if not self.host:
            missing_fields.append("host")
        if not self.user:
            missing_fields.append("user")

        if missing_fields:
            fields = ", ".join(missing_fields)
            raise ValueError(f"Missing required field(s) for {self.engine}: {fields}")

        return self


class SchemaColumn(BaseModel):
    name: str
    type: str


class SchemaTable(BaseModel):
    name: str
    columns: list[SchemaColumn]


class ConnectionSuccessResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    connection_id: str
    label: str
    connection_type: Literal["db", "csv"]
    engine: SupportedDatabaseEngine
    schema_: list[SchemaTable] = Field(alias="schema")


class QueryRequest(BaseModel):
    connection_id: str = Field(..., min_length=1)
    natural_language: str = Field(..., min_length=1, alias="naturalLanguage")


class QueryResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    sql: str
    columns: list[str]
    rows: list[list[Any]]
    row_count: int = Field(alias="rowCount")
