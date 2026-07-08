# Deployment

Container images, Kubernetes manifests and a Helm chart for the Enterprise
Knowledge Assistant.

## Images

| Image | Build context | Notes |
|-------|---------------|-------|
| `eka-api` | `.` (root `Dockerfile`) | Multi-stage, non-root, runs Alembic migrations on start (toggle with `EKA_RUN_MIGRATIONS`), then `uvicorn` with workers. |
| `eka-frontend` | `frontend/` | Next.js standalone output on `node:20-alpine`, non-root. |

```bash
make docker-build                 # build both images locally
```

## Docker Compose (full stack)

Infra (`make up`) is always on the default profile; the app and monitoring are
behind Compose profiles:

```bash
make stack        # infra + API (:8000) + frontend (:3000) + Prometheus/Grafana
make stack-down
```

## Kubernetes (raw manifests)

Assumes PostgreSQL, Redis and Qdrant are reachable in-cluster (managed services
or their own charts) at the hosts in `k8s/configmap.yaml`.

```bash
kubectl apply -f deploy/k8s/namespace.yaml
kubectl apply -f deploy/k8s/configmap.yaml
kubectl apply -f deploy/k8s/secret.example.yaml   # replace with real secrets
kubectl apply -f deploy/k8s/                       # migrations Job, deployments, services, HPA, ingress
```

## Helm (recommended)

```bash
helm lint deploy/helm/eka
helm upgrade --install eka deploy/helm/eka \
  --namespace eka --create-namespace \
  --set api.image.tag=v0.1.0 \
  --set frontend.image.tag=v0.1.0
```

Key values: `api.image.*`, `frontend.image.*`, `api.autoscaling.*`, `config.*`
(ConfigMap env), `secrets.*` (create inline or reference `existingSecret`),
`ingress.*`. Migrations run as a Helm `pre-install`/`pre-upgrade` hook Job; the
API pods then start with `EKA_RUN_MIGRATIONS=false`.

## CI/CD

- **CI** (`.github/workflows/ci.yml`): backend lint/types/tests (PostgreSQL
  service, Alembic up/down), frontend lint/typecheck/build, `helm lint` +
  `helm template`.
- **Release** (`.github/workflows/release.yml`): on `v*` tags, builds & pushes
  both images to GHCR, then `helm upgrade --install` (needs a `KUBE_CONFIG`
  secret and a `production` environment).
