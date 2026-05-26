from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from ..schemas.connection import SchemaColumn, SchemaTable


class SchemaService:
    def extract_schema(self, engine: Engine) -> list[SchemaTable]:
        inspector = inspect(engine)
        schema_tables: list[SchemaTable] = []

        for table_name in inspector.get_table_names():
            columns = inspector.get_columns(table_name)
            schema_tables.append(
                SchemaTable(
                    name=table_name,
                    columns=[
                        SchemaColumn(
                            name=column["name"],
                            type=str(column["type"]),
                        )
                        for column in columns
                    ],
                )
            )

        return schema_tables


schema_service = SchemaService()
