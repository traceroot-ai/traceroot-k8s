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
| `mcp.securityGroupIds` | EKS only: run the MCP pods in these security groups (up to 5, created outside the chart) instead of the cluster group, so they cannot reach the databases |
| `web.trustedProxyCidrs` | proxy ranges in front of the web app, so sign-in rate limits see the real client address |
| `postgresql.*`, `redis.*`, `clickhouse.*`, `s3.*` | external service connection details |
| `*.existingSecret` / `secretKeys` | names of the Kubernetes Secrets holding credentials |

Secrets are referenced by name, never set as values in this chart.

## Contributing

Chart changes are released automatically on merge to `main` — bump `version` in `Chart.yaml`
in the same PR.
