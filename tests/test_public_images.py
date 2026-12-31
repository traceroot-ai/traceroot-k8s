"""Exercise image selection and billing defaults on real rendered resources."""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

CHART = Path(__file__).parents[1] / "charts/traceroot"


@pytest.mark.skipif(shutil.which("helm") is None, reason="helm not installed")
def test_self_host_defaults(env_by_deployment):
    rendered = subprocess.check_output(
        [
            "helm",
            "template",
            "traceroot",
            str(CHART),
            "--set",
            "ingress.host=example.com,mcp.enabled=true,mcp.host=mcp.example.com,betterAuth.url=https://example.com",
        ],
        text=True,
    )
    version = yaml.safe_load((CHART / "Chart.yaml").read_text())["appVersion"]
    for name in (
        "web",
        "rest",
        "worker",
        "agent",
        "detector",
        "mcp",
        "migrate-postgres",
        "migrate-clickhouse",
    ):
        assert f"ghcr.io/traceroot-ai/traceroot-{name}:{version}" in rendered
    env = env_by_deployment()
    assert "traceroot-billing" not in env
    for name in ("web", "rest"):
        assert env[f"traceroot-{name}"]["ENABLE_BILLING"]["value"] == "false"
    enabled = env_by_deployment(
        "--set",
        "billing.enabled=true,enableBilling=true,billing.image.repository=example.org/billing",
    )
    assert "traceroot-billing" in enabled
    assert enabled["traceroot-web"]["ENABLE_BILLING"]["value"] == "true"
