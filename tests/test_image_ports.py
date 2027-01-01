"""Check the image contract locally and optionally exercise a freshly built image."""

import json
import os
import shlex
import subprocess
import time
from pathlib import Path

import pytest


def test_listener_and_probe_share_port_contract():
    lines = (Path(__file__).resolve().parents[1] / "Dockerfile").read_text().splitlines()
    assert "EXPOSE 8001" in lines
    command = json.loads(next(line[4:] for line in lines if line.startswith("CMD [")))
    assert command[:2] == ["sh", "-c"]
    assert shlex.split(command[2])[-2:] == ["--port", "${PORT:-8001}"]
    probe = next(line.strip()[4:] for line in lines if line.strip().startswith("CMD python"))
    assert 'localhost:{os.environ.get("PORT", 8001)}/health' in shlex.split(probe)[2]


@pytest.mark.parametrize("override", [None, "8002"], ids=["default", "compose"])
def test_image_health(override):
    image = os.environ.get("TALOS_AUDIT_TEST_IMAGE")
    if not image:
        pytest.skip("Set TALOS_AUDIT_TEST_IMAGE to a locally built audit image")
    args = ["docker", "run", "--pull=never", "-d", "--network", "none"]
    if override:
        args.extend(["-e", f"PORT={override}"])
    container = subprocess.check_output([*args, "--", image], text=True).strip()
    try:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            info = subprocess.check_output(["docker", "inspect", container], timeout=10)
            state = json.loads(info)[0]["State"]
            assert state["Running"], "Audit service exited before becoming healthy"
            if state["Health"]["Status"] == "healthy":
                break
            time.sleep(1)
        else:
            pytest.fail("Image health check failed to pass within 90 seconds")

        url = f"http://localhost:{override or 8001}/health"
        probe = f"import urllib.request; print(urllib.request.urlopen({url!r}, timeout=3).read().decode())"
        output = subprocess.check_output(
            ["docker", "exec", container, "python", "-c", probe], timeout=10
        )
        assert json.loads(output)["service"] == "audit-service"
    finally:
        subprocess.run(["docker", "rm", "-f", container], check=True, timeout=15)
