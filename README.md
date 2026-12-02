# Demo 05 — NetPulse inventory dashboard

This stage implements the Hands-on 05 inventory dashboard and the backend
capabilities from the earlier NetPulse exercises. FastAPI uses a service and
SQLAlchemy repository with SQLite, structured JSON request logs, and
`X-Request-ID` tracing. The React dashboard remains read-only, with live
total/online/offline cards and the inventory table. Registration and React
filter controls are added to the dashboard in Demo 06.

The learner document's exact 15 devices are inserted idempotently; existing
records are not deleted or overwritten. This standalone snapshot was created
without the learner's Hands-on 1–4 database. It keeps its existing UUID device
IDs and current response schema (`id`), rather than replacing them with the
trainer archive's different `device_id` schema.

## Run the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m scripts.seed_devices
python -m scripts.seed_devices
python -m uvicorn app.main:app --reload
```

The second seed run should report `inserted=0, skipped=15`. API docs:
`http://127.0.0.1:8000/docs`.

The list endpoint supports `status`, `device_type`, `search`, `limit` (1–100)
and `offset` (0 or greater). It sorts by device ID before pagination. No
pagination parameters returns all matches; offset alone uses the default page
size of 20, configurable with `NETPULSE_DEFAULT_PAGE_SIZE` (1–100).

Earlier backend workflows are available in Swagger:

- `POST /devices` registers a device, generates a UUID, and rejects duplicate
  names or IP addresses with HTTP 409.
- `GET /devices/{id}` retrieves one device; `GET /devices/summary` provides
  device totals by status and type.
- `GET /devices/{id}/probe` is a **simulation**, not a real network check: the
  last byte of the IP address determines reachable (even) or unreachable (odd).
- `PATCH /devices/{id}/status` changes status. An online-to-offline transition
  records one alert, visible through `GET /alerts`; repeating the same status
  does not add another alert.

The learner lab's evidence (test output, both seed runs, Swagger response,
dashboard and frontend build) must still be captured separately if required for
submission.

## Run the dashboard

In another terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). The dashboard reads from
the API; it does not embed the sample data.
