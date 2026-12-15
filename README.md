# Ensembl Web Metadata API
Metadata API for new Ensembl website (https://beta.ensembl.org)

Project is managed with uv.
If you don't have it:
```bash
pipx install uv
# This should also give you optional dev dependencies
uv sync --locked
cp .env.sample .env
# Look at .env, edit as appropriate
# ensure the metadata DuckDB is copied to ./data/duck_meta.db
uv run uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

### Build and run with Docker/podman
```bash
sudo podman build --tag=duck-meta .
cp .env.sample .env
vi .env # add values for redis or database settings as needed
sudo podman run -it --env-file .env --mount type=bind,src=./data,dst=/data -p 8014:8014 duck-meta:latest
```

The container image installs dependencies at build time and starts `uvicorn`
directly from the built virtual environment. Do not change the container
startup command to `uv run ...`, because that triggers dependency resolution at
runtime.

### Run together with Redis
```bash
vi .env # add values for PORT / enable or disable redis
sudo podman-compose up
```

### Run unit tests:
```bash
uv run pytest
```

### Readiness

`GET /readyz` returns `200 {"status":"ready"}` when a lightweight `SELECT 1`
query succeeds against the metadata database, or `503 {"status":"not ready"}`
if the check fails. Redis is optional (requests fall back to the database), so it
does not gate readiness. The endpoint is outside the `/api` prefix.

Deployment manifests are maintained in Gitlab's `ensembl-k8s-manifests` under `ensembl-web/ensembl-k8s-manifests/-/blob/k8s123-migration/ensembl-web-metadata-api/deployment.yaml`
on the `k8s123-migration` branch. The shared CI templates clone that branch,
select the application directory using `${BE_MANIFEST_DIR:-${CI_PROJECT_TITLE}}`,
and apply environment overrides from `env/` (review deployments use `env/dev/`).
This repo's `k8s/` directory is not used by that deployment pipeline.

The readiness probe in the shared deployment checks `/readyz` on port 8014
every 5 seconds, with a 2-second timeout. A failed check marks the pod unready;
a successful check makes it eligible for traffic again.
Readiness requires another ready pod to maintain service during restarts.

### Format code
```bash
uv run black src/api
```

### Dependency management
```bash
# Add/remove project dependency
uv add httpx
uv remove httpx
# Dev dependency
uv add --dev httpx
# Alternative
uv add httpx --group dev
uv remove --dev httpx
# List dependencies
uv tree

# A venv is managed by uv. You don't need an extra one. You don't have to
# activate it. pyproject.toml is updated for you. A uv.lock file is written and
# kept up to date. Changes to uv.lock should be committed to git.
```
