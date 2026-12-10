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
