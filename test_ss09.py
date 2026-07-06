from typing import Any, Literal
from fastapi import FastAPI, status, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.requests import Request
from pydantic import BaseModel, Field
from collections.abc import Callable
from datetime import datetime, timezone

flights_db:list[dict[str, str | int]] = [
    	{"id": 1, "flight_number": "VN-213", "destination": "Da Nang", "available_seats": 45, "status": "scheduled"},
    	{"id": 2, "flight_number": "VJ-122", "destination": "Phu Quoc", "available_seats": 12, "status": "scheduled"}
]

app = FastAPI(
    title="Bài này được Kiểm tra vào 06/07/2026"
)

get_the_latest_id:Callable[[list[dict[str, str | int]]], int ] = lambda the_list: int(max(flight["id"] for flight in the_list)) + 1

check_the_flight_number_has_in: Callable[[list[dict[str, str |int]], str], bool] = lambda the_list, flight_number: any(flight["flight_number"] == flight_number for flight in the_list)

find_the_flight: Callable[[list[dict[str, str|int]], int ], dict[str, str|int] | None] = lambda the_list, the_flight_id: next((flight for flight in the_list if flight["id"] == the_flight_id), None)

class InputFlightRequest(BaseModel):
    flight_number: str = Field(..., min_length=5, max_length= 10)
    destination: str = Field(..., min_length=1)
    available_seats: int = Field(..., ge=1)

def unifided_envelope(status_code:int, message:str, data: Any, error: Any, path: str):
    return JSONResponse(
        status_code= status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "data": data,
            "error": error,
            "path": path
        }
    )
    
    
@app.exception_handler(HTTPException)
async def get_the_error(request: Request, exc: HTTPException):
    return unifided_envelope(
        status_code=exc.status_code,
        message=exc.detail,
        error="ERR-AIR-02: Target flight ID is missing from system scope." if exc.status_code == 404 else "ERR-AIR-01: Flight number conflict in current active schedule database.",
        data=None,
        path= request.url.path
    )
@app.exception_handler(Exception)
async def get_global_exception(request: Request, exc: Exception):
    return unifided_envelope(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Mãy chủ bị lỗi ! Vui lòng chờ đợi",
        data= None ,
        error="INTERNAL SERVER ERROR",
        path=request.url.path
    )
@app.exception_handler(RequestValidationError)
async def get_validate_error(request: Request, exc: RequestValidationError):
    return unifided_envelope(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        message="Dữ liệu không hợp lệ",
        data= None,
        error= exc.errors,
        path=request.url.path
    )
@app.get("/flights",tags=["Get_or_filter_flight"] ,status_code=status.HTTP_200_OK)
async def get_all_flight(request:Request, statu:Literal["scheduled", "delayed", "landed"] = Query(None)):
    result = [
        item for item in flights_db 
        if (not status or item["status"] == statu)
    ]
    return unifided_envelope(
        status_code =  status.HTTP_200_OK,
        message="Lấy danh sách chuyến bay thành công !",
        data = result,
        error= None,
        path=request.url.path
    )
    
@app.post("/flights", tags= ["Add_new_flight"], status_code=status.HTTP_201_CREATED)
async def add_new_flight(request: Request, new_flight: InputFlightRequest):
    if check_the_flight_number_has_in(flights_db, new_flight.flight_number):
        raise HTTPException(
            status_code= status.HTTP_400_BAD_REQUEST,
            detail="Lỗi ! Mã số máy bay đã bị trùng !"
        )
    flights_db.append(
        {
            "id": get_the_latest_id(flights_db),
            **new_flight.model_dump(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "scheduled"
        }
    )
    return unifided_envelope(
        status_code=status.HTTP_201_CREATED,
        message="Khởi tạo chuyến bay mới thành công!",
        data= flights_db[-1],
        error=None,
        path=request.url.path
    )
    
@app.delete("/flights/{flight_id}", status_code=status.HTTP_200_OK)
async def delete_a_flight(request:Request, flight_id: int):
    the_delete_flight = find_the_flight(flights_db, flight_id)
    if the_delete_flight is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lỗi: Không tìm thấy mã chuyến bay yêu cầu để hủy!"
        )
    flights_db.remove(the_delete_flight)
    return unifided_envelope(
        status_code=status.HTTP_200_OK,
        message="Hủy chuyến bay thành công",
        data=None,
        error=None,
        path=request.url.path
    )