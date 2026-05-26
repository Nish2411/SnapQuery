from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy.engine import Engine


@dataclass
class StoredConnection:
    connection_id: str
    connection_type: str
    db_engine: str
    engine: Engine
    label: str


class ConnectionStore:
    def __init__(self) -> None:
        self._connections: dict[str, StoredConnection] = {}

    def add(self, connection_type: str, db_engine: str, engine: Engine, label: str) -> StoredConnection:
        connection_id = str(uuid4())
        stored = StoredConnection(
            connection_id=connection_id,
            connection_type=connection_type,
            db_engine=db_engine,
            engine=engine,
            label=label,
        )
        self._connections[connection_id] = stored
        return stored

    def get(self, connection_id: str) -> StoredConnection | None:
        return self._connections.get(connection_id)


connection_store = ConnectionStore()
