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

## API

| Method | Path                                          | Auth   | Description                          |
|--------|-----------------------------------------------|--------|--------------------------------------|
| GET    | `/healthz`                                    | -      | Liveness (no dependency checks)      |
| GET    | `/readyz`                                     | -      | Readiness (runs dependency checks)   |
| GET    | `/metrics`                                    | -      | Prometheus metrics                   |
| GET    | `/api/v1/services`                            | -      | List catalog (filter `team`, paginate) |
| POST   | `/api/v1/services`                            | Bearer | Register a service                   |
| GET    | `/api/v1/services/{name}`                     | -      | Get a service                        |
| PATCH  | `/api/v1/services/{name}`                     | Bearer | Partially update a service           |
| DELETE | `/api/v1/services/{name}`                     | Bearer | Deregister a service                 |
| POST   | `/api/v1/services/{name}/deployments`         | Bearer | Trigger a deployment (202)           |
| GET    | `/api/v1/services/{name}/deployments`         | -      | Deployment history                   |
| GET    | `/api/v1/deployments/{id}`                    | -      | Deployment status                    |
| POST   | `/api/v1/deployments/{id}/cancel`             | Bearer | Cancel a pending deployment          |

Errors are returned as `application/problem+json` (RFC 9457).

## Container

```bash
docker build --target test .                 # run the test suite in the build
docker build -t platform-control-plane:dev . # runtime image (non-root, uid 10001)
docker run --rm -p 8080:8080 -e CP_AUTH_ENABLED=false platform-control-plane:dev
```

## Configuration

| Variable          | Default                  | Description                       |
|-------------------|--------------------------|-----------------------------------|
| `CP_ENVIRONMENT`  | `local`                  | `local`, `dev`, `staging`, `prod` |
| `CP_LOG_LEVEL`    | `INFO`                   | Root log level                    |
| `CP_DOCS_ENABLED` | `true`                   | Serve OpenAPI docs                |
| `CP_AUTH_ENABLED` | `true`                   | Require bearer tokens on mutations |
| `CP_API_TOKEN_HASHES` | `{}`                 | JSON `{"principal": "<sha256 hex>"}` |
| `CP_DEPLOYER`     | `dry-run`                | `dry-run` or `github`             |
| `CP_GITHUB_TOKEN` | -                        | Token with contents:write on the GitOps repo |
| `CP_GITOPS_REPOSITORY` | `siyaduttsharma/devops-platform` | GitOps repository   |
| `CP_GITOPS_VALUES_PATH` | `deploy/helm/{service}/values-{environment}.yaml` | Values file template |

Generate a token hash with:

```bash
python -c 'import hashlib,secrets; t=secrets.token_urlsafe(32); print(t); print(hashlib.sha256(t.encode()).hexdigest())'
```
