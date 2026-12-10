# platform-control-plane

FastAPI service exposing the internal platform's service catalog and a
deployment-trigger API used by product teams and ChatOps.

## Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8080
open http://localhost:8080/docs
```

## Configuration

| Variable          | Default                  | Description                       |
|-------------------|--------------------------|-----------------------------------|
| `CP_ENVIRONMENT`  | `local`                  | `local`, `dev`, `staging`, `prod` |
| `CP_LOG_LEVEL`    | `INFO`                   | Root log level                    |
| `CP_DOCS_ENABLED` | `true`                   | Serve OpenAPI docs                |
