import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

with open(Path(__file__).parent / "reference_examples.json") as f:
    EXAMPLES = json.load(f)

GOOD_READING = EXAMPLES[0]["input"]
JSON_HEADERS = {"Content-Type": "application/json"}


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["input"]["sensor_id"])
def test_reference_examples(example):
    response = client.post("/predict", json=example["input"])
    assert response.status_code == 200
    result = response.json()
    expected = example["expected"]
    assert result["sensor_id"] == expected["sensor_id"]
    assert result["anomaly"] == expected["anomaly"]
    # Sam's scores are rounded to 4 decimal places
    assert result["score"] == pytest.approx(expected["score"], abs=0.0001)
    assert result["model_version"] == "1.2.0"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_version": "1.2.0"}


@pytest.mark.parametrize("field", GOOD_READING)
def test_missing_field(field):
    reading = GOOD_READING.copy()
    del reading[field]
    response = client.post("/predict", json=reading)
    assert response.status_code == 422
    assert response.json()["errors"] == [{"field": field, "message": "Field required"}]


@pytest.mark.parametrize("field, value", [
    ("sensor_id", 101),
    ("sensor_id", ""),
    ("temperature_c", "44.0"),
    ("vibration_mm_s", None),
    ("pressure_bar", True),
    ("temperature_c", -51),
    ("temperature_c", 201),
    ("vibration_mm_s", -0.1),
    ("vibration_mm_s", 101),
    ("pressure_bar", -0.1),
    ("pressure_bar", 2000),
])
def test_bad_value(field, value):
    response = client.post("/predict", json={**GOOD_READING, field: value})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == field


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_nan_and_infinity(value):
    # client's json= refuses NaN, but a gateway could still send it
    body = json.dumps({**GOOD_READING, "pressure_bar": value})
    response = client.post("/predict", content=body, headers=JSON_HEADERS)
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "pressure_bar"


def test_invalid_json():
    response = client.post("/predict", content="{not json", headers=JSON_HEADERS)
    assert response.status_code == 422
    assert response.json()["errors"][0]["message"] == "JSON decode error"


def test_zero_readings_are_accepted():
    # A stopped pump could read zero, so this is scored. See README
    reading = {"sensor_id": "P-101", "temperature_c": 0, "vibration_mm_s": 0, "pressure_bar": 0}
    response = client.post("/predict", json=reading)
    assert response.status_code == 200
    assert response.json()["anomaly"] is False


def test_prediction_is_logged(caplog):
    caplog.set_level("INFO", logger="pump_service")
    response = client.post("/predict", json=GOOD_READING)
    assert json.loads(caplog.messages[0]) == {"event": "prediction", **response.json()}


def test_rejected_reading_is_logged(caplog):
    client.post("/predict", json={**GOOD_READING, "pressure_bar": 2000})
    log = json.loads(caplog.messages[0])
    assert log["event"] == "rejected"
    assert log["errors"][0]["field"] == "pressure_bar"
