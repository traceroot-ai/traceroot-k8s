"""Chart guard: the MCP pods' own security groups, through an EKS SecurityGroupPolicy."""

import shutil
import subprocess

import pytest
import yaml

from conftest import _CHART

pytestmark = pytest.mark.skipif(shutil.which("helm") is None, reason="helm not installed")

_ON = (
    "--set", "mcp.enabled=true",
    "--set", "mcp.host=mcp.example.com",
    "--set", "betterAuth.url=https://app.example.com",
)  # fmt: skip


def _render(*extra: str) -> list[dict]:
    out = subprocess.run(
        ["helm", "template", "traceroot", _CHART, "--set", "ingress.host=example.com", *extra],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [doc for doc in yaml.safe_load_all(out) if doc]


def _ids(*ids: str) -> tuple[str, str]:
    return ("--set", "mcp.securityGroupIds={" + ",".join(ids) + "}")


def _policies(docs):
    return [d for d in docs if d["kind"] == "SecurityGroupPolicy"]


def _pod_annotations(docs):
    mcp = next(d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] == "traceroot-mcp")
    return mcp["spec"]["template"]["metadata"].get("annotations", {})


def test_no_policy_or_pod_annotation_without_ids():
    assert _policies(_render()) == []
    docs = _render(*_ON)
    assert _policies(docs) == []
    assert _pod_annotations(docs) == {}


def test_no_policy_when_mcp_is_disabled():
    assert _policies(_render(*_ids("sg-0123456789abcdef0"))) == []


def test_ids_render_a_policy_selecting_exactly_the_mcp_pods():
    docs = _render(*_ON, *_ids("sg-0123456789abcdef0", "sg-01234567"))
    (policy,) = _policies(docs)
    assert policy["apiVersion"] == "vpcresources.k8s.aws/v1beta1"
    assert policy["metadata"]["name"] == "traceroot-mcp"
    assert policy["spec"]["securityGroups"]["groupIds"] == ["sg-0123456789abcdef0", "sg-01234567"]

    selector = policy["spec"]["podSelector"]["matchLabels"]
    assert selector == {"app.kubernetes.io/instance": "traceroot", "app": "mcp"}
    # The selector picks the MCP pods and no other Deployment's.
    for d in docs:
        if d["kind"] != "Deployment":
            continue
        labels = d["spec"]["template"]["metadata"]["labels"]
        matched = all(labels.get(k) == v for k, v in selector.items())
        assert matched == (d["metadata"]["name"] == "traceroot-mcp"), d["metadata"]["name"]


def test_the_policy_is_a_hook_so_it_exists_before_the_mcp_pods():
    (policy,) = _policies(_render(*_ON, *_ids("sg-0123456789abcdef0")))
    annotations = policy["metadata"]["annotations"]
    assert annotations["helm.sh/hook"] == "pre-install,pre-upgrade"
    assert annotations["helm.sh/hook-delete-policy"] == "before-hook-creation"
    # After the service account hook and every migration Job.
    assert int(annotations["helm.sh/hook-weight"]) > 5


def test_changing_the_ids_replaces_the_mcp_pods():
    one = _pod_annotations(_render(*_ON, *_ids("sg-0123456789abcdef0")))
    two = _pod_annotations(_render(*_ON, *_ids("sg-0123456789abcdef1")))
    both = _pod_annotations(_render(*_ON, *_ids("sg-0123456789abcdef0", "sg-0123456789abcdef1")))
    reordered = _pod_annotations(_render(*_ON, *_ids("sg-0123456789abcdef1", "sg-0123456789abcdef0")))
    key = "checksum/security-group-ids"
    assert len({one[key], two[key], both[key]}) == 3
    assert both[key] == reordered[key]


@pytest.mark.parametrize(
    "ids, message",
    [
        ([f"sg-0123456{i}" for i in range(10, 16)], "at most 5 ids"),
        (["sg-0123456789ABCDEF0"], "must be security group ids"),
        (["sg-0123"], "must be security group ids"),
        (["sg-0123456789abcdef01"], "must be security group ids"),
        (["0123456789abcdef0"], "must be security group ids"),
        (["sg-0123456789abcdef0", "subnet-0123456789abcdef0"], "must be security group ids"),
    ],
)
def test_bad_ids_fail_the_render(ids, message):
    result = subprocess.run(
        ["helm", "template", "traceroot", _CHART, "--set", "ingress.host=example.com", *_ON, *_ids(*ids)],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert message in result.stderr


def test_a_single_id_given_as_a_string_fails_the_render():
    result = subprocess.run(
        ["helm", "template", "traceroot", _CHART, "--set", "ingress.host=example.com", *_ON,
         "--set", "mcp.securityGroupIds=sg-0123456789abcdef0"],
        capture_output=True,
        text=True,
    )  # fmt: skip
    assert result.returncode != 0
    assert "must be a list" in result.stderr
