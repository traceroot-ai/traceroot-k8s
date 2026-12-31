# traceroot-k8s

Kubernetes configuration and Helm chart for [traceroot](https://github.com/traceroot-ai/traceroot).

## Install

```bash
helm repo add traceroot https://traceroot-ai.github.io/traceroot-k8s
helm repo update
helm install traceroot traceroot/traceroot -f my-values.yaml
```

## Requirements

The chart deploys the application only. It expects PostgreSQL, ClickHouse, Redis, and an
S3-compatible object store to exist already, and reads their credentials from Kubernetes
Secrets you provide.

To provision that infrastructure on AWS as well, use
[traceroot-terraform-aws](https://github.com/traceroot-ai/traceroot-terraform-aws), which
installs this chart for you.

## Configuration

See [`charts/traceroot/values.yaml`](charts/traceroot/values.yaml) for the full set of values. The ones most operators change:

| Value | Purpose |
|---|---|
| `image.tag` | application version to run |
| `ingress.host` | public hostname |
| `ingress.blockInternalRoutes` | keep `/api/v1/internal` off the load balancer (default `true`) |
| `mcp.enabled`, `mcp.host` | run the hosted MCP server at `https://<mcp.host>/mcp` for AI assistants, and turn on the web app's sign-in for them (needs `betterAuth.url` and a certificate covering `mcp.host`) |
| `web.trustedProxyCidrs` | proxy ranges in front of the web app, so sign-in rate limits see the real client address |
| `postgresql.*`, `redis.*`, `clickhouse.*`, `s3.*` | external service connection details |
| `*.existingSecret` / `secretKeys` | names of the Kubernetes Secrets holding credentials |

Secrets are referenced by name, never set as values in this chart.

## Contributing

Chart changes are released automatically on merge to `main` — bump `version` in `Chart.yaml`
in the same PR.

### Upgrading to 1.3

The application and migration images default to GHCR with the chart's
`appVersion`. Override each service's `image.repository` and `image.tag`
to retain a private registry. Set both `billing.enabled: true` and
`enableBilling: "true"` with a private billing image to retain billing.
The browser uses the Ingress path `/api/v1` so REST receives the session
cookie for the UI hostname. Keep this route when REST runs on a different
hostname. CORS alone cannot share the session cookie across hosts.
For a separate port on the same hostname, set `web.publicApiUrl` to the
full public API base and allow the UI origin in REST CORS. Keep cluster
addresses server-side.

Before publishing the chart, set `appVersion` to the verified public
image tag (without a leading v) and check all eight images pull anonymously.
