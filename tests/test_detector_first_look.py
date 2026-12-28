"""Chart guard: detector.firstLookSchedulerEnabled=false turns First look off.

The detector worker runs First look unless FIRST_LOOK_SCHEDULER_ENABLED turns it
off, so a ``false`` that gets lost on the way leaves it running with no sign of why.
"""

import shutil

import pytest

from test_mcp import _render_docs

_ENV = "FIRST_LOOK_SCHEDULER_ENABLED"
# First look only runs with Loops on, and an install turns those on in additionalEnv.
_LOOPS_ON = (
    "--set", "additionalEnv[0].name=LOOP_SCHEDULER_ENABLED",
    "--set-string", "additionalEnv[0].value=true",
)  # fmt: skip


@pytest.mark.skipif(shutil.which("helm") is None, reason="helm not installed")
@pytest.mark.parametrize(
    ("args", "sent"),
    [
        # On is the worker's own default, so existing installs get nothing new.
        ((), []),
        (("--set", "detector.firstLookSchedulerEnabled=false"), ["false"]),
        # As a string, the way the Terraform module passes enableBilling.
        (("--set-string", "detector.firstLookSchedulerEnabled=false"), ["false"]),
        # `helm upgrade --reuse-values` from an older chart leaves the key out.
        (("--set", "detector.firstLookSchedulerEnabled=null"), []),
        # additionalEnv wins: with the name listed twice, an upgrade can fail or lose its entry.
        (
            (
                "--set", "detector.firstLookSchedulerEnabled=false",
                "--set", f"additionalEnv[1].name={_ENV}",
                "--set-string", "additionalEnv[1].value=true",
            ),
            ["true"],
        ),
    ],
)  # fmt: skip
def test_only_false_is_sent_and_never_twice(args, sent):
    docs = _render_docs(*_LOOPS_ON, *args)
    detector = next(d for d in docs if d["metadata"]["name"] == "traceroot-detector")
    # The list itself: the env_by_deployment fixture would hide a name listed twice.
    env = detector["spec"]["template"]["spec"]["containers"][0]["env"]
    assert [e["value"] for e in env if e["name"] == _ENV] == sent
