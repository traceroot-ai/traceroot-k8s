"""Keep cluster DNS out of browser requests through the Ingress."""

import shutil

import pytest


@pytest.mark.skipif(shutil.which("helm") is None, reason="helm not installed")
@pytest.mark.parametrize("override", [None, "https://api.example.com/api/v1"])
def test_web_api_routes(env_by_deployment, override: str | None) -> None:
    args = ["--set-string", f"web.publicApiUrl={override}"] if override else []
    web = env_by_deployment(*args)["traceroot-web"]
    assert web["NEXT_PUBLIC_API_URL"]["value"] == (override or "/api/v1")
    assert web["BACKEND_INTERNAL_URL"]["value"] == "http://traceroot-rest:8000"
