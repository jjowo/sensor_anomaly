# Pump anomaly service

A small HTTP service around Sam's pump anomaly model. It takes one sensor reading as JSON and returns whether it looks abnormal, with a score from 0 to 1.

## Run it

You need Python 3.10 or later (tested on 3.13). From this folder:

**Windows (PowerShell)**

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app:app
```

**macOS / Linux**

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app:app
```

The service runs at http://127.0.0.1:8000. The easiest way to try it is the test page at http://127.0.0.1:8000/docs.

## Run the tests

```
.venv\Scripts\python -m pytest     # Windows
.venv/bin/python -m pytest         # macOS / Linux
```

## Endpoints

### POST /predict

Request:

```json
{"sensor_id": "P-104", "temperature_c": 51.2, "vibration_mm_s": 3.9, "pressure_bar": 5.7}
```

Response:

```json
{"sensor_id": "P-104", "anomaly": true, "score": 0.5368082899889803, "model_version": "1.2.0"}
```

Bad input gets a 422 that names each field with a problem:

```json
{"errors": [{"field": "pressure_bar", "message": "Input should be less than or equal to 100"}]}
```

### GET /health

```json
{"status": "ok", "model_version": "1.2.0"}
```

The parameters load at startup, so if `model_params.json` is missing the service does not start.

## Logs

Each prediction and each rejected reading is logged as a timestamp, a level and a line of JSON:

```
2026-12-17 09:02:49,771 INFO {"event": "prediction", "sensor_id": "P-104", "anomaly": true, "score": 0.5368082899889803, "model_version": "1.2.0"}
2026-12-17 09:02:50,023 WARNING {"event": "rejected", "errors": [{"field": "pressure_bar", "message": "Input should be less than or equal to 100"}]}
```

The model version is in every prediction, so a score can be traced back to the model that produced it.

## What I changed in Sam's code

All in `anomaly_model.py`:

1. **Feature order (this changed the predictions).** The code passed the readings as vibration, temperature, pressure, but the parameters are in the order temperature, vibration, pressure. Temperature was being scaled with vibration's mean and std, so all eight reference examples scored about 1.0 and were flagged as anomalies. The order now comes from `features` in `model_params.json`, and all eight match Sam's expected outputs.
2. **Parameter file path.** It was hardcoded to a folder on Sam's machine. It is now found next to `anomaly_model.py`.
3. **Debug print.** Removed, as it would have added a line to the logs for every reading.

The parameters and the calculation are unchanged.

## Assumptions

- **Limits for impossible values.** These are my guesses, kept wide so that real anomalies are scored and not rejected:

  | Field | Min | Max |
  |---|---|---|
  | `temperature_c` | -50 | 200 |
  | `vibration_mm_s` | 0 | 100 |
  | `pressure_bar` | 0 | 100 |

  Without limits, a very large value (2000 bar, for example) crashes the model with an overflow error.
- **Zero readings are accepted**, because a stopped pump could read zero. The risk is that a dead sensor sending all zeros scores 0.0002 and looks healthy.
- **Types are strict.** A number sent as text, such as `"51.2"`, is rejected and not converted.
- **Extra fields are ignored**, so the gateway can add new ones without breaking the service.
- **Scores are not rounded.** The reference scores have 4 decimal places, so the tests allow a difference of 0.0001.

## Questions for Sam

1. Is the feature order in `model_params.json` the one used in training? The reference examples suggest it is.
2. What are the real operating ranges for each sensor?
3. What does the gateway send when a sensor fails: zeros, nulls or nothing?
4. Was the 0.5 threshold chosen deliberately? P-104 is only just over it, at 0.537. Which is worse, a missed fault or a false alarm?
5. The model was trained on Q3 data only. Does it hold up in other seasons?
6. High pressure lowers the score: 100 bar with the other readings at their averages scores almost 0. Should high pressure be flagged another way?

## What I would do next

- Confirm the limits and the handling of zeros with Sam.
- Use the logged scores to watch for drift, such as the share of anomalies rising over time.
- Include the sensor ID in the log when a reading is rejected, so a faulty sensor is easier to find.
- Add a Dockerfile, and run the tests automatically on every change.
- Run it somewhere that checks `/health` and restarts the service if it stops. At the moment it stays down until someone starts it again.
- Ask the gateway team whether readings are sent again if the service is down. If not, those readings are never scored.
- Agree with the gateway team on authentication and expected traffic, then load test.
