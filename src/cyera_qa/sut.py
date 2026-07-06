"""Per-run SUT lifecycle.

Each test run boots its own isolated SUT instance (unique ports + its own DB)
so concurrent runs/users on one machine never collide. Within a run, workers
share this instance and isolate via runId.

Modes (SUT_MODE):
  native   - spawn apps/api (tsx) + apps/web (vite) on free ports (default here)
  docker   - docker compose with a unique project name + port env (standard)
  external - reuse an already-running SUT from API_URL/BASE_URL (CI/shared)
"""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any, cast

def _state_file() -> Path:
    """Per-run state path, shared with xdist workers via CYERA_SUT_STATE (workers
    inherit the controller's environment), so concurrent runs never collide."""
    env = os.environ.get("CYERA_SUT_STATE")
    if env:
        return Path(env)
    return Path(tempfile.gettempdir()) / f"cyera-sut-state-{os.getpid()}.json"


def _free_port() -> int:
    s = socket.socket()
    s.bind(("", 0))
    port = int(s.getsockname()[1])
    s.close()
    return port


def _sut_dir() -> Path:
    default = Path.cwd().parent.parent / "platform-home-assignment"
    return Path(os.environ.get("SUT_DIR", str(default))).resolve()


def _mode() -> str:
    m = (os.environ.get("SUT_MODE") or "").lower()
    if m in ("native", "docker", "external"):
        return m
    if os.environ.get("API_URL") and os.environ.get("BASE_URL"):
        return "external"
    return "native"


def _wait_http(url: str, timeout: float = 60.0) -> None:
    deadline = time.monotonic() + timeout
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:  # noqa: S310
                if resp.status == 200:
                    return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
        time.sleep(0.5)
    raise RuntimeError(f"SUT not ready at {url} within {timeout}s (last error: {last_err})")


def read_state() -> dict[str, Any] | None:
    try:
        return cast(dict[str, Any], json.loads(_state_file().read_text()))
    except Exception:  # noqa: BLE001
        return None


def _write_state(state: dict[str, Any]) -> None:
    # Pin a per-run state path and expose it to workers via env.
    os.environ.setdefault(
        "CYERA_SUT_STATE",
        str(Path(tempfile.gettempdir()) / f"cyera-sut-state-{os.getpid()}.json"),
    )
    _state_file().write_text(json.dumps(state, indent=2))
    os.environ["API_URL"] = state["apiUrl"]
    os.environ["BASE_URL"] = state["baseUrl"]


def launch() -> None:
    """Boot the per-run SUT instance and persist its coordinates."""
    mode = _mode()

    if mode == "external":
        api_url = os.environ["API_URL"]
        base_url = os.environ["BASE_URL"]
        _wait_http(f"{api_url}/api/health")
        _write_state({"mode": mode, "apiUrl": api_url, "baseUrl": base_url})
        return

    run_id = f"{int(time.time() * 1000):x}_{os.getpid()}"
    api_port = int(os.environ.get("API_PORT") or _free_port())
    web_port = int(os.environ.get("WEB_PORT") or _free_port())
    api_url = f"http://localhost:{api_port}"
    base_url = f"http://localhost:{web_port}"
    sut = _sut_dir()

    if mode == "docker":
        project = f"cyera_{run_id}"
        subprocess.run(
            ["docker", "compose", "-p", project, "up", "-d", "--wait"],
            cwd=sut,
            check=True,
            env={**os.environ, "API_PORT": str(api_port), "WEB_PORT": str(web_port)},
        )
        _wait_http(f"{api_url}/api/health")
        _wait_http(base_url)
        _write_state(
            {
                "mode": mode,
                "apiUrl": api_url,
                "baseUrl": base_url,
                "apiPort": api_port,
                "webPort": web_port,
                "project": project,
            }
        )
        return

    # native
    db_path = str(Path(tempfile.gettempdir()) / f"cyera-{run_id}.db")
    api = subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=sut / "apps/api",
        env={**os.environ, "PORT": str(api_port), "DATABASE_PATH": db_path, "LOG_LEVEL": "warn"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    web = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", str(web_port), "--host"],
        cwd=sut / "apps/web",
        env={**os.environ, "VITE_API_URL": api_url},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    _wait_http(f"{api_url}/api/health")
    _wait_http(base_url)
    _write_state(
        {
            "mode": mode,
            "apiUrl": api_url,
            "baseUrl": base_url,
            "apiPort": api_port,
            "webPort": web_port,
            "apiPid": api.pid,
            "webPid": web.pid,
            "dbPath": db_path,
        }
    )


def shutdown() -> None:
    """Tear down the per-run SUT instance; exercise Reset Data as final cleanup."""
    state = read_state()
    if not state:
        return

    try:
        req = urllib.request.Request(
            f"{state['apiUrl']}/api/admin/reset",
            method="POST",
            headers={"Content-Type": "application/json", "Authorization": "Bearer teardown"},
            data=b"{}",
        )
        urllib.request.urlopen(req, timeout=5)  # noqa: S310
    except Exception:  # noqa: BLE001
        pass

    if state.get("mode") == "docker" and state.get("project"):
        try:
            subprocess.run(
                ["docker", "compose", "-p", state["project"], "down", "-v"], cwd=_sut_dir()
            )
        except Exception:  # noqa: BLE001
            pass
    elif state.get("mode") == "native":
        for pid in (state.get("apiPid"), state.get("webPid")):
            if pid:
                try:
                    os.killpg(os.getpgid(pid), signal.SIGTERM)
                except Exception:  # noqa: BLE001
                    pass
        if state.get("dbPath"):
            try:
                os.remove(state["dbPath"])
            except Exception:  # noqa: BLE001
                pass

    try:
        _state_file().unlink()
    except Exception:  # noqa: BLE001
        pass
