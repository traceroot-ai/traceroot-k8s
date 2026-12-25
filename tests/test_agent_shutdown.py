import os
import shutil
import subprocess

import pytest
import yaml

_CHART = os.path.join(os.path.dirname(__file__), "..", "charts", "traceroot")


@pytest.mark.skipif(shutil.which("helm") is None, reason="helm not installed")
@pytest.mark.parametrize(
    ("args", "seconds"),
    [((), 60), (("--set", "agent.terminationGracePeriodSeconds=90"), 90)],
)
def test_agent_has_time_to_delete_its_sandboxes(args, seconds):
    out = subprocess.run(
        ["helm", "template", "traceroot", _CHART, "--set", "ingress.host=example.com", *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    agent = next(
        doc
        for doc in yaml.safe_load_all(out)
        if doc and doc["kind"] == "Deployment" and doc["metadata"]["name"] == "traceroot-agent"
    )
    assert agent["spec"]["template"]["spec"]["terminationGracePeriodSeconds"] == seconds
