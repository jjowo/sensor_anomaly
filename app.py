from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from anomaly_model import PARAMS, predict

app = FastAPI(title="Pump anomaly service")


class Reading(BaseModel):
    model_config = ConfigDict(strict=True, allow_inf_nan=False)

    sensor_id: str = Field(min_length=1)
    # Limits are deliberately wide guesses, to be confirmed with Sam
    temperature_c: float = Field(ge=-50, le=200)
    vibration_mm_s: float = Field(ge=0, le=100)
    pressure_bar: float = Field(ge=0, le=100)


@app.exception_handler(RequestValidationError)
def validation_error(request, exc):
    # FastAPI echoes the bad input by default, which crashes on NaN/Infinity
    errors = [{"field": e["loc"][-1], "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"errors": errors})


@app.get("/health")
def health():
    return {"status": "ok", "model_version": PARAMS["version"]}


@app.post("/predict")
def predict_reading(reading: Reading):
    return predict(reading.model_dump())
