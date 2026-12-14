from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    DuplicateActiveTicketException,
    InvalidLicensePlateException,
    InvalidParkingDurationException,
    NoSpotsAvailableException,
    ParkingException,
    SpotNotFoundException,
    TicketAlreadyPaidException,
    TicketNotFoundException,
)

_ERROR_MAPPING: dict[type[ParkingException], tuple[int, str]] = {
    SpotNotFoundException: (404, "SPOT_NOT_FOUND"),
    TicketNotFoundException: (404, "TICKET_NOT_FOUND"),
    NoSpotsAvailableException: (409, "NO_SPOTS_AVAILABLE"),
    DuplicateActiveTicketException: (409, "DUPLICATE_ACTIVE_TICKET"),
    TicketAlreadyPaidException: (409, "TICKET_ALREADY_PAID"),
    InvalidLicensePlateException: (400, "INVALID_LICENSE_PLATE"),
    InvalidParkingDurationException: (400, "INVALID_PARKING_DURATION"),
}

_DEFAULT_ERROR: tuple[int, str] = (400, "PARKING_ERROR")


async def parking_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    status_code, error_code = _ERROR_MAPPING.get(type(exc), _DEFAULT_ERROR)
    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc), "error_code": error_code},
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ParkingException, parking_exception_handler)
