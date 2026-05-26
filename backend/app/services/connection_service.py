from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL
from sqlalchemy.exc import SQLAlchemyError

from ..db.session_store import connection_store
from ..schemas.connection import DatabaseConnectionRequest


@dataclass
class ConnectionRecord:
    connection_id: str
    label: str
    db_engine: str
    engine: Engine


class ConnectionService:
    def connect_database(self, payload: DatabaseConnectionRequest) -> ConnectionRecord:
        sqlalchemy_engine = self._create_sqlalchemy_engine(payload)
        self._test_connection(sqlalchemy_engine)

        label = self._build_label(payload)
        return connection_store.add(
            connection_type="db",
            db_engine=payload.engine,
            engine=sqlalchemy_engine,
            label=label,
        )

    def _create_sqlalchemy_engine(self, payload: DatabaseConnectionRequest) -> Engine:
        if payload.engine == "sqlite":
            connection_url = f"sqlite:///{payload.database}"
            return create_engine(connection_url, future=True)

        drivername = {
            "mysql": "mysql+pymysql",
            "postgresql": "postgresql+psycopg",
        }[payload.engine]

        url = URL.create(
            drivername=drivername,
            username=payload.user,
            password=payload.password or "",
            host=payload.host,
            port=payload.port,
            database=payload.database,
        )
        return create_engine(url, future=True, pool_pre_ping=True)

    def _test_connection(self, engine: Engine) -> None:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            raise ConnectionError("Could not connect to the database with the provided details.") from exc

    def _build_label(self, payload: DatabaseConnectionRequest) -> str:
        if payload.engine == "sqlite":
            return payload.database

        host = payload.host or "localhost"
        database = payload.database
        user = payload.user or "user"
        return f"{payload.engine}://{user}@{host}/{database}"


connection_service = ConnectionService()
