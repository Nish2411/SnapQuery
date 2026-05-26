from fastapi import APIRouter, File, HTTPException, UploadFile, status

from ..schemas.connection import (
    ConnectionSuccessResponse,
    DatabaseConnectionRequest,
    QueryRequest,
    QueryResponse,
)
from ..services.connection_service import connection_service
from ..services.csv_service import csv_service
from ..services.query_service import query_service
from ..services.schema_service import schema_service


router = APIRouter(tags=["connection"])


@router.post(
    "/connect/db",
    response_model=ConnectionSuccessResponse,
    status_code=status.HTTP_200_OK,
)
def connect_database(payload: DatabaseConnectionRequest) -> ConnectionSuccessResponse:
    try:
        connection_record = connection_service.connect_database(payload)
        schema = schema_service.extract_schema(connection_record.engine)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return ConnectionSuccessResponse(
        connection_id=connection_record.connection_id,
        label=connection_record.label,
        connection_type="db",
        engine=connection_record.db_engine,
        schema_=schema,
    )


@router.post(
    "/connect/csv",
    response_model=ConnectionSuccessResponse,
    status_code=status.HTTP_200_OK,
)
def connect_csv(file: UploadFile = File(...)) -> ConnectionSuccessResponse:
    try:
        connection_record = csv_service.connect_csv(file)
        schema = schema_service.extract_schema(connection_record.engine)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return ConnectionSuccessResponse(
        connection_id=connection_record.connection_id,
        label=connection_record.label,
        connection_type="csv",
        engine="sqlite",
        schema_=schema,
    )


@router.post(
    "/query",
    response_model=QueryResponse,
    status_code=status.HTTP_200_OK,
)
def query_data(payload: QueryRequest) -> QueryResponse:
    try:
        return query_service.run_query(
            connection_id=payload.connection_id,
            natural_language=payload.natural_language,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
